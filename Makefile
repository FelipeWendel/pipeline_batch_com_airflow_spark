# ============================================================================
# Makefile para Pipeline Batch Airflow + Spark
# ============================================================================

.PHONY: help setup start stop restart logs clean test deploy upload-scripts generate-logs

# Variáveis
COMPOSE := docker-compose
PYTHON := python
AWS := aws

# Cores para output
RED := \033[0;31m
GREEN := \033[0;32m
YELLOW := \033[1;33m
NC := \033[0m # No Color

help: ## Mostra esta mensagem de ajuda
	@echo "$(GREEN)Pipeline Batch - Airflow + Spark$(NC)"
	@echo ""
	@echo "$(YELLOW)Comandos disponíveis:$(NC)"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(GREEN)%-20s$(NC) %s\n", $$1, $$2}'
	@echo ""

setup: ## Configura o ambiente completo
	@echo "$(GREEN)Configurando ambiente...$(NC)"
	@if [ ! -f .env ]; then \
		cp .env.example .env; \
		echo "$(YELLOW)Arquivo .env criado. Configure suas credenciais!$(NC)"; \
	fi
	@mkdir -p logs plugins dags/archive scripts/archive
	@$(COMPOSE) up airflow-init
	@echo "$(GREEN)✓ Setup concluído!$(NC)"

start: ## Inicia todos os serviços
	@echo "$(GREEN)Iniciando serviços...$(NC)"
	@$(COMPOSE) up -d
	@echo "$(GREEN)✓ Serviços iniciados!$(NC)"
	@echo "Acesse: http://localhost:8080"

stop: ## Para todos os serviços
	@echo "$(YELLOW)Parando serviços...$(NC)"
	@$(COMPOSE) down
	@echo "$(GREEN)✓ Serviços parados!$(NC)"

restart: ## Reinicia todos os serviços
	@echo "$(YELLOW)Reiniciando serviços...$(NC)"
	@$(COMPOSE) restart
	@echo "$(GREEN)✓ Serviços reiniciados!$(NC)"

logs: ## Mostra logs de todos os serviços
	@$(COMPOSE) logs -f

logs-scheduler: ## Mostra logs do scheduler
	@$(COMPOSE) logs -f airflow-scheduler

logs-webserver: ## Mostra logs do webserver
	@$(COMPOSE) logs -f airflow-webserver

status: ## Mostra status dos containers
	@$(COMPOSE) ps

clean: ## Remove containers, volumes e dados
	@echo "$(RED)ATENÇÃO: Isso vai remover todos os dados!$(NC)"
	@read -p "Confirma? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		$(COMPOSE) down -v; \
		rm -rf logs/* plugins/*; \
		echo "$(GREEN)✓ Limpeza concluída!$(NC)"; \
	fi

shell-webserver: ## Abre shell no container webserver
	@$(COMPOSE) exec airflow-webserver bash

shell-scheduler: ## Abre shell no container scheduler
	@$(COMPOSE) exec airflow-scheduler bash

shell-postgres: ## Abre shell no PostgreSQL
	@$(COMPOSE) exec postgres psql -U airflow

dags-list: ## Lista todas as DAGs
	@$(COMPOSE) exec airflow-webserver airflow dags list

dags-trigger: ## Trigger manual da DAG principal
	@$(COMPOSE) exec airflow-webserver airflow dags trigger s3_to_redshift_pipeline
	@echo "$(GREEN)✓ DAG triggered!$(NC)"

dags-test: ## Testa a DAG principal
	@$(COMPOSE) exec airflow-webserver airflow dags test s3_to_redshift_pipeline 2026-02-20

connections-setup: ## Configura conexões do Airflow
	@echo "$(GREEN)Configurando conexões...$(NC)"
	@$(COMPOSE) exec airflow-webserver python /opt/airflow/config/setup_airflow.py
	@echo "$(GREEN)✓ Conexões configuradas!$(NC)"

test: ## Executa testes
	@echo "$(GREEN)Executando testes...$(NC)"
	@$(COMPOSE) exec airflow-webserver pytest tests/ -v
	@echo "$(GREEN)✓ Testes concluídos!$(NC)"

generate-logs: ## Gera logs de exemplo
	@echo "$(GREEN)Gerando logs de exemplo...$(NC)"
	@$(PYTHON) scripts/generate_sample_logs.py \
		--output-path /tmp/pipeline_logs \
		--num-lines 100000 \
		--start-date 2026-02-20
	@echo "$(GREEN)✓ Logs gerados em /tmp/pipeline_logs$(NC)"

upload-scripts: ## Faz upload dos scripts para S3
	@if [ -z "$(BUCKET)" ]; then \
		echo "$(RED)Erro: Defina BUCKET=seu-bucket$(NC)"; \
		exit 1; \
	fi
	@echo "$(GREEN)Fazendo upload para s3://$(BUCKET)/scripts/$(NC)"
	@$(AWS) s3 cp scripts/process_logs.py s3://$(BUCKET)/scripts/
	@echo "$(GREEN)✓ Scripts enviados!$(NC)"

upload-logs: ## Faz upload dos logs de teste para S3
	@if [ -z "$(BUCKET)" ]; then \
		echo "$(RED)Erro: Defina BUCKET=seu-bucket$(NC)"; \
		exit 1; \
	fi
	@if [ -z "$(DATE)" ]; then \
		echo "$(RED)Erro: Defina DATE=YYYY-MM-DD$(NC)"; \
		exit 1; \
	fi
	@echo "$(GREEN)Fazendo upload para s3://$(BUCKET)/raw-logs/$(DATE)/$(NC)"
	@$(AWS) s3 cp /tmp/pipeline_logs/ s3://$(BUCKET)/raw-logs/$(DATE)/ --recursive
	@echo "$(GREEN)✓ Logs enviados!$(NC)"

deploy: setup start connections-setup ## Setup completo e deploy
	@echo ""
	@echo "$(GREEN)========================================$(NC)"
	@echo "$(GREEN)Deploy concluído com sucesso!$(NC)"
	@echo "$(GREEN)========================================$(NC)"
	@echo ""
	@echo "Acesse: $(YELLOW)http://localhost:8080$(NC)"
	@echo "Usuário: $(YELLOW)airflow$(NC)"
	@echo "Senha: $(YELLOW)airflow$(NC)"
	@echo ""

build: ## Rebuilda as imagens Docker
	@echo "$(GREEN)Rebuildando imagens...$(NC)"
	@$(COMPOSE) build
	@echo "$(GREEN)✓ Build concluído!$(NC)"

validate: ## Valida configuração da DAG
	@echo "$(GREEN)Validando DAGs...$(NC)"
	@$(COMPOSE) exec airflow-webserver airflow dags list-import-errors
	@echo "$(GREEN)✓ Validação concluída!$(NC)"

# Atalhos
up: start
down: stop
ps: status
