FROM apache/airflow:2.8.1-python3.11

USER root

# Instalar dependências do sistema
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    build-essential \
    default-libmysqlclient-dev \
    pkg-config \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

USER airflow

# Copiar arquivo de requirements
COPY requirements.txt /requirements.txt

# Instalar dependências Python
RUN pip install --no-cache-dir -r /requirements.txt

# Variáveis de ambiente
ENV AIRFLOW_HOME=/opt/airflow
ENV PYTHONPATH="${PYTHONPATH}:/opt/airflow"
