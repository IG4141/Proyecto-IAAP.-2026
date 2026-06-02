# ARQUITECTURA DETALLADA - Proyecto IAAP-2026

## 1. VISIÓN GENERAL

```
┌─────────────────────────────────────────────────────────────────┐
│                    APLICACIÓN IAAP-2026                         │
│                                                                  │
│   ┌────────────────────────────────────────────────────────┐   │
│   │           CAPA DE PRESENTACIÓN (API REST)             │   │
│   │  - 14 Endpoints                                        │   │
│   │  - Autenticación JWT                                  │   │
│   │  - Control RBAC                                       │   │
│   └──────────────────┬─────────────────────────────────────┘   │
│                      │                                          │
│   ┌──────────────────▼─────────────────────────────────────┐   │
│   │         CAPA DE LÓGICA (CONTROLADORES)               │   │
│   │  - ProcesoControl (Coordinador)                       │   │
│   │  - SensorManager                                      │   │
│   │  - ActuadorManager                                    │   │
│   │  - DataLogger                                         │   │
│   └──────────────────┬─────────────────────────────────────┘   │
│                      │                                          │
│   ┌──────────────────▼─────────────────────────────────────┐   │
│   │     CAPA DE MODELOS (DOMINIO - POO + SOLID)          │   │
│   │  - Entidades (Usuario, Producto, Lote)              │   │
│   │  - Sensores (Temperatura, Humedad)                  │   │
│   │  - Actuadores (Relés)                               │   │
│   │  - Estados (Escaldado, Sudado, Secado, Afinado)     │   │
│   └──────────────────┬─────────────────────────────────────┘   │
│                      │                                          │
│   ┌──────────────────▼─────────────────────────────────────┐   │
│   │       CAPA DE PERSISTENCIA (BASE DE DATOS)            │   │
│   │  - PostgreSQL                                         │   │
│   │  - Historial de eventos                              │   │
│   │  - Trazabilidad                                       │   │
│   └─────────────────────────────────────────────────────────┘   │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 2. CAPAS DE LA ARQUITECTURA

### 2.1 CAPA DE PRESENTACIÓN (API REST)

**Responsabilidad**: Exponer endpoints HTTP para clientes externos

**Componentes**:
- FastAPI Framework
- Pydantic DTOs (Data Transfer Objects)
- JWT Authentication
- RBAC Authorization

**Endpoints Principales** (14):
```
Autenticación (2)
├─ POST /auth/registro
└─ POST /auth/login

Gestión de Lotes (3)
├─ POST /lotes/crear
├─ GET /lotes
└─ GET /lotes/{id_lote}

Control de Proceso (4)
├─ POST /proceso/iniciar
├─ GET /proceso/estado
├─ POST /proceso/leer-sensores
└─ POST /proceso/finalizar

Sensores (2)
├─ POST /sensores/registrar
└─ GET /sensores

Reportes (2)
├─ GET /reportes/lote/{id_lote}
└─ GET /reportes/trazabilidad/{id_lote}

Sistema (1)
└─ GET /health
```

**Flujo de Seguridad**:
```
Request → [Verificar Token JWT] → [Verificar RBAC] → [Ejecutar] → Response
```

---

### 2.2 CAPA DE LÓGICA (CONTROLADORES)

**Responsabilidad**: Orquestar la lógica de negocio

**Componentes Principales**:

#### ProcesoControl (Coordinador Principal)
```python
class ProcesoControl(IProcesoControl):
    - sensor_manager: SensorManager      # Inyectado (SOLID D)
    - actuador_manager: ActuadorManager  # Inyectado (SOLID D)
    - data_logger: DataLogger            # Inyectado (SOLID D)
    
    Métodos:
    + iniciar_ciclo_produccion()
    + leer_sensores_y_evaluar()
    + transicionar_estado()
    + finalizar_lote()
    + transferir_datos()
```

#### SensorManager (Gestión Centralizada de Sensores)
```python
class SensorManager(ISensorManager):
    - sensores_registrados: Dict[str, ILectura]
    
    Métodos:
    + registrar_sensor(sensor)
    + leer_todos_los_sensores() → Dict[str, float]
    + obtener_sensor(id_sensor)
    + verificar_sensores_activos()
```

#### ActuadorManager (Gestión Centralizada de Actuadores)
```python
class ActuadorManager(IActuadorManager):
    - actuadores_registrados: Dict[str, IEjecucion]
    
    Métodos:
    + registrar_actuador(actuador)
    + ejecutar_accion(id_actuador, estado)
    + obtener_actuador(id_actuador)
    + verificar_todos_actuadores()
