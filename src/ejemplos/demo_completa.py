"""
EJEMPLO DE USO - Proyecto IAAP-2026
Demostración de cómo usar el sistema completo
"""

from datetime import datetime
import time
import sys
from pathlib import Path

# Agregar la carpeta padre al path para importar módulos
sys.path.insert(0, str(Path(__file__).parent.parent))

# Importar componentes del proyecto
from models.domain_models import (
    Usuario, RolUsuario, Lote, Producto,
    SensorTemperaturaExterior, SensorTemperaturaInterior, SensorHumedad,
    Actuador, EstadoProceso
)
from controllers.proceso_controller import (
    ProcesoControl, SensorManager, ActuadorManager, DataLogger, SimuladorProcesoVainilla
)


# ============================================================================
# EJEMPLO 1: Crear usuarios con RBAC
# ============================================================================

def ejemplo_usuarios():
    print("\n" + "="*70)
    print("EJEMPLO 1: CREACIÓN DE USUARIOS Y CONTROL DE ACCESO (RBAC)")
    print("="*70)
    
    # Crear usuarios
    operador = Usuario(
        username="operador_juan",
        password_hash="hash123",
        rol=RolUsuario.OPERADOR,
        email="juan@vainilla.com"
    )
    
    tecnico = Usuario(
        username="tecnico_maria",
        password_hash="hash456",
        rol=RolUsuario.TECNICO,
        email="maria@vainilla.com"
    )
    
    admin = Usuario(
        username="admin_carlos",
        password_hash="hash789",
        rol=RolUsuario.ADMIN,
        email="carlos@vainilla.com"
    )
    
    print(f"\n✓ Usuarios creados:")
    print(f"  - {operador} (ID: {operador.id_usuario})")
    print(f"  - {tecnico} (ID: {tecnico.id_usuario})")
    print(f"  - {admin} (ID: {admin.id_usuario})")
    
    # Verificar permisos (RBAC)
    print(f"\n📋 PERMISOS POR ROL:")
    print(f"\nOPERADOR - ¿Puede crear lotes?: {operador.puede_ejecutar_accion('crear_lote')}")
    print(f"OPERADOR - ¿Puede configurar sensores?: {operador.puede_ejecutar_accion('configurar_sensores')}")
    print(f"TÉCNICO  - ¿Puede configurar sensores?: {tecnico.puede_ejecutar_accion('configurar_sensores')}")
    print(f"ADMIN    - ¿Puede crear usuarios?: {admin.puede_ejecutar_accion('crear_usuarios')}")
    
    return operador, tecnico, admin


# ============================================================================
# EJEMPLO 2: Crear lote y productos
# ============================================================================

def ejemplo_lote_y_productos():
    print("\n" + "="*70)
    print("EJEMPLO 2: CREACIÓN DE LOTE Y PRODUCTOS")
    print("="*70)
    
    # Crear lote
    lote = Lote(
        usuario_id="operador_juan",
        cantidad_productos=5
    )
    
    print(f"\n✓ Lote creado: {lote.id_lote}")
    print(f"  Fecha inicio: {lote.fecha_inicio}")
    print(f"  Estado inicial: {lote.estado_actual.value}")
    
    # Agregar productos (vainas)
    print(f"\n📦 Agregando productos al lote:")
    for i in range(5):
        producto = Producto(
            variedad="Bourbon" if i % 2 == 0 else "Tahitiana",
            peso_inicial=50.0 + (i * 5)
        )
        lote.agregar_producto(producto)
        print(f"  - {producto.sku}: {producto.variedad}, Peso: {producto.peso_inicial}g")
    
    # Inicializar secuencia de estados
    lote.inicializar_secuencia()
    print(f"\n🔄 Secuencia de estados inicializada:")
    for estado in lote.secuencia_estados:
        print(f"  {estado.value}", end=" → " if estado != EstadoProceso.COMPLETADO else "\n")
    
    return lote


# ============================================================================
# EJEMPLO 3: Crear sensores y actuadores
# ============================================================================

