# Guia de Início Rápido

Este guia vai te ajudar a colocar o pipeline rodando em minutos.

## 🚀 Setup Rápido (5 minutos)

### Windows

```powershell
# 1. Execute o script de setup
.\setup.ps1

# 2. Acesse a UI do Airflow
# http://localhost:8080
# Usuário: airflow | Senha: airflow
```

### Linux/Mac

```bash
# 1. Torne o script executável
chmod +x setup.sh

# 2. Execute o script de setup
./setup.sh

# 3. Acesse a UI do Airflow
# http://localhost:8080
# Usuário: airflow | Senha: airflow
```

## ⚙️ Configuração Inicial

### 1. Edite o arquivo `.env`

```bash
# Abra o arquivo .env e configure:
AWS_ACCESS_KEY_ID=sua_chave_aws
AWS_SECRET_ACCESS_KEY=sua_secret_key
S3_BUCKET=seu-bucket-s3
REDSHIFT_HOST=seu-cluster.redshift.amazonaws.com
REDSHIFT_PASSWORD=sua_senha
```

### 2. Configure as conexões no Airflow

```bash
docker-compose exec airflow-webserver python /opt/airflow/config/setup_airflow.py
```

Ou configure manualmente na UI:
- Navegue para **Admin → Connections**
- Crie as conexões: `aws_default`, `redshift_default`, `emr_default`

### 3. Configure as variáveis

Na UI do Airflow:
- Navegue para **Admin → Variables**
- Adicione:
  - `s3_bucket`: nome do seu bucket S3
  - `redshift_iam_role`: ARN da IAM role do Redshift
  - `emr_ec2_key_pair`: nome do key pair EC2
  - `emr_ec2_subnet_id`: ID da subnet

## 📊 Testando o Pipeline

### 1. Gere logs de teste

```bash
python scripts/generate_sample_logs.py --output-path /tmp/logs --num-lines 100000
```

### 2. Faça upload para o S3

```bash
aws s3 cp /tmp/logs/ s3://SEU-BUCKET/raw-logs/2026-02-20/ --recursive
```

### 3. Execute a DAG

Na UI do Airflow:
1. Localize a DAG `s3_to_redshift_pipeline`
2. Ative a DAG (toggle no switch)
3. Clique em **Trigger DAG**
4. Monitore a execução na view Graph ou Grid

## 🔍 Verificando Resultados

### No Redshift

```sql
-- Conecte ao Redshift
psql -h SEU-CLUSTER.redshift.amazonaws.com -U admin -d analytics

-- Verifique os dados processados
SELECT COUNT(*) FROM logs_analytics;

SELECT * FROM daily_summary;

SELECT * FROM top_active_users;
```

### No S3

```bash
# Verifique dados processados
aws s3 ls s3://SEU-BUCKET/processed-logs/2026-02-20/

# Verifique dados agregados
aws s3 ls s3://SEU-BUCKET/processed-logs/2026-02-20/aggregations/
```

## 🛠️ Comandos Úteis

### Docker Compose

```bash
# Iniciar serviços
docker-compose up -d

# Parar serviços
docker-compose down

# Ver logs
docker-compose logs -f

# Ver logs de um serviço específico
docker-compose logs -f airflow-scheduler

# Reiniciar um serviço
docker-compose restart airflow-webserver

# Executar comando no container
docker-compose exec airflow-webserver bash
```

### Airflow CLI

```bash
# Listar DAGs
docker-compose exec airflow-webserver airflow dags list

# Testar uma DAG
docker-compose exec airflow-webserver airflow dags test s3_to_redshift_pipeline 2026-02-20

# Trigger manual
docker-compose exec airflow-webserver airflow dags trigger s3_to_redshift_pipeline

# Ver configurações
docker-compose exec airflow-webserver airflow config list
```

### AWS CLI

```bash
# Upload de scripts
aws s3 cp scripts/process_logs.py s3://SEU-BUCKET/scripts/

# Upload de logs
aws s3 cp /tmp/logs/ s3://SEU-BUCKET/raw-logs/2026-02-20/ --recursive

# Listar dados processados
aws s3 ls s3://SEU-BUCKET/processed-logs/ --recursive

# Download de resultados
aws s3 sync s3://SEU-BUCKET/processed-logs/2026-02-20/ /tmp/processed/
```

## 🐛 Troubleshooting Rápido

### DAG não aparece na UI

```bash
# Verifique erros de sintaxe
docker-compose exec airflow-webserver airflow dags list-import-errors

# Reinicie o scheduler
docker-compose restart airflow-scheduler
```

### Erro de permissão

```bash
# Linux/Mac: ajuste permissões
sudo chown -R $(id -u):$(id -g) logs/ plugins/

# Ou recrie usando o UID correto
echo "AIRFLOW_UID=$(id -u)" >> .env
docker-compose down
docker-compose up -d
```

### Container não sobe

```bash
# Veja os logs do container com problema
docker-compose logs postgres
docker-compose logs airflow-webserver

# Limpe e recrie
docker-compose down -v
docker-compose up -d
```

### Erro de conexão AWS

```bash
# Teste credenciais AWS
aws s3 ls

# Verifique variáveis de ambiente
docker-compose exec airflow-webserver env | grep AWS

# Reconfigure conexão
docker-compose exec airflow-webserver python /opt/airflow/config/setup_airflow.py
```

## 📚 Próximos Passos

1. **Customize o processamento**: Edite `scripts/process_logs.py`
2. **Adicione mais agregações**: Modifique a função `aggregate_data()`
3. **Configure alertas**: Adicione webhooks ou SNS na DAG
4. **Otimize performance**: Ajuste tamanho do cluster EMR
5. **Adicione testes**: Implemente testes em `tests/`
6. **Configure CI/CD**: Adicione GitHub Actions ou Jenkins

## 🔗 Links Úteis

- [Documentação Airflow](https://airflow.apache.org/docs/)
- [PySpark Guide](https://spark.apache.org/docs/latest/api/python/)
- [AWS EMR Best Practices](https://docs.aws.amazon.com/emr/latest/ManagementGuide/emr-plan.html)
- [Redshift Best Practices](https://docs.aws.amazon.com/redshift/latest/dg/best-practices.html)

## 💡 Dicas

- **Desenvolvimento local**: Use `LocalExecutor` para testes
- **Logs detalhados**: Configure `AIRFLOW__LOGGING__LOGGING_LEVEL=DEBUG`
- **Performance**: Cache DataFrames Spark com `.cache()`
- **Custos**: Use instâncias SPOT no EMR para economizar até 90%
- **Monitoramento**: Integre com CloudWatch ou DataDog

## 🆘 Precisa de Ajuda?

- 📖 Consulte o [README.md](README.md) completo
- 🐛 Abra uma issue no GitHub
- 📧 Email: engenharia.dados@empresa.com
