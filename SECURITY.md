# Guia de Segurança

## 🔒 Visão Geral

Este documento descreve as práticas de segurança implementadas no pipeline e como mantê-las.

## Controles de Segurança Implementados

### 1. Gerenciamento de Secrets

**✅ Implementado:**
- Secrets nunca hardcoded no código
- Uso de variáveis de ambiente
- Secrets Manager integrado
- Cache seguro de credenciais

**📝 Como usar:**
```python
from config.security import get_secret

# Obtém secret de forma segura
aws_key = get_secret('AWS_ACCESS_KEY_ID')
db_password = get_secret('DB_PASSWORD')
```

**🔧 Configuração:**
```bash
# No .env (nunca commitar!)
AWS_ACCESS_KEY_ID=your_key
AWS_SECRET_ACCESS_KEY=your_secret
REDSHIFT_PASSWORD=your_password
```

### 2. Validação de Input

**✅ Proteções:**
- SQL Injection prevention
- Path traversal prevention
- XSS prevention
- Input sanitization

**📝 Como usar:**
```python
from config.security import validate_input, sanitize_filename

# Valida SQL
if validate_input(user_input, 'sql'):
    execute_query(user_input)

# Sanitiza filename
safe_name = sanitize_filename(user_filename)
```

### 3. Auditoria e Logging

**✅ Recursos:**
- Audit log de todos os acessos
- Registro de operações de dados
- Logs estruturados
- Retenção configurável

**📝 Como usar:**
```python
from config.security import audit_logger

# Log de acesso
audit_logger.log_access(
    user='john.doe',
    resource='table:logs_analytics',
    action='SELECT',
    status='success'
)

# Log de modificação de dados
audit_logger.log_data_access(
    user='etl_service',
    table='logs_analytics',
    operation='INSERT',
    rows_affected=1000
)
```

### 4. Criptografia

**✅ Implementado:**
- Hash de senhas com PBKDF2
- Salting automático
- Geração segura de tokens
- Mascaramento de dados sensíveis

**📝 Como usar:**
```python
from config.security import encryption_helper, mask_sensitive

# Hash de senha
hash_value, salt = encryption_helper.hash_password('mypassword')

# Verifica senha
is_valid = encryption_helper.verify_password('mypassword', hash_value, salt)

# Mascara dados sensíveis
masked = mask_sensitive('1234567890')  # ******7890
```

### 5. Rate Limiting

**✅ Proteção contra:**
- Brute force attacks
- DDoS
- Resource exhaustion

**📝 Como usar:**
```python
from config.security import rate_limiter

# Verifica limite
if rate_limiter.is_allowed(user_ip):
    process_request()
else:
    return 429  # Too Many Requests
```

### 6. Autenticação e Autorização

**✅ Recursos:**
- Decorator de autenticação
- Audit trail completo
- Session management

**📝 Como usar:**
```python
from config.security import require_authentication, audit_log

@require_authentication
@audit_log(action='data_export')
def export_data():
    # Função protegida
    pass
```

## Configurações de Segurança

### Airflow Security

**airflow.cfg:**
```ini
[webserver]
authenticate = True
auth_backend = airflow.providers.fab.auth_manager.fab_auth_manager.FabAuthManager
rbac = True
expose_config = False
expose_hostname = False
expose_stacktrace = False

[core]
fernet_key = [GERAR COM: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"]
```

### AWS Security

