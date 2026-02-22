# Guia Completo de Troubleshooting

Este guia cobre os problemas mais comuns e suas soluções.

## 📋 Índice

- [Problemas de Inicialização](#problemas-de-inicialização)
- [Problemas com DAGs](#problemas-com-dags)
- [Problemas com AWS](#problemas-com-aws)
- [Problemas de Performance](#problemas-de-performance)
- [Problemas com Docker](#problemas-com-docker)
- [Logs e Debug](#logs-e-debug)

---

## Problemas de Inicialização

### Container não inicia

**Sintoma:** Container fica em estado "restarting" ou "exited"

**Solução:**
```bash
# Veja os logs do container
docker-compose logs [service-name]

# Exemplos:
docker-compose logs postgres
docker-compose logs airflow-webserver
docker-compose logs airflow-scheduler

# Recrie os containers
docker-compose down
docker-compose up -d
```

**Causas comuns:**
- Porta já em uso (8080)
- Problemas de permissão
- Variável AIRFLOW_UID incorreta

### Erro de permissão nos volumes

**Sintoma:** 
```
PermissionError: [Errno 13] Permission denied: '/opt/airflow/logs'
```

**Solução (Linux/Mac):**
```bash
# Ajuste permissões
sudo chown -R $(id -u):$(id -g) logs/ plugins/ dags/

# Ou reconfigure AIRFLOW_UID
echo "AIRFLOW_UID=$(id -u)" >> .env
docker-compose down
docker-compose up -d
```

**Solução (Windows):**
```powershell
# Limpe volumes e recrie
docker-compose down -v
docker-compose up -d
```

### PostgreSQL não conecta

**Sintoma:**
```
sqlalchemy.exc.OperationalError: could not connect to server
```

**Solução:**
```bash
# Verifique se o PostgreSQL está saudável
docker-compose ps postgres

# Aguarde healthcheck passar
docker-compose logs -f postgres

# Se necessário, recrie o banco
docker-compose down postgres
docker volume rm pipeline_postgres_data
docker-compose up -d postgres
```

---

## Problemas com DAGs

### DAG não aparece na UI

**Sintoma:** DAG não é listada no Airflow

**Diagnóstico:**
```bash
# Verifique erros de importação
docker-compose exec airflow-webserver airflow dags list-import-errors

# Liste todas as DAGs
docker-compose exec airflow-webserver airflow dags list
```

**Causas comuns:**
1. **Erro de sintaxe Python**
```bash
# Valide sintaxe
python -m py_compile dags/s3_to_redshift_pipeline.py
```

2. **Imports faltando**
```bash
# Instale dependências faltantes no container
docker-compose exec airflow-webserver pip install <package>
```

3. **DAG pausada**
```bash
# Despausa via CLI
docker-compose exec airflow-webserver \
  airflow dags unpause s3_to_redshift_pipeline
```

### Task fica em estado "queued"

**Sintoma:** Tasks não executam, ficam na fila

**Causas:**
- `max_active_runs` atingido
- Executor não está rodando
- Recursos insuficientes

**Solução:**
```bash
# Verifique scheduler
docker-compose logs airflow-scheduler

# Reinicie scheduler
docker-compose restart airflow-scheduler

# Verifique configuração
docker-compose exec airflow-webserver \
  airflow config get-value core executor
```

### Task falha repetidamente

**Sintoma:** Task falha após todos os retries

**Debug:**
```bash
# Veja logs da task
# Via UI: DAG → Grid → Click na task → Logs

# Via CLI:
docker-compose exec airflow-webserver \
  airflow tasks test s3_to_redshift_pipeline check_s3_data_exists 2026-02-20
```

**Checklist:**
- [ ] Conexões configuradas corretamente?
- [ ] Variáveis definidas?
- [ ] Credenciais AWS válidas?
- [ ] Dados existem no S3?

---

## Problemas com AWS

### Erro de autenticação AWS

**Sintoma:**
```
botocore.exceptions.NoCredentialsError: Unable to locate credentials
```

**Solução:**
```bash
# Verifique credenciais no .env
cat .env | grep AWS

# Teste credenciais
docker-compose exec airflow-webserver bash
aws s3 ls
```

**Configuração via Airflow:**
1. Navegue para **Admin → Connections**
2. Edite `aws_default`
3. Configure:
   - **Login**: AWS Access Key ID
   - **Password**: AWS Secret Access Key
   - **Extra**: `{"region_name": "us-east-1"}`

### Cluster EMR não cria

**Sintoma:** Task `create_emr_cluster` falha

**Causas comuns:**
1. **Permissões IAM insuficientes**
```json
{
  "Action": [
    "elasticmapreduce:RunJobFlow",
    "elasticmapreduce:DescribeCluster",
    "elasticmapreduce:TerminateJobFlowsec2:DescribeInstances",
    "ec2:DescribeSubnets"
  ],
  "Effect": "Allow",
  "Resource": "*"
}
```

2. **Subnet ID inválida**
```bash
# Verifique subnet
aws ec2 describe-subnets --subnet-ids subnet-xxxxx
```

3. **Instâncias não disponíveis**
- Tente região diferente
- Use instâncias menores
- Mude de SPOT para ON_DEMAND

### Redshift COPY falha

**Sintoma:**
```
ERROR: Load failed for table [...] check stl_load_errors
```

**Debug:**
```sql
-- Conecte ao Redshift
psql -h cluster.redshift.amazonaws.com -U admin -d analytics

-- Veja erros
SELECT * FROM stl_load_errors 
ORDER BY starttime DESC 
LIMIT 10;

-- Detalhes do erro
SELECT 
  line_number,
  colname,
  err_reason,
  raw_line
FROM stl_load_errors
WHERE query = <query_id>;
```

**Soluções:**
1. **Formato de dados incorreto**
   - Verifique se arquivos são Parquet válidos
   - Valide schema

2. **IAM Role sem permissão**
```sql
-- Teste role
COPY test_table FROM 's3://bucket/test/'
IAM_ROLE 'arn:aws:iam::123456789012:role/RedshiftRole'
FORMAT AS PARQUET;
```

3. **Caminho S3 incorreto**
```bash
# Verifique se dados existem
aws s3 ls s3://bucket/processed-logs/2026-02-20/
```

---

## Problemas de Performance

### Pipeline muito lento

**Sintoma:** Processamento leva horas

**Otimizações:**

1. **Aumente cluster EMR**
```python
# Em dags/s3_to_redshift_pipeline.py
'InstanceType': 'm5.2xlarge',  # Maior
'InstanceCount': 4,             # Mais workers
```

2. **Otimize Spark**
```python
# Em scripts/process_logs.py
.config("spark.executor.memory", "8g")
.config("spark.executor.cores", "4")
.config("spark.default.parallelism", "200")
```

3. **Particione dados**
```python
# Escreva em mais partições
df.repartition(100).write.parquet(...)
```

4. **Use cache inteligentemente**
```python
# Cache apenas DataFrames reutilizados
df.cache()
# ... múltiplas operações
df.unpersist()
```

### Airflow lento

**Sintoma:** UI travando, scheduler lento

**Soluções:**
```bash
# Aumente recursos do container
# Em docker-compose.yml, adicione:
deploy:
  resources:
    limits:
      cpus: '2'
      memory: 4G

# Limpe logs antigos
docker-compose exec airflow-webserver \
  airflow db clean --clean-before-timestamp "2026-01-01"

# Vacuum PostgreSQL
docker-compose exec postgres \
  psql -U airflow -c "VACUUM FULL;"
```

### Redshift queries lentas

**Sintoma:** Queries demoram muito

**Otimizações:**
```sql
-- Vacuum e analyze
VACUUM logs_analytics;
ANALYZE logs_analytics;

-- Veja queries lentas
SELECT 
  query,
  trim(querytxt) as querytext,
  starttime,
  endtime,
  DATEDIFF(second, starttime, endtime) as duration
FROM svl_qlog
WHERE userid > 1
ORDER BY duration DESC
LIMIT 10;

-- Otimize distribution
ALTER TABLE logs_analytics
ALTER DISTSTYLE KEY
DISTKEY (processing_date);
```

---

## Problemas com Docker

### Espaço em disco cheio

**Sintoma:**
```
no space left on device
```

**Solução:**
```bash
# Limpe containers parados
docker container prune -f

# Limpe imagens não usadas
docker image prune -a -f

# Limpe volumes não usados
docker volume prune -f

# Limpe tudo (CUIDADO!)
docker system prune -a --volumes -f
```

### Build falha

**Sintoma:** `docker-compose build` falha

**Debug:**
```bash
# Build com output detalhado
docker-compose build --no-cache --progress=plain

# Build individual
docker build -t pipeline-test -f Dockerfile .
```

### Memória insuficiente

**Sintoma:** Containers killados, OOM

**Solução:**
```bash
# Aumente memória no Docker Desktop
# Settings → Resources → Memory → 8GB+

# Limite memória dos containers
# Em docker-compose.yml:
mem_limit: 2g
```

---

## Logs e Debug

### Onde encontrar logs

**Airflow:**
```bash
# Logs do scheduler
docker-compose logs -f airflow-scheduler

# Logs do webserver
docker-compose logs -f airflow-webserver

# Logs de tasks (dentro do container)
/opt/airflow/logs/dag_id/task_id/execution_date/
```

**EMR:**
```bash
# Logs no S3
s3://bucket/emr-logs/cluster-id/

# Baixe logs
aws s3 sync s3://bucket/emr-logs/j-XXXXXXXXX/ ./emr-logs/
```

**Spark:**
```bash
# Via EMR Console
# Cluster → Steps → View logs

# stderr
s3://bucket/emr-logs/j-XXX/steps/s-XXX/stderr.gz

# stdout
s3://bucket/emr-logs/j-XXX/steps/s-XXX/stdout.gz
```

### Aumentar verbosidade

**Airflow:**
```bash
# No .env
AIRFLOW__LOGGING__LOGGING_LEVEL=DEBUG

# Reinicie
docker-compose restart
```

**Spark:**
```python
# Em scripts/process_logs.py
spark.sparkContext.setLogLevel("DEBUG")
```

### Debug interativo

**Python no container:**
```bash
# Shell no webserver
docker-compose exec airflow-webserver bash

# Python REPL
python

# Teste imports
>>> from dags.s3_to_redshift_pipeline import *
>>> print(dag)
```

**PySpark local:**
```bash
# Instale PySpark
pip install pyspark

# Execute script localmente
python scripts/process_logs.py \
  --input-path /tmp/logs/ \
  --output-path /tmp/output/ \
  --date 2026-02-20
```

---

## Comandos Úteis de Diagnóstico

```bash
# Status geral
docker-compose ps

# Uso de recursos
docker stats

# Inspecionar container
docker inspect pipeline_airflow_webserver

# Verificar rede
docker network inspect pipeline_network

# Testar conectividade
docker-compose exec airflow-webserver ping postgres

# Variáveis de ambiente
docker-compose exec airflow-webserver env | grep AIRFLOW

# Processos no container
docker-compose exec airflow-webserver ps aux

# Espaço em disco
docker-compose exec airflow-webserver df -h
```

---

## Quando pedir ajuda

Se nada funcionar, colete as seguintes informações:

1. **Logs relevantes**
2. **Versões** (Docker, Airflow, Python)
3. **Configuração** (docker-compose.yml, .env)
4. **Passos para reproduzir**
5. **Comportamento esperado vs atual**

Abra uma issue no GitHub com essas informações! 

---

**Dica:** 90% dos problemas são resolvidos com:
```bash
docker-compose down
docker-compose up -d
```

😄
