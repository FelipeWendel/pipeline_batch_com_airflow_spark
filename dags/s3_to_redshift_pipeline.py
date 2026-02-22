"""
DAG do Airflow para Pipeline Batch: S3 -> PySpark -> Redshift
"""
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator  # type: ignore
from airflow.providers.amazon.aws.operators.emr import (  # type: ignore
    EmrCreateJobFlowOperator,
    EmrAddStepsOperator,
    EmrTerminateJobFlowOperator
)
from airflow.providers.amazon.aws.sensors.emr import EmrStepSensor  # type: ignore
from airflow.providers.amazon.aws.hooks.s3 import S3Hook  # type: ignore
from airflow.models import Variable
import json

# Configurações do DAG
default_args = {
    'owner': 'data-engineering',
    'depends_on_past': False,
    'email_on_failure': True,
    'email_on_retry': False,
    'email': ['engenharia.dados@empresa.com'],
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
    'execution_timeout': timedelta(hours=2),
}

# Configurações do EMR (AWS Spark)
EMR_JOB_FLOW_OVERRIDES = {
    'Name': 'pipeline-batch-spark-cluster',
    'ReleaseLabel': 'emr-6.15.0',
    'Applications': [{'Name': 'Spark'}],
    'Instances': {
        'InstanceGroups': [
            {
                'Name': 'Master node',
                'Market': 'SPOT',
                'InstanceRole': 'MASTER',
                'InstanceType': 'm5.xlarge',
                'InstanceCount': 1,
            },
            {
                'Name': 'Worker nodes',
                'Market': 'SPOT',
                'InstanceRole': 'CORE',
                'InstanceType': 'm5.xlarge',
                'InstanceCount': 2,
            }
        ],
        'KeepJobFlowAliveWhenNoSteps': True,
        'TerminationProtected': False,
    },
    'JobFlowRole': 'EMR_EC2_DefaultRole',
    'ServiceRole': 'EMR_DefaultRole',
    'LogUri': 's3://{{ var.value.s3_bucket }}/emr-logs/',
}

# Steps do Spark para processar os dados
SPARK_STEPS = [
    {
        'Name': 'process-logs-with-pyspark',
        'ActionOnFailure': 'CONTINUE',
        'HadoopJarStep': {
            'Jar': 'command-runner.jar',
            'Args': [
                'spark-submit',
                '--deploy-mode', 'cluster',
                '--master', 'yarn',
                '--conf', 'spark.sql.adaptive.enabled=true',
                '--conf', 'spark.sql.adaptive.coalescePartitions.enabled=true',
                '--driver-memory', '4g',
                '--executor-memory', '4g',
                '--executor-cores', '2',
                '--num-executors', '2',
                's3://{{ var.value.s3_bucket }}/scripts/process_logs.py',
                '--input-path', 's3://{{ var.value.s3_bucket }}/raw-logs/{{ ds }}/',
                '--output-path', 's3://{{ var.value.s3_bucket }}/processed-logs/{{ ds }}/',
                '--date', '{{ ds }}',
            ],
        },
    }
]


def check_s3_data_exists(**context):
    """Verifica se existem dados no S3 para processar"""
    s3_hook = S3Hook(aws_conn_id='aws_default')
    bucket = Variable.get('s3_bucket')
    execution_date = context['ds']
    prefix = f'raw-logs/{execution_date}/'
    
    keys = s3_hook.list_keys(bucket_name=bucket, prefix=prefix)
    
    if not keys or len(keys) == 0:
        raise ValueError(f'Nenhum dado encontrado no S3: s3://{bucket}/{prefix}')
    
    print(f'Encontrados {len(keys)} arquivos para processar')
    return True


def validate_processing_results(**context):
    """Valida se o processamento gerou resultados"""
    s3_hook = S3Hook(aws_conn_id='aws_default')
    bucket = Variable.get('s3_bucket')
    execution_date = context['ds']
    prefix = f'processed-logs/{execution_date}/'
    
    keys = s3_hook.list_keys(bucket_name=bucket, prefix=prefix)
    
    if not keys or len(keys) == 0:
        raise ValueError(f'Processamento não gerou resultados: s3://{bucket}/{prefix}')
    
    print(f'Processing concluído com sucesso: {len(keys)} arquivos gerados')
    return True


