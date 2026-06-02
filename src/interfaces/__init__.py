# src/interfaces/__init__.py
"""
Interfaces SOLID del Proyecto IAAP-2026
Define contratos que todas las implementaciones deben cumplir
"""

from .solid_interfaces import (
    # Interfaces de Lectura
    ILectura,
    
    # Interfaces de Ejecución
    IEjecucion,
    
    # Interfaces de Persistencia
    IDataLogger,
    
    # Interfaces de Autenticación
    IAutenticacion,
    
    # Interfaces de Managers
    ISensorManager,
    IActuadorManager,
    
    # Interfaces de Proceso
    IProceso,
    IProcesoControl,
    
    # Interfaces de Gestión
    IGestion,
    IReportes,
    
    # Interfaces de Conectividad
    IWiFiConnectivity,
    IPanelControl,
    
    # Interfaces de Usuario
    IUsuario,
)

__all__ = [
    "ILectura",
    "IEjecucion",
    "IDataLogger",
    "IAutenticacion",
    "ISensorManager",
    "IActuadorManager",
    "IProceso",
    "IProcesoControl",
    "IGestion",
    "IReportes",
    "IWiFiConnectivity",
    "IPanelControl",
    "IUsuario",
]
