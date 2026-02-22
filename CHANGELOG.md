# Changelog

Todas as mudanças notáveis neste projeto serão documentadas neste arquivo.

O formato é baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.0.0/),
e este projeto adere ao [Semantic Versioning](https://semver.org/lang/pt-BR/).

## [1.0.0] - 2026-02-20

### Adicionado
- Pipeline batch completo com Airflow + Spark
- DAG `s3_to_redshift_pipeline` para orquestração ETL
- Script PySpark `process_logs.py` para processamento de logs
- Suporte para leitura de logs do S3
- Processamento distribuído com EMR
- Carregamento automático no Redshift
- Docker Compose para ambiente local
- Configuração de conexões AWS, EMR e Redshift
- Scripts SQL para criação de tabelas no Redshift
- Gerador de logs de exemplo para testes
- Documentação completa (README, QUICKSTART, ARCHITECTURE)
- Testes unitários para DAG
- Scripts de setup automatizado (Bash e PowerShell)
- Makefile com comandos úteis
- Integração com AWS S3, EMR e Redshift
- Agregações automáticas (hourly, user, resources, IPs)
- Views analíticas no Redshift
- Monitoramento via Airflow UI
- Sistema de retry e alertas por email
- Validação de dados em cada etapa

### Configurações
- Airflow 2.8.1 com LocalExecutor
- PySpark 3.5.0
- PostgreSQL 15 como backend
- Python 3.11
- EMR 6.15.0

### Segurança
- Variáveis de ambiente para credenciais
- IAM Roles para acesso AWS
- Encryption at rest no S3 e Redshift
- Security Groups configuráveis

## [Unreleased]

### Planejado
- [ ] Integração com Apache Kafka para streaming
- [ ] Dashboard Grafana para métricas
- [ ] Alertas via Slack/Teams
- [ ] CI/CD com GitHub Actions
- [ ] Testes de integração
- [ ] Documentação de API
- [ ] Suporte para múltiplos ambientes (dev/staging/prod)
- [ ] Data Quality checks com Great Expectations
- [ ] Lineage tracking com Apache Atlas
- [ ] Performance tuning automatizado
