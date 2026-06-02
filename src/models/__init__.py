# src/models/__init__.py
"""
Modelos de Dominio - Proyecto IAAP-2026
Clases del modelo POO que representan entidades del negocio
"""

from .domain_models import (
    # Enumeraciones
    RolUsuario,
    EstadoActuador,
    EstadoSensor,
    EstadoProceso,
    
    # Entidades
    Usuario,
    Producto,
    Lote,
    
    # Sensores
    Sensor,
    SensorTemperaturaExterior,
    SensorTemperaturaInterior,
    SensorHumedad,
    
    # Actuadores
    Actuador,
    
    # Estados del Proceso
    EstadoEscaldado,
    EstadoSudado,
    EstadoSecado,
    EstadoAfinado,
)

__all__ = [
    "RolUsuario",
    "EstadoActuador",
    "EstadoSensor",
    "EstadoProceso",
    "Usuario",
    "Producto",
    "Lote",
    "Sensor",
    "SensorTemperaturaExterior",
    "SensorTemperaturaInterior",
    "SensorHumedad",
    "Actuador",
    "EstadoEscaldado",
    "EstadoSudado",
    "EstadoSecado",
    "EstadoAfinado",
]
