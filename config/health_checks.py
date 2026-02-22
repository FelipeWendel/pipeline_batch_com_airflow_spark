"""
Health checks e monitoring para o pipeline
"""
import os
import time
import psutil
import requests
from typing import Dict, Any, List
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class HealthCheck:
    """Classe base para health checks"""
    
    def __init__(self, name: str, timeout: int = 30):
        self.name = name
        self.timeout = timeout
    
    def check(self) -> Dict[str, Any]:
        """
        Executa health check
        
        Returns:
            Dict com status e detalhes
        """
        raise NotImplementedError


class PostgresHealthCheck(HealthCheck):
    """Health check do PostgreSQL"""
    
    def __init__(self):
        super().__init__("postgres")
    
    def check(self) -> Dict[str, Any]:
        """Verifica saúde do PostgreSQL"""
        try:
            import psycopg2  # type: ignore
            
            conn = psycopg2.connect(
                host=os.getenv('POSTGRES_HOST', 'localhost'),
                port=int(os.getenv('POSTGRES_PORT', 5432)),
                user=os.getenv('POSTGRES_USER', 'airflow'),
                password=os.getenv('POSTGRES_PASSWORD', 'airflow'),
                database=os.getenv('POSTGRES_DB', 'airflow'),
                connect_timeout=self.timeout
            )
            
            cursor = conn.cursor()
            cursor.execute('SELECT 1')
            cursor.fetchone()
            
            cursor.close()
            conn.close()
            
            return {
                'status': 'healthy',
                'message': 'PostgreSQL is responsive',
                'response_time_ms': 0
            }
        
        except Exception as e:
            return {
                'status': 'unhealthy',
                'message': str(e),
                'error_type': type(e).__name__
            }


class AirflowHealthCheck(HealthCheck):
    """Health check do Airflow"""
    
    def __init__(self):
        super().__init__("airflow")
    
    def check(self) -> Dict[str, Any]:
        """Verifica saúde do Airflow"""
        try:
            url = f"http://{os.getenv('AIRFLOW_HOST', 'localhost')}:8080/health"
            
            start = time.time()
            response = requests.get(url, timeout=self.timeout)
            elapsed = (time.time() - start) * 1000
            
            if response.status_code == 200:
                return {
                    'status': 'healthy',
                    'message': 'Airflow webserver is responsive',
                    'response_time_ms': round(elapsed, 2)
                }
            else:
                return {
                    'status': 'unhealthy',
                    'message': f'HTTP {response.status_code}',
                    'response_time_ms': round(elapsed, 2)
                }
        
        except Exception as e:
            return {
                'status': 'unhealthy',
                'message': str(e),
                'error_type': type(e).__name__
            }


class S3HealthCheck(HealthCheck):
    """Health check do S3"""
    
    def __init__(self):
        super().__init__("s3")
    
    def check(self) -> Dict[str, Any]:
        """Verifica acesso ao S3"""
        try:
            import boto3  # type: ignore
            
            s3 = boto3.client('s3')
            bucket = os.getenv('S3_BUCKET')
            
            if not bucket:
                return {
                    'status': 'unhealthy',
                    'message': 'S3_BUCKET not configured'
                }
            
            start = time.time()
            s3.head_bucket(Bucket=bucket)
            elapsed = (time.time() - start) * 1000
            
            return {
                'status': 'healthy',
                'message': f'S3 bucket {bucket} is accessible',
                'response_time_ms': round(elapsed, 2)
            }
        
        except Exception as e:
            return {
                'status': 'unhealthy',
                'message': str(e),
                'error_type': type(e).__name__
            }


class RedshiftHealthCheck(HealthCheck):
    """Health check do Redshift"""
    
    def __init__(self):
        super().__init__("redshift")
    
    def check(self) -> Dict[str, Any]:
        """Verifica conexão com Redshift"""
        try:
            import redshift_connector  # type: ignore
            
            conn = redshift_connector.connect(
                host=os.getenv('REDSHIFT_HOST'),
                port=int(os.getenv('REDSHIFT_PORT', 5439)),
                database=os.getenv('REDSHIFT_DB'),
                user=os.getenv('REDSHIFT_USER'),
                password=os.getenv('REDSHIFT_PASSWORD'),
                timeout=self.timeout
            )
            
            cursor = conn.cursor()
            cursor.execute('SELECT 1')
            cursor.fetchone()
            
            cursor.close()
            conn.close()
            
            return {
                'status': 'healthy',
                'message': 'Redshift is responsive'
            }
        
        except Exception as e:
            return {
                'status': 'unhealthy',
                'message': str(e),
                'error_type': type(e).__name__
            }


