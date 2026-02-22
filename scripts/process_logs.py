"""
Script PySpark para processar logs do S3
Realiza limpeza, agregação e salva resultados em formato Parquet
"""
import sys
from argparse import ArgumentParser
from datetime import datetime
from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, to_timestamp, regexp_extract, when, 
    count, avg, sum as spark_sum, min as spark_min, max as spark_max,
    percentile_approx, current_timestamp, lit, date_format
)
from pyspark.sql.types import StructType, StructField, StringType, IntegerType, TimestampType


def create_spark_session(app_name="LogProcessing"):
    """Cria sessão Spark com configurações otimizadas"""
    spark = SparkSession.builder \
        .appName(app_name) \
        .config("spark.sql.adaptive.enabled", "true") \
        .config("spark.sql.adaptive.coalescePartitions.enabled", "true") \
        .config("spark.sql.parquet.compression.codec", "snappy") \
        .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem") \
        .getOrCreate()
    
    spark.sparkContext.setLogLevel("WARN")
    return spark


def read_raw_logs(spark, input_path):
    """
    Lê logs brutos do S3
    Formato esperado: linha de log Apache/Nginx
    """
    print(f"Lendo dados de: {input_path}")
    
    # Lê arquivos de texto
    df = spark.read.text(input_path)
    
    # Expressão regular para parsear logs (formato Apache/Nginx comum)
    log_pattern = r'^(\S+) \S+ \S+ \[([\w:/]+\s[+\-]\d{4})\] "(\S+) (\S+)\s*(\S*)" (\d{3}) (\d+|-) "([^"]*)" "([^"]*)" "([^"]*)"'
    
    # Extrai campos usando regex
    parsed_df = df.select(
        regexp_extract('value', log_pattern, 1).alias('ip_address'),
        regexp_extract('value', log_pattern, 2).alias('timestamp_str'),
        regexp_extract('value', log_pattern, 3).alias('method'),
        regexp_extract('value', log_pattern, 4).alias('resource'),
        regexp_extract('value', log_pattern, 5).alias('protocol'),
        regexp_extract('value', log_pattern, 6).alias('status_code'),
        regexp_extract('value', log_pattern, 7).alias('response_size'),
        regexp_extract('value', log_pattern, 8).alias('referer'),
        regexp_extract('value', log_pattern, 9).alias('user_agent'),
        regexp_extract('value', log_pattern, 10).alias('session_id')
    )
    
    print(f"Total de linhas lidas: {df.count()}")
    return parsed_df


def clean_data(df):
    """
    Limpa e transforma os dados
    """
    print("Aplicando limpeza de dados...")
    
    # Converte timestamp para formato correto
    cleaned_df = df.withColumn(
        'timestamp',
        to_timestamp(col('timestamp_str'), 'dd/MMM/yyyy:HH:mm:ss Z')
    )
    
    # Converte tipos de dados
    cleaned_df = cleaned_df.withColumn(
        'status_code',
        col('status_code').cast(IntegerType())
    )
    
    # Trata response_size (pode ser '-' para algumas requisições)
    cleaned_df = cleaned_df.withColumn(
        'response_size',
        when(col('response_size') == '-', 0)
        .otherwise(col('response_size').cast(IntegerType()))
    )
    
    # Remove linhas inválidas (sem timestamp ou IP)
    cleaned_df = cleaned_df.filter(
        (col('timestamp').isNotNull()) & 
        (col('ip_address').isNotNull()) &
        (col('ip_address') != '')
    )
    
    # Adiciona campos derivados
    cleaned_df = cleaned_df.withColumn(
        'action',
        when(col('method') == 'GET', 'read')
        .when(col('method') == 'POST', 'create')
        .when(col('method') == 'PUT', 'update')
        .when(col('method') == 'DELETE', 'delete')
        .otherwise('other')
    )
    
    # Classifica status code
    cleaned_df = cleaned_df.withColumn(
        'status_category',
        when(col('status_code') < 200, 'informational')
        .when(col('status_code') < 300, 'success')
        .when(col('status_code') < 400, 'redirect')
        .when(col('status_code') < 500, 'client_error')
        .otherwise('server_error')
    )
    
    # Extrai user_id do session_id (simulação)
    cleaned_df = cleaned_df.withColumn(
        'user_id',
        regexp_extract(col('session_id'), r'user[_-](\w+)', 1)
    )
    
    # Remove user_id vazio
    cleaned_df = cleaned_df.withColumn(
        'user_id',
        when(col('user_id') == '', None).otherwise(col('user_id'))
    )
    
    print(f"Linhas após limpeza: {cleaned_df.count()}")
    return cleaned_df


