# Arquitetura do Pipeline

## Visão Geral

```
┌──────────────────────────────────────────────────────────────────┐
│                        PIPELINE BATCH ETL                         │
│              S3 → PySpark (EMR) → Redshift                        │
└──────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│ FASE 1: EXTRAÇÃO (Extract)                                      │
└─────────────────────────────────────────────────────────────────┘
                              │
                    ┌─────────▼─────────┐
                    │   Amazon S3       │
                    │   Bucket          │
                    │   raw-logs/       │
                    │   ├── 2026-02-20/ │
                    │   ├── 2026-02-21/ │
                    │   └── ...         │
                    └─────────┬─────────┘
                              │
                    ┌─────────▼─────────┐
                    │ Airflow Sensor    │
                    │ Check S3 Data     │
                    └─────────┬─────────┘
                              │
┌─────────────────────────────────────────────────────────────────┐
│ FASE 2: PROCESSAMENTO (Transform)                               │
└─────────────────────────────────────────────────────────────────┘
                              │
                    ┌─────────▼─────────┐
                    │ Create EMR        │
                    │ Cluster           │
                    │                   │
                    │ Master: m5.xlarge │
                    │ Workers: 2x       │
                    └─────────┬─────────┘
                              │
                    ┌─────────▼─────────┐
                    │   PySpark Job     │
                    │   process_logs.py │
                    │                   │
                    │ ┌───────────────┐ │
                    │ │ 1. Read Logs  │ │
                    │ │ 2. Parse      │ │
                    │ │ 3. Clean      │ │
                    │ │ 4. Aggregate  │ │
                    │ │ 5. Write      │ │
                    │ └───────────────┘ │
                    └─────────┬─────────┘
                              │
                    ┌─────────▼─────────┐
                    │   Amazon S3       │
                    │   processed-logs/ │
                    │   └── parquet/    │
                    └─────────┬─────────┘
                              │
┌─────────────────────────────────────────────────────────────────┐
│ FASE 3: CARREGAMENTO (Load)                                     │
└─────────────────────────────────────────────────────────────────┘
                              │
                    ┌─────────▼─────────┐
                    │ Redshift COPY     │
                    │ Command           │
                    │                   │
                    │ IAM Role Auth     │
                    └─────────┬─────────┘
                              │
                    ┌─────────▼─────────┐
                    │  Amazon Redshift  │
                    │  Data Warehouse   │
                    │                   │
                    │ ┌───────────────┐ │
                    │ │ logs_analytics│ │
                    │ │ hourly_stats  │ │
                    │ │ user_stats    │ │
                    │ │ top_resources │ │
                    │ └───────────────┘ │
                    └───────────────────┘
```

## Fluxo de Dados Detalhado

### 1. Ingestão de Logs (S3)

```
Formato Bruto (Apache/Nginx Logs):
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
192.168.1.1 - user-1234 [20/Feb/2026:10:30:45 +0000] 
"GET /api/users HTTP/1.1" 200 1234 
"https://example.com" "Mozilla/5.0..." "session-xyz"
```

**Estrutura no S3:**
```
s3://pipeline-batch-logs/
├── raw-logs/
│   ├── 2026-02-20/
│   │   ├── access_00.log
│   │   ├── access_01.log
│   │   └── ...
│   └── 2026-02-21/
│       └── ...
└── scripts/
    └── process_logs.py
```

### 2. Processamento PySpark (EMR)

**Cluster EMR:**
- **Master**: 1x m5.xlarge (4 vCPU, 16GB RAM)
- **Core**: 2x m5.xlarge (4 vCPU, 16GB RAM cada)
- **Total**: 12 vCPU, 48GB RAM

**Pipeline de Transformação:**

```python
# 1. LEITURA
raw_logs = spark.read.text("s3://bucket/raw-logs/2026-02-20/")

# 2. PARSING (Regex)
parsed_df = extract_fields(raw_logs)
# Campos: ip, timestamp, method, resource, status, size, etc.

# 3. LIMPEZA
cleaned_df = (
    parsed_df
    .filter(col("timestamp").isNotNull())      # Remove inválidos
    .withColumn("status_code", cast("int"))    # Conversão de tipos
    .withColumn("action", classify_method())   # Enriquecimento
)

# 4. AGREGAÇÕES
# 4a. Por Hora
hourly_stats = cleaned_df.groupBy("hour", "status").agg(
    count("*").alias("requests"),
    avg("response_size").alias("avg_size")
)

# 4b. Por Usuário
user_stats = cleaned_df.groupBy("user_id").agg(
    count("*").alias("total_requests"),
    sum("response_size").alias("total_data")
)

# 5. ESCRITA (Parquet)
cleaned_df.write.parquet("s3://bucket/processed-logs/2026-02-20/")
```

**Saída S3:**
```
s3://pipeline-batch-logs/
└── processed-logs/
    └── 2026-02-20/
        ├── part-00000.parquet
        ├── part-00001.parquet
        ├── ...
        └── aggregations/
            ├── hourly_stats/
            ├── user_stats/
            ├── top_resources/
            └── top_ips/
```

### 3. Carregamento (Redshift)

**COPY Command:**
```sql
COPY logs_analytics
FROM 's3://bucket/processed-logs/2026-02-20/'
IAM_ROLE 'arn:aws:iam::123456789012:role/RedshiftCopyRole'
FORMAT AS PARQUET;
```

**Schema Redshift:**
```sql
logs_analytics
├── timestamp          (TIMESTAMP)
├── user_id           (VARCHAR(50))
├── action            (VARCHAR(100))
├── resource          (VARCHAR(200))
├── status_code       (INT)
├── response_size     (INT)
├── ip_address        (VARCHAR(45))
└── processing_date   (DATE) ← DISTKEY, SORTKEY
```

