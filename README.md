# IAAP-2026: Sistema de Automatización de Producción de  Vainilla

Solución de software para automatizar la producción de esencia de vainilla con POO y SOLID.

## Instalación


```bash
pip install -r requirements.txt
```

## Uso Rápido

```bash
# Ejecutar demostración
python src/ejemplos/demo_completa.py

# Iniciar API REST
uvicorn src.api.rest_api:app --reload
# Acceder a: http://localhost:8000/docs
```

## Estructura

```
src/
├── interfaces/solid_interfaces.py    # 13 interfaces SOLID
├── models/domain_models.py           # 20+ clases POO
├── controllers/proceso_controller.py # Managers + Coordinador
├── api/rest_api.py                   # 14 endpoints REST
└── ejemplos/demo_completa.py         # Ejemplos funcionales

docs/
├── ANALISIS_Y_DISEÑO.md   # Análisis completo + requisitos
└── ARQUITECTURA.md         # Arquitectura técnica + SOLID
```

## Características

✓ POO completo (20+ clases)  
✓ SOLID implementado (5/5 principios)  
✓ API REST con autenticación JWT  
✓ Control de acceso por roles (RBAC)  
✓ Sensores y actuadores simulados  
✓ Estados automáticos del proceso  
✓ Trazabilidad de datos  

## Roles y Permisos

| Acción | Operador | Técnico | Admin |
|--------|----------|---------|-------|
| Crear Lote | ✓ | ✓ | ✓ |
| Iniciar Proceso | ✓ | ✓ | ✓ |
| Configurar Sensores | ✗ | ✓ | ✓ |
| Crear Usuarios | ✗ | ✗ | ✓ |

## Endpoints Principales

- `POST /auth/registro` - Registrar
- `POST /auth/login` - Autenticar
- `POST /lotes/crear` - Crear lote
- `POST /proceso/iniciar` - Iniciar ciclo
- `GET /proceso/estado` - Estado actual
- `GET /sensores` - Listar sensores
- `GET /reportes/lote/{id}` - Reporte

## Documentación

Ver [ANALISIS_Y_DISEÑO.md](docs/ANALISIS_Y_DISEÑO.md) para análisis completo.
