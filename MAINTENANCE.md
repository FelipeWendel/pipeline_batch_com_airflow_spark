# Guia de Manutenção

## 🔧 Visão Geral

Este documento descreve procedimentos de manutenção preventiva e corretiva do pipeline.

## Manutenção Preventiva

### Diária

#### 1. Health Checks
```bash
# Verificar saúde do sistema
python -c "from config.health_checks import health_check_manager; print(health_check_manager.get_health_summary())"

# Ou via endpoint (se configurado)
curl http://localhost:8080/health
```

#### 2. Verificar DAG Runs
```bash
# Airflow CLI
docker-compose exec airflow-webserver airflow dags list-runs -d s3_to_redshift_pipeline --state failed

# Via UI
# http://localhost:8080 > DAGs > s3_to_redshift_pipeline
```

#### 3. Monitorar Recursos
```bash
# Containers
docker stats

# Disk usage
docker system df

# Logs recentes
docker-compose logs --tail=100 --follow
```

### Semanal

#### 1. Revisar Logs de Auditoria
```bash
# Logs de auditoria
cat logs/audit.log | grep -i "failure\|error" | tail -100

# Tentativas de SQL injection
grep -i "drop\|delete\|truncate" logs/audit.log
```

#### 2. Verificar Performance
```python
from config.observability import metrics_collector

# Ver métricas coletadas
for metric_name in metrics_collector.metrics:
    summary = metrics_collector.get_summary(metric_name)
    print(f"{metric_name}: {summary}")
```

#### 3. Limpeza de Dados Temporários
```bash
# Limpar logs antigos do Airflow
docker-compose exec airflow-webserver airflow db clean --clean-before-timestamp "$(date -d '30 days ago' '+%Y-%m-%d')" --yes

# Limpar arquivos temporários
find ./logs -type f -name "*.log" -mtime +30 -delete
```

### Mensal

#### 1. Atualizar Dependências
```bash
# Verificar vulnerabilidades
pip install safety
safety check

# Atualizar packages
pip list --outdated > outdated_packages.txt
# Revisar e atualizar conforme necessário
```

#### 2. Backup Completo
```bash
# Executar backup completo
python scripts/backup_restore.py

# Verificar integridade
ls -lh ./backups/backup_*
```

#### 3. Revisar Permissões IAM
```bash
# AWS IAM Access Analyzer
aws accessanalyzer list-findings --analyzer-arn arn:aws:access-analyzer:region:account-id:analyzer/analyzer-name

# Listar políticas anexadas
aws iam list-attached-user-policies --user-name pipeline-user
```

#### 4. Otimização de Performance
```sql
-- Redshift: Analyze tables
ANALYZE logs_analytics;

-- Vacuum para recuperar espaço
VACUUM logs_analytics;

-- Verificar query performance
SELECT query, elapsed, rows
FROM svl_qlog
WHERE userid > 1
ORDER BY elapsed DESC
LIMIT 10;
```

### Trimestral

#### 1. Disaster Recovery Test
```bash
# Simular falha e recuperação
# 1. Criar backup
python scripts/backup_restore.py

# 2. Destruir ambiente
docker-compose down -v

# 3. Restaurar backup
python scripts/backup_restore.py --restore ./backups/backup_YYYYMMDD_HHMMSS

# 4. Verificar integridade
# Executar health checks e testes
```

#### 2. Security Audit
```bash
# Scan de vulnerabilidades em containers
trivy image airflow-custom:latest

# Análise de código
bandit -r dags/ scripts/ config/ -f html -o security_report.html

# Verificar secrets expostos
docker run --rm -v $(pwd):/src trufflesecurity/trufflehog:latest filesystem /src
```

#### 3. Capacity Planning
```python
# Analisar crescimento de dados
from scripts.process_logs import analyze_data_growth

growth_report = analyze_data_growth(days=90)
print(f"Growth rate: {growth_report['growth_rate_pct']}% per month")
print(f"Projected size in 6 months: {growth_report['projected_size_gb']} GB")
```

### Anual

#### 1. Revisar Arquitetura
- [ ] Avaliar novas features do Airflow
- [ ] Considerar otimizações de custo AWS
- [ ] Revisar design de tabelas Redshift
- [ ] Avaliar alternativas de tecnologia

#### 2. Auditoria Completa
- [ ] Compliance check (LGPD, SOC 2)
- [ ] Penetration testing
- [ ] Code review completo
- [ ] Documentation review

#### 3. Treinamento da Equipe
- [ ] Novos procedimentos
- [ ] Atualizações de segurança
- [ ] Best practices
- [ ] Incident response drill

## Manutenção Corretiva

### Problemas Comuns e Soluções

#### 1. DAG Não Aparece no Airflow

**Diagnóstico:**
```bash
# Verificar parsing de DAG
docker-compose exec airflow-webserver airflow dags list

# Ver erros de parsing
docker-compose exec airflow-webserver python /opt/airflow/dags/s3_to_redshift_pipeline.py
```

**Solução:**
```bash
# Reiniciar scheduler
docker-compose restart airflow-scheduler

# Verificar logs
docker-compose logs airflow-scheduler | grep ERROR
```

#### 2. EMR Cluster Falha ao Criar

**Diagnóstico:**
```bash
# Verificar limites de serviço
aws service-quotas get-service-quota --service-code elasticmapreduce --quota-code L-XXXXXXXX

# Ver logs de criação
aws emr describe-cluster --cluster-id j-XXXXXXXXXXXXX
```

**Solução:**
```bash
# Solicitar aumento de quota
aws service-quotas request-service-quota-increase \
  --service-code elasticmapreduce \
  --quota-code L-XXXXXXXX \
  --desired-value NEW_VALUE

# Ou usar instâncias menores
# Editar config/settings.py: EMR_CONFIG
```

