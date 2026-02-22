-- Script SQL para criar tabelas no Redshift

-- ============================================================================
-- Tabela principal de logs processados
-- ============================================================================
CREATE TABLE IF NOT EXISTS logs_analytics (
    timestamp TIMESTAMP NOT NULL,
    user_id VARCHAR(50),
    action VARCHAR(100),
    resource VARCHAR(200),
    status_code INT,
    response_size INT,
    ip_address VARCHAR(45),
    user_agent VARCHAR(500),
    session_id VARCHAR(100),
    status_category VARCHAR(20),
    processing_date DATE NOT NULL,
    PRIMARY KEY (timestamp, ip_address, processing_date)
)
DISTSTYLE KEY
DISTKEY (processing_date)
SORTKEY (processing_date, timestamp);

-- ============================================================================
-- Tabela de estatísticas por hora
-- ============================================================================
CREATE TABLE IF NOT EXISTS hourly_statistics (
    hour TIMESTAMP NOT NULL,
    status_category VARCHAR(20),
    action VARCHAR(100),
    request_count BIGINT,
    avg_response_size DOUBLE PRECISION,
    total_response_size BIGINT,
    min_response_size INT,
    max_response_size INT,
    p95_response_size DOUBLE PRECISION,
    processing_date DATE,
    PRIMARY KEY (hour, status_category, action)
)
DISTSTYLE KEY
DISTKEY (processing_date)
SORTKEY (hour);

-- ============================================================================
-- Tabela de estatísticas por usuário
-- ============================================================================
CREATE TABLE IF NOT EXISTS user_statistics (
    user_id VARCHAR(50) NOT NULL,
    total_requests BIGINT,
    successful_requests BIGINT,
    client_errors BIGINT,
    server_errors BIGINT,
    total_data_transferred BIGINT,
    processing_date DATE,
    PRIMARY KEY (user_id, processing_date)
)
DISTSTYLE KEY
DISTKEY (user_id)
SORTKEY (user_id, processing_date);

-- ============================================================================
-- Tabela de recursos mais acessados
-- ============================================================================
CREATE TABLE IF NOT EXISTS top_resources (
    resource VARCHAR(200) NOT NULL,
    access_count BIGINT,
    processing_date DATE,
    PRIMARY KEY (resource, processing_date)
)
DISTSTYLE ALL
SORTKEY (access_count DESC);

-- ============================================================================
-- Tabela de IPs mais ativos
-- ============================================================================
CREATE TABLE IF NOT EXISTS top_ips (
    ip_address VARCHAR(45) NOT NULL,
    request_count BIGINT,
    errors BIGINT,
    processing_date DATE,
    PRIMARY KEY (ip_address, processing_date)
)
DISTSTYLE ALL
SORTKEY (request_count DESC);

-- ============================================================================
-- Views para análise
-- ============================================================================

-- View: Estatísticas diárias gerais
CREATE OR REPLACE VIEW daily_summary AS
SELECT
    processing_date,
    COUNT(*) as total_requests,
    COUNT(DISTINCT user_id) as unique_users,
    COUNT(DISTINCT ip_address) as unique_ips,
    AVG(response_size) as avg_response_size,
    SUM(response_size) as total_data_transferred,
    COUNT(CASE WHEN status_category = 'success' THEN 1 END) as successful_requests,
    COUNT(CASE WHEN status_category = 'client_error' THEN 1 END) as client_errors,
    COUNT(CASE WHEN status_category = 'server_error' THEN 1 END) as server_errors
FROM logs_analytics
GROUP BY processing_date
ORDER BY processing_date DESC;

-- View: Taxa de erro por hora
CREATE OR REPLACE VIEW hourly_error_rate AS
SELECT
    DATE_TRUNC('hour', timestamp) as hour,
    COUNT(*) as total_requests,
    COUNT(CASE WHEN status_category IN ('client_error', 'server_error') THEN 1 END) as errors,
    ROUND(100.0 * COUNT(CASE WHEN status_category IN ('client_error', 'server_error') THEN 1 END) / COUNT(*), 2) as error_rate_pct
FROM logs_analytics
GROUP BY DATE_TRUNC('hour', timestamp)
ORDER BY hour DESC;

-- View: Top 10 usuários mais ativos
CREATE OR REPLACE VIEW top_active_users AS
SELECT
    user_id,
    total_requests,
    successful_requests,
    client_errors,
    server_errors,
    ROUND(100.0 * successful_requests / total_requests, 2) as success_rate_pct,
    processing_date
FROM user_statistics
WHERE user_id IS NOT NULL
ORDER BY total_requests DESC
LIMIT 10;

-- Comentários nas tabelas
COMMENT ON TABLE logs_analytics IS 'Tabela principal com logs processados do S3';
COMMENT ON TABLE hourly_statistics IS 'Agregações de estatísticas por hora';
COMMENT ON TABLE user_statistics IS 'Estatísticas de uso por usuário';
COMMENT ON TABLE top_resources IS 'Recursos mais acessados';
COMMENT ON TABLE top_ips IS 'IPs com maior volume de requisições';
