"""
Módulo de segurança centralizado
Implementa best practices de segurança
"""
import os
import re
import secrets
import hashlib
import logging
from typing import Dict, Any, Optional, List
from functools import wraps
from datetime import datetime, timedelta
import jwt

logger = logging.getLogger(__name__)


class SecurityValidator:
    """Validador de segurança centralizado"""
    
    @staticmethod
    def validate_sql_input(input_string: str) -> bool:
        """
        Valida input SQL para prevenir injection
        
        Args:
            input_string: String a validar
        
        Returns:
            True se seguro, False caso contrário
        """
        # Patterns perigosos
        dangerous_patterns = [
            r"(\bDROP\b|\bDELETE\b|\bTRUNCATE\b)",
            r"(;\s*--)",
            r"(\bUNION\b.*\bSELECT\b)",
            r"(\bEXEC\b|\bEXECUTE\b)",
            r"(xp_cmdshell)",
        ]
        
        for pattern in dangerous_patterns:
            if re.search(pattern, input_string, re.IGNORECASE):
                logger.warning(f"Dangerous SQL pattern detected: {pattern}")
                return False
        
        return True
    
    @staticmethod
    def validate_s3_path(path: str) -> bool:
        """
        Valida path S3
        
        Args:
            path: Path S3 a validar
        
        Returns:
            True se válido
        """
        s3_pattern = r'^s3://[a-z0-9\-\.]+/.*$'
        
        if not re.match(s3_pattern, path, re.IGNORECASE):
            logger.warning(f"Invalid S3 path format: {path}")
            return False
        
        # Verifica path traversal
        if '..' in path:
            logger.warning(f"Path traversal detected: {path}")
            return False
        
        return True
    
    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """
        Sanitiza nome de arquivo
        
        Args:
            filename: Nome do arquivo
        
        Returns:
            Nome sanitizado
        """
        # Remove caracteres perigosos
        sanitized = re.sub(r'[^\w\s\-\.]', '', filename)
        # Remove .. para prevenir path traversal
        sanitized = sanitized.replace('..', '')
        return sanitized
    
    @staticmethod
    def validate_ip_address(ip: str) -> bool:
        """
        Valida endereço IP
        
        Args:
            ip: Endereço IP
        
        Returns:
            True se válido
        """
        ip_pattern = r'^(\d{1,3}\.){3}\d{1,3}$'
        
        if not re.match(ip_pattern, ip):
            return False
        
        # Valida ranges
        parts = ip.split('.')
        return all(0 <= int(part) <= 255 for part in parts)
    
    @staticmethod
    def mask_sensitive_data(data: str, mask_char: str = '*', visible: int = 4) -> str:
        """
        Mascara dados sensíveis
        
        Args:
            data: Dados a mascarar
            mask_char: Caractere de máscara
            visible: Número de caracteres visíveis no final
        
        Returns:
            String mascarada
        """
        if len(data) <= visible:
            return mask_char * len(data)
        
        masked_length = len(data) - visible
        return mask_char * masked_length + data[-visible:]


class SecretsManager:
    """Gerenciador de secrets"""
    
    def __init__(self):
        self._secrets_cache: Dict[str, Any] = {}
    
    def get_secret(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """
        Obtém secret de forma segura
        
        Args:
            key: Chave do secret
            default: Valor padrão
        
        Returns:
            Valor do secret
        """
        # Primeiro tenta do cache
        if key in self._secrets_cache:
            return self._secrets_cache[key]
        
        # Tenta de variáveis de ambiente
        value = os.getenv(key, default)
        
        # TODO: Integrar com AWS Secrets Manager ou HashiCorp Vault
        # value = self._get_from_aws_secrets_manager(key)
        
        if value:
            self._secrets_cache[key] = value
        
        return value
    
    def set_secret(self, key: str, value: str):
        """
        Define secret no cache
        
        Args:
            key: Chave
            value: Valor
        """
        self._secrets_cache[key] = value
    
    def clear_cache(self):
        """Limpa cache de secrets"""
        self._secrets_cache.clear()


class AuditLogger:
    """Logger de auditoria"""
    
    def __init__(self, log_file: str = './logs/audit.log'):
        self.log_file = log_file
        self._setup_logger()
    
    def _setup_logger(self):
        """Configura logger de auditoria"""
        self.logger = logging.getLogger('audit')
        self.logger.setLevel(logging.INFO)
        
        os.makedirs(os.path.dirname(self.log_file), exist_ok=True)
        
        handler = logging.FileHandler(self.log_file)
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)
    
    def log_access(self, user: str, resource: str, action: str, 
                   status: str, details: Optional[Dict] = None):
        """
        Registra acesso
        
        Args:
            user: Usuário
            resource: Recurso acessado
            action: Ação realizada
            status: Status (success/failure)
            details: Detalhes adicionais
        """
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'user': user,
            'resource': resource,
            'action': action,
            'status': status,
            'details': details or {}
        }
        
        self.logger.info(f"AUDIT: {log_entry}")
    
    def log_data_access(self, user: str, table: str, operation: str, 
                       rows_affected: int = 0):
        """
        Registra acesso a dados
        
        Args:
            user: Usuário
            table: Tabela acessada
            operation: Operação (SELECT, INSERT, etc)
            rows_affected: Número de linhas afetadas
        """
        self.log_access(
            user=user,
            resource=f"table:{table}",
            action=operation,
            status='success',
            details={'rows_affected': rows_affected}
        )


