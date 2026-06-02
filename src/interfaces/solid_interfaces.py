"""
Interfaces SOLID - Proyecto IAAP-2026
Aplicación del principio D: Dependency Inversion
Las clases dependerán de estas abstracciones, no de implementaciones concretas.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any
from datetime import datetime


# ============================================================================
# INTERFACES DE LECTURA (Single Responsibility + Interface Segregation)
# ============================================================================

class ILectura(ABC):
    """Interface para dispositivos que leen datos (sensores)"""
    
    @abstractmethod
    def leer_valor(self) -> float:
        """Retorna el valor leído del sensor"""
        pass
    
    @abstractmethod
    def obtener_id(self) -> str:
        """Retorna el ID único del sensor"""
        pass
    
    @abstractmethod
    def obtener_tipo(self) -> str:
        """Retorna el tipo de sensor (ej: 'temperatura_exterior')"""
        pass
    
    @abstractmethod
    def notificar_alerta(self, mensaje: str) -> None:
        """Dispara una alerta si el valor está fuera de rango"""
        pass


# ============================================================================
# INTERFACES DE EJECUCIÓN (Single Responsibility + Interface Segregation)
# ============================================================================

class IEjecucion(ABC):
    """Interface para dispositivos que ejecutan acciones (actuadores)"""
    
    @abstractmethod
    def ejecutar_accion(self, estado: str) -> None:
        """Ejecuta una acción (ej: activar/desactivar relé)"""
        pass
    
    @abstractmethod
    def obtener_estado(self) -> str:
        """Retorna el estado actual (ON/OFF/ERROR)"""
        pass
    
    @abstractmethod
    def verificar_status(self) -> bool:
        """Verifica que el actuador responda correctamente"""
        pass


# ============================================================================
# INTERFACES DE PERSISTENCIA (Single Responsibility)
# ============================================================================

class IDataLogger(ABC):
    """Interface para persistencia de datos"""
    
    @abstractmethod
    def guardar(self, evento: Dict[str, Any]) -> bool:
        """Persiste un evento en la base de datos"""
        pass
    
    @abstractmethod
    def guardar_lectura_sensor(self, id_sensor: str, valor: float, timestamp: datetime) -> bool:
        """Registra lectura de sensor"""
        pass
    
    @abstractmethod
    def guardar_cambio_estado(self, id_lote: str, estado_actual: str, timestamp: datetime) -> bool:
        """Registra cambio de estado en el proceso"""
        pass
    
    @abstractmethod
    def obtener_historial_lote(self, id_lote: str) -> List[Dict[str, Any]]:
        """Recupera todo el historial de un lote"""
        pass


# ============================================================================
# INTERFACES DE AUTENTICACIÓN (Single Responsibility)
# ============================================================================

class IAutenticacion(ABC):
    """Interface para autenticación de usuarios"""
    
    @abstractmethod
    def autenticar(self, username: str, password: str) -> Dict[str, Any]:
        """Autentica un usuario y retorna token/sesión"""
        pass
    
    @abstractmethod
    def verificar_token(self, token: str) -> bool:
        """Verifica validez del token JWT"""
        pass
    
    @abstractmethod
    def autorizar_acceso(self, usuario_id: str, accion: str) -> bool:
        """Verifica si el usuario tiene permiso para la acción (RBAC)"""
        pass


# ============================================================================
# INTERFACES DE GESTIÓN DE SENSORES (Open/Closed + Dependency Inversion)
# ============================================================================

class ISensorManager(ABC):
    """Interface para gestión centralizada de sensores"""
    
    @abstractmethod
    def registrar_sensor(self, sensor: ILectura) -> bool:
        """Registra un nuevo sensor en el sistema"""
        pass
    
    @abstractmethod
    def leer_todos_los_sensores(self) -> Dict[str, float]:
        """Lee todos los sensores registrados en paralelo"""
        pass
    
    @abstractmethod
    def obtener_sensor(self, id_sensor: str) -> ILectura:
        """Obtiene una referencia a un sensor específico"""
        pass
    
    @abstractmethod
    def verificar_sensores_activos(self) -> bool:
        """Verifica que todos los sensores estén operacionales"""
        pass


# ============================================================================
# INTERFACES DE GESTIÓN DE ACTUADORES (Open/Closed + Dependency Inversion)
# ============================================================================

class IActuadorManager(ABC):
    """Interface para gestión centralizada de actuadores"""
    
    @abstractmethod
    def registrar_actuador(self, actuador: IEjecucion) -> bool:
        """Registra un nuevo actuador en el sistema"""
        pass
    
    @abstractmethod
    def ejecutar_accion(self, id_actuador: str, estado: str) -> bool:
        """Ejecuta una acción en un actuador específico"""
        pass
    
    @abstractmethod
    def obtener_actuador(self, id_actuador: str) -> IEjecucion:
        """Obtiene una referencia a un actuador específico"""
        pass
    
    @abstractmethod
    def verificar_todos_actuadores(self) -> bool:
        """Verifica que todos los actuadores estén operacionales"""
        pass


# ============================================================================
# INTERFACES DE CONTROL DE PROCESO (Open/Closed)
# ============================================================================

class IProceso(ABC):
    """Interface base para objetos de estado del proceso"""
    
    @abstractmethod
    def obtener_nombre(self) -> str:
        """Retorna el nombre del estado (ej: 'Escaldado')"""
        pass
    
    @abstractmethod
    def obtener_temperatura_objetivo(self) -> float:
        """Retorna la temperatura objetivo para este estado"""
        pass
    
    @abstractmethod
    def obtener_humedad_objetivo(self) -> float:
        """Retorna la humedad objetivo para este estado"""
        pass
    
    @abstractmethod
    def obtener_duracion_minima(self) -> int:
        """Retorna duración mínima en minutos para este estado"""
        pass
    
    @abstractmethod
    def puede_transicionar(self, temp_actual: float, humedad_actual: float, tiempo_transcurrido: int) -> bool:
        """Evalúa si se cumplen las condiciones para pasar al siguiente estado"""
        pass


class IProcesoControl(ABC):
    """Interface coordinadora del proceso de producción"""
    
    @abstractmethod
    def iniciar_ciclo_produccion(self, id_lote: str) -> bool:
        """Inicia un nuevo ciclo de producción"""
        pass
    
    @abstractmethod
    def leer_sensores_y_evaluar(self) -> Dict[str, float]:
        """Lee sensores y evalúa si hay que cambiar de estado"""
        pass
    
    @abstractmethod
    def transicionar_estado(self) -> bool:
        """Ejecuta la transición al siguiente estado"""
        pass
    
    @abstractmethod
    def finalizar_lote(self) -> Dict[str, Any]:
        """Finaliza el ciclo y retorna resumen de producción"""
        pass
    
    @abstractmethod
    def transferir_datos(self) -> bool:
        """Disparador que invoca guardar() en el logger"""
        pass


# ============================================================================
# INTERFACES DE GESTIÓN DE LOTES (Open/Closed)
# ============================================================================

class IGestion(ABC):
    """Interface para gestión de lotes y productos"""
    
    @abstractmethod
    def crear_lote(self, usuario_id: str, cantidad_vainas: int) -> str:
        """Crea un nuevo lote, retorna ID_Lote"""
        pass
    
    @abstractmethod
    def obtener_lote(self, id_lote: str) -> Dict[str, Any]:
        """Retorna información completa de un lote"""
        pass
    
    @abstractmethod
    def actualizar_estado_lote(self, id_lote: str, nuevo_estado: str) -> bool:
        """Actualiza estado del lote"""
        pass
    
    @abstractmethod
    def registrar_producto(self, id_lote: str, sku: str, variedad: str, peso: float) -> str:
        """Registra producto en lote, retorna ID_Producto"""
        pass
    
    @abstractmethod
    def obtener_historial_completo(self, id_lote: str) -> List[Dict[str, Any]]:
        """Retorna trazabilidad completa del lote"""
        pass


# ============================================================================
# INTERFACES DE REPORTES (Open/Closed)
# ============================================================================

class IReportes(ABC):
    """Interface para generación de reportes y análisis"""
    
    @abstractmethod
    def calcular_rinde_lote(self, id_lote: str) -> float:
        """Calcula rendimiento del lote en porcentaje"""
        pass
    
    @abstractmethod
    def generar_reporte_trazabilidad(self, id_lote: str) -> Dict[str, Any]:
        """Genera reporte de trazabilidad completa"""
        pass
    
    @abstractmethod
    def generar_grafica_variables(self, id_lote: str) -> Dict[str, List]:
        """Retorna series de datos para graficar T° y H vs tiempo"""
        pass
    
    @abstractmethod
    def detectar_anomalias(self, id_lote: str) -> List[Dict[str, Any]]:
        """Detecta anomalías durante el procesamiento"""
        pass


# ============================================================================
# INTERFACES DE CONECTIVIDAD WiFi (Single Responsibility)
# ============================================================================

class IWiFiConnectivity(ABC):
    """Interface para comunicación WiFi"""
    
    @abstractmethod
    def conectar(self) -> bool:
        """Establece conexión WiFi"""
        pass
    
    @abstractmethod
    def enviar_datos(self, endpoint: str, datos: Dict[str, Any]) -> bool:
        """Envía datos a servidor via API REST"""
        pass
    
    @abstractmethod
    def recibir_comando(self) -> Dict[str, Any]:
        """Recibe comandos del servidor"""
        pass
    
    @abstractmethod
    def obtener_status_conexion(self) -> bool:
        """Verifica si la conexión está activa"""
        pass


# ============================================================================
# INTERFACES DE PANEL DE CONTROL (Single Responsibility)
# ============================================================================

class IPanelControl(ABC):
    """Interface para panel de control local/remoto"""
    
    @abstractmethod
    def mostrar_estado_actual(self, estado: str, temp: float, humedad: float) -> None:
        """Muestra estado actual en panel"""
        pass
    
    @abstractmethod
    def mostrar_alerta(self, mensaje: str, severidad: str) -> None:
        """Muestra alerta en panel (INFO, WARNING, ERROR)"""
        pass
    
    @abstractmethod
    def capturar_entrada_usuario(self) -> Dict[str, Any]:
        """Captura comando o entrada del usuario"""
        pass
    
    @abstractmethod
    def actualizar_progreso(self, porcentaje: int) -> None:
        """Actualiza barra de progreso del ciclo"""
        pass


# ============================================================================
# INTERFACES PARA USUARIOS (Single Responsibility + RBAC)
# ============================================================================

class IUsuario(ABC):
    """Interface para entidad Usuario"""
    
    @abstractmethod
    def obtener_id(self) -> str:
        pass
    
    @abstractmethod
    def obtener_rol(self) -> str:
        """Retorna rol: 'Operador', 'Técnico', 'Admin'"""
        pass
    
    @abstractmethod
    def puede_ejecutar_accion(self, accion: str) -> bool:
        """Verifica si el usuario tiene permiso para la acción"""
        pass


# ============================================================================
# RESUMEN DE RELACIONES SOLID
# ============================================================================
"""
S - Single Responsibility:
  ✓ ILectura → solo lectura de sensores
  ✓ IEjecucion → solo ejecución de actuadores
  ✓ IDataLogger → solo persistencia
  ✓ IAutenticacion → solo autenticación
  ✓ IWiFiConnectivity → solo conectividad

O - Open/Closed:
  ✓ IProceso → abierto a extensión (Escaldado, Sudado, Secado, Afinado)
  ✓ ISensorManager → abierto a nuevos tipos de sensores
  ✓ IActuadorManager → abierto a nuevos tipos de actuadores

L - Liskov Substitution:
  ✓ Cualquier ILectura puede reemplazar a otra sin romper ProcesoControl
  ✓ Cualquier IProceso puede reemplazar a otro en la secuencia

I - Interface Segregation:
  ✓ No existe "IDispositivo" gigante - interfaces pequeñas y específicas
  ✓ Sensores solo usan ILectura, actuadores solo usan IEjecucion

D - Dependency Inversion:
  ✓ ProcesoControl depende de ISensorManager, no de SensorManager concreto
  ✓ Los managers pueden inyectarse via constructor (inyección de dependencia)
"""