**IAM Policies:**
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:PutObject",
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::your-bucket/*",
        "arn:aws:s3:::your-bucket"
      ]
    },
    {
      "Effect": "Allow",
      "Action": [
        "emr:RunJobFlow",
        "emr:TerminateJobFlows",
        "emr:AddJobFlowSteps"
      ],
      "Resource": "*",
      "Condition": {
        "StringEquals": {
          "aws:RequestedRegion": "us-east-1"
        }
      }
    }
  ]
}
```

### Network Security

**Docker Network:**
```yaml
# docker-compose.yml
networks:
  airflow_network:
    driver: bridge
    ipam:
      config:
        - subnet: 172.28.0.0/16
```

**Firewall Rules:**
- Apenas portas necessárias expostas
- Airflow UI: 8080 (somente interno)
- PostgreSQL: 5432 (somente interno)
- Redshift: 5439 (VPC)

## Checklist de Segurança

### Antes do Deploy

- [ ] Todas as credenciais em variáveis de ambiente
- [ ] .env NÃO commitado no Git
- [ ] Fernet key gerado e configurado
- [ ] IAM roles com least privilege
- [ ] Security groups configurados
- [ ] SSL/TLS habilitado em todas as conexões
- [ ] Audit logging habilitado
- [ ] Backup de secrets configurado

### Configuração de Produção

- [ ] Airflow authentication habilitado
- [ ] RBAC configurado
- [ ] Rate limiting ativo
- [ ] Logs de auditoria rotacionando
- [ ] Monitoring de tentativas de acesso
- [ ] Alertas de segurança configurados
- [ ] VPN/Bastion host para acesso
- [ ] WAF configurado (se aplicável)

### Manutenção Regular

- [ ] Revisar logs de auditoria semanalmente
- [ ] Rotar credenciais mensalmente
- [ ] Atualizar dependências (security patches)
- [ ] Revisar permissões IAM
- [ ] Testar disaster recovery
- [ ] Verificar compliance

## Resposta a Incidentes

### 1. Detecção

**Indicadores de comprometimento:**
- Múltiplas tentativas de autenticação falhas
- Acesso de IPs desconhecidos
- Queries SQL suspeitas
- Alterações não autorizadas em dados

**Monitoramento:**
```bash
# Verificar logs de auditoria
tail -f logs/audit.log | grep "FAILURE"

# Verificar tentativas de SQL injection
grep -i "drop\|delete\|truncate" logs/audit.log
```

### 2. Contenção

**Ações imediatas:**
1. Isolar sistema afetado
2. Revogar credenciais comprometidas
3. Bloquear IPs suspeitos
4. Preservar logs para investigação

**Comandos:**
```bash
# Parar pipeline
docker-compose stop

# Backup de logs
./scripts/backup_restore.py

# Revogar credenciais AWS
aws iam delete-access-key --access-key-id COMPROMISED_KEY
```

### 3. Investigação

**Análise:**
- Revisar audit logs
- Verificar alterações em dados
- Identificar escopo do incidente
- Documentar timeline

### 4. Recuperação

**Passos:**
1. Aplicar patches de segurança
2. Restaurar de backup limpo
3. Gerar novas credenciais
4. Atualizar todas as configurações
5. Redeployar sistema
6. Monitoring intensivo

### 5. Pós-Incidente

**Ações:**
- Relatório detalhado do incidente
- Lições aprendidas
- Atualizar políticas de segurança
- Treinar equipe
- Melhorar detecção

## Compliance

### LGPD/GDPR

**Implementações:**
- Logs de acesso a dados pessoais
- Mascaramento de PII em logs
- Direito ao esquecimento (scripts de deleção)
- Consentimento rastreável

**Retenção de Dados:**
```python
# Configurado em config/settings.py
DATA_RETENTION_DAYS = 90
LOG_RETENTION_DAYS = 365
AUDIT_RETENTION_DAYS = 2555  # 7 anos
```

### SOC 2

**Controles implementados:**
- Acesso baseado em roles
- Audit logging completo
- Change management
- Incident response plan
- Regular security assessments

## Ferramentas de Segurança

### Análise Estática

```bash
# Bandit - Security linting
bandit -r dags/ scripts/ config/

# Safety - Dependency vulnerability check
safety check

# Trivy - Container scanning
trivy image airflow-custom:latest
```

### Testes de Segurança

```bash
# Executar testes de segurança
pytest tests/test_complete.py::TestSecurityValidation -v

# Verificar secrets expostos
docker run --rm -v $(pwd):/path trufflesecurity/trufflehog:latest filesystem /path
```

## Contatos de Segurança

**Reportar vulnerabilidades:**
- Email: security@yourcompany.com
- PGP Key: [fingerprint]

**Escalação:**
1. Security Team
2. Engineering Manager
3. CTO
4. Legal/Compliance

## Recursos Adicionais

- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [AWS Security Best Practices](https://aws.amazon.com/security/best-practices/)
- [Airflow Security](https://airflow.apache.org/docs/apache-airflow/stable/security/)
- [CIS Benchmarks](https://www.cisecurity.org/cis-benchmarks/)

---

**Última atualização:** 20/02/2026  
**Versão:** 1.0  
**Responsável:** Security Team