class RateLimiter:
    """Rate limiter simples"""
    
    def __init__(self, max_requests: int = 100, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: Dict[str, List[datetime]] = {}
    
    def is_allowed(self, identifier: str) -> bool:
        """
        Verifica se request é permitido
        
        Args:
            identifier: Identificador (user, IP, etc)
        
        Returns:
            True se permitido
        """
        now = datetime.now()
        
        # Inicializa se não existe
        if identifier not in self._requests:
            self._requests[identifier] = []
        
        # Remove requests antigas
        cutoff = now - timedelta(seconds=self.window_seconds)
        self._requests[identifier] = [
            req_time for req_time in self._requests[identifier]
            if req_time > cutoff
        ]
        
        # Verifica limite
        if len(self._requests[identifier]) >= self.max_requests:
            logger.warning(f"Rate limit exceeded for {identifier}")
            return False
        
        # Adiciona nova request
        self._requests[identifier].append(now)
        return True


class EncryptionHelper:
    """Helper para encriptação"""
    
    @staticmethod
    def hash_password(password: str, salt: Optional[bytes] = None) -> tuple:
        """
        Hash de senha com salt
        
        Args:
            password: Senha em texto claro
            salt: Salt (gerado se None)
        
        Returns:
            Tuple (hash, salt)
        """
        if salt is None:
            salt = secrets.token_bytes(32)
        
        hash_obj = hashlib.pbkdf2_hmac(
            'sha256',
            password.encode('utf-8'),
            salt,
            100000  # iterations
        )
        
        return hash_obj, salt
    
    @staticmethod
    def verify_password(password: str, hash_value: bytes, salt: bytes) -> bool:
        """
        Verifica senha
        
        Args:
            password: Senha a verificar
            hash_value: Hash esperado
            salt: Salt usado
        
        Returns:
            True se senha válida
        """
        computed_hash, _ = EncryptionHelper.hash_password(password, salt)
        return secrets.compare_digest(computed_hash, hash_value)
    
    @staticmethod
    def generate_token(length: int = 32) -> str:
        """
        Gera token seguro
        
        Args:
            length: Comprimento do token
        
        Returns:
            Token hexadecimal
        """
        return secrets.token_hex(length)


def require_authentication(func):
    """Decorator para exigir autenticação"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        # Implementação simplificada
        # Em produção, verificar JWT token ou session
        if not os.getenv('AUTHENTICATED'):
            logger.warning(f"Unauthorized access attempt to {func.__name__}")
            raise PermissionError("Authentication required")
        
        return func(*args, **kwargs)
    
    return wrapper


def audit_log(action: str):
    """Decorator para logging de auditoria"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            audit_logger = AuditLogger()
            
            try:
                result = func(*args, **kwargs)
                audit_logger.log_access(
                    user=os.getenv('USER', 'system'),
                    resource=func.__name__,
                    action=action,
                    status='success'
                )
                return result
            except Exception as e:
                audit_logger.log_access(
                    user=os.getenv('USER', 'system'),
                    resource=func.__name__,
                    action=action,
                    status='failure',
                    details={'error': str(e)}
                )
                raise
        
        return wrapper
    return decorator


# Instância global
security_validator = SecurityValidator()
secrets_manager = SecretsManager()
audit_logger = AuditLogger()
rate_limiter = RateLimiter()
encryption_helper = EncryptionHelper()


# Funções de conveniência
def validate_input(input_str: str, input_type: str = 'sql') -> bool:
    """
    Valida input de acordo com o tipo
    
    Args:
        input_str: String a validar
        input_type: Tipo de validação (sql, s3path, ip)
    
    Returns:
        True se válido
    """
    validators = {
        'sql': security_validator.validate_sql_input,
        's3path': security_validator.validate_s3_path,
        'ip': security_validator.validate_ip_address,
    }
    
    validator = validators.get(input_type)
    if not validator:
        raise ValueError(f"Unknown validation type: {input_type}")
    
    return validator(input_str)


def get_secret(key: str, default: Optional[str] = None) -> Optional[str]:
    """Wrapper para obter secret"""
    return secrets_manager.get_secret(key, default)


def mask_sensitive(data: str) -> str:
    """Wrapper para mascarar dados sensíveis"""
    return security_validator.mask_sensitive_data(data)
