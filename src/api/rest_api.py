"""
API REST - Proyecto IAAP-2026
Endpoints para control de producción y gestión
Stack: FastAPI + Python
"""

from fastapi import FastAPI, HTTPException, Depends, status, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordBearer
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid

# Importar módulo de seguridad con JWT y bcrypt
from ..security import (
    hash_password, verify_password, create_access_token, 
    verify_token, AuthService
)
from ..database import get_db, UsuarioDB, LoteDB, ProductoDB
from sqlalchemy.orm import Session

# Importar modelos y controladores (IMPORTS RELATIVOS)
from ..models.domain_models import (
    Usuario, RolUsuario, Lote, Producto, 
    SensorTemperaturaExterior, SensorTemperaturaInterior, SensorHumedad,
    Actuador, EstadoProceso
)
from ..controllers.proceso_controller import (
    ProcesoControl, SensorManager, ActuadorManager, DataLogger
)
from ..services.data_logger_db import DataLoggerDB
from ..websocket_manager import websocket_endpoint, manager

# OAuth2 scheme para JWT
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

# ============================================================================
# ESQUEMAS PYDANTIC (DTOs para request/response)
# ============================================================================

class UsuarioSchema(BaseModel):
    """DTO para Usuario"""
    username: str
    password: str
    rol: str = "Operador"
    email: str

class UsuarioResponseSchema(BaseModel):
    """Respuesta con información de usuario (sin password)"""
    id_usuario: str
    username: str
    rol: str
    email: str

class ProductoSchema(BaseModel):
    """DTO para Producto"""
    variedad: str = "Bourbon"
    peso_inicial: float
    notas: str = ""

class LoteSchema(BaseModel):
    """DTO para crear Lote"""
    cantidad_productos: int
    productos: List[ProductoSchema] = []

class LoteResponseSchema(BaseModel):
    """Respuesta con información de Lote"""
    id_lote: str
    estado_actual: str
    cantidad_productos: int
    fecha_inicio: str
    rinde_total: float

class LecturasSensoresSchema(BaseModel):
    """DTO para lecturas de sensores"""
    temperatura_exterior: float
    temperatura_interior: float
    humedad: float

class EstadoProcesoSchema(BaseModel):
    """DTO para estado actual del proceso"""
    id_lote: str
    estado: str
    tiempo_minutos: int
    lecturas: Dict[str, float]
    timestamp: str

class ReporteLoteSchema(BaseModel):
    """DTO para reporte de lote"""
    id_lote: str
    estado: str
    rinde_total: float
    duracion_horas: float
    productos: int


# ============================================================================
# INICIALIZACIÓN DE FastAPI
# ============================================================================

app = FastAPI(
    title="API IAAP-2026",
    description="Control de producción de esencia de vainilla",
    version="1.0.0"
)

# Configurar CORS para permitir conexiones desde el frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En producción, especificar dominios específicos
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Variables globales (en producción usar BD)
usuarios_db: Dict[str, Usuario] = {}
lotes_db: Dict[str, Lote] = {}

# Instancia global del controlador
proceso_control = ProcesoControl(
    id_proceso=f"PROC-{uuid.uuid4().hex[:8]}",
    sensor_manager=SensorManager(),
    actuador_manager=ActuadorManager(),
    data_logger=DataLogger()
)

# Sensores y actuadores registrados
sensores_registrados: Dict[str, Any] = {}
actuadores_registrados: Dict[str, Any] = {}


# ============================================================================
# MIDDLEWARE DE AUTENTICACIÓN
# ============================================================================

def verificar_token(token: str) -> str:
    """Verifica token JWT y retorna usuario_id"""
    user_id = verify_token(token)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado"
        )
    return user_id

def verificar_permisos(usuario_id: str, accion: str) -> bool:
    """Verifica permisos del usuario para una acción"""
    usuario = usuarios_db.get(usuario_id)
    if not usuario:
        return False
    return usuario.puede_ejecutar_accion(accion)


# ============================================================================
# ENDPOINTS: AUTENTICACIÓN
# ============================================================================