def aggregate_data(df):
    """
    Realiza agregações nos dados limpos
    """
    print("Realizando agregações...")
    
    # Agregação por hora, status, e action
    hourly_stats = df.withColumn(
        'hour',
        date_format(col('timestamp'), 'yyyy-MM-dd HH:00:00')
    ).groupBy('hour', 'status_category', 'action').agg(
        count('*').alias('request_count'),
        avg('response_size').alias('avg_response_size'),
        spark_sum('response_size').alias('total_response_size'),
        spark_min('response_size').alias('min_response_size'),
        spark_max('response_size').alias('max_response_size'),
        percentile_approx('response_size', 0.95).alias('p95_response_size')
    )
    
    # Agregação por usuário
    user_stats = df.filter(col('user_id').isNotNull()).groupBy('user_id').agg(
        count('*').alias('total_requests'),
        count(when(col('status_category') == 'success', 1)).alias('successful_requests'),
        count(when(col('status_category') == 'client_error', 1)).alias('client_errors'),
        count(when(col('status_category') == 'server_error', 1)).alias('server_errors'),
        spark_sum('response_size').alias('total_data_transferred')
    )
    
    # Top recursos acessados
    top_resources = df.groupBy('resource').agg(
        count('*').alias('access_count')
    ).orderBy(col('access_count').desc()).limit(1000)
    
    # IPs mais ativos
    top_ips = df.groupBy('ip_address').agg(
        count('*').alias('request_count'),
        count(when(col('status_category') == 'client_error', 1)).alias('errors')
    ).orderBy(col('request_count').desc()).limit(1000)
    
    return {
        'hourly_stats': hourly_stats,
        'user_stats': user_stats,
        'top_resources': top_resources,
        'top_ips': top_ips
    }


def save_processed_data(df, output_path, processing_date):
    """
    Salva dados processados no S3
    """
    print(f"Salvando dados limpos em: {output_path}")
    
    # Adiciona data de processamento
    df_with_date = df.withColumn('processing_date', lit(processing_date))
    
    # Salva em formato Parquet particionado
    df_with_date.write \
        .mode('overwrite') \
        .partitionBy('processing_date') \
        .parquet(output_path)
    
    print(f"Dados salvos com sucesso!")


def save_aggregations(agg_dict, output_path):
    """
    Salva agregações em diretórios separados
    """
    for agg_name, agg_df in agg_dict.items():
        agg_output_path = f"{output_path}/aggregations/{agg_name}"
        print(f"Salvando agregação '{agg_name}' em: {agg_output_path}")
        
        agg_df.write \
            .mode('overwrite') \
            .parquet(agg_output_path)
    
    print("Todas as agregações salvas com sucesso!")


def main():
    """
    Função principal
    """
    parser = ArgumentParser(description='Processar logs do S3 com PySpark')
    parser.add_argument('--input-path', required=True, help='Caminho S3 para logs brutos')
    parser.add_argument('--output-path', required=True, help='Caminho S3 para dados processados')
    parser.add_argument('--date', required=True, help='Data de processamento (YYYY-MM-DD)')
    
    args = parser.parse_args()
    
    print("="*80)
    print("Iniciando processamento de logs com PySpark")
    print(f"Input: {args.input_path}")
    print(f"Output: {args.output_path}")
    print(f"Data: {args.date}")
    print("="*80)
    
    # Cria sessão Spark
    spark = create_spark_session("LogProcessing")
    
    try:
        # 1. Lê dados brutos
        raw_df = read_raw_logs(spark, args.input_path)
        
        # 2. Limpa dados
        cleaned_df = clean_data(raw_df)
        
        # Cache para otimizar múltiplas operações
        cleaned_df.cache()
        
        # 3. Salva dados limpos
        save_processed_data(cleaned_df, args.output_path, args.date)
        
        # 4. Realiza agregações
        aggregations = aggregate_data(cleaned_df)
        
        # 5. Salva agregações
        save_aggregations(aggregations, args.output_path)
        
        # Mostra estatísticas finais
        print("="*80)
        print("ESTATÍSTICAS DO PROCESSAMENTO")
        print("="*80)
        print(f"Total de logs processados: {cleaned_df.count()}")
        print(f"Período: {cleaned_df.select(spark_min('timestamp')).collect()[0][0]} até {cleaned_df.select(spark_max('timestamp')).collect()[0][0]}")
        print("="*80)
        
        cleaned_df.unpersist()
        
        print("Processamento concluído com sucesso!")
        return 0
        
    except Exception as e:
        print(f"ERRO durante processamento: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1
        
    finally:
        spark.stop()


if __name__ == '__main__':
    sys.exit(main())