def ejemplo_sensores_y_actuadores():
    print("\n" + "="*70)
    print("EJEMPLO 3: CONFIGURACIÓN DE SENSORES Y ACTUADORES")
    print("="*70)
    
    # Crear sensores
    sensor_temp_ext = SensorTemperaturaExterior(pin="A0")
    sensor_temp_int = SensorTemperaturaInterior(pin="A1")
    sensor_humedad = SensorHumedad(pin="A2")
    
    print(f"\n🌡️  SENSORES CREADOS:")
    print(f"  - {sensor_temp_ext}")
    print(f"  - {sensor_temp_int}")
    print(f"  - {sensor_humedad}")
    
    # Crear actuadores
    rele_calentamiento = Actuador(
        tipo="rele",
        pin=3,
        potencia_watts=1500
    )
    
    print(f"\n⚡ ACTUADORES CREADOS:")
    print(f"  - {rele_calentamiento}")
    
    # Simular lecturas
    print(f"\n📊 SIMULANDO LECTURAS:")
    sensor_temp_ext.registrar_lectura(22.5)
    sensor_temp_int.registrar_lectura(65.0)
    sensor_humedad.registrar_lectura(78.5)
    
    print(f"  T°Exterior: {sensor_temp_ext.leer_valor()}°C")
    print(f"  T°Interior: {sensor_temp_int.leer_valor()}°C")
    print(f"  Humedad: {sensor_humedad.leer_valor()}%")
    
    # Activar actuador
    print(f"\n🔌 ACTIVANDO ACTUADOR:")
    rele_calentamiento.ejecutar_accion("ON")
    print(f"  Estado: {rele_calentamiento.obtener_estado()}")
    print(f"  Status verificado: {rele_calentamiento.verificar_status()}")
    
    return sensor_temp_ext, sensor_temp_int, sensor_humedad, rele_calentamiento


# ============================================================================
# EJEMPLO 4: Gestión de Managers (SOLID - Dependency Injection)
# ============================================================================

def ejemplo_managers():
    print("\n" + "="*70)
    print("EJEMPLO 4: MANAGERS (SOLID - INYECCIÓN DE DEPENDENCIAS)")
    print("="*70)
    
    # Crear managers
    sensor_manager = SensorManager()
    actuador_manager = ActuadorManager()
    data_logger = DataLogger()
    # Crear y registrar sensores
    sensor_temp = SensorTemperaturaInterior(pin="A1")
    sensor_humedad = SensorHumedad(pin="A2")
    
    print(f"\n📝 Registrando sensores:")
    sensor_manager.registrar_sensor(sensor_temp)
    sensor_manager.registrar_sensor(sensor_humedad)
    
    # Crear y registrar actuador
    rele = Actuador(tipo="rele", pin=3)
    print(f"\n⚙️  Registrando actuadores:")
    actuador_manager.registrar_actuador(rele)
    
    # Leer sensores
    print(f"\n📊 Leyendo todos los sensores:")
    sensor_temp.registrar_lectura(48.0)
    sensor_humedad.registrar_lectura(75.0)
    
    lecturas = sensor_manager.leer_todos_los_sensores()
    for id_sensor, valor in lecturas.items():
        print(f"  {id_sensor}: {valor}")
    
    # Ejecutar acción en actuador
    print(f"\n🔌 Ejecutando acciones:")
    actuador_manager.ejecutar_accion(rele.id_actuador, "ON")
    
    # Guardar datos
    print(f"\n💾 Persistiendo datos:")
    data_logger.guardar({
        "tipo": "lectura_sensores",
        "sensores": lecturas
    })
    
    print(f"  Eventos registrados: {len(data_logger.eventos_log)}")
    
    return sensor_manager, actuador_manager, data_logger


# ============================================================================
# EJEMPLO 5: CONTROLADOR DE PROCESO (El coordinador principal)
# ============================================================================