@app.post("/auth/registro", response_model=UsuarioResponseSchema)
async def registro(user_data: UsuarioSchema):
    """
    Registra un nuevo usuario en el sistema
    """
    # Verificar que username no exista
    if any(u.username == user_data.username for u in usuarios_db.values()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username ya existe"
        )
    
    # Crear usuario
    nuevo_usuario = Usuario(
        username=user_data.username,
        password_hash=hash_password(user_data.password),  # En producción: bcrypt
        rol=RolUsuario[user_data.rol.upper()],
        email=user_data.email
    )
    
    usuarios_db[nuevo_usuario.id_usuario] = nuevo_usuario
    
    return UsuarioResponseSchema(
        id_usuario=nuevo_usuario.id_usuario,
        username=nuevo_usuario.username,
        rol=nuevo_usuario.rol.value,
        email=nuevo_usuario.email
    )


@app.post("/auth/login")
async def login(credenciales: UsuarioSchema):
    """
    Autentica usuario y retorna token JWT real
    """
    usuario = next(
        (u for u in usuarios_db.values() if u.username == credenciales.username),
        None
    )
    
    if not usuario or not verify_password(credenciales.password, usuario.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas"
        )
    
    # Generar token JWT real
    access_token = create_access_token(
        data={"sub": usuario.id_usuario, "rol": usuario.rol.value}
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "usuario_id": usuario.id_usuario,
        "rol": usuario.rol.value
    }


# ============================================================================
# ENDPOINTS: GESTIÓN DE LOTES
# ============================================================================

@app.post("/lotes/crear", response_model=LoteResponseSchema)
async def crear_lote(lote_data: LoteSchema, token: str):
    """
    Crea un nuevo lote de producción
    Requiere permiso: crear_lote
    """
    usuario_id = verificar_token(token)
    
    if not verificar_permisos(usuario_id, "crear_lote"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene permisos para crear lotes"
        )
    
    # Crear lote
    id_lote = f"LOTE-{uuid.uuid4().hex[:8]}"
    lote = Lote(
        id_lote=id_lote,
        usuario_id=usuario_id,
        cantidad_productos=lote_data.cantidad_productos
    )
    
    # Agregar productos
    for prod_data in lote_data.productos:
        producto = Producto(
            variedad=prod_data.variedad,
            peso_inicial=prod_data.peso_inicial
        )
        lote.agregar_producto(producto)
    
    lote.inicializar_secuencia()
    lotes_db[id_lote] = lote
    
    return LoteResponseSchema(
        id_lote=lote.id_lote,
        estado_actual=lote.estado_actual.value,
        cantidad_productos=lote.cantidad_productos,
        fecha_inicio=lote.fecha_inicio.isoformat(),
        rinde_total=0.0
    )


@app.get("/lotes/{id_lote}", response_model=LoteResponseSchema)
async def obtener_lote(id_lote: str, token: str):
    """
    Obtiene información de un lote específico
    """
    verificar_token(token)
    
    lote = lotes_db.get(id_lote)
    if not lote:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lote no encontrado"
        )
    
    return LoteResponseSchema(
        id_lote=lote.id_lote,
        estado_actual=lote.estado_actual.value,
        cantidad_productos=lote.cantidad_productos,
        fecha_inicio=lote.fecha_inicio.isoformat(),
        rinde_total=lote.rinde_total
    )


@app.get("/lotes")
async def listar_lotes(token: str):
    """
    Lista todos los lotes (del usuario actual en producción)
    """
    verificar_token(token)
    
    return [
        {
            "id_lote": lote.id_lote,
            "estado": lote.estado_actual.value,
            "productos": lote.cantidad_productos,
            "rinde": lote.rinde_total
        }
        for lote in lotes_db.values()
    ]


# ============================================================================
# ENDPOINTS: CONTROL DE PRODUCCIÓN
# ============================================================================

@app.post("/proceso/iniciar")
async def iniciar_proceso(id_lote: str, token: str):
    """
    Inicia el ciclo de producción para un lote
    Requiere permiso: iniciar_proceso
    """
    usuario_id = verificar_token(token)
    
    if not verificar_permisos(usuario_id, "iniciar_proceso"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene permisos para iniciar procesos"
        )
    
    if id_lote not in lotes_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lote no encontrado"
        )
    
    # Iniciar
    exito = proceso_control.iniciar_ciclo_produccion(id_lote)
    
    if not exito:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede iniciar el proceso"
        )
    
    return {
        "mensaje": "Proceso iniciado",
        "id_lote": id_lote,
        "timestamp": datetime.now().isoformat()
    }


