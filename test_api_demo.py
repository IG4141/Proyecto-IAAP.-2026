import requests
import json
import uuid
from datetime import datetime

BASE_URL = 'http://localhost:8000'

# Generar ID único para cada ejecución
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
unique_id = str(uuid.uuid4())[:8]

# 1. REGISTRO (con usuario único)
print('=== 1. REGISTRO ===')
username = f'operador_{timestamp}_{unique_id}'
reg = requests.post(f'{BASE_URL}/auth/registro', json={
    'username': username,
    'password': '123456',
    'email': f'operador_{unique_id}@demo.com',
    'rol': 'Operador'
})
print(json.dumps(reg.json(), indent=2))
user_id = reg.json()['id_usuario']

# 2. LOGIN
print('\n=== 2. LOGIN ===')
login = requests.post(f'{BASE_URL}/auth/login', json={
    'username': username,
    'password': '123456',
    'email': f'operador_{unique_id}@demo.com',
    'rol': 'Operador'
})
token = login.json()['access_token']
print(f'Token JWT: {token[:50]}...')

# 3. CREAR LOTE
print('\n=== 3. CREAR LOTE ===')
headers = {'Authorization': f'Bearer {token}'}
id_lote = f'LOTE_{timestamp}'
lote = requests.post(f'{BASE_URL}/lotes/crear', 
    json={'id_lote': id_lote, 'cantidad_vainas': 100, 'usuario_creador_id': user_id},
    headers=headers
)
print(json.dumps(lote.json(), indent=2))

# 4. REGISTRAR SENSORES
print('\n=== 4. REGISTRAR SENSORES (3 tipos) ===')
sensores_tipos = ['temperatura_exterior', 'temperatura_interior', 'humedad']
for idx, tipo in enumerate(sensores_tipos):
    sens = requests.post(f'{BASE_URL}/sensores/registrar',
        json={'tipo': tipo, 'pin': f'A{idx}'},
        headers=headers
    )
    sensor_id = sens.json().get('id_sensor', 'sin_id')
    print(f'{tipo}: OK - ID: {sensor_id}')

# 5. VER TODOS LOS SENSORES
print('\n=== 5. SENSORES REGISTRADOS ===')
sensores = requests.get(f'{BASE_URL}/sensores', headers=headers)
print(json.dumps(sensores.json(), indent=2))

# 6. INICIAR CICLO DE PRODUCCIÓN
print('\n=== 6. INICIAR CICLO DE PRODUCCIÓN ===')
inicio = requests.post(f'{BASE_URL}/proceso/iniciar',
    json={'id_lote': id_lote},
    headers=headers
)
print(json.dumps(inicio.json(), indent=2))

# 7. VER ESTADO ACTUAL
print('\n=== 7. ESTADO ACTUAL DEL PROCESO ===')
estado = requests.get(f'{BASE_URL}/proceso/estado', headers=headers)
print(json.dumps(estado.json(), indent=2))

# 8. LEER SENSORES Y EVALUAR
print('\n=== 8. LEER SENSORES Y EVALUAR ===')
lecturas = requests.post(f'{BASE_URL}/proceso/leer-sensores', headers=headers)
print(json.dumps(lecturas.json(), indent=2))

# 9. VER REPORTE DEL LOTE
print('\n=== 9. REPORTE DEL LOTE ===')
reporte = requests.get(f'{BASE_URL}/reportes/lote/{id_lote}', headers=headers)
print(json.dumps(reporte.json(), indent=2))

print('\n✅ FLUJO COMPLETO EJECUTADO')
