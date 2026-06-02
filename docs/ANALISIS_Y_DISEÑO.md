# Proyecto IAAP-2026: Análisis y Diseño Orientado a Objetos
## Sistema de Automatización de Producción de Esencia de Vainilla

---

## 1. DEFINICIÓN DEL PROBLEMA Y OBJETIVOS

### Problema Central
Procesar vainas de vainilla en el menor tiempo posible, logrando **máxima calidad y rendimiento** mediante control automatizado de variables físicas (temperatura, humedad) en tiempo real.

### Objetivos Principales
1. **Automatización del proceso de curado**: Eliminar dependencia de interpretación subjetiva
2. **Trazabilidad total**: Registrar cada estado y cambio del proceso
3. **Optimización de rinde**: Maximizar la extracción de esencia mediante algoritmos de control
4. **Escalabilidad**: Permitir operación simultánea de múltiples cámaras climáticas

### Usuarios del Sistema
- **Operador**: Supervisión de procesos, gestión de lotes, lectura de reportes
- **Técnico**: Configuración de parámetros, mantenimiento, análisis avanzado

---

## 2. SISTEMA 1: CONTROL DE PRODUCCIÓN (Capa Física y Lógica)

### 2.1 Requisitos Funcionales

| Funcionalidad | Descripción |
|---|---|
| Lectura de Sensores | Captura continua de T°ext, T°int, Humedad |
| Control de Actuadores | Activación/desactivación de relé de calentamiento |
| Gestión de Estados | Transición automática: Escaldado → Sudado → Secado → Afinado |
| Transferencia de Datos | Registro en BD cada cambio de estado |
| Panel de Control Local | Interfaz de supervisión en tiempo real |
| Conectividad WiFi | Comunicación API Rest con sistema de gestión |

### 2.2 Requisitos No Funcionales

| Atributo | Descripción |
|---|---|
| **Precisión** | ±0.5°C en lecturas de temperatura |
| **Latencia** | < 100ms en respuesta de API |
| **Disponibilidad** | 99.5% uptime |
| **Seguridad** | Cifrado en transmisión de datos |
| **Escalabilidad** | Soporte para N cámaras simultáneas |

### 2.3 Arquitectura de Control

```
┌─────────────────────────────────────────────────────────────┐
│                    LÓGICA DE CONTROL (POO)                 │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  ProcesoControl: Coordinador Principal               │  │
│  │  - Gestiona secuencias de estados                    │  │
│  │  - Dispara transiciones automáticas                  │  │
│  │  - Invoca guardar() en cambios críticos              │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
         ↓         ↓         ↓          ↓
    ┌────────┬─────────┬──────────┬─────────┐
    │Sensores│Actuadores│ Logger  │ WiFi   │
    └────────┴─────────┴──────────┴─────────┘
         ↓         ↓         ↓          ↓
    ┌────────────────────────────────────────────┐
    │      HARDWARE FÍSICO (Cámara Tecnal)       │
    │  - Sensores Analógicos                     │
    │  - Relés de Control                        │
    │  - Panel Local                             │
    └────────────────────────────────────────────┘
```

### 2.4 Estados del Proceso

```
ESCALDADO → SUDADO → SECADO → AFINADO → COMPLETADO
   ↓          ↓        ↓         ↓
[60-70°C] [45-50°C] [35-40°C] [25°C]
[Control] [Control] [Control] [Reposo]
```

---

## 3. SISTEMA 2: GESTIÓN INTEGRAL DEL PROCESO

### 3.1 Requisitos Funcionales

#### Autenticación y Perfiles
- Login seguro (username/contraseña hasheada)
- Roles diferenciados (Operador, Técnico, Admin)
- Control de acceso basado en roles (RBAC)

#### CRUD de Productos
- Crear nuevo lote
- Registrar vainas (entrada)
- Actualizar estado en tiempo real
- Consultar historial de procesamiento
- Exportar datos de lote

#### Reportes
- Eficiencia de rinde por lote
- Trazabilidad completa (timestamp de cada estado)
- Gráficas de variables vs tiempo
- Alertas de anomalías

### 3.2 Requisitos No Funcionales

| Atributo | Estándar |
|---|---|
| **Seguridad** | Autenticación JWT, HTTPS, cifrado de BD |
| **Rendimiento** | Respuesta < 200ms en consultas |
| **Escalabilidad** | Arquitectura MVC/REST preparada para crecer |
| **Disponibilidad** | Código desacoplado para actualizaciones sin downtime |
| **Responsiveness** | Compatible con web y móvil |

---

## 4. MODELO DE DOMINIO (POO)

