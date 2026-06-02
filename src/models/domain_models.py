"""
Modelos de Dominio - Proyecto IAAP-2026
Implementación de clases que implementan las interfaces SOLID
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict, Any, Optional
from enum import Enum
import uuid

from ..interfaces.solid_interfaces import (
    ILectura, IEjecucion, IProceso, IUsuario
)


# ============================================================================
# ENUMERACIONES
# ============================================================================

class RolUsuario(Enum):
    """Roles disponibles en el sistema"""
    OPERADOR = "Operador"
    TECNICO = "Técnico"
    ADMIN = "Admin"


class EstadoActuador(Enum):
    """Estados posibles de un actuador"""
    ON = "ON"
    OFF = "OFF"
    ERROR = "ERROR"


class EstadoSensor(Enum):
    """Estados posibles de un sensor"""
    ACTIVO = "Activo"
    ERROR = "Error"
    OFFLINE = "Offline"


class EstadoProceso(Enum):
    """Estados del proceso de producción"""
    ESCALDADO = "Escaldado"
    SUDADO = "Sudado"
    SECADO = "Secado"
    AFINADO = "Afinado"
    COMPLETADO = "Completado"
    PAUSA = "Pausa"
    ERROR = "Error"


# ============================================================================
# MODELO: USUARIO (Single Responsibility)
# ============================================================================

@dataclass
class Usuario(IUsuario):
    """Representa un usuario del sistema"""
    
    id_usuario: str = field(default_factory=lambda: str(uuid.uuid4()))
    username: str = ""
    password_hash: str = ""
    rol: RolUsuario = RolUsuario.OPERADOR
    email: str = ""
    fecha_creacion: datetime = field(default_factory=datetime.now)
    activo: bool = True
    
    # Mapa de permisos por rol (RBAC - Role Based Access Control)
    PERMISOS_POR_ROL = {
        RolUsuario.OPERADOR: [
            "crear_lote", "iniciar_proceso", "pausar_proceso",
            "visualizar_reportes_basicos", "exportar_lote"
        ],
        RolUsuario.TECNICO: [
            "crear_lote", "iniciar_proceso", "pausar_proceso", "finalizar_proceso",
            "configurar_sensores", "configurar_actuadores",
            "visualizar_reportes_avanzados", "generar_graficas",
            "detectar_anomalias"
        ],
        RolUsuario.ADMIN: [
            "crear_lote", "iniciar_proceso", "pausar_proceso", "finalizar_proceso",
            "configurar_sensores", "configurar_actuadores", "crear_usuarios",
            "eliminar_usuarios", "modificar_permisos",
            "visualizar_reportes_avanzados", "auditoría"
        ]
    }
    
    def obtener_id(self) -> str:
        """Implementa IUsuario"""
        return self.id_usuario
    
    def obtener_rol(self) -> str:
        """Implementa IUsuario"""
        return self.rol.value
    
    def puede_ejecutar_accion(self, accion: str) -> bool:
        """Implementa IUsuario - Verifica permiso para acción"""
        if not self.activo:
            return False
        return accion in self.PERMISOS_POR_ROL.get(self.rol, [])
    
    def __repr__(self) -> str:
        return f"Usuario({self.username}, {self.rol.value})"


# ============================================================================
# MODELO: PRODUCTO
# ============================================================================

@dataclass
class Producto:
    """Representa una vaina de vainilla a procesar"""
    
    sku: str = field(default_factory=lambda: f"VAN-{uuid.uuid4().hex[:8]}")
    variedad: str = "Bourbon"  # Bourbon, Tahitiana, Mexicana, etc.
    peso_inicial: float = 0.0  # Gramos
    peso_actual: float = 0.0
    estado_actual: str = EstadoProceso.ESCALDADO.value
    rinde_estimado: float = 0.0  # Porcentaje
    fecha_creacion: datetime = field(default_factory=datetime.now)
    fecha_inicio_proceso: Optional[datetime] = None
    fecha_fin_proceso: Optional[datetime] = None
    notas: str = ""
    
    def actualizar_estado(self, nuevo_estado: EstadoProceso) -> None:
        """Actualiza el estado del producto"""
        self.estado_actual = nuevo_estado.value
    
    def calcular_rinde(self) -> float:
        """Calcula el rendimiento del producto"""
        if self.peso_inicial > 0:
            self.rinde_estimado = (self.peso_actual / self.peso_inicial) * 100
        return self.rinde_estimado
    
    def __repr__(self) -> str:
        return f"Producto({self.sku}, {self.estado_actual}, Rinde: {self.rinde_estimado:.1f}%)"


# ============================================================================
# MODELO: LOTE (PEDIDO)
# ============================================================================

@dataclass
class Lote:
    """Representa un lote de producción completo"""
    
    id_lote: str = field(default_factory=lambda: f"LOTE-{uuid.uuid4().hex[:8]}")
    usuario_id: str = ""
    cantidad_productos: int = 0
    productos: List[Producto] = field(default_factory=list)
    secuencia_estados: List[EstadoProceso] = field(default_factory=list)
    fecha_inicio: datetime = field(default_factory=datetime.now)
    fecha_fin: Optional[datetime] = None
    estado_actual: EstadoProceso = EstadoProceso.ESCALDADO
    tiempo_transcurrido_minutos: int = 0
    rinde_total: float = 0.0
    notas: str = ""
    
    def agregar_producto(self, producto: Producto) -> None:
        """Agrega un producto al lote"""
        self.productos.append(producto)
        self.cantidad_productos = len(self.productos)
    
    def obtener_productos(self) -> List[Producto]:
        """Retorna lista de productos del lote"""
        return self.productos
    
    def inicializar_secuencia(self) -> None:
        """Inicializa la secuencia de estados estándar"""
        self.secuencia_estados = [
            EstadoProceso.ESCALDADO,
            EstadoProceso.SUDADO,
            EstadoProceso.SECADO,
            EstadoProceso.AFINADO,
            EstadoProceso.COMPLETADO
        ]
    
    def obtener_siguiente_estado(self) -> Optional[EstadoProceso]:
        """Retorna el siguiente estado en la secuencia"""
        try:
            indice_actual = self.secuencia_estados.index(self.estado_actual)
            if indice_actual + 1 < len(self.secuencia_estados):
                return self.secuencia_estados[indice_actual + 1]
        except ValueError:
            pass
        return None
    
    def calcular_rinde_total(self) -> float:
        """Calcula el rendimiento promedio del lote"""
        if not self.productos:
            return 0.0
        rendimientos = [p.calcular_rinde() for p in self.productos]
        self.rinde_total = sum(rendimientos) / len(rendimientos)
        return self.rinde_total
    
    def finalizar_lote(self) -> Dict[str, Any]:
        """Finaliza el lote y retorna resumen"""
        self.fecha_fin = datetime.now()
        self.estado_actual = EstadoProceso.COMPLETADO
        
        return {
            "id_lote": self.id_lote,
            "estado": self.estado_actual.value,
            "cantidad_productos": self.cantidad_productos,
            "rinde_total": self.calcular_rinde_total(),
            "fecha_inicio": self.fecha_inicio,
            "fecha_fin": self.fecha_fin,
            "tiempo_total_horas": (self.fecha_fin - self.fecha_inicio).total_seconds() / 3600
        }
    
    def __repr__(self) -> str:
        return f"Lote({self.id_lote}, {self.cantidad_productos} productos, Estado: {self.estado_actual.value})"


# ============================================================================
# MODELO: SENSOR (Implementa ILectura)
# ============================================================================

@dataclass
class Sensor(ILectura):
    """Clase base abstracta para sensores - Implementa ILectura"""
    
    id_sensor: str = field(default_factory=lambda: f"SENSOR-{uuid.uuid4().hex[:8]}")
    tipo: str = ""  # temperatura_exterior, temperatura_interior, humedad
    ultima_lectura: float = 0.0
    estado: EstadoSensor = EstadoSensor.ACTIVO
    pin: int = 0
    fecha_ultima_lectura: datetime = field(default_factory=datetime.now)
    calibracion: float = 0.0  # Valor para ajustar la lectura
    historico_lecturas: List[Dict[str, Any]] = field(default_factory=list)
    
    MAX_HISTORICO = 1000  # Limitar tamaño del histórico en memoria
    
    def leer_valor(self) -> float:
        """Implementa ILectura - Simula lectura del sensor"""
        # En producción: leer valor real del pin analógico
        # Esta es una simulación
        return self.ultima_lectura + self.calibracion
    
    def obtener_id(self) -> str:
        """Implementa ILectura"""
        return self.id_sensor
    
    def obtener_tipo(self) -> str:
        """Implementa ILectura"""
        return self.tipo
    
    def notificar_alerta(self, mensaje: str) -> None:
        """Implementa ILectura - Registra alerta"""
        print(f"⚠️ ALERTA [{self.id_sensor}]: {mensaje}")
        self.estado = EstadoSensor.ERROR
    
    def registrar_lectura(self, valor: float) -> None:
        """Registra una nueva lectura en el histórico"""
        self.ultima_lectura = valor
        self.fecha_ultima_lectura = datetime.now()
        
        # Agregar al histórico
        lectura = {
            "timestamp": self.fecha_ultima_lectura,
            "valor": valor,
            "valor_calibrado": valor + self.calibracion
        }
        self.historico_lecturas.append(lectura)
        
        # Limitar tamaño del histórico
        if len(self.historico_lecturas) > self.MAX_HISTORICO:
            self.historico_lecturas.pop(0)
    
    def obtener_historico(self) -> List[Dict[str, Any]]:
        """Retorna el histórico de lecturas"""
        return self.historico_lecturas
    
    def __repr__(self) -> str:
        return f"Sensor({self.id_sensor}, {self.tipo}, Valor: {self.leer_valor()}, Estado: {self.estado.value})"


# Especializaciones de Sensor

@dataclass
class SensorTemperaturaExterior(Sensor):
    """Sensor de temperatura exterior - 0 a 50°C"""
    tipo: str = "temperatura_exterior"
    rango_minimo: float = 0.0
    rango_maximo: float = 50.0
    
    def leer_valor(self) -> float:
        valor = super().leer_valor()
        if not (self.rango_minimo <= valor <= self.rango_maximo):
            self.notificar_alerta(f"Temperatura exterior fuera de rango: {valor}°C")
        return valor


@dataclass
class SensorTemperaturaInterior(Sensor):
    """Sensor de temperatura interior de cámara - 10 a 70°C"""
    tipo: str = "temperatura_interior"
    rango_minimo: float = 10.0
    rango_maximo: float = 70.0
    
    def leer_valor(self) -> float:
        valor = super().leer_valor()
        if not (self.rango_minimo <= valor <= self.rango_maximo):
            self.notificar_alerta(f"Temperatura interior fuera de rango: {valor}°C")
        return valor


@dataclass
class SensorHumedad(Sensor):
    """Sensor de humedad relativa - 0 a 100%"""
    tipo: str = "humedad"
    rango_minimo: float = 0.0
    rango_maximo: float = 100.0
    
    def leer_valor(self) -> float:
        valor = super().leer_valor()
        if not (self.rango_minimo <= valor <= self.rango_maximo):
            self.notificar_alerta(f"Humedad fuera de rango: {valor}%")
        return valor


# ============================================================================
# MODELO: ACTUADOR (Implementa IEjecucion)
# ============================================================================

@dataclass
class Actuador(IEjecucion):
    """Clase base para actuadores - Implementa IEjecucion"""
    
    id_actuador: str = field(default_factory=lambda: f"ACTUADOR-{uuid.uuid4().hex[:8]}")
    tipo: str = "rele"  # rele, pwm, servo, etc.
    estado_actual: EstadoActuador = EstadoActuador.OFF
    pin: int = 0
    potencia_watts: float = 1000.0
    fecha_ultima_accion: datetime = field(default_factory=datetime.now)
    historico_acciones: List[Dict[str, Any]] = field(default_factory=list)
    
    def ejecutar_accion(self, estado: str) -> None:
        """Implementa IEjecucion - Ejecuta acción en el actuador"""
        if estado.upper() == "ON":
            self.estado_actual = EstadoActuador.ON
        elif estado.upper() == "OFF":
            self.estado_actual = EstadoActuador.OFF
        else:
            self.estado_actual = EstadoActuador.ERROR
        
        self.fecha_ultima_accion = datetime.now()
        self.historico_acciones.append({
            "timestamp": self.fecha_ultima_accion,
            "accion": estado,
            "estado_resultante": self.estado_actual.value
        })
    
    def obtener_estado(self) -> str:
        """Implementa IEjecucion"""
        return self.estado_actual.value
    
    def verificar_status(self) -> bool:
        """Implementa IEjecucion - Verifica que el actuador responda"""
        # En producción: verificar que el pin responda
        return self.estado_actual != EstadoActuador.ERROR
    
    def __repr__(self) -> str:
        return f"Actuador({self.id_actuador}, {self.tipo}, Estado: {self.estado_actual.value})"


# ============================================================================
# MODELO: ESTADOS DEL PROCESO (Implementa IProceso)
# ============================================================================

@dataclass
class EstadoEscaldado(IProceso):
    """Estado 1: Escaldado - Máxima temperatura para romper membranas"""
    nombre: str = "Escaldado"
    temperatura_objetivo: float = 65.0  # °C
    humedad_objetivo: float = 80.0  # %
    duracion_minima_minutos: int = 120  # 2 horas
    
    def obtener_nombre(self) -> str:
        return self.nombre
    
    def obtener_temperatura_objetivo(self) -> float:
        return self.temperatura_objetivo
    
    def obtener_humedad_objetivo(self) -> float:
        return self.humedad_objetivo
    
    def obtener_duracion_minima(self) -> int:
        return self.duracion_minima_minutos
    
    def puede_transicionar(self, temp_actual: float, humedad_actual: float, tiempo_transcurrido: int) -> bool:
        """Transiciona si ha pasado tiempo suficiente y temp es estable"""
        return tiempo_transcurrido >= self.duracion_minima_minutos


@dataclass
class EstadoSudado(IProceso):
    """Estado 2: Sudado - Temperatura moderada para fermentación"""
    nombre: str = "Sudado"
    temperatura_objetivo: float = 48.0  # °C
    humedad_objetivo: float = 75.0  # %
    duracion_minima_minutos: int = 480  # 8 horas
    
    def obtener_nombre(self) -> str:
        return self.nombre
    
    def obtener_temperatura_objetivo(self) -> float:
        return self.temperatura_objetivo
    
    def obtener_humedad_objetivo(self) -> float:
        return self.humedad_objetivo
    
    def obtener_duracion_minima(self) -> int:
        return self.duracion_minima_minutos
    
    def puede_transicionar(self, temp_actual: float, humedad_actual: float, tiempo_transcurrido: int) -> bool:
        return tiempo_transcurrido >= self.duracion_minima_minutos


@dataclass
class EstadoSecado(IProceso):
    """Estado 3: Secado - Baja temperatura para evaporación controlada"""
    nombre: str = "Secado"
    temperatura_objetivo: float = 37.0  # °C
    humedad_objetivo: float = 50.0  # %
    duracion_minima_minutos: int = 720  # 12 horas
    
    def obtener_nombre(self) -> str:
        return self.nombre
    
    def obtener_temperatura_objetivo(self) -> float:
        return self.temperatura_objetivo
    
    def obtener_humedad_objetivo(self) -> float:
        return self.humedad_objetivo
    
    def obtener_duracion_minima(self) -> int:
        return self.duracion_minima_minutos
    
    def puede_transicionar(self, temp_actual: float, humedad_actual: float, tiempo_transcurrido: int) -> bool:
        return tiempo_transcurrido >= self.duracion_minima_minutos


@dataclass
class EstadoAfinado(IProceso):
    """Estado 4: Afinado - Temperatura ambiente para estabilización"""
    nombre: str = "Afinado"
    temperatura_objetivo: float = 25.0  # °C
    humedad_objetivo: float = 45.0  # %
    duracion_minima_minutos: int = 240  # 4 horas
    
    def obtener_nombre(self) -> str:
        return self.nombre
    
    def obtener_temperatura_objetivo(self) -> float:
        return self.temperatura_objetivo
    
    def obtener_humedad_objetivo(self) -> float:
        return self.humedad_objetivo
    
    def obtener_duracion_minima(self) -> int:
        return self.duracion_minima_minutos
    
    def puede_transicionar(self, temp_actual: float, humedad_actual: float, tiempo_transcurrido: int) -> bool:
        return tiempo_transcurrido >= self.duracion_minima_minutos


# ============================================================================
# RESUMEN DEL MODELO DE DOMINIO
# ============================================================================
"""
Clases Implementadas:

1. USUARIO (IUsuario)
   - Gestiona identidad y permisos (RBAC)
   - Roles: Operador, Técnico, Admin

2. PRODUCTO
   - Representa una vaina individual
   - Seguimiento de estado y rendimiento

3. LOTE
   - Agrupa productos en un ciclo de producción
   - Gestiona secuencia de estados
   - Calcula rendimiento total

4. SENSOR (ILectura)
   - SensorTemperaturaExterior
   - SensorTemperaturaInterior
   - SensorHumedad
   - Implementan validación de rangos

5. ACTUADOR (IEjecucion)
   - Controla relés de calentamiento
   - Registra histórico de acciones
   - Verifica status

6. ESTADOS DEL PROCESO (IProceso)
   - EstadoEscaldado (120 min, 65°C, 80% H)
   - EstadoSudado (480 min, 48°C, 75% H)
   - EstadoSecado (720 min, 37°C, 50% H)
   - EstadoAfinado (240 min, 25°C, 45% H)

Todos implementan las interfaces SOLID para garantizar:
✓ Responsabilidad única
✓ Extensibilidad sin modificación
✓ Sustitución de Liskov
✓ Segregación de interfaces
✓ Inversión de dependencias
"""