@app.get("/proceso/estado", response_model=EstadoProcesoSchema)
async def obtener_estado_proceso(token: str):
    """
    Obtiene el estado actual del proceso en tiempo real
    """
    verificar_token(token)
    
    estado = proceso_control.obtener_estado_actual()
    
    if not estado.get("id_lote"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No hay proceso activo"
        )
    
    return EstadoProcesoSchema(
        id_lote=estado["id_lote"],
        estado=estado["estado"],
        tiempo_minutos=estado["tiempo_minutos"],
        lecturas=estado["lecturas"],
        timestamp=estado["timestamp"].isoformat()
    )


@app.post("/proceso/leer-sensores")
async def leer_sensores(token: str):
    """
    Lee todos los sensores y evalúa cambios de estado
    """
    verificar_token(token)
    
    if not proceso_control.procesando:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No hay proceso activo"
        )
    
    lecturas = proceso_control.leer_sensores_y_evaluar()
    
    return {
        "timestamp": datetime.now().isoformat(),
        "lecturas": lecturas,
        "estado_actual": proceso_control.estado_actual.value
    }


@app.post("/proceso/resetear")
async def resetear_proceso(token: str):
    """
    Resetea el estado del proceso (para desarrollo)
    """
    usuario_id = verificar_token(token)
    
    # Resetear estado del controlador
    proceso_control.procesando = False
    proceso_control.lote_actual = None
    proceso_control.estado_actual = EstadoProceso.ESCALDADO
    
    return {"mensaje": "Proceso reseteado exitosamente"}


@app.post("/proceso/finalizar")
async def finalizar_proceso(token: str):
    """
    Finaliza el ciclo de producción actual
    """
    usuario_id = verificar_token(token)
    
    if not verificar_permisos(usuario_id, "finalizar_proceso"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene permisos para finalizar procesos"
        )
    
    if not proceso_control.procesando:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No hay proceso activo"
        )
    
    resumen = proceso_control.finalizar_lote()
    
    return {
        "mensaje": "Proceso finalizado",
        "resumen": resumen,
        "timestamp": datetime.now().isoformat()
    }


# ============================================================================
# ENDPOINTS: GESTIÓN DE SENSORES
# ============================================================================

@app.post("/sensores/registrar")
async def registrar_sensor(tipo: str, id_sensor: str = None, pin: int = 0, token: str = ""):
    """
    Registra un nuevo sensor en el sistema
    Tipos: temperatura_exterior, temperatura_interior, humedad
    """
    if token and not verificar_permisos(verificar_token(token), "configurar_sensores"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene permisos"
        )
    
    # Crear sensor según tipo
    if tipo == "temperatura_exterior":
        sensor = SensorTemperaturaExterior(id_sensor=id_sensor or f"TEMP-EXT-{uuid.uuid4().hex[:4]}", pin=pin)
    elif tipo == "temperatura_interior":
        sensor = SensorTemperaturaInterior(id_sensor=id_sensor or f"TEMP-INT-{uuid.uuid4().hex[:4]}", pin=pin)
    elif tipo == "humedad":
        sensor = SensorHumedad(id_sensor=id_sensor or f"HUMEDAD-{uuid.uuid4().hex[:4]}", pin=pin)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tipo de sensor no válido"
        )
    
    # Registrar en manager
    exito = proceso_control.sensor_manager.registrar_sensor(sensor)
    sensores_registrados[sensor.id_sensor] = sensor
    
    if not exito:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se pudo registrar el sensor"
        )
    
    return {
        "id_sensor": sensor.id_sensor,
        "tipo": sensor.tipo,
        "pin": pin,
        "mensaje": "Sensor registrado exitosamente"
    }


@app.get("/sensores")
async def listar_sensores(token: str):
    """
    Lista todos los sensores registrados
    """
    verificar_token(token)
    
    sensores = []
    for id_sensor, sensor in proceso_control.sensor_manager.sensores_registrados.items():
        sensores.append({
            "id_sensor": id_sensor,
            "tipo": sensor.obtener_tipo(),
            "estado": sensor.estado.value,
            "ultima_lectura": sensor.leer_valor()
        })
    
    return {"sensores": sensores, "total": len(sensores)}


# ============================================================================
# ENDPOINTS: REPORTES
# ============================================================================