## Orquestração (Airflow)

### DAG: s3_to_redshift_pipeline

```
┌────────────────────┐
│ check_s3_data      │  ← Verifica existência de dados
└─────────┬──────────┘
          │
┌─────────▼──────────┐
│ create_emr_cluster │  ← Provisiona cluster Spark
└─────────┬──────────┘
          │
┌─────────▼──────────┐
│ add_spark_steps    │  ← Submete job PySpark
└─────────┬──────────┘
          │
┌─────────▼──────────┐
│ wait_for_spark     │  ← Aguarda conclusão (sensor)
└─────────┬──────────┘
          │
┌─────────▼──────────┐
│ validate_results   │  ← Valida output no S3
└─────────┬──────────┘
          │
┌─────────▼──────────┐
│ load_to_redshift   │  ← COPY do S3 para Redshift
└─────────┬──────────┘
          │
┌─────────▼──────────┐
│ terminate_cluster  │  ← Encerra cluster (economia)
└────────────────────┘
```

**Configurações:**
- **Schedule**: `0 2 * * *` (diário, 2h AM)
- **Retries**: 2 tentativas
- **Timeout**: 2 horas por task
- **Email**: Alertas on failure

## Stack Tecnológico

### Orquestração
```
┌─────────────────────────────────────┐
│         Apache Airflow 2.8.1        │
├─────────────────────────────────────┤
│ • LocalExecutor                     │
│ • PostgreSQL Backend                │
│ • Docker Compose                    │
└─────────────────────────────────────┘
```

### Processamento
```
┌─────────────────────────────────────┐
│          AWS EMR (Spark)            │
├─────────────────────────────────────┤
│ • PySpark 3.5.0                     │
│ • EMR 6.15.0                        │
│ • YARN Resource Manager             │
│ • Adaptive Query Execution          │
└─────────────────────────────────────┘
```

### Storage & Analytics
```
┌──────────────┐    ┌──────────────┐
│  Amazon S3   │    │   Redshift   │
├──────────────┤    ├──────────────┤
│ • Raw Logs   │    │ • Analytics  │
│ • Processed  │    │ • Data Mart  │
│ • Parquet    │    │ • BI Queries │
└──────────────┘    └──────────────┘
```

## Escalabilidade

### Volume de Dados

| Scenario        | Logs/Dia | Tamanho  | Cluster         | Tempo  |
|----------------|----------|----------|-----------------|--------|
| Small          | 1M       | 500 MB   | 1 Master + 2 Core | 5 min  |
| Medium         | 10M      | 5 GB     | 1 Master + 4 Core | 15 min |
| Large          | 100M     | 50 GB    | 1 Master + 8 Core | 45 min |
| Extra Large    | 1B       | 500 GB   | 1 Master + 20 Core| 3 hrs  |

### Otimizações

**PySpark:**
- Adaptive Query Execution (AQE)
- Dynamic Partition Pruning
- Broadcast Joins para tabelas pequenas
- Caching de DataFrames reutilizados

**Redshift:**
- Distribution Key: `processing_date`
- Sort Key: `processing_date, timestamp`
- Compression: ZSTD
- Vacuum & Analyze agendados

**S3:**
- Lifecycle Policies (30 dias raw → Glacier)
- Particionamento por data
- Formato Parquet com Snappy

## Custos Estimados (AWS)

### Pay-as-you-go (10GB/dia)

| Serviço     | Uso              | Custo/Dia | Custo/Mês |
|-------------|------------------|-----------|-----------|
| EMR         | 2h cluster       | $1.20     | $36       |
| S3          | 300GB storage    | $0.69     | $21       |
| Redshift    | dc2.large (24h)  | $8.00     | $240      |
| Data Transfer| 10GB out        | $0.90     | $27       |
| **TOTAL**   |                  | **$10.79**| **$324**  |

### Otimizações de Custo

1. **SPOT Instances**: -70% no EMR
2. **Redshift Pause**: Pausar quando não usado
3. **S3 Intelligent Tiering**: -30% storage
4. **Reserved Instances**: -50% Redshift

**Total Otimizado**: ~$120/mês

## Monitoramento

### Métricas-Chave

**Airflow:**
- Success Rate por DAG
- Duração de Tasks
- Queue Time
- Failures e Retries

**EMR:**
- Cluster Utilization
- Job Duration
- Data Skew
- Memory Usage

**Redshift:**
- Query Performance
- Disk Usage
- Connections
- Load Errors

### Alertas

- Email on DAG failure
- Slack webhook on SLA miss
- PagerDuty on critical errors
- CloudWatch alarms on costs

## Segurança

### IAM Roles

```
┌─────────────────┐
│  EMR EC2 Role   │ → S3 Read/Write, CloudWatch Logs
├─────────────────┤
│ Redshift Role   │ → S3 Read (COPY)
├─────────────────┤
│ Airflow Role    │ → EMR Create, S3 List, Redshift Connect
└─────────────────┘
```

### Network

- VPC privada para EMR e Redshift
- Security Groups restritivos
- S3 VPC Endpoints (sem internet)
- SSL/TLS em trânsito

### Data

- S3 Server-Side Encryption (SSE-S3)
- Redshift Encryption at Rest (KMS)
- Audit Logging habilitado
- Backup diário do Redshift

## Disaster Recovery

### Backup
- Redshift: Snapshots automáticos (1 dia)
- S3: Versionamento habilitado
- Airflow: Backup diário do PostgreSQL

### Recovery
- **RTO**: < 4 horas
- **RPO**: < 24 horas
- Failover para região secundária disponível
