#!/usr/bin/env pwsh
#Requires -Version 5.0
<#
.SYNOPSIS
    Setup automático do Pipeline Batch com Airflow + Spark

.DESCRIPTION
    Executa todas as etapas necessárias para iniciar o pipeline

.PARAMETER SkipDocker
    Se fornecido, pula a inicialização do Docker
#>
param(
    [switch]$SkipDocker = $false
)

$ErrorActionPreference = "Stop"

try {
    Write-Host "==========================================" -ForegroundColor Cyan
    Write-Host "Pipeline Batch - Setup Rápido" -ForegroundColor Cyan
    Write-Host "==========================================" -ForegroundColor Cyan
    Write-Host ""

    # 1. Verificar pré-requisitos
    Write-Host "[INFO] Verificando pré-requisitos..." -ForegroundColor Green

    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
        Write-Host "[ERRO] Docker não encontrado. Instale: https://docs.docker.com/desktop/install/windows-install/" -ForegroundColor Red
        exit 1
    }

    if (-not (Get-Command docker-compose -ErrorAction SilentlyContinue)) {
        Write-Host "[ERRO] Docker Compose não encontrado. Geralmente vem com Docker Desktop." -ForegroundColor Red
        exit 1
    }

    Write-Host "[INFO] OK - Docker e Docker Compose encontrados" -ForegroundColor Green

    # 2. Configurar variáveis de ambiente
    Write-Host "[INFO] Configurando variáveis de ambiente..." -ForegroundColor Green

    if (-not (Test-Path .env)) {
        Write-Host "[AVISO] Arquivo .env não encontrado. Criando do template..." -ForegroundColor Yellow
        Copy-Item .env.example .env -ErrorAction Stop
        Write-Host "[INFO] OK - Arquivo .env criado. IMPORTANTE: Edite com suas credenciais AWS!" -ForegroundColor Green
        Write-Host "[AVISO] Execute: notepad .env (ou seu editor preferido)" -ForegroundColor Yellow
        Write-Host ""
        Read-Host "Pressione ENTER após configurar o arquivo .env..."
    }
    else {
        Write-Host "[INFO] OK - Arquivo .env já existe" -ForegroundColor Green
    }

    # Adicionar AIRFLOW_UID para Windows (50000 é o padrão)
    if (-not (Select-String -Path .env -Pattern "AIRFLOW_UID" -Quiet)) {
        Add-Content -Path .env -Value "AIRFLOW_UID=50000"
        Write-Host "[INFO] OK - AIRFLOW_UID adicionado ao .env" -ForegroundColor Green
    }

    # 3. Criar diretórios necessários
    Write-Host "[INFO] Criando estrutura de diretórios..." -ForegroundColor Green

    $dirs = @("logs", "plugins", "dags\archive", "scripts\archive")
    foreach ($dir in $dirs) {
        if (-not (Test-Path $dir)) {
            New-Item -ItemType Directory -Path $dir -Force | Out-Null
        }
    }

    Write-Host "[INFO] OK - Diretórios criados" -ForegroundColor Green

    if (-not $SkipDocker) {
        # 4. Inicializar banco de dados do Airflow
        Write-Host "[INFO] Inicializando banco de dados do Airflow..." -ForegroundColor Green
        Write-Host "[AVISO] Isso pode levar alguns minutos..." -ForegroundColor Yellow

        docker-compose up airflow-init

        if ($LASTEXITCODE -eq 0) {
            Write-Host "[INFO] OK - Banco de dados inicializado" -ForegroundColor Green
        }
        else {
            Write-Host "[ERRO] Falha na inicialização do banco de dados" -ForegroundColor Red
            exit 1
        }

        # 5. Iniciar serviços
        Write-Host "[INFO] Iniciando serviços do Airflow..." -ForegroundColor Green

        docker-compose up -d

        if ($LASTEXITCODE -eq 0) {
            Write-Host "[INFO] OK - Serviços iniciados" -ForegroundColor Green
        }
        else {
            Write-Host "[ERRO] Falha ao iniciar serviços" -ForegroundColor Red
            exit 1
        }

        # 6. Aguardar serviços ficarem prontos
        Write-Host "[INFO] Aguardando serviços ficarem prontos..." -ForegroundColor Green
        Start-Sleep -Seconds 10

        # Verificar status
        Write-Host "[INFO] Status dos containers:" -ForegroundColor Green
        docker-compose ps
    }

    Write-Host ""
    Write-Host "==========================================" -ForegroundColor Green
    Write-Host "Setup concluído com sucesso!" -ForegroundColor Green
    Write-Host "==========================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "Próximos passos:" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "1. Acesse a UI do Airflow:"
    Write-Host "   http://localhost:8080"
    Write-Host "   Usuário: airflow"
    Write-Host "   Senha: airflow"
    Write-Host ""
    Write-Host "2. Configure conexões e variáveis:"
    Write-Host "   docker-compose exec airflow-webserver python /opt/airflow/config/setup_airflow.py"
    Write-Host ""
    Write-Host "3. Faça upload do script PySpark para S3:"
    Write-Host "   aws s3 cp scripts/process_logs.py s3://SEU-BUCKET/scripts/"
    Write-Host ""
    Write-Host "4. Crie tabelas no Redshift:"
    Write-Host "   psql -h SEU-CLUSTER -U admin -d analytics -f sql/create_tables.sql"
    Write-Host ""
    Write-Host "5. Gere logs de teste:"
    Write-Host "   python scripts/generate_sample_logs.py --output-path C:\temp\logs --num-lines 100000"
    Write-Host ""
    Write-Host "6. Faça upload dos logs para S3:"
    Write-Host "   aws s3 cp C:\temp\logs\ s3://SEU-BUCKET/raw-logs/2026-02-20/ --recursive"
    Write-Host ""
    Write-Host "7. Ative e execute a DAG via UI"
    Write-Host ""
    Write-Host "Para parar os serviços:" -ForegroundColor Yellow
    Write-Host "   docker-compose down"
    Write-Host ""
    Write-Host "Para ver logs:" -ForegroundColor Yellow
    Write-Host "   docker-compose logs -f"
    Write-Host ""
}
catch {
    Write-Host "[ERRO] Exceção durante execução: $_" -ForegroundColor Red
    exit 1
}