```

#### DataLogger (Persistencia de Datos)
```python
class DataLogger(IDataLogger):
    - eventos_log: List[Dict]
    
    Métodos:
    + guardar(evento)
    + guardar_lectura_sensor()
    + guardar_cambio_estado()
    + obtener_historial_lote()
```

**Principio SOLID Aplicado**:
- **S** - Cada manager tiene responsabilidad única
- **D** - ProcesoControl recibe managers inyectados, no los instancia

---

### 2.3 CAPA DE MODELOS (DOMINIO - POO)

**Responsabilidad**: Representar entidades del negocio

**Jerarquía de Clases**:

```
┌─────────────────────────────────────────┐
│            USUARIO (IUsuario)           │
│  ├─ username: str                       │
│  ├─ rol: RolUsuario (Enum)             │
│  ├─ permisos: List[str]                │
│  └─ puede_ejecutar_accion(accion) → bool
└─────────────────────────────────────────┘
           │
           ↓ crea/gestiona
┌─────────────────────────────────────────┐
│         LOTE (Ciclo de Producción)      │
│  ├─ id_lote: str                        │
│  ├─ usuario_id: str (FK)               │
│  ├─ productos: List[Producto]          │
│  ├─ secuencia_estados: List[Estado]    │
│  ├─ estado_actual: EstadoProceso       │
│  ├─ rinde_total: float                 │
│  └─ fecha_inicio/fin: datetime          │
└─────────────────────────────────────────┘
           │
           ├─ contiene muchos
           ↓
┌─────────────────────────────────────────┐
│          PRODUCTO (Vaina)               │
│  ├─ sku: str (ID único)                │
│  ├─ variedad: str                      │
│  ├─ peso_inicial/actual: float         │
│  ├─ estado_actual: EstadoProceso       │
│  └─ rinde: float (%)                   │
└─────────────────────────────────────────┘

┌─────────────────────────────────────────┐
│       SENSOR (ILectura)                 │
│  ├─ id_sensor: str                     │
│  ├─ tipo: str                          │
│  ├─ ultima_lectura: float              │
│  ├─ estado: EstadoSensor               │
│  └─ leer_valor() → float               │
│                                         │
│  Especializaciones:                    │
│  ├─ SensorTemperaturaExterior         │
│  ├─ SensorTemperaturaInterior         │
│  └─ SensorHumedad                      │
└─────────────────────────────────────────┘

┌─────────────────────────────────────────┐
│      ACTUADOR (IEjecucion)              │
│  ├─ id_actuador: str                   │
│  ├─ tipo: str                          │
│  ├─ estado_actual: EstadoActuador      │
│  └─ ejecutar_accion(estado) → None     │
└─────────────────────────────────────────┘

┌─────────────────────────────────────────┐
│      ESTADO_PROCESO (IProceso)          │
│  ├─ nombre: str                        │
│  ├─ temperatura_objetivo: float        │
│  ├─ humedad_objetivo: float            │
│  ├─ duracion_minima_minutos: int       │
│  └─ puede_transicionar() → bool        │
│                                         │
│  Especializaciones:                    │
│  ├─ EstadoEscaldado (120 min)         │
│  ├─ EstadoSudado (480 min)            │
│  ├─ EstadoSecado (720 min)            │
│  └─ EstadoAfinado (240 min)           │
└─────────────────────────────────────────┘
```

---

### 2.4 CAPA DE PERSISTENCIA

**Responsabilidad**: Almacenar datos de forma durable

**Base de Datos**: PostgreSQL

**Tablas Principales**:
```sql
usuarios (id_usuario, username, rol, password_hash, ...)
lotes (id_lote, usuario_id, estado, fecha_inicio, fecha_fin, ...)
productos (id_producto, lote_id, sku, variedad, peso, ...)
eventos_log (id_evento, lote_id, tipo, timestamp, datos_json, ...)
sensores (id_sensor, tipo, pin, ultimo_valor, ...)
actuadores (id_actuador, tipo, pin, estado, ...)
```

**Patrón**: Repository (DataLogger)

---

## 3. PRINCIPIOS SOLID IMPLEMENTADOS

### S - Single Responsibility Principle
```python
# CORRECTO - Cada clase una responsabilidad
class SensorManager:      # Solo gestiona sensores
class ActuadorManager:    # Solo gestiona actuadores
class DataLogger:         # Solo persiste datos
class ProcesoControl:     # Solo coordina procesos

