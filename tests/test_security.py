"""
Tests de Seguridad - Proyecto IAAP-2026
Tests para JWT y bcrypt
"""

import pytest
from datetime import datetime, timedelta

from src.security import (
    hash_password, verify_password, create_access_token,
    decode_access_token, verify_token, is_token_expired
)


# ============================================================================
# TESTS DE BCRYPT
# ============================================================================

def test_hash_password():
    """Test que hashea contraseña correctamente"""
    password = "pass123"  # Contraseña corta (<72 bytes)
    hashed = hash_password(password)
    
    assert hashed is not None
    assert isinstance(hashed, str)
    assert hashed != password
    assert len(hashed) > 50  # bcrypt hashes son largos


def test_verify_password_correct():
    """Test que verifica contraseña correcta"""
    password = "pass123"  # Contraseña corta (<72 bytes)
    hashed = hash_password(password)
    
    assert verify_password(password, hashed) is True


def test_verify_password_incorrect():
    """Test que rechaza contraseña incorrecta"""
    password = "pass123"  # Contraseña corta (<72 bytes)
    wrong_password = "wrong456"
    hashed = hash_password(password)
    
    assert verify_password(wrong_password, hashed) is False


def test_hash_is_deterministic():
    """Test que el mismo password genera hashes diferentes (salt de bcrypt)"""
    password = "pass123"  # Contraseña corta (<72 bytes)
    hash1 = hash_password(password)
    hash2 = hash_password(password)
    
    # bcrypt usa salt, así que los hashes deben ser diferentes
    assert hash1 != hash2
    # pero ambos deben verificar correctamente
    assert verify_password(password, hash1) is True
    assert verify_password(password, hash2) is True


# ============================================================================
# TESTS DE JWT
# ============================================================================

def test_create_access_token():
    """Test que crea token JWT correctamente"""
    data = {"sub": "user-123", "rol": "OPERADOR"}
    token = create_access_token(data)
    
    assert token is not None
    assert isinstance(token, str)
    assert len(token) > 50  # JWT tokens son largos


def test_decode_valid_token():
    """Test que decodifica token válido"""
    data = {"sub": "user-123", "rol": "OPERADOR"}
    token = create_access_token(data)
    
    decoded = decode_access_token(token)
    
    assert decoded is not None
    assert decoded["sub"] == "user-123"
    assert decoded["rol"] == "OPERADOR"
    assert "exp" in decoded
    assert "iat" in decoded


def test_decode_invalid_token():
    """Test que rechaza token inválido"""
    invalid_token = "token_invalido"
    
    decoded = decode_access_token(invalid_token)
    
    assert decoded is None


def test_verify_token_valid():
    """Test que verifica token válido y retorna user_id"""
    data = {"sub": "user-123", "rol": "OPERADOR"}
    token = create_access_token(data)
    
    user_id = verify_token(token)
    
    assert user_id == "user-123"


def test_verify_token_invalid():
    """Test que retorna None para token inválido"""
    invalid_token = "token_invalido"
    
    user_id = verify_token(invalid_token)
    
    assert user_id is None


def test_token_expiration():
    """Test que token expira después del tiempo configurado"""
    data = {"sub": "user-123"}
    # Crear token que expira en 1 segundo
    token = create_access_token(data, expires_delta=timedelta(seconds=1))
    
    # Inmediatamente no debe estar expirado
    assert is_token_expired(token) is False
    
    # Esperar 2 segundos
    import time
    time.sleep(2.5)  # Esperar un poco más para asegurar expiración
    
    # Ahora debe estar expirado
    assert is_token_expired(token) is True


def test_token_with_custom_claims():
    """Test que token puede incluir claims personalizados"""
    data = {
        "sub": "user-123",
        "rol": "ADMIN",
        "departamento": "produccion",
        "permisos": ["crear_lote", "configurar_sensores"]
    }
    token = create_access_token(data)
    
    decoded = decode_access_token(token)
    
    assert decoded["sub"] == "user-123"
    assert decoded["rol"] == "ADMIN"
    assert decoded["departamento"] == "produccion"
    assert "crear_lote" in decoded["permisos"]


# ============================================================================
# TESTS DE INTEGRACIÓN
# ============================================================================

def test_full_authentication_flow():
    """Test flujo completo de autenticación"""
    # 1. Registrar usuario (hash password)
    password = "pass123"  # Contraseña corta (<72 bytes)
    hashed = hash_password(password)
    
    # 2. Verificar credenciales
    assert verify_password(password, hashed) is True
    
    # 3. Crear token
    token = create_access_token({"sub": "user-123", "rol": "OPERADOR"})
    
    # 4. Verificar token
    user_id = verify_token(token)
    assert user_id == "user-123"
    
    # 5. Decodificar token
    decoded = decode_access_token(token)
    assert decoded["rol"] == "OPERADOR"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