#### 3. Redshift COPY Falha

**Diagnóstico:**
```sql
-- Verificar erros de COPY
SELECT *
FROM stl_load_errors
ORDER BY starttime DESC
LIMIT 10;

-- Ver queries recentes
SELECT query, trim(querytxt) as sqlquery
FROM stl_query
WHERE userid > 1
ORDER BY starttime DESC
LIMIT 10;
```

**Solução:**
```bash
# Verificar formato de dados
aws s3 cp s3://bucket/processed/sample.parquet - | file -

# Verificar permissões IAM
aws iam get-role-policy --role-name RedshiftRole --policy-name S3Access

# Testar COPY manualmente
psql -h cluster.region.redshift.amazonaws.com -U user -d db -c "COPY ..."
```

#### 4. Out of Memory

**Diagnóstico:**
```bash
# Verificar uso de memória
docker stats --no-stream

# Logs de OOM
docker-compose logs | grep -i "out of memory\|oom"
```

**Solução:**
```yaml
# Aumentar memória em docker-compose.yml
services:
  airflow-scheduler:
    mem_limit: 4g
    mem_reservation: 2g
```

#### 5. Disco Cheio

**Diagnóstico:**
```bash
# Verificar uso de disco
df -h
docker system df

# Identificar arquivos grandes
du -sh ./* | sort -rh | head -10
```

**Solução:**
```bash
# Limpar containers parados
docker container prune -f

# Limpar imagens não usadas
docker image prune -a -f

# Limpar volumes não usados
docker volume prune -f

# Limpar logs antigos
find ./logs -type f -mtime +7 -delete
```

#### 6. Conexão Lenta com AWS

**Diagnóstico:**
```bash
# Testar latência
ping s3.amazonaws.com
traceroute s3.amazonaws.com

# Verificar bandwidth
aws s3 cp s3://bucket/large-file.dat - | pv > /dev/null
```

**Solução:**
```bash
# Usar VPC endpoint para S3
aws ec2 create-vpc-endpoint \
  --vpc-id vpc-XXXXX \
  --service-name com.amazonaws.region.s3 \
  --route-table-ids rtb-XXXXX

# Configurar S3 Transfer Acceleration
aws s3api put-bucket-accelerate-configuration \
  --bucket your-bucket \
  --accelerate-configuration Status=Enabled
```

## Procedimentos de Upgrade

### Upgrade do Airflow

```bash
# 1. Backup
python scripts/backup_restore.py

# 2. Atualizar requirements.txt
# apache-airflow==2.8.1 -> apache-airflow==2.9.0

# 3. Rebuild images
docker-compose build

# 4. Upgrade database
docker-compose run airflow-webserver airflow db upgrade

# 5. Verificar compatibilidade
docker-compose run airflow-webserver airflow dags list

# 6. Restart
docker-compose up -d
```

### Upgrade do Spark

```bash
# 1. Atualizar EMR_CONFIG em config/settings.py
EMR_CONFIG = {
    'ReleaseLabel': 'emr-6.16.0',  # Nova versão
    # ...
}

# 2. Testar em DEV primeiro
# 3. Deploy em produção
```

### Upgrade do Python

```bash
# 1. Atualizar Dockerfile
# FROM apache/airflow:2.8.1-python3.11
# PARA
# FROM apache/airflow:2.8.1-python3.12

# 2. Testar dependências
pip install -r requirements.txt

# 3. Executar testes
pytest tests/

# 4. Rebuild e deploy
docker-compose build
docker-compose up -d
```

## Monitoramento Contínuo

### Métricas Chave (KPIs)

1. **Disponibilidade**
   - Target: 99.9%
   - Métrica: Uptime do Airflow e DAGs

2. **Performance**
   - Target: Pipeline completo < 30 minutos
   - Métrica: Duração de DAG runs

3. **Qualidade de Dados**
   - Target: 0 falhas de qualidade
   - Métrica: Data quality check pass rate

4. **Custo**
   - Target: < $500/mês AWS
   - Métrica: AWS Cost Explorer

### Dashboards

**Grafana:**
```yaml
# docker-compose.yml - adicionar Grafana
grafana:
  image: grafana/grafana:latest
  ports:
    - "3000:3000"
  environment:
    - GF_SECURITY_ADMIN_PASSWORD=admin
  volumes:
    - grafana-data:/var/lib/grafana
```

**Métricas Prometheus:**
```python
# Expor métricas
from config.observability import metrics_collector

@app.route('/metrics')
def prometheus_metrics():
    return metrics_collector.export_prometheus()
```

## Contatos e Escalação

**Tier 1 - Data Engineer:**
- Problemas de DAG
- Falhas de data quality
- Performance degradation

**Tier 2 - DevOps/SRE:**
- Infraestrutura AWS
- Container issues
- Network problems

**Tier 3 - Arquiteto:**
- Design changes
- Major incidents
- Capacity planning

**Emergência 24/7:**
- PagerDuty: +XX XXXX-XXXX
- Email: oncall@yourcompany.com

## Documentação de Mudanças

Toda manutenção deve ser documentada em:
- `CHANGELOG.md` - Mudanças no código
- `logs/maintenance.log` - Operações de manutenção
- Tickets no JIRA/Linear

**Template:**
```markdown
## [Data] - [Tipo de Manutenção]

**Descrição:** Breve descrição da manutenção

**Motivação:** Por que foi necessária

**Ações Realizadas:**
1. Ação 1
2. Ação 2

**Impacto:** Downtime, mudanças visíveis

**Responsável:** Nome

**Verificação:** Como validar que funcionou
```

---

**Última atualização:** 20/02/2026  
**Versão:** 1.0  
**Responsável:** Data Engineering Team
