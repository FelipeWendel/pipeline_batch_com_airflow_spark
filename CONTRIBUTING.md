# Guia de Contribuição

Obrigado por considerar contribuir para o Pipeline Batch com Airflow + Spark! 🎉

## 📋 Como Contribuir

### 1. Fork e Clone

```bash
# Fork o repositório no GitHub
# Clone seu fork
git clone https://github.com/SEU-USUARIO/pipeline_batch_com_airflow_spark.git
cd pipeline_batch_com_airflow_spark

# Adicione o repositório original como upstream
git remote add upstream https://github.com/ORIGINAL/pipeline_batch_com_airflow_spark.git
```

### 2. Crie uma Branch

```bash
# Atualize main
git checkout main
git pull upstream main

# Crie uma branch para sua feature/fix
git checkout -b feature/nova-funcionalidade
# ou
git checkout -b fix/correcao-bug
```

### 3. Faça suas Alterações

- Siga o estilo de código do projeto
- Adicione testes para novas funcionalidades
- Atualize a documentação conforme necessário
- Mantenha commits atômicos e com mensagens claras

### 4. Teste suas Alterações

```bash
# Execute os testes
make test

# Valide as DAGs
make validate

# Execute lint
flake8 dags/ scripts/ config/
black --check dags/ scripts/ config/
```

### 5. Commit suas Alterações

```bash
git add .
git commit -m "feat: adiciona nova funcionalidade X"
```

**Formato de Mensagens de Commit:**

- `feat:` nova funcionalidade
- `fix:` correção de bug
- `docs:` mudanças na documentação
- `style:` formatação, falta de `;`, etc
- `refactor:` refatoração de código
- `test:` adição de testes
- `chore:` manutenção

### 6. Push e Pull Request

```bash
# Push para seu fork
git push origin feature/nova-funcionalidade

# Abra um Pull Request no GitHub
```

## 🧪 Testes

### Executando Testes

```bash
# Todos os testes
pytest tests/ -v

# Com coverage
pytest tests/ --cov=dags --cov=scripts --cov-report=html

# Apenas testes unitários
pytest tests/ -m unit

# Apenas testes de integração
pytest tests/ -m integration
```

### Escrevendo Testes

- Coloque testes em `tests/`
- Nome dos arquivos: `test_*.py`
- Nome das funções: `test_*`
- Use fixtures quando apropriado
- Mantenha cobertura acima de 80%

## 📝 Estilo de Código

### Python

- Siga PEP 8
- Use type hints quando possível
- Máximo 120 caracteres por linha
- Use docstrings (Google style)

```python
def process_data(df: DataFrame, config: Dict[str, Any]) -> DataFrame:
    """
    Processa DataFrame com configurações especificadas.
    
    Args:
        df: DataFrame de entrada
        config: Dicionário de configurações
    
    Returns:
        DataFrame processado
    
    Raises:
        ValueError: Se configuração inválida
    """
    pass
```

### Formatação

Use Black para formatação automática:

```bash
black dags/ scripts/ config/ tests/
```

### Linting

```bash
flake8 dags/ scripts/ config/ tests/
mypy dags/ scripts/ config/
```

## 🏗️ Estrutura do Projeto

```
pipeline_batch_com_airflow_spark/
├── dags/           # DAGs do Airflow
├── scripts/        # Scripts PySpark
├── config/         # Configurações
├── sql/            # Scripts SQL
├── tests/          # Testes
└── docs/           # Documentação
```

## 🐛 Reportando Bugs

Ao reportar bugs, inclua:

1. **Descrição clara** do problema
2. **Passos para reproduzir**
3. **Comportamento esperado** vs **atual**
4. **Ambiente** (OS, versões, etc.)
5. **Logs relevantes**

Use o template de issue do GitHub.

## 💡 Sugerindo Funcionalidades

Ao sugerir funcionalidades:

1. **Descreva o problema** que a funcionalidade resolve
2. **Proponha uma solução**
3. **Considere alternativas**
4. **Impacto** na base de código existente

## 📚 Documentação

- Atualize README.md se adicionar funcionalidades
- Mantenha CHANGELOG.md atualizado
- Adicione docstrings em funções públicas
- Atualize diagramas se mudar arquitetura

## 🔍 Code Review

Todos os PRs passarão por code review. Esperamos:

- Código limpo e legível
- Testes adequados
- Documentação atualizada
- CI passando (todos os checks verdes)

## ✅ Checklist do PR

Antes de submeter, verifique:

- [ ] Testes adicionados/atualizados
- [ ] Documentação atualizada
- [ ] Código formatado (Black)
- [ ] Lint passando (Flake8)
- [ ] Commits atômicos com mensagens claras
- [ ] Branch atualizada com main

## 🎯 Prioridades

Áreas que precisam de contribuição:

1. **Testes** - aumentar cobertura
2. **Documentação** - exemplos, tutoriais
3. **Monitoramento** - métricas, dashboards
4. **Otimizações** - performance
5. **Integrações** - novos providers

## 📞 Contato

- **Issues**: GitHub Issues
- **Discussões**: GitHub Discussions
- **Email**: engenharia.dados@empresa.com

## 📄 Licença

Ao contribuir, você concorda que suas contribuições serão licenciadas sob a licença MIT do projeto.

---

**Obrigado por contribuir! 🚀**
