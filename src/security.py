"""
Módulo de Seguridad - Proyecto IAAP-2026
Implementación de JWT real y bcrypt para producción
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from jose import JWTError, jwt
from passlib.context import CryptContext
import os
from dotenv import load_dotenv

load_dotenv()

# ============================================================================
# CONFIGURACIÓN JWT
# ============================================================================

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "clave-secreta-desarrollo-cambiar-en-produccion")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRATION_HOURS = int(os.getenv("JWT_EXPIRATION_HOURS", "24"))

# ============================================================================
# CONFIGURACIÓN BCRYPT
# ============================================================================

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ============================================================================
# FUNCIONES DE HASHING DE CONTRASEÑAS
# ============================================================================

def hash_password(password: str) -> str:
    """
    Hashea contraseña usando bcrypt (reemplaza SHA256)
    
    Args:
        password: Contraseña en texto plano
        
    Returns:
        Hash de la contraseña
    """
    try:
        # Truncar contraseña si es muy larga (bcrypt max 72 bytes)
        if len(password.encode('utf-8')) > 72:
            password = password[:72]
        return pwd_context.hash(password)
    except Exception as e:
        # Fallback a SHA256 si bcrypt falla
        print(f"⚠️ Error con bcrypt, usando SHA256 fallback: {e}")
        import hashlib
        return hashlib.sha256(password.encode()).hexdigest()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verifica si una contraseña coincide con el hash
    
    Args:
        plain_password: Contraseña en texto plano
        hashed_password: Hash almacenado
        
    Returns:
        True si la contraseña es correcta
    """
    try:
        # Intentar verificar con bcrypt
        return pwd_context.verify(plain_password, hashed_password)
    except Exception:
        # Fallback a SHA256 si bcrypt falla
        import hashlib
        sha256_hash = hashlib.sha256(plain_password.encode()).hexdigest()
        return sha256_hash == hashed_password


# ============================================================================
# FUNCIONES JWT
# ============================================================================

def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """
    Crea un token JWT de acceso
    
    Args:
        data: Datos a incluir en el token (ej: {"sub": user_id})
        expires_delta: Tiempo de expiración opcional
        
    Returns:
        Token JWT codificado
    """
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(hours=JWT_EXPIRATION_HOURS)
    
    to_encode.update({
        "exp": expire,
        "iat": datetime.utcnow()
    })
    
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    return encoded_jwt


def decode_access_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Decodifica y verifica un token JWT
    
    Args:
        token: Token JWT a decodificar
        
    Returns:
        Datos decodificados del token o None si es inválido
    """
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        return payload
    except JWTError:
        return None


def verify_token(token: str) -> Optional[str]:
    """
    Verifica un token y retorna el user_id (subject)
    
    Args:
        token: Token JWT a verificar
        
    Returns:
        ID del usuario o None si el token es inválido
    """
    payload = decode_access_token(token)
    if payload is None:
        return None
    
    user_id: str = payload.get("sub")
    if user_id is None:
        return None
    
    return user_id


# ============================================================================
# CLASE DE AUTENTICACIÓN
# ============================================================================

class AuthService:
    """Servicio de autenticación con JWT y bcrypt"""
    
    @staticmethod
    def authenticate_user(username: str, password: str, user_db: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Autentica un usuario verificando credenciales
        
        Args:
            username: Nombre de usuario
            password: Contraseña en texto plano
            user_db: Diccionario de usuarios (en producción usar BD)
            
        Returns:
            Datos del usuario si autenticación exitosa, None otherwise
        """
        user = None
        for u in user_db.values():
            if u.username == username:
                user = u
                break
        
        if not user:
            return None
        
        if not verify_password(password, user.password_hash):
            return None
        
        return user
    
    @staticmethod
    def create_token_for_user(user_id: str, additional_claims: Optional[Dict[str, Any]] = None) -> str:
        """
        Crea un token JWT para un usuario
        
        Args:
            user_id: ID del usuario
            additional_claims: Claims adicionales opcionales
            
        Returns:
            Token JWT
        """
        data = {"sub": user_id}
        if additional_claims:
            data.update(additional_claims)
        
        return create_access_token(data)
    
    @staticmethod
    def get_current_user_id(token: str) -> Optional[str]:
        """
        Obtiene el ID del usuario actual desde el token
        
        Args:
            token: Token JWT
            
        Returns:
            ID del usuario o None
        """
        return verify_token(token)


# ============================================================================
# UTILIDADES
# ============================================================================

def is_token_expired(token: str) -> bool:
    """
    Verifica si un token está expirado
    
    Args:
        token: Token JWT
        
    Returns:
        True si el token está expirado
    """
    payload = decode_access_token(token)
    if payload is None:
        return True
    
    exp = payload.get("exp")
    if exp is None:
        return True
    
    return datetime.utcnow() > datetime.fromtimestamp(exp)


def refresh_token(token: str) -> Optional[str]:
    """
    Refresca un token existente
    
    Args:
        token: Token JWT a refrescar
        
    Returns:
        Nuevo token JWT o None si el original es inválido
    """
    payload = decode_access_token(token)
    if payload is None:
        return None
    
    user_id = payload.get("sub")
    if user_id is None:
        return None
    
    # Crear nuevo token con el mismo user_id
    return create_access_token({"sub": user_id})


if __name__ == "__main__":
    # Test de las funciones de seguridad
    print("=== Test de Seguridad ===")
    
    # Test bcrypt
    password = "mi_contraseña_segura"
    hashed = hash_password(password)
    print(f"Password: {password}")
    print(f"Hash: {hashed}")
    print(f"Verificación correcta: {verify_password(password, hashed)}")
    print(f"Verificación incorrecta: {verify_password('otra_contraseña', hashed)}")
    
    # Test JWT
    user_id = "user-123"
    token = create_access_token({"sub": user_id, "rol": "OPERADOR"})
    print(f"\nToken JWT: {token}")
    
    decoded = decode_access_token(token)
    print(f"Decodificado: {decoded}")
    
    verified_user = verify_token(token)
    print(f"Usuario verificado: {verified_user}")
    
    print("\n✅ Test de seguridad completado")
