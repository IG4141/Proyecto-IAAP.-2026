"""
DataLogger con Persistencia en PostgreSQL - Proyecto IAAP-2026
Reemplaza el DataLogger en memoria por persistencia real en BD
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
from sqlalchemy.orm import Session

from ..database import EventoLogDB, get_db


class DataLoggerDB:
    """
    Gestión de persistencia de datos en PostgreSQL
    Implementa IDataLogger pero con persistencia real
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def guardar(self, evento: Dict[str, Any]) -> bool:
        """Guarda un evento en la base de datos"""
        try:
            evento_db = EventoLogDB(
                tipo=evento.get("tipo", "unknown"),
                id_lote=evento.get("id_lote"),
                id_sensor=evento.get("id_sensor"),
                valor=evento.get("valor"),
                estado=evento.get("estado"),
                datos_json=evento.get("datos_json") or evento,
                timestamp=evento.get("timestamp", datetime.now())
            )
            
            self.db.add(evento_db)
            self.db.commit()
            
            print(f"📝 Evento guardado en BD: {evento.get('tipo', 'unknown')}")
            return True
        except Exception as e:
            self.db.rollback()
            print(f"❌ Error guardando evento en BD: {e}")
            return False
    
    def guardar_lectura_sensor(self, id_sensor: str, valor: float, timestamp: datetime) -> bool:
        """Registra lectura de sensor en BD"""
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
        """Retorna eventos de un lote específico desde BD"""
        try:
            eventos = self.db.query(EventoLogDB).filter(
                EventoLogDB.id_lote == id_lote
            ).order_by(EventoLogDB.timestamp).all()
            
            return [
                {
                    "id": e.id,
                    "tipo": e.tipo,
                    "id_lote": e.id_lote,
                    "id_sensor": e.id_sensor,
                    "valor": e.valor,
                    "estado": e.estado,
                    "datos_json": e.datos_json,
                    "timestamp": e.timestamp.isoformat() if e.timestamp else None
                }
                for e in eventos
            ]
        except Exception as e:
            print(f"❌ Error obteniendo historial: {e}")
            return []
    
    def obtener_ultimos_eventos(self, cantidad: int = 100) -> List[Dict[str, Any]]:
        """Retorna los últimos N eventos desde BD"""
        try:
            eventos = self.db.query(EventoLogDB).order_by(
                EventoLogDB.timestamp.desc()
            ).limit(cantidad).all()
            
            return [
                {
                    "id": e.id,
                    "tipo": e.tipo,
                    "id_lote": e.id_lote,
                    "id_sensor": e.id_sensor,
                    "valor": e.valor,
                    "estado": e.estado,
                    "datos_json": e.datos_json,
                    "timestamp": e.timestamp.isoformat() if e.timestamp else None
                }
                for e in eventos
            ]
        except Exception as e:
            print(f"❌ Error obteniendo últimos eventos: {e}")
            return []
    
    def obtener_estadisticas_lote(self, id_lote: str) -> Dict[str, Any]:
        """Retorna estadísticas de un lote"""
        try:
            eventos = self.db.query(EventoLogDB).filter(
                EventoLogDB.id_lote == id_lote
            ).all()
            
            total_eventos = len(eventos)
            lecturas_sensor = sum(1 for e in eventos if e.tipo == "lectura_sensor")
            cambios_estado = sum(1 for e in eventos if e.tipo == "cambio_estado")
            
            return {
                "id_lote": id_lote,
                "total_eventos": total_eventos,
                "lecturas_sensor": lecturas_sensor,
                "cambios_estado": cambios_estado,
                "primer_evento": eventos[0].timestamp.isoformat() if eventos else None,
                "ultimo_evento": eventos[-1].timestamp.isoformat() if eventos else None
            }
        except Exception as e:
            print(f"❌ Error obteniendo estadísticas: {e}")
            return {}
