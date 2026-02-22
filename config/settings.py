"""
Configurações e constantes do pipeline
"""
from typing import Dict, List

# ============================================================================
# CONFIGURAÇÕES DE PROCESSAMENTO
# ============================================================================

# Spark
SPARK_CONFIG = {
    "app_name": "LogProcessing",
    "executor_memory": "4g",
    "executor_cores": "2",
    "num_executors": "2",
    "driver_memory": "4g",
    "adaptive_enabled": "true",
    "compression": "snappy",
}

# Processamento
BATCH_SIZE = 10000
MAX_RETRIES = 3
TIMEOUT_SECONDS = 7200  # 2 horas

# ============================================================================
# PATHS E PREFIXOS
# ============================================================================

S3_PATHS = {
    "raw_logs": "raw-logs",
    "processed_logs": "processed-logs",
    "scripts": "scripts",
    "emr_logs": "emr-logs",
    "airflow_logs": "airflow-logs",
}

# ============================================================================
# EMR CONFIGURAÇÕES
# ============================================================================

EMR_CONFIG = {
    "release_label": "emr-6.15.0",
    "master_instance_type": "m5.xlarge",
    "core_instance_type": "m5.xlarge",
    "core_instance_count": 2,
    "market": "SPOT",  # ou "ON_DEMAND"
}

# ============================================================================
# REDSHIFT CONFIGURAÇÕES
# ============================================================================

REDSHIFT_TABLES = {
    "main": "logs_analytics",
    "hourly": "hourly_statistics",
    "users": "user_statistics",
    "resources": "top_resources",
    "ips": "top_ips",
}

# ============================================================================
# VALIDAÇÕES
# ============================================================================

# Métodos HTTP válidos
VALID_HTTP_METHODS = ["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"]

# Status codes válidos
VALID_STATUS_CODES = list(range(100, 600))

# Tamanho máximo de campos
MAX_FIELD_LENGTHS = {
    "user_id": 50,
    "action": 100,
    "resource": 200,
    "ip_address": 45,
    "user_agent": 500,
    "session_id": 100,
}

# ============================================================================
# AGREGAÇÕES
# ============================================================================

AGGREGATION_INTERVALS = {
    "hourly": "1 hour",
    "daily": "1 day",
    "weekly": "7 days",
}

# ============================================================================
# QUALIDADE DE DADOS
# ============================================================================

DATA_QUALITY_THRESHOLDS = {
    "min_valid_rows_pct": 95.0,  # Mínimo 95% de linhas válidas
    "max_null_pct": 5.0,          # Máximo 5% de nulos
    "max_duplicates_pct": 1.0,    # Máximo 1% de duplicatas
}

# ============================================================================
# ALERTAS
# ============================================================================

ALERT_CONFIG = {
    "email_on_failure": True,
    "email_on_retry": False,
    "email_on_success": False,
    "sla_minutes": 120,
}

# Emails para alertas
ALERT_EMAILS: List[str] = [
    "engenharia.dados@empresa.com",
    "data-ops@empresa.com",
]

# ============================================================================
# LOGS
# ============================================================================

LOG_LEVELS = {
    "development": "DEBUG",
    "staging": "INFO",
    "production": "WARNING",
}

# ============================================================================
# RETENÇÃO DE DADOS
# ============================================================================

RETENTION_POLICY = {
    "raw_logs_days": 7,        # Logs brutos: 7 dias no S3 Standard
    "processed_days": 30,      # Processados: 30 dias
    "redshift_days": 90,       # Redshift: 90 dias
    "archive_days": 365,       # Archive (Glacier): 1 ano
}

# ============================================================================
# OTIMIZAÇÕES
# ============================================================================

OPTIMIZATION_CONFIG = {
    "enable_caching": True,
    "broadcast_threshold": "10MB",
    "partition_size": "128MB",
    "shuffle_partitions": 200,
}

# ============================================================================
# REGEX PATTERNS
# ============================================================================

# Padrão para parsing de logs Apache/Nginx
LOG_PATTERN = r'^(\S+) \S+ \S+ \[([\w:/]+\s[+\-]\d{4})\] "(\S+) (\S+)\s*(\S*)" (\d{3}) (\d+|-) "([^"]*)" "([^"]*)" "([^"]*)"'

# Padrão para extração de user_id
USER_ID_PATTERN = r'user[_-](\w+)'

# Padrão para validação de IP
IP_PATTERN = r'^(\d{1,3}\.){3}\d{1,3}$'

# ============================================================================
# FUNÇÕES AUXILIARES
# ============================================================================

def get_s3_path(bucket: str, prefix_key: str, date: str = None) -> str:
    """
    Constrói path S3 completo
    
    Args:
        bucket: Nome do bucket S3
        prefix_key: Chave do dicionário S3_PATHS
        date: Data opcional (YYYY-MM-DD)
    
    Returns:
        Path S3 completo
    """
    prefix = S3_PATHS.get(prefix_key, "")
    
    if date:
        return f"s3://{bucket}/{prefix}/{date}/"
    return f"s3://{bucket}/{prefix}/"


def get_table_name(table_key: str) -> str:
    """
    Retorna nome da tabela Redshift
    
    Args:
        table_key: Chave do dicionário REDSHIFT_TABLES
    
    Returns:
        Nome da tabela
    """
    return REDSHIFT_TABLES.get(table_key, "")


def get_environment_log_level(environment: str = "production") -> str:
    """
    Retorna nível de log para o ambiente
    
    Args:
        environment: Nome do ambiente
    
    Returns:
        Nível de log (DEBUG, INFO, WARNING, etc.)
    """
    return LOG_LEVELS.get(environment.lower(), "INFO")