def ejemplo_controlador_proceso():
    print("\n" + "="*70)
    print("EJEMPLO 5: CONTROLADOR DE PROCESO (COORDINADOR PRINCIPAL)")
    print("="*70)
    
    # Crear managers
    sensor_mgr = SensorManager()
    actuador_mgr = ActuadorManager()
    logger = DataLogger()
    
    # Crear controlador con inyección de dependencias (SOLID - D)
    proceso = ProcesoControl(
        id_proceso="PROC-2026-001",
        sensor_manager=sensor_mgr,
        actuador_manager=actuador_mgr,
        data_logger=logger
    )
    
    print(f"\n✓ ProcesoControl creado (SOLID - Dependency Inversion)")
    print(f"  Managers inyectados vía constructor")
    print(f"  ID: {proceso.id_proceso}")
    
    # Registrar hardware
    print(f"\n🔧 Configurando hardware:")
    sensor_temp_ext = SensorTemperaturaExterior(pin="A0")
    sensor_temp_int = SensorTemperaturaInterior(pin="A1")
    sensor_humedad = SensorHumedad(pin="A2")
    rele = Actuador(tipo="rele", pin=3)
    
    sensor_mgr.registrar_sensor(sensor_temp_ext)
    sensor_mgr.registrar_sensor(sensor_temp_int)
    sensor_mgr.registrar_sensor(sensor_humedad)
    actuador_mgr.registrar_actuador(rele)
    
    # Iniciar ciclo
    print(f"\n🚀 Iniciando ciclo de producción:")
    proceso.iniciar_ciclo_produccion("LOTE-2026-001")
    
    # Simular ciclo
    print(f"\n📊 Simulando lecturas y transiciones:")
    
    for ciclo in range(3):
        print(f"\n--- Ciclo {ciclo + 1} ---")
        
        # Simular lecturas (datos sintéticos progresivos)
        temp_ext = 25.0
        temp_int = 65.0 - (ciclo * 10)
        humedad = 80.0 - (ciclo * 5)
        
        sensor_temp_ext.registrar_lectura(temp_ext)
        sensor_temp_int.registrar_lectura(temp_int)
        sensor_humedad.registrar_lectura(humedad)
        
        # Leer y evaluar
        proceso.leer_sensores_y_evaluar()
        
        print(f"Tiempo en estado: {proceso.tiempo_en_estado_minutos} min")
        print(f"Estado actual: {proceso.estado_actual.value}")
    
    # Finalizar
    print(f"\n✅ Finalizando ciclo:")
    resumen = proceso.finalizar_lote()
    
    print(f"\n📈 RESUMEN:")
    for clave, valor in resumen.items():
        print(f"  {clave}: {valor}")
    
    return proceso


# ============================================================================
# EJEMPLO 6: SIMULADOR DE CICLO COMPLETO
# ============================================================================

def ejemplo_simulador_completo():
    print("\n" + "="*70)
    print("EJEMPLO 6: SIMULADOR DE CICLO COMPLETO (PRODUCCIÓN)")
    print("="*70)
    
    # Crear sistema completo
    sensor_mgr = SensorManager()
    actuador_mgr = ActuadorManager()
    logger = DataLogger()
    
    proceso = ProcesoControl(
        id_proceso="PROC-2026-SIMULADO",
        sensor_manager=sensor_mgr,
        actuador_manager=actuador_mgr,
        data_logger=logger
    )
    
    # Registrar hardware
    sensores = [
        SensorTemperaturaExterior(pin="A0"),
        SensorTemperaturaInterior(pin="A1"),
        SensorHumedad(pin="A2")
    ]
    
    for sensor in sensores:
        sensor_mgr.registrar_sensor(sensor)
    
    rele = Actuador(tipo="rele", pin=3)
    actuador_mgr.registrar_actuador(rele)
    
    # Usar simulador
    simulador = SimuladorProcesoVainilla(proceso)
    
    print(f"\n🎬 EJECUTANDO SIMULACIÓN:")
    print(f"   (Simula ciclo completo con datos sintéticos)")
    
    resumen = simulador.simular_ciclo_completo(
        id_lote="LOTE-SIM-2026",
        velocidad_simulacion=10  # Acelerado 10x
    )
    
    print(f"\n✅ SIMULACIÓN COMPLETADA")
    print(f"\n📊 Datos persistidos en DataLogger:")
    print(f"   Total eventos: {len(logger.eventos_log)}")
    print(f"   Últimos 5 eventos:")
    
    for evento in logger.obtener_ultimos_eventos(5):
        print(f"   - {evento.get('tipo')}: {evento.get('timestamp')}")


