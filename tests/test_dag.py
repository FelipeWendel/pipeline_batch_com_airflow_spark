"""
Testes unitários para a DAG s3_to_redshift_pipeline
"""
import pytest
from datetime import datetime
from airflow.models import DagBag


def test_dag_loaded():
    """Testa se a DAG é carregada sem erros"""
    dagbag = DagBag(dag_folder='dags/', include_examples=False)
    assert len(dagbag.import_errors) == 0, f"DAG import errors: {dagbag.import_errors}"
    assert 's3_to_redshift_pipeline' in dagbag.dags


def test_dag_structure():
    """Testa a estrutura da DAG"""
    dagbag = DagBag(dag_folder='dags/', include_examples=False)
    dag = dagbag.get_dag('s3_to_redshift_pipeline')
    
    assert dag is not None
    assert len(dag.tasks) == 7
    
    # Verifica tasks esperadas
    expected_tasks = [
        'check_s3_data_exists',
        'create_emr_cluster',
        'add_spark_processing_steps',
        'wait_for_spark_processing',
        'validate_processing_results',
        'load_to_redshift',
        'terminate_emr_cluster'
    ]
    
    actual_tasks = [task.task_id for task in dag.tasks]
    assert set(expected_tasks) == set(actual_tasks)


def test_dag_dependencies():
    """Testa as dependências entre tasks"""
    dagbag = DagBag(dag_folder='dags/', include_examples=False)
    dag = dagbag.get_dag('s3_to_redshift_pipeline')
    
    # Verifica dependências específicas
    check_s3 = dag.get_task('check_s3_data_exists')
    create_emr = dag.get_task('create_emr_cluster')
    load_redshift = dag.get_task('load_to_redshift')
    terminate_emr = dag.get_task('terminate_emr_cluster')
    
    # check_s3 deve vir antes de create_emr
    assert create_emr in check_s3.downstream_list
    
    # load_redshift deve vir antes de terminate_emr
    assert terminate_emr in load_redshift.downstream_list


def test_dag_schedule():
    """Testa o agendamento da DAG"""
    dagbag = DagBag(dag_folder='dags/', include_examples=False)
    dag = dagbag.get_dag('s3_to_redshift_pipeline')
    
    assert dag.schedule_interval == '0 2 * * *'  # Diário às 2h AM


def test_dag_default_args():
    """Testa os argumentos padrão da DAG"""
    dagbag = DagBag(dag_folder='dags/', include_examples=False)
    dag = dagbag.get_dag('s3_to_redshift_pipeline')
    
    assert dag.default_args['owner'] == 'data-engineering'
    assert dag.default_args['retries'] == 2
    assert dag.catchup is False
    assert dag.max_active_runs == 1


def test_dag_tags():
    """Testa as tags da DAG"""
    dagbag = DagBag(dag_folder='dags/', include_examples=False)
    dag = dagbag.get_dag('s3_to_redshift_pipeline')
    
    expected_tags = {'batch', 'spark', 's3', 'redshift', 'etl'}
    assert set(dag.tags) == expected_tags