### 4.1 Mapeo de Clases de Dominio

```
┌─────────────────────────────────────────────────────────────┐
│                    ENTIDADES DE DOMINIO                     │
├─────────────────────────────────────────────────────────────┤
│ USUARIO                          PRODUCTO                   │
│ ├─ ID                            ├─ SKU                     │
│ ├─ Username                      ├─ Variedad (Bourbon/etc)  │
│ ├─ PasswordHash                  ├─ Peso                    │
│ ├─ Rol (Operator/Tech)           ├─ EstadoActual            │
│ ├─ Email                         └─ Rinde (%)               │
│ └─ FechaCreacion                                             │
│                                                              │
├─────────────────────────────────────────────────────────────┤
│ LOTE / PEDIDO                    SENSOR                      │
│ ├─ ID_Lote                       ├─ ID_Sensor               │
│ ├─ FechaInicio                   ├─ Tipo (T°ext/T°int/H)    │
│ ├─ FechaFin                      ├─ UltimaLectura           │
│ ├─ Usuario (FK)                  ├─ Estado (Activo/Error)   │
│ ├─ Productos[] (relación)        ├─ Calibration             │
│ └─ Secuencia[] (Estados)         └─ PIN (ubicación)         │
│                                                              │
├─────────────────────────────────────────────────────────────┤
│ ACTUADOR                         ESTADO_PROCESO             │
│ ├─ ID_Actuador                   ├─ Nombre (Escaldado, etc) │
│ ├─ Tipo (Relé/PWM)               ├─ Timestamp               │
│ ├─ EstadoActual (ON/OFF)         ├─ T°_Objetivo             │
│ ├─ PIN                           ├─ H_Objetivo              │
│ └─ PowerUsage                    └─ Duracion_Estimada       │
│                                                              │
├─────────────────────────────────────────────────────────────┤
│ PROCESO_CONTROL                  DATA_LOGGER                │
│ ├─ ID_Proceso                    ├─ ID_Log                  │
│ ├─ Timestamp                     ├─ Lote_ID (FK)            │
│ ├─ Sensores[] (lectura)          ├─ Evento                  │
│ ├─ Actuadores[] (estado)         ├─ Timestamp               │
│ └─ Secuencia[] (referencia)      └─ guardar()               │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### 4.2 Relaciones Entre Clases

```
Usuario 1────────N Lote
  │
  └── Rol: Define acceso a operaciones

Lote 1────────N Producto
  │
  └── Cada lote contiene múltiples vainas

Lote 1────────N EstadoProceso (Secuencia[])
  │
  └── Secuencia ordenada de estados

EstadoProceso 1────────N Sensor (lecturas)
  │
  └── Cada estado requiere valores de sensores

EstadoProceso 1────────N Actuador (acciones)
  │
  └── Cada estado dispara cambios en actuadores

ProcesoControl 1────────N DataLogger
  │
  └── Cada cambio crítico genera un log
```

---

## 5. PRINCIPIOS SOLID - APLICACIÓN AL PROYECTO

### S — Single Responsibility (Responsabilidad Única)

**Principio**: Cada clase debe tener una única razón para cambiar.

```
✓ SensorManager      → Solo lectura de sensores
✓ ActuadorController → Solo control de actuadores
✓ DataLogger         → Solo persistencia de datos
✓ AuthService        → Solo autenticación
```

**Violación a Evitar**:
```
✗ CamaraControl (mala) → Lee sensores + controla actuadores + guarda datos + autentica
```

### O — Open/Closed (Abierto a Extensión, Cerrado a Modificación)

**Principio**: Las clases deben estar abiertas para extensión pero cerradas para modificación.

```java
// Clase Base (cerrada a modificación)
abstract class Sensor {
    protected String id;
    abstract double leerValor();
    abstract void notificarAlerta();
}

// Extensiones (abiertas a extensión)
class SensorTemperaturaExt extends Sensor { ... }
class SensorTemperaturaInt extends Sensor { ... }
class SensorHumedad extends Sensor { ... }
class SensorCO2 extends Sensor { ... } // Nueva característica sin modificar base
```

### L — Liskov Substitution (Sustitución de Liskov)

**Principio**: Los objetos de una clase derivada deben poder sustituir objetos de la clase base.

```java
// Correcto: SensorTemperaturaExt puede reemplazar a Sensor
Sensor sensor = new SensorTemperaturaExt(idSensor);
double valor = sensor.leerValor(); // Funciona transparentemente

