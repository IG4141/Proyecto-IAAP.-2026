"""
Gestor de WebSockets - Proyecto IAAP-2026
Actualizaciones en tiempo real para sensores y estados del proceso
"""

from fastapi import WebSocket, WebSocketDisconnect
from typing import Dict, List, Set, Any
from datetime import datetime
import json
import asyncio
from dataclasses import dataclass, field


# ============================================================================
# MODELOS DE MENSAJES WEBSOCKET
# ============================================================================

@dataclass
class WebSocketMessage:
    """Mensaje estructurado para WebSocket"""
    type: str  # sensor_update, state_change, alert, etc.
    data: Dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.now)
    
    def to_json(self) -> str:
        """Convierte mensaje a JSON"""
        return json.dumps({
            "type": self.type,
            "data": self.data,
            "timestamp": self.timestamp.isoformat()
        })


# ============================================================================
# GESTOR DE CONEXIONES WEBSOCKET
# ============================================================================

class ConnectionManager:
    """
    Gestiona conexiones WebSocket activas
    Permite broadcast de mensajes a todos los clientes conectados
    """
    
    def __init__(self):
        # Diccionario: user_id -> set de WebSockets
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        # Set de todas las conexiones activas (para broadcast global)
        self.all_connections: Set[WebSocket] = set()
    
    async def connect(self, websocket: WebSocket, user_id: str):
        """
        Acepta nueva conexión WebSocket
        
        Args:
            websocket: Conexión WebSocket
            user_id: ID del usuario
        """
        await websocket.accept()
        
        # Agregar a todas las conexiones
        self.all_connections.add(websocket)
        
        # Agregar a conexiones del usuario
        if user_id not in self.active_connections:
            self.active_connections[user_id] = set()
        self.active_connections[user_id].add(websocket)
        
        print(f"✓ WebSocket conectado: user_id={user_id}, total={len(self.all_connections)}")
    
    def disconnect(self, websocket: WebSocket, user_id: str):
        """
        Remueve conexión WebSocket
        
        Args:
            websocket: Conexión a desconectar
            user_id: ID del usuario
        """
        # Remover de todas las conexiones
        self.all_connections.discard(websocket)
        
        # Remover de conexiones del usuario
        if user_id in self.active_connections:
            self.active_connections[user_id].discard(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
        
        print(f"✗ WebSocket desconectado: user_id={user_id}, total={len(self.all_connections)}")
    
    async def send_personal_message(self, message: str, websocket: WebSocket):
        """
        Envía mensaje a un WebSocket específico
        
        Args:
            message: Mensaje a enviar
            websocket: Destinatario
        """
        try:
            await websocket.send_text(message)
        except Exception as e:
            print(f"❌ Error enviando mensaje personal: {e}")
    
    async def broadcast(self, message: str):
        """
        Envía mensaje a todas las conexiones activas
        
        Args:
            message: Mensaje a broadcast
        """
        disconnected = set()
        
        for connection in self.all_connections:
            try:
                await connection.send_text(message)
            except Exception as e:
                print(f"❌ Error en broadcast a conexión: {e}")
                disconnected.add(connection)
        
        # Limpiar conexiones muertas
        for conn in disconnected:
            self.all_connections.discard(conn)
    
    async def broadcast_to_user(self, message: str, user_id: str):
        """
        Envía mensaje a todas las conexiones de un usuario específico
        
        Args:
            message: Mensaje a enviar
            user_id: ID del usuario destinatario
        """
        if user_id not in self.active_connections:
            return
        
        disconnected = set()
        
        for connection in self.active_connections[user_id]:
            try:
                await connection.send_text(message)
            except Exception as e:
                print(f"❌ Error enviando a usuario {user_id}: {e}")
                disconnected.add(connection)
        
        # Limpiar conexiones muertas del usuario
        for conn in disconnected:
            self.active_connections[user_id].discard(conn)
    
    def get_connection_count(self) -> int:
        """Retorna número de conexiones activas"""
        return len(self.all_connections)
    
    def get_user_connection_count(self, user_id: str) -> int:
        """Retorna número de conexiones de un usuario"""
        return len(self.active_connections.get(user_id, set()))


# ============================================================================
# PUBLICADOR DE EVENTOS EN TIEMPO REAL
# ============================================================================

class RealTimePublisher:
    """
    Publica eventos en tiempo real via WebSocket
    Se integra con ProcesoControl para emitir actualizaciones
    """
    
    def __init__(self, connection_manager: ConnectionManager):
        self.manager = connection_manager
    
    async def publish_sensor_update(self, sensor_id: str, value: float, sensor_type: str):
        """
        Publica actualización de sensor
        
        Args:
            sensor_id: ID del sensor
            value: Valor leído
            sensor_type: Tipo de sensor
        """
        message = WebSocketMessage(
            type="sensor_update",
            data={
                "sensor_id": sensor_id,
                "value": value,
                "sensor_type": sensor_type,
                "unit": "°C" if "temperatura" in sensor_type else "%"
            }
        )
        
        await self.manager.broadcast(message.to_json())
    
    async def publish_state_change(self, lote_id: str, old_state: str, new_state: str):
        """
        Publica cambio de estado del proceso
        
        Args:
            lote_id: ID del lote
            old_state: Estado anterior
            new_state: Estado nuevo
        """
        message = WebSocketMessage(
            type="state_change",
            data={
                "lote_id": lote_id,
                "old_state": old_state,
                "new_state": new_state
            }
        )
        
        await self.manager.broadcast(message.to_json())
    
    async def publish_actuator_change(self, actuator_id: str, state: str):
        """
        Publica cambio de estado de actuador
        
        Args:
            actuator_id: ID del actuador
            state: Estado (ON/OFF)
        """
        message = WebSocketMessage(
            type="actuator_change",
            data={
                "actuator_id": actuator_id,
                "state": state
            }
        )
        
        await self.manager.broadcast(message.to_json())
    
    async def publish_alert(self, alert_type: str, message: str, severity: str = "warning"):
        """
        Publica alerta
        
        Args:
            alert_type: Tipo de alerta
            message: Mensaje de alerta
            severity: Severidad (info, warning, error, critical)
        """
        message = WebSocketMessage(
            type="alert",
            data={
                "alert_type": alert_type,
                "message": message,
                "severity": severity
            }
        )
        
        await self.manager.broadcast(message.to_json())
    
    async def publish_process_status(self, lote_id: str, status: Dict[str, Any]):
        """
        Publica estado completo del proceso
        
        Args:
            lote_id: ID del lote
            status: Estado completo del proceso
        """
        message = WebSocketMessage(
            type="process_status",
            data={
                "lote_id": lote_id,
                "status": status
            }
        )
        
        await self.manager.broadcast(message.to_json())


# ============================================================================
# INSTANCIA GLOBAL
# ============================================================================

# Instancia global del manager de conexiones
manager = ConnectionManager()
publisher = RealTimePublisher(manager)


# ============================================================================
# ENDPOINTS WEBSOCKET (para agregar a FastAPI)
# ============================================================================

async def websocket_endpoint(websocket: WebSocket, user_id: str):
    """
    Endpoint WebSocket para conexión de clientes
    
    Args:
        websocket: Conexión WebSocket
        user_id: ID del usuario (del token JWT)
    """
    await manager.connect(websocket, user_id)
    
    try:
        # Enviar mensaje de bienvenida
        welcome_msg = WebSocketMessage(
            type="connected",
            data={
                "user_id": user_id,
                "message": "Conectado al sistema en tiempo real"
            }
        )
        await manager.send_personal_message(welcome_msg.to_json(), websocket)
        
        # Mantener conexión abierta y escuchar mensajes
        while True:
            data = await websocket.receive_text()
            
            # Procesar mensaje recibido (si es necesario)
            try:
                msg_data = json.loads(data)
                print(f"📩 Mensaje recibido de {user_id}: {msg_data}")
                
                # Echo de respuesta (opcional)
                if msg_data.get("type") == "ping":
                    pong_msg = WebSocketMessage(type="pong", data={"timestamp": datetime.now().isoformat()})
                    await manager.send_personal_message(pong_msg.to_json(), websocket)
                    
            except json.JSONDecodeError:
                print(f"⚠️ Mensaje inválido recibido de {user_id}")
                
    except WebSocketDisconnect:
        manager.disconnect(websocket, user_id)
    except Exception as e:
        print(f"❌ Error en WebSocket de {user_id}: {e}")
        manager.disconnect(websocket, user_id)


# ============================================================================
# UTILIDADES
# ============================================================================

async def simulate_real_time_updates():
    """
    Simula actualizaciones en tiempo real para pruebas
    """
    print("=== Simulación de Actualizaciones en Tiempo Real ===")
    
    # Simular actualizaciones de sensores
    for i in range(5):
        await publisher.publish_sensor_update(
            sensor_id="SENSOR-TEMP-INT",
            value=65.0 + (i * 0.5),
            sensor_type="temperatura_interior"
        )
        await asyncio.sleep(2)
    
    # Simular cambio de estado
    await publisher.publish_state_change(
        lote_id="LOTE-TEST",
        old_state="ESCALDADO",
        new_state="SUDADO"
    )
    
    # Simular alerta
    await publisher.publish_alert(
        alert_type="temperatura_alta",
        message="Temperatura exterior supera umbral",
        severity="warning"
    )


if __name__ == "__main__":
    # Test del gestor de WebSockets
    print("=== Test de Gestor WebSocket ===")
    print(f"Conexiones activas: {manager.get_connection_count()}")
    print("✓ Gestor WebSocket inicializado correctamente")
