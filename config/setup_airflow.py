"""
Script de configuração do Airflow
Define conexões e variáveis necessárias para o pipeline
"""
from airflow import settings
from airflow.models import Connection, Variable
import os


def create_aws_connection():
    """Cria conexão AWS"""
    conn = Connection(
        conn_id='aws_default',
        conn_type='aws',
        login=os.getenv('AWS_ACCESS_KEY_ID'),
        password=os.getenv('AWS_SECRET_ACCESS_KEY'),
        extra={
            'region_name': os.getenv('AWS_DEFAULT_REGION', 'us-east-1')
        }
    )
    
    session = settings.Session()
    
    # Remove conexão existente se houver
    existing = session.query(Connection).filter(Connection.conn_id == conn.conn_id).first()
    if existing:
        session.delete(existing)
    
    session.add(conn)
    session.commit()
    print(f"Conexão '{conn.conn_id}' criada com sucesso!")


def create_redshift_connection():
    """Cria conexão Redshift"""
    conn = Connection(
        conn_id='redshift_default',
        conn_type='redshift',
        host=os.getenv('REDSHIFT_HOST'),
        port=int(os.getenv('REDSHIFT_PORT', 5439)),
        schema=os.getenv('REDSHIFT_DB'),
        login=os.getenv('REDSHIFT_USER'),
        password=os.getenv('REDSHIFT_PASSWORD')
    )
    
    session = settings.Session()
    
    existing = session.query(Connection).filter(Connection.conn_id == conn.conn_id).first()
    if existing:
        session.delete(existing)
    
    session.add(conn)
    session.commit()
    print(f"Conexão '{conn.conn_id}' criada com sucesso!")


def create_emr_connection():
    """Cria conexão EMR"""
    conn = Connection(
        conn_id='emr_default',
        conn_type='emr',
        extra={
            'region_name': os.getenv('AWS_DEFAULT_REGION', 'us-east-1')
        }
    )
    
    session = settings.Session()
    
    existing = session.query(Connection).filter(Connection.conn_id == conn.conn_id).first()
    if existing:
        session.delete(existing)
    
    session.add(conn)
    session.commit()
    print(f"Conexão '{conn.conn_id}' criada com sucesso!")


def set_airflow_variables():
    """Define variáveis do Airflow"""
    variables = {
        's3_bucket': os.getenv('S3_BUCKET', 'pipeline-batch-logs'),
        'redshift_iam_role': os.getenv('REDSHIFT_IAM_ROLE'),
        'emr_ec2_key_pair': os.getenv('EMR_EC2_KEY_PAIR'),
        'emr_ec2_subnet_id': os.getenv('EMR_EC2_SUBNET_ID'),
    }
    
    for key, value in variables.items():
        Variable.set(key, value)
        print(f"Variável '{key}' definida com sucesso!")


def main():
    """Executa todas as configurações"""
    print("Iniciando configuração do Airflow...")
    print("="*80)
    
    create_aws_connection()
    create_redshift_connection()
    create_emr_connection()
    set_airflow_variables()
    
    print("="*80)
    print("Configuração concluída com sucesso!")


if __name__ == '__main__':
    main()