// Cualquier hijo de Sensor debe cumplir el contrato de la clase base
```

### I — Interface Segregation (Segregación de Interfaces)

**Principio**: Los clientes no deben depender de interfaces que no usan.

```java
// Interfaz genérica (MALA)
interface Dispositivo {
    double leerValor();      // No todos la usan
    void triggerAction();    // No todos la usan
}

// Interfaces segregadas (BUENA)
interface ILectura {
    double leerValor();
}

interface IEjecucion {
    void triggerAction();
}

class SensorTemperatura implements ILectura { ... }
class ReleCalentamiento implements IEjecucion { ... }
```

### D — Dependency Inversion (Inversión de Dependencias)

**Principio**: Depender de abstracciones, no de implementaciones concretas.

```java
// MALA - Dependencia directa en implementación
class ProcesoControl {
    SensorTemperaturaExt sensor = new SensorTemperaturaExt();
}

// BUENA - Depende de abstracción
class ProcesoControl {
    private ISensor sensor;
    
    public ProcesoControl(ISensor sensor) {
        this.sensor = sensor; // Inyección de dependencia
    }
}

// Beneficio: Puedo cambiar de SensorTemperaturaExt a SensorTemperaturaInt sin modificar ProcesoControl
```

---

## 6. DIAGRAMAS UML SIMPLIFICADOS

### Diagrama de Clases (Visión General)

```
    ┌──────────────┐
    │   Usuario    │
    ├──────────────┤
    │ - id         │
    │ - username   │
    │ - rol        │
    ├──────────────┤
    │ + autenticar │
    └──────┬───────┘
           │ crea
           ↓
    ┌──────────────┐         ┌──────────────┐
    │     Lote     │────────→│   Producto   │
    ├──────────────┤         ├──────────────┤
    │ - id         │         │ - sku        │
    │ - fecha_ini  │         │ - variedad   │
    │ - secuencia[]│         │ - peso       │
    └──────┬───────┘         └──────────────┘
           │ instancia
           ↓
    ┌──────────────────────┐
    │  ProcesoControl      │
    ├──────────────────────┤
    │ - sensores[]         │
    │ - actuadores[]       │
    │ - estado_actual      │
    ├──────────────────────┤
    │ + leerSensores()     │
    │ + cambiarEstado()    │
    │ + ejecutarAccion()   │
    │ + transferirDatos()  │
    └──────────────────────┘
```

---

## 7. FLUJO DE DATOS Y CONTROL

### Secuencia de Procesamiento

```
1. INICIO DE LOTE (Usuario - Operador)
   Usuario → Sistema → Crear Lote → Iniciar ProcesoControl

2. LECTURA CONTINUA (Ciclo automático cada 5 seg)
   SensorManager → LeerTemperaturaExt
              → LeerTemperaturaInt
              → LeerHumedad
   
3. EVALUACIÓN DE ESTADO
   ProcesoControl → ¿Condiciones cumplidas?
                 → SÍ: Transicionar a siguiente estado
                 → NO: Mantener estado actual

4. EJECUCIÓN DE ACCIÓN
   ProcesoControl → ActuadorController → ReleCalentamiento (ON/OFF)

5. PERSISTENCIA
   ProcesoControl → DataLogger → guardar() → BD

6. NOTIFICACIÓN
   Sistema → Panel Local + API WiFi → Usuario
```

---

## 8. ESPECIFICACIONES TÉCNICAS MÍNIMAS

### Hardware Requerido
- **Cámara Climática Tecnal**: Control de T° y humedad
- **Sensores**: 3x Analógicos (2xT° + 1xH)
- **Actuadores**: Relé para resistencia de calentamiento
- **Conectividad**: ESP32 con WiFi integrado
- **Persistencia**: Base de datos SQL (PostgreSQL/MySQL)

### Stack Tecnológico Sugerido
- **Backend**: Python/FastAPI o Node.js/Express
- **BD**: PostgreSQL
- **Frontend**: React/Vue.js
- **Comunicación**: REST API + WebSockets
- **Hardware**: ESP32/Arduino + Arduino IDE

---

## 9. PRÓXIMOS PASOS (Road Map)

- [x] Definir problema y objetivos
- [x] Relevar requisitos (funcionales y no funcionales)
- [x] Diseñar modelo de dominio
- [x] Aplicar principios SOLID
- [ ] **Implementar clases base del modelo**
- [ ] **Crear API Rest endpoints**
- [ ] **Configurar sistema de sensores/actuadores**
- [ ] **Desarrollar panel de control web**
- [ ] **Testing y validación**
- [ ] **Despliegue en producción**

---

**Documento preparado para implementación - Proyecto IAAP-2026**
