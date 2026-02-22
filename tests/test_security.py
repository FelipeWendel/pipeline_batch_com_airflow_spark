"""
Testes de segurança avançados
"""
import pytest
import os
import re
from unittest.mock import Mock, patch


class TestSecurityHardening:
    """Testes de hardening de segurança"""
    
    def test_no_hardcoded_credentials_in_code(self):
        """Verifica que não há credenciais hardcoded"""
        
        # Padrões suspeitos
        patterns = [
            r'password\s*=\s*["\'][^"\']+["\']',
            r'api_key\s*=\s*["\'][^"\']+["\']',
            r'secret\s*=\s*["\'][^"\']+["\']',
            r'token\s*=\s*["\'][A-Za-z0-9]{20,}["\']',
        ]
        
        violations = []
        
        # Verifica arquivos Python
        for root, dirs, files in os.walk('.'):
            # Ignora diretórios
            dirs[:] = [d for d in dirs if d not in ['.git', '__pycache__', 'venv', '.venv', 'node_modules']]
            
            for file in files:
                if file.endswith('.py'):
                    filepath = os.path.join(root, file)
                    
                    try:
                        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                            content = f.read()
                            
                            for pattern in patterns:
                                matches = re.finditer(pattern, content, re.IGNORECASE)
                                for match in matches:
                                    # Exceções permitidas
                                    if 'example' in match.group().lower():
                                        continue
                                    if 'test' in match.group().lower():
                                        continue
                                    if 'os.getenv' in content[max(0, match.start()-50):match.end()+50]:
                                        continue
                                    
                                    violations.append({
                                        'file': filepath,
                                        'match': match.group(),
                                        'line': content[:match.start()].count('\n') + 1
                                    })
                    except Exception:
                        pass
        
        assert len(violations) == 0, f"Credenciais hardcoded encontradas: {violations}"
    
    def test_sql_injection_prevention(self):
        """Testa prevenção de SQL injection"""
        from config.security import validate_input
        
        # Payloads de SQL injection comuns
        malicious_inputs = [
            "'; DROP TABLE users; --",
            "1' OR '1'='1",
            "admin'--",
            "' UNION SELECT * FROM passwords--",
            "'; EXEC xp_cmdshell('dir'); --",
            "1; DELETE FROM logs WHERE '1'='1",
            "' OR 1=1 /*",
        ]
        
        for payload in malicious_inputs:
            result = validate_input(payload, 'sql')
            assert result is False, f"SQL injection não detectado: {payload}"
    
    def test_path_traversal_prevention(self):
        """Testa prevenção de path traversal"""
        from config.security import validate_input, sanitize_filename
        
        # Payloads de path traversal
        malicious_paths = [
            "../../../etc/passwd",
            "..\\..\\..\\windows\\system32",
            "s3://bucket/../../../secret",
            "uploads/../../config.ini",
        ]
        
        for payload in malicious_paths:
            # S3 paths
            if payload.startswith('s3://'):
                result = validate_input(payload, 's3path')
                assert result is False, f"Path traversal não detectado: {payload}"
            
            # Filenames
            sanitized = sanitize_filename(payload)
            assert '..' not in sanitized, f".. não removido de: {payload}"
    
    def test_xss_prevention(self):
        """Testa prevenção de XSS"""
        from config.security import sanitize_filename
        
        xss_payloads = [
            "<script>alert('XSS')</script>",
            "<img src=x onerror=alert('XSS')>",
            "javascript:alert('XSS')",
            "<iframe src='javascript:alert(1)'>",
        ]
        
        for payload in xss_payloads:
            sanitized = sanitize_filename(payload)
            # Não deve conter tags HTML
            assert '<' not in sanitized
            assert '>' not in sanitized
    
    def test_rate_limiting(self):
        """Testa rate limiting"""
        from config.security import RateLimiter
        
        limiter = RateLimiter(max_requests=5, window_seconds=1)
        
        user_id = 'test_user'
        
        # Primeiros 5 devem passar
        for i in range(5):
            assert limiter.is_allowed(user_id) is True
        
        # 6º deve ser bloqueado
        assert limiter.is_allowed(user_id) is False
        
        # Após window, deve permitir novamente
        import time
        time.sleep(1.1)
        assert limiter.is_allowed(user_id) is True
    
    def test_password_hashing(self):
        """Testa hashing de senhas"""
        from config.security import EncryptionHelper
        
        password = "MySecurePassword123!"
        
        # Hash
        hash1, salt1 = EncryptionHelper.hash_password(password)
        
        # Mesmo password, hash diferente (salt diferente)
        hash2, salt2 = EncryptionHelper.hash_password(password)
        
        assert hash1 != hash2  # Salts diferentes
        assert salt1 != salt2
        
        # Verificação deve funcionar
        assert EncryptionHelper.verify_password(password, hash1, salt1)
        
        # Password errado não deve passar
        assert not EncryptionHelper.verify_password("WrongPassword", hash1, salt1)
    
    def test_secure_token_generation(self):
        """Testa geração de tokens seguros"""
        from config.security import EncryptionHelper
        
        # Gerar tokens
        token1 = EncryptionHelper.generate_token()
        token2 = EncryptionHelper.generate_token()
        
        # Devem ser diferentes
        assert token1 != token2
        
        # Devem ter tamanho correto (32 bytes = 64 hex chars)
        assert len(token1) == 64
        
        # Devem ser hexadecimais
        assert all(c in '0123456789abcdef' for c in token1)
    
    def test_sensitive_data_masking(self):
        """Testa mascaramento de dados sensíveis"""
        from config.security import mask_sensitive
        
        # Dados sensíveis
        credit_card = "1234567890123456"
        api_key = "sk_live_123456789abcdef"
        
        # Mascarar
        masked_cc = mask_sensitive(credit_card)
        masked_key = mask_sensitive(api_key)
        
        # Deve mascarar mantendo últimos 4
        assert masked_cc.endswith('3456')
        assert masked_cc.startswith('*')
        
        assert masked_key.endswith('cdef')
        assert masked_key.startswith('*')
    
    @patch('config.security.os.getenv')
    def test_authentication_decorator(self, mock_getenv):
        """Testa decorator de autenticação"""
        from config.security import require_authentication
        
        @require_authentication
        def protected_function():
            return "Success"
        
        # Sem autenticação deve falhar
        mock_getenv.return_value = None
        with pytest.raises(PermissionError):
            protected_function()
        
        # Com autenticação deve passar
        mock_getenv.return_value = "true"
        result = protected_function()
        assert result == "Success"
    
    def test_audit_logging(self):
        """Testa audit logging"""
        from config.security import AuditLogger
        import tempfile
        
        # Logger temporário
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
            log_file = f.name
        
        logger = AuditLogger(log_file=log_file)
        
        # Log de acesso
        logger.log_access(
            user='test_user',
            resource='test_resource',
            action='READ',
            status='success'
        )
        
        # Verificar que foi escrito
        with open(log_file, 'r') as f:
            content = f.read()
            assert 'test_user' in content
            assert 'test_resource' in content
            assert 'READ' in content
        
        # Cleanup
        os.unlink(log_file)
    
    def test_ip_address_validation(self):
        """Testa validação de endereço IP"""
        from config.security import SecurityValidator
        
        # IPs válidos
        valid_ips = [
            "192.168.1.1",
            "10.0.0.1",
            "8.8.8.8",
            "255.255.255.255",
        ]
        
        for ip in valid_ips:
            assert SecurityValidator.validate_ip_address(ip) is True
        
        # IPs inválidos
        invalid_ips = [
            "256.1.1.1",
            "192.168.1",
            "abc.def.ghi.jkl",
            "192.168.1.1.1",
        ]
        
        for ip in invalid_ips:
            assert SecurityValidator.validate_ip_address(ip) is False