class SystemResourcesCheck(HealthCheck):
    """Health check de recursos do sistema"""
    
    def __init__(self):
        super().__init__("system_resources")
    
    def check(self) -> Dict[str, Any]:
        """Verifica recursos do sistema"""
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            status = 'healthy'
            warnings = []
            
            # Thresholds
            if cpu_percent > 80:
                status = 'degraded'
                warnings.append(f'High CPU usage: {cpu_percent}%')
            
            if memory.percent > 85:
                status = 'degraded'
                warnings.append(f'High memory usage: {memory.percent}%')
            
            if disk.percent > 90:
                status = 'degraded'
                warnings.append(f'High disk usage: {disk.percent}%')
            
            return {
                'status': status,
                'cpu_percent': cpu_percent,
                'memory_percent': memory.percent,
                'memory_available_gb': round(memory.available / (1024**3), 2),
                'disk_percent': disk.percent,
                'disk_free_gb': round(disk.free / (1024**3), 2),
                'warnings': warnings
            }
        
        except Exception as e:
            return {
                'status': 'unknown',
                'message': str(e),
                'error_type': type(e).__name__
            }


class HealthCheckManager:
    """Gerenciador de health checks"""
    
    def __init__(self):
        self.checks: List[HealthCheck] = []
        self._register_default_checks()
    
    def _register_default_checks(self):
        """Registra checks padrão"""
        self.checks = [
            PostgresHealthCheck(),
            AirflowHealthCheck(),
            S3HealthCheck(),
            RedshiftHealthCheck(),
            SystemResourcesCheck(),
        ]
    
    def add_check(self, check: HealthCheck):
        """Adiciona check customizado"""
        self.checks.append(check)
    
    def run_all_checks(self) -> Dict[str, Any]:
        """
        Executa todos os health checks
        
        Returns:
            Dict com resultados de todos os checks
        """
        results = {
            'timestamp': datetime.now().isoformat(),
            'overall_status': 'healthy',
            'checks': {}
        }
        
        for check in self.checks:
            logger.info(f"Running health check: {check.name}")
            
            try:
                check_result = check.check()
                results['checks'][check.name] = check_result
                
                # Atualiza status geral
                if check_result['status'] == 'unhealthy':
                    results['overall_status'] = 'unhealthy'
                elif check_result['status'] == 'degraded' and results['overall_status'] == 'healthy':
                    results['overall_status'] = 'degraded'
            
            except Exception as e:
                logger.error(f"Health check {check.name} failed: {e}")
                results['checks'][check.name] = {
                    'status': 'error',
                    'message': str(e),
                    'error_type': type(e).__name__
                }
                results['overall_status'] = 'unhealthy'
        
        return results
    
    def get_health_summary(self) -> str:
        """
        Retorna resumo de saúde
        
        Returns:
            String com resumo formatado
        """
        results = self.run_all_checks()
        
        summary = f"""
╔══════════════════════════════════════════════════════════════╗
║                    HEALTH CHECK SUMMARY                      ║
╠══════════════════════════════════════════════════════════════╣
║ Timestamp: {results['timestamp']}                            ║
║ Overall Status: {results['overall_status'].upper()}          ║
╠══════════════════════════════════════════════════════════════╣
"""
        
        for check_name, check_result in results['checks'].items():
            status = check_result['status']
            icon = '✓' if status == 'healthy' else '⚠' if status == 'degraded' else '✗'
            summary += f"║ {icon} {check_name:20s} : {status:15s}           ║\n"
        
        summary += "╚══════════════════════════════════════════════════════════════╝"
        
        return summary


def create_health_check_endpoint(app):
    """
    Cria endpoint de health check para Flask/FastAPI
    
    Args:
        app: Aplicação Flask ou FastAPI
    """
    manager = HealthCheckManager()
    
    @app.route('/health')
    def health():
        results = manager.run_all_checks()
        
        status_code = 200
        if results['overall_status'] == 'unhealthy':
            status_code = 503
        elif results['overall_status'] == 'degraded':
            status_code = 200  # ou 429
        
        return results, status_code


# Instância global
health_check_manager = HealthCheckManager()


if __name__ == '__main__':
    # Teste standalone
    manager = HealthCheckManager()
    print(manager.get_health_summary())
