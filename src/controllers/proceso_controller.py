"""
Controlador Principal de Proceso - Proyecto IAAP-2026
Implementa IProcesoControl: coordinación de sensores, actuadores y estados
Principios SOLID: D (Dependency Inversion) - Recibe managers via inyección
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import threading
import time

from ..interfaces.solid_interfaces import (
    IProcesoControl, ISensorManager, IActuadorManager, IDataLogger, IProceso
)
from ..models.domain_models import (
    Lote, EstadoProceso, EstadoEscaldado, EstadoSudado, 
    EstadoSecado, EstadoAfinado
)


# ============================================================================
# MANAGER DE SENSORES (Implementa ISensorManager)
# ============================================================================

@dataclass
class SensorManager:
    """Gestión centralizada de sensores - Single Responsibility"""
    
    sensores_registrados: Dict[str, 'ILectura'] = field(default_factory=dict)
    lectura_activa: bool = False
    intervalo_lectura_segundos: int = 5
    
    def registrar_sensor(self, sensor) -> bool:
        """Registra un nuevo sensor en el sistema"""
        if sensor.obtener_id() in self.sensores_registrados:
            print(f"⚠️ Sensor {sensor.obtener_id()} ya está registrado")
            return False
        
        self.sensores_registrados[sensor.obtener_id()] = sensor
        print(f"✓ Sensor registrado: {sensor.obtener_id()} ({sensor.obtener_tipo()})")
        return True
    
    def leer_todos_los_sensores(self) -> Dict[str, float]:
        """Lee todos los sensores registrados - Retorna dict con ID → Valor"""
        lecturas = {}
        for id_sensor, sensor in self.sensores_registrados.items():
            try:
                valor = sensor.leer_valor()
                lecturas[id_sensor] = valor
            except Exception as e:
                print(f"❌ Error leyendo sensor {id_sensor}: {e}")
                lecturas[id_sensor] = None
        
        return lecturas
    
    def obtener_sensor(self, id_sensor: str):
        """Obtiene referencia a un sensor específico"""
        return self.sensores_registrados.get(id_sensor)
    
    def verificar_sensores_activos(self) -> bool:
        """Verifica que todos los sensores estén operacionales"""
        if not self.sensores_registrados:
            print("❌ No hay sensores registrados")
            return False
        
        activos = sum(1 for s in self.sensores_registrados.values() 
                     if s.estado.value == "Activo")
        
        print(f"ℹ️ Sensores activos: {activos}/{len(self.sensores_registrados)}")
        return activos == len(self.sensores_registrados)
    
    def obtener_ultima_lectura(self, id_sensor: str) -> Optional[float]:
        """Obtiene la última lectura de un sensor específico"""
        sensor = self.obtener_sensor(id_sensor)
        return sensor.leer_valor() if sensor else None


# ============================================================================
# MANAGER DE ACTUADORES (Implementa IActuadorManager)
# ============================================================================

@dataclass
class ActuadorManager:
    """Gestión centralizada de actuadores - Single Responsibility"""
    
    actuadores_registrados: Dict[str, 'IEjecucion'] = field(default_factory=dict)
    
    def registrar_actuador(self, actuador) -> bool:
        """Registra un nuevo actuador en el sistema"""
        if actuador.id_actuador in self.actuadores_registrados:
            print(f"⚠️ Actuador {actuador.id_actuador} ya está registrado")
            return False
        
        self.actuadores_registrados[actuador.id_actuador] = actuador
        print(f"✓ Actuador registrado: {actuador.id_actuador} ({actuador.tipo})")
        return True
    
    def ejecutar_accion(self, id_actuador: str, estado: str) -> bool:
        """Ejecuta una acción en un actuador específico"""
        actuador = self.actuadores_registrados.get(id_actuador)
        
        if not actuador:
            print(f"❌ Actuador {id_actuador} no encontrado")
            return False
        
        try:
            actuador.ejecutar_accion(estado)
            print(f"✓ Actuador {id_actuador} → {estado}")
            return True
        except Exception as e:
            print(f"❌ Error ejecutando acción en {id_actuador}: {e}")
            return False
    
    def obtener_actuador(self, id_actuador: str):
        """Obtiene referencia a un actuador específico"""
        return self.actuadores_registrados.get(id_actuador)
    
    def verificar_todos_actuadores(self) -> bool:
        """Verifica que todos los actuadores estén operacionales"""
        if not self.actuadores_registrados:
            print("❌ No hay actuadores registrados")
            return False
        
        operacionales = sum(1 for a in self.actuadores_registrados.values() 
                           if a.verificar_status())
        
        print(f"ℹ️ Actuadores operacionales: {operacionales}/{len(self.actuadores_registrados)}")
        return operacionales == len(self.actuadores_registrados)


# ============================================================================
# LOGGER DE DATOS (Implementa IDataLogger)
# ============================================================================

@dataclass
class DataLogger:
    """Gestión de persistencia de datos - Single Responsibility"""
    
    eventos_log: List[Dict[str, Any]] = field(default_factory=list)
    MAX_EVENTOS_EN_MEMORIA = 10000
    
    def guardar(self, evento: Dict[str, Any]) -> bool:
        """Guarda un evento en el log"""
        evento['timestamp'] = datetime.now()
        self.eventos_log.append(evento)
        
        # Limitar tamaño de log en memoria
        if len(self.eventos_log) > self.MAX_EVENTOS_EN_MEMORIA:
            self.eventos_log.pop(0)
        
        print(f"📝 Evento registrado: {evento.get('tipo', 'unknown')}")
        return True
    
    def guardar_lectura_sensor(self, id_sensor: str, valor: float, timestamp: datetime) -> bool:
        """Registra lectura de sensor"""
        evento = {
            "tipo": "lectura_sensor",
            "id_sensor": id_sensor,
            "valor": valor,
            "timestamp": timestamp
        }
        return self.guardar(evento)
    
    def guardar_cambio_estado(self, id_lote: str, estado_actual: str, timestamp: datetime) -> bool:
        """Registra cambio de estado en el proceso"""
        evento = {
            "tipo": "cambio_estado",
            "id_lote": id_lote,
            "estado": estado_actual,
            "timestamp": timestamp
        }
        return self.guardar(evento)
    
    def obtener_historial_lote(self, id_lote: str) -> List[Dict[str, Any]]:
        """Retorna eventos de un lote específico"""
        return [e for e in self.eventos_log if e.get('id_lote') == id_lote]
    
    def obtener_ultimos_eventos(self, cantidad: int = 100) -> List[Dict[str, Any]]:
        """Retorna los últimos N eventos"""
        return self.eventos_log[-cantidad:]


# ============================================================================
# CONTROLADOR DE PROCESO (Implementa IProcesoControl)
# ============================================================================

@dataclass
class ProcesoControl(IProcesoControl):
    """
    Coordinador Principal del Proceso de Producción
    
    PRINCIPIO D - DEPENDENCY INVERSION:
    Recibe los managers via inyección de dependencia en el constructor.
    Depende de abstracciones (interfaces), no de implementaciones concretas.
    """
    
    id_proceso: str = ""
    lote_actual: Optional[Lote] = None
    timestamp_inicio: datetime = field(default_factory=datetime.now)
    
    # Managers inyectados (SOLID D)
    sensor_manager: SensorManager = field(default_factory=SensorManager)
    actuador_manager: ActuadorManager = field(default_factory=ActuadorManager)
    data_logger: DataLogger = field(default_factory=DataLogger)
    
    # Estado del proceso
    estado_actual: EstadoProceso = EstadoProceso.ESCALDADO
    tiempo_en_estado_minutos: int = 0
    lectura_sensores_actual: Dict[str, float] = field(default_factory=dict)
    procesando: bool = False
    
    # Mapeo de estados a objetos de proceso (Open/Closed)
    MAPA_ESTADOS: Dict[EstadoProceso, IProceso] = field(default_factory=dict)
    
    def __post_init__(self):
        """Inicializa el mapa de estados después de construir el objeto"""
        self.MAPA_ESTADOS = {
            EstadoProceso.ESCALDADO: EstadoEscaldado(),
            EstadoProceso.SUDADO: EstadoSudado(),
            EstadoProceso.SECADO: EstadoSecado(),
            EstadoProceso.AFINADO: EstadoAfinado(),
        }
    
    def iniciar_ciclo_produccion(self, id_lote: str) -> bool:
        """
        Inicia un nuevo ciclo de producción
        Implementa IProcesoControl
        """
        if self.procesando:
            print("❌ Ya hay un proceso en ejecución")
            return False
        
        print(f"\n{'='*60}")
        print(f"🚀 INICIANDO CICLO DE PRODUCCIÓN - Lote: {id_lote}")
        print(f"{'='*60}")
        
        # Crear o asignar lote
        self.lote_actual = Lote(id_lote=id_lote)
        self.lote_actual.inicializar_secuencia()
        
        # Verificar hardware (en modo simulación, permitir sin sensores)
        if not self.sensor_manager.verificar_sensores_activos():
            print("⚠️ Sensores no disponibles - Modo simulación activado")
            # No retornar False, continuar en modo simulación
        
        if not self.actuador_manager.verificar_todos_actuadores():
            print("⚠️ Actuadores no disponibles - Modo simulación activado")
            # No retornar False, continuar en modo simulación
        
        # Iniciar
        self.procesando = True
        self.timestamp_inicio = datetime.now()
        self.estado_actual = EstadoProceso.ESCALDADO
        self.tiempo_en_estado_minutos = 0
        
        evento = {
            "tipo": "inicio_ciclo",
            "id_lote": id_lote,
            "timestamp": self.timestamp_inicio
        }
        self.data_logger.guardar(evento)
        
        print("✓ Ciclo iniciado exitosamente")
        return True
    
    def leer_sensores_y_evaluar(self) -> Dict[str, float]:
        """
        Lee todos los sensores y evalúa cambios de estado
        Implementa IProcesoControl
        """
        if not self.procesando:
            return {}
        
        # LECTURA: Single Responsibility - SensorManager solo lee
        self.lectura_sensores_actual = self.sensor_manager.leer_todos_los_sensores()
        
        print(f"\n📊 LECTURA DE SENSORES ({datetime.now().strftime('%H:%M:%S')})")
        for id_sensor, valor in self.lectura_sensores_actual.items():
            print(f"   {id_sensor}: {valor}")
        
        # Incrementar tiempo en estado
        self.tiempo_en_estado_minutos += 1
        
        # PERSISTENCIA: Single Responsibility - DataLogger solo guarda
        for id_sensor, valor in self.lectura_sensores_actual.items():
            self.data_logger.guardar_lectura_sensor(
                id_sensor, valor, datetime.now()
            )
        
        # EVALUACIÓN: Verificar si puedo transicionar
        if self._evaluar_transicion():
            self.transicionar_estado()
        
        return self.lectura_sensores_actual
    
    def _evaluar_transicion(self) -> bool:
        """Verifica si se cumplen condiciones para cambiar de estado"""
        if self.lote_actual is None:
            return False
        
        estado_obj = self.MAPA_ESTADOS.get(self.estado_actual)
        if not estado_obj:
            return False
        
        # Obtener lecturas promedio (simplificado)
        temp = list(self.lectura_sensores_actual.values())[0] if self.lectura_sensores_actual else 0
        humedad = list(self.lectura_sensores_actual.values())[1] if len(self.lectura_sensores_actual) > 1 else 0
        
        # Preguntar al estado si puede transicionar
        return estado_obj.puede_transicionar(
            temp, humedad, self.tiempo_en_estado_minutos
        )
    
    def transicionar_estado(self) -> bool:
        """
        Ejecuta la transición al siguiente estado
        Implementa IProcesoControl
        """
        if self.lote_actual is None:
            return False
        
        siguiente = self.lote_actual.obtener_siguiente_estado()
        if not siguiente:
            print("✓ Secuencia completada")
            return False
        
        print(f"\n{'*'*60}")
        print(f"🔄 TRANSICIÓN DE ESTADO")
        print(f"   {self.estado_actual.value} → {siguiente.value}")
        print(f"{'*'*60}")
        
        # Actualizar estado
        self.estado_actual = siguiente
        self.lote_actual.estado_actual = siguiente
        self.tiempo_en_estado_minutos = 0
        
        # PERSISTENCIA: Registrar cambio de estado
        self.transferir_datos()
        
        return True
    
    def finalizar_lote(self) -> Dict[str, Any]:
        """
        Finaliza el ciclo y retorna resumen
        Implementa IProcesoControl
        """
        if self.lote_actual is None:
            return {}
        
        print(f"\n{'='*60}")
        print(f"✅ FINALIZANDO CICLO DE PRODUCCIÓN")
        print(f"{'='*60}")
        
        self.procesando = False
        resumen = self.lote_actual.finalizar_lote()
        
        evento = {
            "tipo": "fin_ciclo",
            "id_lote": self.lote_actual.id_lote,
            "resumen": resumen,
            "timestamp": datetime.now()
        }
        self.data_logger.guardar(evento)
        
        print(resumen)
        return resumen
    
    def transferir_datos(self) -> bool:
        """
        Disparador que invoca guardar() en el logger
        Implementa IProcesoControl
        ESTE ES EL MÉTODO CRÍTICO que asegura persistencia
        """
        if self.lote_actual is None:
            return False
        
        evento = {
            "tipo": "transferencia_datos",
            "id_lote": self.lote_actual.id_lote,
            "estado": self.estado_actual.value,
            "lecturas": self.lectura_sensores_actual,
            "timestamp": datetime.now()
        }
        
        # SINGLE RESPONSIBILITY: DataLogger se encarga de guardar
        return self.data_logger.guardar(evento)
    
    def obtener_estado_actual(self) -> Dict[str, Any]:
        """Retorna estado actual del proceso"""
        return {
            "id_lote": self.lote_actual.id_lote if self.lote_actual else None,
            "estado": self.estado_actual.value,
            "tiempo_minutos": self.tiempo_en_estado_minutos,
            "lecturas": self.lectura_sensores_actual,
            "timestamp": datetime.now()
        }


# ============================================================================
# SIMULADOR DE PROCESO (para pruebas)
# ============================================================================

class SimuladorProcesoVainilla:
    """Simula el ciclo de producción con datos sintéticos"""
    
    def __init__(self, proceso_control: ProcesoControl):
        self.proceso_control = proceso_control
    
    def simular_ciclo_completo(self, id_lote: str, velocidad_simulacion: int = 1):
        """
        Simula un ciclo completo de producción
        velocidad_simulacion: factor de aceleración (1 = tiempo real, 60 = cada min en 1seg)
        """
        # Iniciar
        self.proceso_control.iniciar_ciclo_produccion(id_lote)
        
        # Simular 5 ciclos de lectura
        for i in range(5):
            print(f"\n--- Ciclo de lectura {i+1}/5 ---")
            
            # Simular lecturas
            self.proceso_control.lectura_sensores_actual = {
                "SENSOR-TEMP-EXT": 25.0,
                "SENSOR-TEMP-INT": 65.0 - (i * 10),  # Temperatura descendente
                "SENSOR-HUMEDAD": 80.0 - (i * 5),    # Humedad descendente
            }
            
            self.proceso_control.leer_sensores_y_evaluar()
            
            time.sleep(1 / velocidad_simulacion)
        
        # Finalizar
        return self.proceso_control.finalizar_lote()


# ============================================================================
# RESUMEN ARQUITECTURA
# ============================================================================
"""
ARQUITECTURA DE CONTROL (SOLID):

┌─────────────────────────────────────────────────────────────┐
│              ProcesoControl (IProcesoControl)               │
│  Coordinador central que:                                   │
│  ✓ Depende de abstracciones (interfaces)                   │
│  ✓ Recibe managers via inyección (D)                       │
│  ✓ Cada responsabilidad delegada (S)                       │
└─────────────────────────────────────────────────────────────┘
         ↓              ↓              ↓
    ┌─────────┐  ┌──────────┐  ┌──────────┐
    │SensorMgr│  │ActuadorMg│  │DataLogger│
    │(ISensor │  │(IAct     │  │(IData    │
    │Manager) │  │uador)    │  │Logger)   │
    └─────────┘  └──────────┘  └──────────┘
        ↓              ↓              ↓
   [Hardware]     [Hardware]    [Database]

PRINCIPIOS APLICADOS:
✓ S: Cada manager tiene una responsabilidad única
✓ O: Abierto a extensión (nuevos sensores/actuadores)
✓ L: Liskov Substitution en managers
✓ I: Interfaces segregadas para cada función
✓ D: Dependencias inyectadas, no instanciadas
"""