def load_to_redshift(**context):
    """Carrega dados processados do S3 para o Redshift"""
    from airflow.providers.amazon.aws.hooks.redshift_sql import RedshiftSQLHook  # type: ignore
    
    redshift_hook = RedshiftSQLHook(redshift_conn_id='redshift_default')
    bucket = Variable.get('s3_bucket')
    execution_date = context['ds']
    s3_path = f's3://{bucket}/processed-logs/{execution_date}/'
    
    # Cria tabela temporária
    create_temp_table = f"""
    CREATE TEMP TABLE staging_logs (
        timestamp TIMESTAMP,
        user_id VARCHAR(50),
        action VARCHAR(100),
        resource VARCHAR(200),
        status_code INT,
        response_time_ms INT,
        ip_address VARCHAR(45),
        user_agent VARCHAR(500),
        session_id VARCHAR(100),
        processing_date DATE
    );
    """
    
    # COPY do S3 para tabela temporária
    copy_command = f"""
    COPY staging_logs
    FROM '{s3_path}'
    IAM_ROLE '{{{{ var.value.redshift_iam_role }}}}'
    FORMAT AS PARQUET;
    """
    
    # Merge na tabela final
    merge_command = """
    BEGIN TRANSACTION;
    
    DELETE FROM logs_analytics
    WHERE processing_date = '{execution_date}';
    
    INSERT INTO logs_analytics
    SELECT * FROM staging_logs;
    
    END TRANSACTION;
    """.format(execution_date=execution_date)
    
    # Executa comandos
    redshift_hook.run([create_temp_table, copy_command, merge_command])
    
    print(f'Dados carregados no Redshift para data: {execution_date}')
    return True


# Definição do DAG
with DAG(
    dag_id='s3_to_redshift_pipeline',
    default_args=default_args,
    description='Pipeline batch: Lê logs do S3, processa com Spark, salva no Redshift',
    schedule_interval='0 2 * * *',  # Executa diariamente às 2h AM
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    tags=['batch', 'spark', 's3', 'redshift', 'etl'],
) as dag:
    
    # Task 1: Verificar dados no S3
    check_s3_data = PythonOperator(
        task_id='check_s3_data_exists',
        python_callable=check_s3_data_exists,
        provide_context=True,
    )
    
    # Task 2: Criar cluster EMR
    create_emr_cluster = EmrCreateJobFlowOperator(
        task_id='create_emr_cluster',
        job_flow_overrides=EMR_JOB_FLOW_OVERRIDES,
        aws_conn_id='aws_default',
        emr_conn_id='emr_default',
    )
    
    # Task 3: Adicionar steps Spark ao cluster
    add_spark_steps = EmrAddStepsOperator(
        task_id='add_spark_processing_steps',
        job_flow_id="{{ task_instance.xcom_pull(task_ids='create_emr_cluster', key='return_value') }}",
        aws_conn_id='aws_default',
        steps=SPARK_STEPS,
    )
    
    # Task 4: Aguardar conclusão do processamento Spark
    wait_for_spark_step = EmrStepSensor(
        task_id='wait_for_spark_processing',
        job_flow_id="{{ task_instance.xcom_pull(task_ids='create_emr_cluster', key='return_value') }}",
        step_id="{{ task_instance.xcom_pull(task_ids='add_spark_processing_steps', key='return_value')[0] }}",
        aws_conn_id='aws_default',
        timeout=3600,
        poke_interval=60,
    )
    
    # Task 5: Validar resultados do processamento
    validate_results = PythonOperator(
        task_id='validate_processing_results',
        python_callable=validate_processing_results,
        provide_context=True,
    )
    
    # Task 6: Carregar dados no Redshift
    load_redshift = PythonOperator(
        task_id='load_to_redshift',
        python_callable=load_to_redshift,
        provide_context=True,
    )
    
    # Task 7: Terminar cluster EMR
    terminate_emr_cluster = EmrTerminateJobFlowOperator(
        task_id='terminate_emr_cluster',
        job_flow_id="{{ task_instance.xcom_pull(task_ids='create_emr_cluster', key='return_value') }}",
        aws_conn_id='aws_default',
        trigger_rule='all_done',  # Executa mesmo se houver falha
    )
    
    # Definir ordem de execução
    check_s3_data >> create_emr_cluster >> add_spark_steps >> wait_for_spark_step
    wait_for_spark_step >> validate_results >> load_redshift >> terminate_emr_cluster
