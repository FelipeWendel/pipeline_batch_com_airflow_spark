# Pipeline Batch com Airflow + Spark

Pipeline de processamento batch que orquestra a leitura de logs do S3, processamento com PySpark e carregamento no Redshift usando Apache Airflow.

## 📋 Índice

- [Visão Geral](#visão-geral)
- [Arquitetura](#arquitetura)
- [Tecnologias](#tecnologias)
- [Pré-requisitos](#pré-requisitos)
- [Instalação](#instalação)
- [Configuração](#configuração)
- [Uso](#uso)
- [Estrutura do Projeto](#estrutura-do-projeto)
- [Monitoramento](#monitoramento)
- [Troubleshooting](#troubleshooting)

## 🎯 Visão Geral

Este projeto implementa um pipeline ETL (Extract, Transform, Load) completo para processamento de logs em larga escala:

1. **Extract**: Lê arquivos de log do Amazon S3
2. **Transform**: Processa dados com PySpark no EMR (limpeza, agregação, enriquecimento)
3. **Load**: Carrega resultados processados no Amazon Redshift

O Airflow orquestra todo o processo, gerenciando dependências, retry lógicas, monitoramento e alertas.

## 🏗️ Arquitetura

```
┌─────────────┐
│   S3 Logs   │
│  (Raw Data) │
└──────┬──────┘
       │
       ▼
┌─────────────┐       ┌──────────────┐
│   Airflow   │──────▶│  EMR Cluster │
│  Scheduler  │       │   PySpark    │
└──────┬──────┘       └──────┬───────┘
       │                     │
       │                     ▼
       │              ┌─────────────┐
       │              │ S3 Processed│
       │              │    Data     │
       │              └──────┬──────┘
       │                     │
       ▼                     ▼
┌─────────────┐       ┌─────────────┐
│  Redshift   │◀──────│   COPY CMD  │
│  Analytics  │       └─────────────┘
└─────────────┘
```

## 🛠️ Tecnologias

- **Apache Airflow 2.8.1**: Orquestração de workflows
- **PySpark 3.5.0**: Processamento distribuído de dados
- **AWS EMR**: Cluster Spark gerenciado
- **Amazon S3**: Armazenamento de dados (raw e processados)
- **Amazon Redshift**: Data warehouse para analytics
- **Docker & Docker Compose**: Containerização
- **PostgreSQL**: Backend de metadados do Airflow

## 📦 Pré-requisitos

### Locais
- Docker Desktop 4.0+
- Docker Compose 2.0+
- Python 3.11+
- Git

### AWS
- Conta AWS ativa
- IAM User com permissões:
  - S3 (read/write)
  - EMR (criar/gerenciar clusters)
  - Redshift (conexão e COPY)
- Bucket S3 criado
- Cluster Redshift configurado

## 🚀 Instalação

### 1. Clone o repositório

```bash
git clone <repository-url>
cd pipeline_batch_com_airflow_spark
```

### 2. Configure variáveis de ambiente

```bash
# Copie o arquivo de exemplo
cp .env.example .env

# Edite com suas credenciais AWS e configurações
nano .env
```

### 3. Configure permissões (Linux/Mac)

```bash
echo -e "AIRFLOW_UID=$(id -u)" >> .env
```

### 4. Inicie os serviços

```bash
# Inicialize o banco de dados do Airflow
docker-compose up airflow-init

# Inicie todos os serviços
docker-compose up -d
```

### 5. Acesse a interface do Airflow

Abra o navegador em: `http://localhost:8080`

- **Usuário**: `airflow`
- **Senha**: `airflow`

## ⚙️ Configuração

### 1. Upload do script PySpark para S3

```bash
aws s3 cp scripts/process_logs.py s3://SEU-BUCKET/scripts/
```

### 2. Configure conexões no Airflow

Execute o script de setup:

```bash
docker-compose exec airflow-webserver python /opt/airflow/config/setup_airflow.py
```

Ou configure manualmente via UI:
- **Admin** → **Connections**
  - Adicione: `aws_default`, `redshift_default`, `emr_default`

### 3. Defina variáveis do Airflow

**Admin** → **Variables**:
- `s3_bucket`: Nome do bucket S3
- `redshift_iam_role`: ARN da role IAM para Redshift
- `emr_ec2_key_pair`: Nome do key pair EC2
- `emr_ec2_subnet_id`: ID da subnet para EMR

### 4. Crie tabelas no Redshift

```bash
# Conecte ao Redshift e execute
psql -h SEU-CLUSTER.redshift.amazonaws.com -U admin -d analytics -f sql/create_tables.sql
```

## 📊 Uso

### Execução Manual

1. Acesse a UI do Airflow: `http://localhost:8080`
2. Localize a DAG: `s3_to_redshift_pipeline`
3. Ative a DAG (toggle)
4. Clique em **Trigger DAG**

### Execução Agendada

A DAG está configurada para executar diariamente às 2h AM:

```python
schedule_interval='0 2 * * *'
```

Para alterar o agendamento, edite o arquivo `dags/s3_to_redshift_pipeline.py`.

### Testando o Pipeline

```bash
# Gere logs de teste
python scripts/generate_sample_logs.py --output-path /tmp/logs --num-lines 100000

# Faça upload para o S3
aws s3 cp /tmp/logs/ s3://SEU-BUCKET/raw-logs/2026-02-20/ --recursive

# Trigger a DAG manualmente
docker-compose exec airflow-webserver airflow dags trigger s3_to_redshift_pipeline
```

## 📁 Estrutura do Projeto

```
pipeline_batch_com_airflow_spark/
│
├── dags/                           # DAGs do Airflow
│   └── s3_to_redshift_pipeline.py  # DAG principal
│
├── scripts/                        # Scripts PySpark
│   └── process_logs.py             # Processamento de logs
│
├── config/                         # Configurações
│   └── setup_airflow.py            # Setup de conexões
│
├── sql/                            # Scripts SQL
│   └── create_tables.sql           # Criação de tabelas Redshift
│
├── tests/                          # Testes unitários
│   ├── test_dag.py
│   └── test_spark_processing.py
│
├── logs/                           # Logs do Airflow (gerado)
├── plugins/                        # Plugins customizados
│
├── docker-compose.yml              # Orquestração Docker
├── Dockerfile                      # Imagem customizada Airflow
├── requirements.txt                # Dependências Python
├── .env.example                    # Exemplo de variáveis
├── .gitignore
└── README.md
```

## 📈 Monitoramento

### Airflow UI

- **DAG Runs**: Histórico de execuções
- **Task Instances**: Status de cada task
- **Gantt Chart**: Timeline de execução
- **Graph View**: Visualização do fluxo

### Logs

```bash
# Logs do Airflow
docker-compose logs -f airflow-scheduler

# Logs de uma task específica
# Via UI: DAG → Task → Logs

# Logs do EMR
# Disponíveis no S3: s3://SEU-BUCKET/emr-logs/
```

### Métricas no Redshift

```sql
-- Resumo diário
SELECT * FROM daily_summary ORDER BY processing_date DESC LIMIT 7;

-- Taxa de erro por hora
SELECT * FROM hourly_error_rate ORDER BY hour DESC LIMIT 24;

-- Top usuários ativos
SELECT * FROM top_active_users;
```

## 🔧 Troubleshooting

### Problema: DAG não aparece na UI

```bash
# Verifique erros de sintaxe
docker-compose exec airflow-webserver airflow dags list

# Force refresh
docker-compose restart airflow-scheduler airflow-webserver
```

### Problema: Falha na criação do cluster EMR

- Verifique permissões IAM
- Confirme subnet ID e disponibilidade de instâncias
- Revise logs: `s3://SEU-BUCKET/emr-logs/`

### Problema: Erro no COPY para Redshift

- Confirme IAM Role tem permissões S3
- Verifique formato dos dados Parquet
- Analise logs: `SELECT * FROM stl_load_errors ORDER BY starttime DESC LIMIT 10;`

### Problema: Pipeline lento

```python
# Ajuste recursos do EMR em dags/s3_to_redshift_pipeline.py
'InstanceType': 'm5.2xlarge',  # Instâncias maiores
'InstanceCount': 4,             # Mais workers

# Ajuste configurações Spark em scripts/process_logs.py
.config("spark.executor.memory", "8g")
.config("spark.executor.cores", "4")
```

## 🧪 Testes

```bash
# Execute testes unitários
docker-compose exec airflow-webserver pytest tests/ -v

# Teste a DAG
docker-compose exec airflow-webserver airflow dags test s3_to_redshift_pipeline 2026-02-20
```

## 🔒 Segurança

- **Credenciais**: Nunca commite `.env` com credentials reais
- **IAM**: Use roles com princípio do menor privilégio
- **Networking**: Configure Security Groups restritivos
- **Encryption**: Habilite encryption at rest (S3, Redshift)

## 📝 Manutenção

### Limpeza de Logs Antigos

```bash
# Airflow auto-limpa logs após 30 dias (configurável)
# Para limpeza manual:
docker-compose exec airflow-webserver airflow db clean --clean-before-timestamp "2026-01-01"
```

### Backup

```bash
# Backup do banco de metadados
docker-compose exec postgres pg_dump -U airflow airflow > backup_$(date +%Y%m%d).sql
```

## 🤝 Contribuindo

1. Fork o projeto
2. Crie uma branch: `git checkout -b feature/nova-funcionalidade`
3. Commit: `git commit -m 'Adiciona nova funcionalidade'`
4. Push: `git push origin feature/nova-funcionalidade`
5. Abra um Pull Request

## 📄 Licença

Este projeto está sob a licença MIT.

## 👥 Autores

- Equipe de Engenharia de Dados

## 📞 Suporte

Para dúvidas ou problemas:
- Abra uma issue no GitHub
- Email: engenharia.dados@empresa.com