# ============================================================================
# FUNCIÓN MAIN - EJECUTAR TODOS LOS EJEMPLOS
# ============================================================================

def main():
    print("\n")
    print("╔" + "="*68 + "╗")
    print("║" + " PROYECTO IAAP-2026: DEMOSTRACIÓN COMPLETA ".center(68) + "║")
    print("║" + " Sistema de Automatización de Producción de Esencia de Vainilla ".center(68) + "║")
    print("╚" + "="*68 + "╝")
    
    try:
        # Ejecutar ejemplos
        ejemplo_usuarios()
        lote = ejemplo_lote_y_productos()
        sensor_ext, sensor_int, sensor_hum, rele = ejemplo_sensores_y_actuadores()
        sensor_mgr, actuador_mgr, logger = ejemplo_managers()
        proceso = ejemplo_controlador_proceso()
        ejemplo_simulador_completo()
        
        print("\n" + "="*70)
        print("✅ TODOS LOS EJEMPLOS EJECUTADOS EXITOSAMENTE")
        print("="*70)
        
        print("\n📚 CONCEPTOS DEMOSTRADOS:")
        print("  ✓ Programación Orientada a Objetos (POO)")
        print("  ✓ Principios SOLID:")
        print("    - S: Single Responsibility (Managers independientes)")
        print("    - O: Open/Closed (Estados extensibles)")
        print("    - L: Liskov Substitution (Sensores intercambiables)")
        print("    - I: Interface Segregation (Interfaces específicas)")
        print("    - D: Dependency Inversion (Inyección de dependencias)")
        print("  ✓ Patrones de Diseño:")
        print("    - Manager Pattern (SensorManager, ActuadorManager)")
        print("    - Repository Pattern (DataLogger)")
        print("    - Injection of Dependency")
        print("  ✓ Control de Acceso (RBAC)")
        print("  ✓ Automatización de Procesos")
        print("  ✓ Trazabilidad de Datos")
        
        print("\n🔗 ARQUITECTURA:")
        print("  ProcesoControl (coordinador)")
        print("  ├─ SensorManager (lectura)")
        print("  ├─ ActuadorManager (ejecución)")
        print("  └─ DataLogger (persistencia)")
        
        print("\n🚀 PRÓXIMOS PASOS:")
        print("  1. Ejecutar API Rest: uvicorn src.api.rest_api:app --reload")
        print("  2. Probar endpoints con Postman o curl")
        print("  3. Integrar base de datos real (PostgreSQL)")
        print("  4. Implementar WebSockets para tiempo real")
        print("  5. Desarrollar frontend (React/Vue.js)")
        
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()


# ============================================================================
# NOTAS IMPORTANTES
# ============================================================================
"""
Este archivo de ejemplo demuestra:

1. CREACIÓN DE OBJETOS
   - Usuarios con roles diferenciados
   - Lotes de producción con productos
   - Sensores especializados (temperatura, humedad)
   - Actuadores (relés)

2. PRINCIPIOS SOLID IMPLEMENTADOS
   - Single Responsibility: Cada clase tiene una tarea
   - Open/Closed: Nuevos sensores sin modificar código existente
   - Liskov Substitution: Sensores intercambiables
   - Interface Segregation: Interfaces pequeñas y específicas
   - Dependency Inversion: Managers inyectados, no hardcodeados

3. PATRONES DE DISEÑO
   - Manager Pattern: Gestión centralizada
   - Inyección de Dependencias: Flexibilidad y testabilidad
   - Strategy Pattern: Diferentes tipos de sensores

4. FUNCIONALIDADES COMPLETAS
   - Autenticación y autorización
   - Gestión de lotes y productos
   - Lectura continua de sensores
   - Control de actuadores
   - Transición automática de estados
   - Persistencia de datos
   - Generación de reportes

Para ejecutar: python src/ejemplos/demo_completa.py

Para iniciar API: uvicorn src.api.rest_api:app --reload
"""