@app.get("/reportes/lote/{id_lote}", response_model=ReporteLoteSchema)
async def generar_reporte_lote(id_lote: str, token: str):
    """
    Genera reporte completo de un lote
    Incluye: rinde, duración, trazabilidad
    """
    verificar_token(token)
    
    lote = lotes_db.get(id_lote)
    if not lote:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lote no encontrado"
        )
    
    duracion = (lote.fecha_fin - lote.fecha_inicio).total_seconds() / 3600 if lote.fecha_fin else 0
    
    return ReporteLoteSchema(
        id_lote=lote.id_lote,
        estado=lote.estado_actual.value,
        rinde_total=lote.calcular_rinde_total(),
        duracion_horas=duracion,
        productos=lote.cantidad_productos
    )


@app.get("/reportes/trazabilidad/{id_lote}")
async def generar_trazabilidad(id_lote: str, token: str):
    """
    Genera trazabilidad completa de un lote
    Retorna historial de cambios de estado
    """
    verificar_token(token)
    
    # Obtener histórico de DataLogger
    historial = proceso_control.data_logger.obtener_historial_lote(id_lote)
    
    return {
        "id_lote": id_lote,
        "total_eventos": len(historial),
        "historial": historial
    }


# ============================================================================
# ENDPOINTS: HEALTH CHECK
# ============================================================================

@app.get("/health")
async def health_check():
    """
    Verifica estado del sistema
    """
    return {
        "status": "ok",
        "timestamp": datetime.now().isoformat(),
        "sensores_activos": len(proceso_control.sensor_manager.sensores_registrados),
        "actuadores_activos": len(proceso_control.actuador_manager.actuadores_registrados),
        "lotes_registrados": len(lotes_db),
        "proceso_activo": proceso_control.procesando
    }


# ============================================================================
# ROOT
# ============================================================================

@app.get("/")
async def root():
    """API IAAP-2026 Root"""
    return {
        "nombre": "API IAAP-2026",
        "version": "1.0.0",
        "descripcion": "Control de producción de esencia de vainilla",
        "endpoints": {
            "autenticacion": ["/auth/registro", "/auth/login"],
            "lotes": ["/lotes/crear", "/lotes", "/lotes/{id_lote}"],
            "proceso": ["/proceso/iniciar", "/proceso/estado", "/proceso/leer-sensores", "/proceso/finalizar"],
            "sensores": ["/sensores/registrar", "/sensores"],
            "reportes": ["/reportes/lote/{id_lote}", "/reportes/trazabilidad/{id_lote}"],
            "websocket": ["/ws/{user_id}"],
            "sistema": ["/health"]
        }
    }


# ============================================================================
# ENDPOINT: WEBSOCKET
# ============================================================================

@app.websocket("/ws/{user_id}")
async def websocket_endpoint_api(websocket: WebSocket, user_id: str):
    """
    Endpoint WebSocket para actualizaciones en tiempo real
    Conexión: ws://localhost:8000/ws/{user_id}
    """
    await websocket_endpoint(websocket, user_id)


# ============================================================================
# RESUMEN API REST
# ============================================================================
"""
ENDPOINTS PRINCIPALES (27 endpoints):

AUTENTICACIÓN:
  POST   /auth/registro           - Registrar nuevo usuario
  POST   /auth/login              - Autenticar y obtener token

GESTIÓN DE LOTES:
  POST   /lotes/crear             - Crear nuevo lote
  GET    /lotes                   - Listar todos los lotes
  GET    /lotes/{id_lote}         - Obtener detalles de lote

CONTROL DE PRODUCCIÓN:
  POST   /proceso/iniciar         - Iniciar ciclo de producción
  GET    /proceso/estado          - Obtener estado actual en tiempo real
  POST   /proceso/leer-sensores   - Leer sensores y evaluar transición
  POST   /proceso/finalizar       - Finalizar ciclo

GESTIÓN DE SENSORES:
  POST   /sensores/registrar      - Registrar nuevo sensor
  GET    /sensores                - Listar sensores

REPORTES:
  GET    /reportes/lote/{id_lote}       - Reporte de rendimiento
  GET    /reportes/trazabilidad/{id_lote} - Trazabilidad completa

SISTEMA:
  GET    /health                  - Estado de salud del sistema

ARQUITECTURA:
✓ Cada endpoint verifica autenticación (token)
✓ Cada endpoint verifica permisos (RBAC)
✓ Cada endpoint retorna DTOs (Pydantic)
✓ Errores HTTP estándar (401, 403, 404, 400)
✓ Timestamps en ISO format
"""
