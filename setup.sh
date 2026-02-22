#!/bin/bash

# ============================================================================
# Script de Setup Rápido - Pipeline Airflow + Spark
# ============================================================================

set -e  # Para no primeiro erro

echo "=========================================="
echo "Pipeline Batch - Setup Rápido"
echo "=========================================="
echo ""

# Cores para output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Função para logs
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 1. Verificar pré-requisitos
log_info "Verificando pré-requisitos..."

if ! command -v docker &> /dev/null; then
    log_error "Docker não encontrado. Instale: https://docs.docker.com/get-docker/"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    log_error "Docker Compose não encontrado. Instale: https://docs.docker.com/compose/install/"
    exit 1
fi

log_info "✓ Docker e Docker Compose encontrados"

# 2. Configurar variáveis de ambiente
log_info "Configurando variáveis de ambiente..."

if [ ! -f .env ]; then
    log_warning "Arquivo .env não encontrado. Criando do template..."
    cp .env.example .env
    log_info "✓ Arquivo .env criado. IMPORTANTE: Edite com suas credenciais AWS!"
    log_warning "Execute: nano .env (ou seu editor preferido)"
    echo ""
    read -p "Pressione ENTER após configurar o arquivo .env..." 
else
    log_info "✓ Arquivo .env já existe"
fi

# Adicionar AIRFLOW_UID se não existir
if ! grep -q "AIRFLOW_UID" .env; then
    echo "AIRFLOW_UID=$(id -u)" >> .env
    log_info "✓ AIRFLOW_UID adicionado ao .env"
fi

# 3. Criar diretórios necessários
log_info "Criando estrutura de diretórios..."

mkdir -p logs plugins dags/archive scripts/archive

log_info "✓ Diretórios criados"

# 4. Inicializar banco de dados do Airflow
log_info "Inicializando banco de dados do Airflow..."
log_warning "Isso pode levar alguns minutos..."

docker-compose up airflow-init

if [ $? -eq 0 ]; then
    log_info "✓ Banco de dados inicializado"
else
    log_error "Falha na inicialização do banco de dados"
    exit 1
fi

# 5. Iniciar serviços
log_info "Iniciando serviços do Airflow..."

docker-compose up -d

if [ $? -eq 0 ]; then
    log_info "✓ Serviços iniciados"
else
    log_error "Falha ao iniciar serviços"
    exit 1
fi

# 6. Aguardar serviços ficarem prontos
log_info "Aguardando serviços ficarem prontos..."
sleep 10

# Verificar status
log_info "Status dos containers:"
docker-compose ps

echo ""
echo "=========================================="
echo -e "${GREEN}Setup concluído com sucesso!${NC}"
echo "=========================================="
echo ""
echo "Próximos passos:"
echo ""
echo "1. Acesse a UI do Airflow:"
echo "   http://localhost:8080"
echo "   Usuário: airflow"
echo "   Senha: airflow"
echo ""
echo "2. Configure conexões e variáveis:"
echo "   docker-compose exec airflow-webserver python /opt/airflow/config/setup_airflow.py"
echo ""
echo "3. Faça upload do script PySpark para S3:"
echo "   aws s3 cp scripts/process_logs.py s3://SEU-BUCKET/scripts/"
echo ""
echo "4. Crie tabelas no Redshift:"
echo "   psql -h SEU-CLUSTER -U admin -d analytics -f sql/create_tables.sql"
echo ""
echo "5. Gere logs de teste:"
echo "   python scripts/generate_sample_logs.py --output-path /tmp/logs --num-lines 100000"
echo ""
echo "6. Faça upload dos logs para S3:"
echo "   aws s3 cp /tmp/logs/ s3://SEU-BUCKET/raw-logs/2026-02-20/ --recursive"
echo ""
echo "7. Ative e execute a DAG via UI"
echo ""
echo "Para parar os serviços:"
echo "   docker-compose down"
echo ""
echo "Para ver logs:"
echo "   docker-compose logs -f"
echo ""