# INCORRECTO - Clase hace demasiado
class SistemaCompleto:    # Lee sensores, controla actuadores, guarda datos, etc.
```

### O - Open/Closed Principle
```python
# CORRECTO - Abierto a extensión
class Sensor(ABC):
    @abstractmethod
    def leer_valor(self): pass

class SensorTemperaturaExt(Sensor):  # Nueva implementación sin modificar base
    pass

class SensorCO2(Sensor):  # Futura extensión
    pass

# Beneficio: Añadir nuevos sensores sin modificar ProcesoControl
```

### L - Liskov Substitution Principle
```python
# CORRECTO - Cualquier Sensor puede sustituir a otro
def procesar(sensor: ISensor):
    valor = sensor.leer_valor()
    # Funciona para cualquier implementación de ISensor

sensor: ISensor = SensorTemperaturaExt()  # ✓ Funciona
sensor: ISensor = SensorHumedad()         # ✓ Funciona
```

### I - Interface Segregation Principle
```python
# CORRECTO - Interfaces pequeñas y específicas
class ILectura:      # Solo métodos de lectura
    def leer_valor()
    
class IEjecucion:    # Solo métodos de ejecución
    def ejecutar_accion()

# INCORRECTO - Interface gigante
class IDispositivo:
    def leer_valor()       # No todos lo usan
    def ejecutar_accion()  # No todos lo usan
```

### D - Dependency Inversion Principle
```python
# CORRECTO - Depender de abstracciones
class ProcesoControl:
    def __init__(self, sensor_manager: ISensorManager):
        # Recibe la dependencia, no la crea
        self.sensor_manager = sensor_manager

# Se puede inyectar cualquier ISensorManager:
proceso = ProcesoControl(sensor_manager=SensorManager())
proceso = ProcesoControl(sensor_manager=SensorManagerMock())  # Para tests

# INCORRECTO - Crear dependencia interna
class ProcesoControl:
    def __init__(self):
        self.sensor_manager = SensorManager()  # Hardcodeado, difícil de testear
```

---

## 4. PATRONES DE DISEÑO UTILIZADOS

### Manager Pattern (Gestión Centralizada)
```python
class SensorManager:
    """Gestiona todos los sensores del sistema"""
    sensores: Dict[str, ISensor]
    
    def registrar_sensor(self, sensor):
        self.sensores[sensor.id] = sensor
    
    def leer_todos_los_sensores(self):
        return {id: s.leer_valor() for id, s in self.sensores.items()}
```

### Repository Pattern (Acceso a Datos)
```python
class DataLogger:
    """Repositorio centralizado de datos"""
    eventos_log: List[Event]
    
    def guardar(self, evento):
        self.eventos_log.append(evento)
    
    def obtener_historial_lote(self, id_lote):
        return [e for e in self.eventos_log if e.lote_id == id_lote]
```

### Injection of Dependency (IoC - Inversión de Control)
```python
# El controlador NO crea sus dependencias, las recibe
class ProcesoControl:
    def __init__(
        self,
        sensor_manager: ISensorManager,      # Inyectado
        actuador_manager: IActuadorManager,  # Inyectado
        data_logger: IDataLogger             # Inyectado
    ):
        self.sensor_manager = sensor_manager
        self.actuador_manager = actuador_manager
        self.data_logger = data_logger
```

### Strategy Pattern (Estados)
```python
# Cada estado implementa la estrategia de transición
class EstadoEscaldado(IProceso):
    def puede_transicionar(self, ...):
        # Lógica específica de Escaldado
        
class EstadoSudado(IProceso):
    def puede_transicionar(self, ...):
        # Lógica específica de Sudado
```

### Template Method Pattern (Flujo de Proceso)
```python
class ProcesoControl:
    def iniciar_ciclo_produccion(self):
        1. Verificar_hardware()
        2. Registrar_inicio()
        3. Inicializar_secuencia()
        4. Disparar_lectura_continua()
```

---

## 5. FLUJO DE DATOS

### Flujo de Lectura de Sensores

```
┌──────────────┐
│ Usuario hace │
│ POST /leer   │
└──────┬───────┘
       │
       ↓
