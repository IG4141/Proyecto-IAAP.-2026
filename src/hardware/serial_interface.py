"""
Interfaz de Comunicación Serial - Proyecto IAAP-2026
Comunicación con ESP32/Arduino para sensores y actuadores reales
"""

import serial
import serial.tools.list_ports
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from datetime import datetime
import json
import time
import os
from dotenv import load_dotenv

load_dotenv()


# ============================================================================
# CONFIGURACIÓN SERIAL
# ============================================================================

PUERTO_SERIAL = os.getenv("PUERTO_SERIAL_ESP32", "COM3")  # Windows: COM3, Linux: /dev/ttyUSB0
BAUDRATE = int(os.getenv("BAUDRATE_SERIAL", "115200"))
TIMEOUT = float(os.getenv("SERIAL_TIMEOUT", "1.0"))


# ============================================================================
# INTERFAZ SERIAL
# ============================================================================

@dataclass
class SerialMessage:
    """Mensaje serial estructurado"""
    command: str  # READ_SENSOR, WRITE_ACTUADOR, etc.
    device_id: str  # ID del dispositivo
    data: Dict[str, Any]
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()
    
    def to_json(self) -> str:
        """Convierte mensaje a JSON para transmisión serial"""
        return json.dumps({
            "cmd": self.command,
            "id": self.device_id,
            "data": self.data,
            "ts": self.timestamp.isoformat()
        })
    
    @staticmethod
    def from_json(json_str: str) -> 'SerialMessage':
        """Crea mensaje desde JSON recibido"""
        try:
            data = json.loads(json_str)
            return SerialMessage(
                command=data.get("cmd"),
                device_id=data.get("id"),
                data=data.get("data", {}),
                timestamp=datetime.fromisoformat(data.get("ts")) if data.get("ts") else datetime.now()
            )
        except json.JSONDecodeError:
            raise ValueError("JSON inválido")


class SerialInterface:
    """
    Interfaz para comunicación serial con ESP32/Arduino
    Implementa patrón Singleton para mantener una sola conexión
    """
    
    _instance = None
    _connection = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        self.port = PUERTO_SERIAL
        self.baudrate = BAUDRATE
        self.timeout = TIMEOUT
        self.connected = False
        self.simulation_mode = False  # Si True, simula hardware
    
    @staticmethod
    def list_available_ports() -> List[str]:
        """Lista todos los puertos seriales disponibles"""
        ports = serial.tools.list_ports.comports()
        return [port.device for port in ports]
    
    def connect(self, port: Optional[str] = None) -> bool:
        """
        Establece conexión serial
        
        Args:
            port: Puerto serial (usa default si no se especifica)
            
        Returns:
            True si conexión exitosa
        """
        if port:
            self.port = port
        
        try:
            self._connection = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=self.timeout
            )
            self.connected = True
            print(f"✓ Conectado a puerto serial: {self.port}")
            return True
        except serial.SerialException as e:
            print(f"❌ Error conectando a {self.port}: {e}")
            print("ℹ️ Activando modo simulación")
            self.simulation_mode = True
            return False
    
    def disconnect(self) -> None:
        """Cierra conexión serial"""
        if self._connection and self._connection.is_open:
            self._connection.close()
            self.connected = False
            print("✓ Conexión serial cerrada")
    
    def send_message(self, message: SerialMessage) -> bool:
        """
        Envía mensaje serial
        
        Args:
            message: Mensaje a enviar
            
        Returns:
            True si envío exitoso
        """
        if self.simulation_mode:
            print(f"[SIMULACIÓN] Enviando: {message.to_json()}")
            return True
        
        if not self.connected or not self._connection:
            print("❌ No hay conexión serial")
            return False
        
        try:
            json_str = message.to_json()
            self._connection.write(json_str.encode('utf-8'))
            self._connection.write(b'\n')  # Nueva línea como delimitador
            return True
        except serial.SerialException as e:
            print(f"❌ Error enviando mensaje: {e}")
            return False
    
    def receive_message(self) -> Optional[SerialMessage]:
        """
        Recibe mensaje serial
        
        Returns:
            Mensaje recibido o None si timeout/error
        """
        if self.simulation_mode:
            # Simular respuesta después de un delay
            time.sleep(0.1)
            return None  # En simulación, no hay respuesta real
        
        if not self.connected or not self._connection:
            return None
        
        try:
            line = self._connection.readline().decode('utf-8').strip()
            if line:
                return SerialMessage.from_json(line)
        except serial.SerialException as e:
            print(f"❌ Error recibiendo mensaje: {e}")
        except ValueError as e:
            print(f"❌ Error parseando JSON: {e}")
        
        return None
    
    def send_and_receive(self, message: SerialMessage, timeout: float = 2.0) -> Optional[SerialMessage]:
        """
        Envía mensaje y espera respuesta
        
        Args:
            message: Mensaje a enviar
            timeout: Tiempo máximo de espera en segundos
            
        Returns:
            Respuesta recibida o None
        """
        if not self.send_message(message):
            return None
        
        start_time = time.time()
        while time.time() - start_time < timeout:
            response = self.receive_message()
            if response:
                return response
            time.sleep(0.1)
        
        print("⚠️ Timeout esperando respuesta")
        return None


