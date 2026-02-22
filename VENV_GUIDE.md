# Guia do Ambiente Virtual

## ✅ Status: Ambiente Virtual Configurado

### Localização
```
c:\Users\felip\OneDrive\Documentos\pipeline_batch_com_airflow_spark\venv\
```

### Python
- **Versão:** Python 3.14.3

### Pacotes Instalados

#### AWS & Cloud
- ✅ `boto3` 1.42.49 - AWS SDK
- ✅ `s3fs` - Interface S3

#### Data Processing
- ✅ `pandas` 3.0.1 - DataFrames
- ✅ `numpy` - Computação numérica

#### Testing
- ✅ `pytest` 9.0.2 - Framework de testes
- ✅ `pytest-cov` - Coverage
- ✅ `pytest-mock` - Mocking
- ✅ `pytest-timeout` - Timeouts
- ✅ `pytest-xdist` - Execução paralela
- ✅ `faker` - Dados fake

#### Code Quality
- ✅ `black` - Formatador
- ✅ `flake8` - Linter
- ✅ `mypy` - Type checker

#### Security & Utils
- ✅ `PyJWT` - JSON Web Tokens
- ✅ `python-json-logger` - Logging estruturado
- ✅ `psutil` - System monitoring
- ✅ `cryptography` - Criptografia
- ✅ `requests` - HTTP client
- ✅ `python-dotenv` - Variáveis de ambiente

## Como Usar

### Ativar Ambiente Virtual

**PowerShell:**
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process -Force
.\venv\Scripts\Activate.ps1
```

**Command Prompt:**
```cmd
.\venv\Scripts\activate.bat
```

**Git Bash / WSL:**
```bash
source venv/Scripts/activate
```

### Verificar Ativação
Quando ativo, você verá `(venv)` no prompt:
```
(venv) PS C:\...\pipeline_batch_com_airflow_spark>
```

### Desativar
```powershell
deactivate
```

## Executar Testes

```powershell
# Ativar ambiente
.\venv\Scripts\Activate.ps1

# Executar todos os testes
pytest tests/ -v

# Executar com coverage
pytest tests/ -v --cov=config --cov=scripts

# Executar testes específicos
pytest tests/test_security.py -v

# Executar em paralelo
pytest tests/ -n auto
```

## Verificar Code Quality

```powershell
# Formatar código
black dags/ scripts/ config/ tests/

# Lint
flake8 dags/ scripts/ config/ tests/

# Type check
mypy dags/ scripts/ config/
```

## Instalar Pacotes Adicionais

```powershell
# Com ambiente ativo
pip install nome-do-pacote

# Salvar em requirements
pip freeze > requirements_new.txt
```

## Notas Importantes

### ⚠️ Airflow Completo
O Airflow completo **NÃO** está instalado neste ambiente virtual porque:
1. É muito pesado (~2GB de dependências)
2. Roda melhor no Docker (isolado)
3. Requer PostgreSQL e Redis

**Para desenvolvimento do Airflow, use Docker:**
```powershell
docker-compose up -d
```

### 📦 Arquivos de Requirements
- `requirements.txt` - Dependências completas (para Docker)
- `requirements_dev.txt` - Dependências de desenvolvimento (para venv local)

### 🔒 Segurança
O ambiente virtual **não deve ser commitado** no Git.  
Ele está listado no `.gitignore` como `venv/`

## Solução de Problemas

### Erro de Execution Policy
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process -Force
```

### Ambiente não ativa
Verifique se está na pasta correta:
```powershell
cd c:\Users\felip\OneDrive\Documentos\pipeline_batch_com_airflow_spark
```

### Pacote não encontrado
Reinstale:
```powershell
pip install -r requirements_dev.txt
```

### Limpar e Recriar
```powershell
# Desativar primeiro
deactivate

# Remover ambiente
Remove-Item -Recurse -Force venv

# Recriar
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements_dev.txt
```

---

**Status:** ✅ Pronto para desenvolvimento  
**Última atualização:** 20/02/2026