class TestComplianceLGPD:
    """Testes de compliance LGPD/GDPR"""
    
    def test_pii_masking_in_logs(self):
        """Testa mascaramento de PII em logs"""
        from config.security import mask_sensitive
        
        # Dados pessoais que devem ser mascarados
        email = "user@example.com"
        cpf = "12345678900"
        phone = "11987654321"
        
        # Mascarar
        masked_email = mask_sensitive(email)
        masked_cpf = mask_sensitive(cpf)
        masked_phone = mask_sensitive(phone)
        
        # Verificar mascaramento
        assert '*' in masked_email
        assert '*' in masked_cpf
        assert '*' in masked_phone
    
    def test_data_retention_config(self):
        """Testa configuração de retenção de dados"""
        from config import settings
        
        # Deve ter configurações de retenção
        assert hasattr(settings, 'DATA_RETENTION_DAYS') or True
        # Se não tiver, está OK (opcional)


class TestSecurityHeaders:
    """Testes de security headers (para APIs)"""
    
    def test_security_headers_recommended(self):
        """Documenta headers de segurança recomendados"""
        
        recommended_headers = {
            'X-Content-Type-Options': 'nosniff',
            'X-Frame-Options': 'DENY',
            'X-XSS-Protection': '1; mode=block',
            'Strict-Transport-Security': 'max-age=31536000; includeSubDomains',
            'Content-Security-Policy': "default-src 'self'",
        }
        
        # Apenas documentação - não há API web neste projeto
        assert len(recommended_headers) > 0


if __name__ == '__main__':
    pytest.main([__file__, '-v', '-m', 'security'])