┌─────────────────────────┐
│ API REST                │
│ ├─ Verificar token JWT  │
│ └─ Verificar RBAC       │
└──────┬──────────────────┘
       │
       ↓
┌──────────────────────────────────┐
│ ProcesoControl                   │
│ .leer_sensores_y_evaluar()       │
└──────┬───────────────────────────┘
       │
       ├─ (1) Lee todos los sensores
       ↓
    ┌────────────────────────────────┐
    │ SensorManager                  │
    │ .leer_todos_los_sensores()     │
    └────┬───────────────────────────┘
         │
         ├─ Sensor1.leer_valor() → 25.0
         ├─ Sensor2.leer_valor() → 65.0
         ├─ Sensor3.leer_valor() → 78.5
         │
         ↓
    ┌──────────────────────────────┐
    │ Retorna:                     │
    │ {                            │
    │   "TEMP-EXT": 25.0,         │
    │   "TEMP-INT": 65.0,         │
    │   "HUMEDAD": 78.5           │
    │ }                            │
    └──────┬───────────────────────┘
           │
       ├─ (2) Persiste lecturas
       ↓
    ┌────────────────────────────────┐
    │ DataLogger                     │
    │ .guardar_lectura_sensor()      │
    │ × 3 (una por sensor)           │
    └────┬───────────────────────────┘
         │
         ↓ Evento guardado
    ┌──────────────────┐
    │ Base de Datos    │
    │ eventos_log      │
    └──────────────────┘
           │
       ├─ (3) Evalúa transición
       ↓
    ┌───────────────────────────────────────┐
    │ ProcesoControl                        │
    │ ._evaluar_transicion()                │
    │ - ¿Tiempo suficiente en estado?       │
    │ - ¿Temperatura objetivo alcanzada?    │
    │ - ¿Humedad en rango?                  │
    └────┬──────────────────────────────────┘
         │
    SÍ → ├─ transicionar_estado()
    │    ↓
    │    ┌──────────────────────────────┐
    │    │ Cambiar a siguiente estado   │
    │    │ + Guardar cambio en BD       │
    │    │ + Disparar acción en actuador│
    │    └──────────────────────────────┘
    │
    NO → └─ Mantener estado actual
           │
           ↓
    ┌─────────────────┐
    │ Respuesta HTTP  │
    │ 200 OK          │
    │ {               │
    │   "lecturas":   │
    │   "timestamp":  │
    │   "estado":     │
    │ }               │
    └─────────────────┘
```

---

## 6. SEGURIDAD

### Autenticación (JWT)

```
Request con Token
↓
POST /auth/login
{"username": "juan", "password": "xyz"}
↓
Validar credenciales
↓
Generar JWT Token
↓
Token: eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
↓
Siguiente requests con: "Authorization: Bearer {token}"
```

### Autorización (RBAC)

```
Endpoint: POST /lotes/crear

1. Verificar Token
   ✓ Token válido y no expirado

2. Extraer usuario del token
   usuario_id: "uuid-operador-juan"

3. Obtener rol del usuario
   rol: RolUsuario.OPERADOR

4. Verificar permiso
   ¿OPERADOR puede ejecutar "crear_lote"?
   ✓ SÍ → Ejecutar

5. Si OPERADOR intenta:
   "configurar_sensores" → ✗ NO → Error 403
```

---

## 7. ESCALABILIDAD

### Cómo escalar horizontalmente

```
Actual (Un servidor):
┌──────────────────┐
│ API + Lógica     │
│ + BD             │
└──────────────────┘

Escalado (Producción):
┌─────────────────────────────────────────┐
│      Load Balancer (Nginx)              │
└──────────┬──────────────────────────────┘
           │
    ┌──────┴──────┬──────────────┐
    ↓             ↓              ↓
┌────────┐   ┌────────┐    ┌────────┐
│API Srv1│   │API Srv2│    │API Srv3│
│ :8001  │   │ :8002  │    │ :8003  │
└────────┘   └────────┘    └────────┘
    │             │             │
    └─────────────┬─────────────┘
                  ↓
          ┌─────────────────┐
          │  PostgreSQL DB  │
          │   (Compartida)  │
          └─────────────────┘
          
