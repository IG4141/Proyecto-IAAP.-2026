"""
Configuración de Base de Datos - Proyecto IAAP-2026
Integración con PostgreSQL usando SQLAlchemy
"""

from sqlalchemy import create_engine, Column, String, Float, Integer, DateTime, JSON, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import os
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

# URL de conexión a PostgreSQL
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/iaap_vainilla"
)

# Crear engine
engine = create_engine(DATABASE_URL, echo=True)

# Crear sesión local
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base declarativa para modelos
Base = declarative_base()


# ============================================================================
# MODELOS SQLALCHEMY
# ============================================================================

class UsuarioDB(Base):
    """Modelo de Usuario en PostgreSQL"""
    __tablename__ = "usuarios"
    
    id_usuario = Column(String, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    rol = Column(String, nullable=False)
    email = Column(String, unique=True, index=True)
    fecha_creacion = Column(DateTime, default=datetime.now)
    activo = Column(Boolean, default=True)


class LoteDB(Base):
    """Modelo de Lote en PostgreSQL"""
    __tablename__ = "lotes"
    
    id_lote = Column(String, primary_key=True, index=True)
    usuario_id = Column(String, ForeignKey("usuarios.id_usuario"))
    cantidad_productos = Column(Integer, default=0)
    estado_actual = Column(String, nullable=False)
    fecha_inicio = Column(DateTime, default=datetime.now)
    fecha_fin = Column(DateTime, nullable=True)
    tiempo_transcurrido_minutos = Column(Integer, default=0)
    rinde_total = Column(Float, default=0.0)
    notas = Column(String, default="")
    
    # Relaciones
    usuario = relationship("UsuarioDB", backref="lotes")


class ProductoDB(Base):
    """Modelo de Producto en PostgreSQL"""
    __tablename__ = "productos"
    
    sku = Column(String, primary_key=True, index=True)
    lote_id = Column(String, ForeignKey("lotes.id_lote"))
    variedad = Column(String, default="Bourbon")
    peso_inicial = Column(Float, default=0.0)
    peso_actual = Column(Float, default=0.0)
    estado_actual = Column(String, nullable=False)
    rinde_estimado = Column(Float, default=0.0)
    fecha_creacion = Column(DateTime, default=datetime.now)
    fecha_inicio_proceso = Column(DateTime, nullable=True)
    fecha_fin_proceso = Column(DateTime, nullable=True)
    notas = Column(String, default="")
    
    # Relaciones
    lote = relationship("LoteDB", backref="productos")


class SensorDB(Base):
    """Modelo de Sensor en PostgreSQL"""
    __tablename__ = "sensores"
    
    id_sensor = Column(String, primary_key=True, index=True)
    tipo = Column(String, nullable=False)  # temperatura_exterior, temperatura_interior, humedad
    ultima_lectura = Column(Float, default=0.0)
    estado = Column(String, default="Activo")
    pin = Column(Integer, default=0)
    fecha_ultima_lectura = Column(DateTime, default=datetime.now)
    calibracion = Column(Float, default=0.0)


class ActuadorDB(Base):
    """Modelo de Actuador en PostgreSQL"""
    __tablename__ = "actuadores"
    
    id_actuador = Column(String, primary_key=True, index=True)
    tipo = Column(String, default="rele")
    estado_actual = Column(String, default="OFF")
    pin = Column(Integer, default=0)
    potencia_watts = Column(Float, default=1000.0)
    fecha_ultima_accion = Column(DateTime, default=datetime.now)


class EventoLogDB(Base):
    """Modelo de Evento Log en PostgreSQL - Reemplaza DataLogger en memoria"""
    __tablename__ = "eventos_log"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    tipo = Column(String, nullable=False, index=True)  # lectura_sensor, cambio_estado, transferencia_datos
    id_lote = Column(String, ForeignKey("lotes.id_lote"), nullable=True, index=True)
    id_sensor = Column(String, nullable=True)
    valor = Column(Float, nullable=True)
    estado = Column(String, nullable=True)
    datos_json = Column(JSON, nullable=True)
    timestamp = Column(DateTime, default=datetime.now, index=True)
    
    # Relaciones
    lote = relationship("LoteDB", backref="eventos")


# ============================================================================
# FUNCIONES DE UTILIDAD
# ============================================================================

def get_db():
    """Dependency para obtener sesión de BD"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Inicializa la base de datos creando todas las tablas"""
    Base.metadata.create_all(bind=engine)
    print("✓ Base de datos inicializada correctamente")


def drop_db():
    """Elimina todas las tablas (CUIDADO: solo para desarrollo)"""
    Base.metadata.drop_all(bind=engine)
    print("⚠️ Base de datos eliminada")


if __name__ == "__main__":
    # Test de conexión
    try:
        init_db()
        print("✓ Conexión a PostgreSQL exitosa")
    except Exception as e:
        print(f"❌ Error conectando a PostgreSQL: {e}")
        print("ℹ️ Asegúrate de que PostgreSQL esté corriendo y la DATABASE_URL sea correcta")