# ============================================================================
# ADAPTADORES DE HARDWARE
# ============================================================================

class HardwareSensorAdapter:
    """Adaptador para leer sensores via serial"""
    
    def __init__(self, serial_interface: SerialInterface):
        self.serial = serial_interface
    
    def read_sensor(self, sensor_id: str, sensor_type: str) -> Optional[float]:
        """
        Lee valor de sensor via serial
        
        Args:
            sensor_id: ID del sensor
            sensor_type: Tipo de sensor (temperatura_exterior, temperatura_interior, humedad)
            
        Returns:
            Valor leído o None si error
        """
        message = SerialMessage(
            command="READ_SENSOR",
            device_id=sensor_id,
            data={"type": sensor_type}
        )
        
        response = self.serial.send_and_receive(message)
        
        if response and response.data:
            return response.data.get("value")
        
        return None


class HardwareActuatorAdapter:
    """Adaptador para controlar actuadores via serial"""
    
    def __init__(self, serial_interface: SerialInterface):
        self.serial = serial_interface
    
    def set_actuator(self, actuator_id: str, state: str) -> bool:
        """
        Controla actuador via serial
        
        Args:
            actuator_id: ID del actuador
            state: Estado (ON, OFF)
            
        Returns:
            True si comando exitoso
        """
        message = SerialMessage(
            command="WRITE_ACTUADOR",
            device_id=actuator_id,
            data={"state": state}
        )
        
        response = self.serial.send_and_receive(message)
        
        if response and response.data:
            return response.data.get("success", False)
        
        return False


# ============================================================================
# MANAGER DE HARDWARE
# ============================================================================

class HardwareManager:
    """
    Manager centralizado de hardware
    Coordina comunicación serial con ESP32/Arduino
    """
    
    def __init__(self):
        self.serial_interface = SerialInterface()
        self.sensor_adapter = HardwareSensorAdapter(self.serial_interface)
        self.actuator_adapter = HardwareActuatorAdapter(self.serial_interface)
        self.connected = False
    
    def initialize(self, port: Optional[str] = None) -> bool:
        """
        Inicializa conexión hardware
        
        Args:
            port: Puerto serial opcional
            
        Returns:
            True si inicialización exitosa
        """
        # Listar puertos disponibles
        available_ports = SerialInterface.list_available_ports()
        print(f"Puertos disponibles: {available_ports}")
        
        # Intentar conectar
        self.connected = self.serial_interface.connect(port)
        return self.connected
    
    def shutdown(self) -> None:
        """Apaga conexión hardware"""
        self.serial_interface.disconnect()
        self.connected = False
    
    def read_sensor_value(self, sensor_id: str, sensor_type: str) -> Optional[float]:
        """Lee valor de sensor"""
        if not self.connected:
            print("⚠️ Hardware no conectado, usando simulación")
            return self._simulate_sensor_reading(sensor_type)
        
        return self.sensor_adapter.read_sensor(sensor_id, sensor_type)
    
    def set_actuator_state(self, actuator_id: str, state: str) -> bool:
        """Controla actuador"""
        if not self.connected:
            print("⚠️ Hardware no conectado, simulando comando")
            return True  # Simular éxito
        
        return self.actuator_adapter.set_actuator(actuator_id, state)
    
    def _simulate_sensor_reading(self, sensor_type: str) -> float:
        """Simula lectura de sensor cuando no hay hardware"""
        if "temperatura" in sensor_type:
            return 25.0 + (hash(sensor_type) % 10)
        elif "humedad" in sensor_type:
            return 60.0 + (hash(sensor_type) % 20)
        return 0.0


# ============================================================================
# UTILIDADES
# ============================================================================

def test_hardware_connection() -> bool:
    """Test de conexión hardware"""
    print("=== Test de Conexión Hardware ===")
    
    manager = HardwareManager()
    
    # Listar puertos
    ports = SerialInterface.list_available_ports()
    print(f"Puertos disponibles: {ports}")
    
    if not ports:
        print("⚠️ No hay puertos seriales disponibles")
        print("ℹ️ El sistema funcionará en modo simulación")
        return False
    
    # Intentar conectar al primer puerto
    if manager.initialize(ports[0]):
        print("✓ Conexión hardware exitosa")
        
        # Test lectura sensor
        valor = manager.read_sensor_value("TEST-SENSOR", "temperatura_interior")
        print(f"Valor leído: {valor}")
        
        manager.shutdown()
        return True
    else:
        print("❌ No se pudo conectar al hardware")
        return False


if __name__ == "__main__":
    test_hardware_connection()