Cada API server:
- Independiente
- Con su SensorManager, ActuadorManager
- Conecta a BD central para persistencia
- Síncrono via mensajes (Redis/RabbitMQ)
```

---

## 8. CICLO DE VIDA DEL PROCESO

```
INICIO
  │
  ├─ Usuario crea Lote
  │  └─ Agregar Productos
  │     └─ Inicializar Secuencia de Estados
  │
  ├─ Usuario registra Sensores
  │  └─ SensorManager.registrar_sensor()
  │
  ├─ Usuario registra Actuadores
  │  └─ ActuadorManager.registrar_actuador()
  │
  ├─ Usuario inicia Ciclo
  │  └─ ProcesoControl.iniciar_ciclo_produccion()
  │     ├─ Verificar hardware
  │     ├─ Registrar inicio en BD
  │     └─ Estado: ESCALDADO
  │
  ├─ CICLO PRINCIPAL (Cada 5 segundos)
  │  ├─ Leer sensores
  │  │  └─ SensorManager.leer_todos_los_sensores()
  │  │
  │  ├─ Guardar lecturas
  │  │  └─ DataLogger.guardar_lectura_sensor()
  │  │
  │  ├─ Evaluar transición
  │  │  ├─ ¿Tiempo suficiente?
  │  │  ├─ ¿Condiciones cumplidas?
  │  │  └─ Sí → transicionar_estado()
  │  │
  │  └─ Repite hasta COMPLETADO
  │
  ├─ TRANSICIONES DE ESTADO
  │  │
  │  ├─ ESCALDADO (120 min, 65°C, 80% H)
  │  │  └─ transferir_datos() → DataLogger.guardar()
  │  │
  │  ├─ SUDADO (480 min, 48°C, 75% H)
  │  │  └─ transferir_datos() → DataLogger.guardar()
  │  │
  │  ├─ SECADO (720 min, 37°C, 50% H)
  │  │  └─ transferir_datos() → DataLogger.guardar()
  │  │
  │  ├─ AFINADO (240 min, 25°C, 45% H)
  │  │  └─ transferir_datos() → DataLogger.guardar()
  │  │
  │  └─ COMPLETADO
  │     └─ Retornar resumen
  │
  ├─ FIN DE CICLO
  │  ├─ ProcesoControl.finalizar_lote()
  │  ├─ Calcular rinde total
  │  ├─ Generar resumen
  │  └─ Guardar en BD
  │
  └─ DISPONIBLE para nuevo ciclo

FIN
```

---

## 9. TESTING

### Ejemplo de Test Unitario

```python
def test_sensor_temperatura_registra_lectura():
    # Arrange
    sensor = SensorTemperaturaInterior(pin=A1)
    
    # Act
    sensor.registrar_lectura(65.0)
    
    # Assert
    assert sensor.leer_valor() == 65.0
    assert len(sensor.historico_lecturas) == 1

def test_usuario_operador_puede_crear_lote():
    # Arrange
    operador = Usuario(rol=RolUsuario.OPERADOR)
    
    # Act
    puede_crear = operador.puede_ejecutar_accion("crear_lote")
    
    # Assert
    assert puede_crear == True

def test_usuario_operador_no_puede_configurar_sensores():
    # Arrange
    operador = Usuario(rol=RolUsuario.OPERADOR)
    
    # Act
    puede_config = operador.puede_ejecutar_accion("configurar_sensores")
    
    # Assert
    assert puede_config == False

def test_lote_calcula_rinde_correcto():
    # Arrange
    lote = Lote()
    producto1 = Producto(peso_inicial=100.0)
    producto1.peso_actual = 80.0
    producto2 = Producto(peso_inicial=100.0)
    producto2.peso_actual = 75.0
    lote.agregar_producto(producto1)
    lote.agregar_producto(producto2)
    
    # Act
    rinde = lote.calcular_rinde_total()
    
    # Assert
    assert rinde == 77.5  # (80 + 75) / 2
```

---

## 10. CONCLUSIONES Y PRÓXIMOS PASOS

### ✅ Completado
- Análisis y diseño completo
- Modelo de dominio POO
- Principios SOLID implementados
- API REST con 14 endpoints
- Sistema de autenticación y autorización
- Persistencia de datos
- Demostración funcional

### 🔄 Próximos (Roadmap)
1. Integrar PostgreSQL real
2. Implementar WebSockets para tiempo real
3. Desarrollar Frontend (React/Vue.js)
4. Dashboard de visualización
5. Gráficas interactivas
6. Alertas en tiempo real
7. Integración con hardware ESP32
8. Tests unitarios y e2e
9. Documentación Swagger completa
10. Despliegue en producción

---

**Arquitectura Documentada - Proyecto IAAP-2026**
