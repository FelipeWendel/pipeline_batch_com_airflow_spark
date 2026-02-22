"""
Testes de performance e benchmarks
"""
import pytest
import time
import re
from typing import List
import json


class TestPerformanceBenchmarks:
    """Benchmarks de performance"""
    
    @pytest.fixture
    def sample_log_lines(self) -> List[str]:
        """Gera linhas de log de exemplo"""
        return [
            f'192.168.1.{i % 255} - user-{i} [{time.strftime("%d/%b/%Y:%H:%M:%S +0000")}] "GET /api/endpoint HTTP/1.1" 200 {i*10} "-" "Mozilla/5.0" "session-{i}"'
            for i in range(10000)
        ]
    
    @pytest.mark.performance
    def test_log_parsing_performance(self, sample_log_lines, benchmark):
        """Benchmark de parsing de logs"""
        from config.settings import LOG_PATTERN
        
        def parse_logs():
            results = []
            for line in sample_log_lines[:1000]:  # 1000 linhas
                match = re.search(LOG_PATTERN, line)
                if match:
                    results.append(match.groups())
            return results
        
        # Benchmark
        result = benchmark(parse_logs)
        
        # Deve processar 1000 linhas
        assert len(result) >= 900  # Permitir algumas falhas
    
    @pytest.mark.performance
    def test_data_validation_performance(self, benchmark):
        """Benchmark de validação de dados"""
        from config.security import validate_input
        
        test_inputs = [
            f"SELECT * FROM table WHERE id = {i}"
            for i in range(1000)
        ]
        
        def validate_all():
            return [validate_input(inp, 'sql') for inp in test_inputs]
        
        result = benchmark(validate_all)
        assert len(result) == 1000
    
    @pytest.mark.performance
    def test_json_serialization_performance(self, benchmark):
        """Benchmark de serialização JSON"""
        
        data = {
            'timestamp': time.time(),
            'metrics': [
                {'name': f'metric_{i}', 'value': i * 1.5}
                for i in range(1000)
            ]
        }
        
        def serialize():
            return json.dumps(data)
        
        result = benchmark(serialize)
        assert len(result) > 0
    
    @pytest.mark.performance
    def test_metric_collection_overhead(self, benchmark):
        """Testa overhead de coleta de métricas"""
        from config.observability import metrics_collector
        
        def collect_metrics():
            for i in range(100):
                metrics_collector.record(
                    'test_metric',
                    float(i),
                    tags={'type': 'test', 'iteration': str(i)}
                )
        
        benchmark(collect_metrics)


class TestLoadTests:
    """Testes de carga"""
    
    @pytest.mark.slow
    def test_concurrent_health_checks(self):
        """Testa múltiplos health checks concorrentes"""
        from concurrent.futures import ThreadPoolExecutor
        from config.health_checks import SystemResourcesCheck
        
        check = SystemResourcesCheck()
        
        def run_check():
            return check.check()
        
        # 10 checks concorrentes
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(run_check) for _ in range(10)]
            results = [f.result() for f in futures]
        
        # Todos devem completar
        assert len(results) == 10
        # Todos devem ter status
        assert all('status' in r for r in results)
    
    @pytest.mark.slow
    def test_alert_throughput(self):
        """Testa throughput do sistema de alertas"""
        from config.alerts import AlertManager
        from unittest.mock import Mock
        
        manager = AlertManager()
        
        # Mock channel
        mock_channel = Mock()
        mock_channel.send.return_value = True
        manager.add_channel(mock_channel)
        
        # Enviar 100 alertas
        start = time.time()
        for i in range(100):
            manager.send_alert(f'Alert {i}', f'Message {i}', 'INFO')
        elapsed = time.time() - start
        
        # Deve completar em menos de 5 segundos
        assert elapsed < 5.0
        # Deve ter chamado send 100 vezes
        assert mock_channel.send.call_count == 100


class TestMemoryUsage:
    """Testes de uso de memória"""
    
    @pytest.mark.performance
    def test_metrics_memory_growth(self):
        """Testa crescimento de memória na coleta de métricas"""
        import sys
        from config.observability import MetricsCollector
        
        collector = MetricsCollector()
        
        # Tamanho inicial
        initial_size = sys.getsizeof(collector.metrics)
        
        # Adicionar 1000 métricas
        for i in range(1000):
            collector.record('test_metric', float(i))
        
        # Tamanho final
        final_size = sys.getsizeof(collector.metrics)
        
        # Crescimento deve ser proporcional
        growth = final_size - initial_size
        
        # Não deve crescer exponencialmente (< 1MB para 1000 métricas)
        assert growth < 1_000_000


class TestScalability:
    """Testes de escalabilidade"""
    
    @pytest.mark.slow
    def test_large_dataset_handling(self):
        """Testa manipulação de datasets grandes"""
        # Simula processamento de 10k registros
        records = [
            {
                'id': i,
                'timestamp': time.time(),
                'value': i * 1.5,
                'status': 'success' if i % 2 == 0 else 'failure'
            }
            for i in range(10000)
        ]
        
        # Processamento
        start = time.time()
        
        # Filtrar sucessos
        successes = [r for r in records if r['status'] == 'success']
        
        # Calcular média
        avg = sum(r['value'] for r in successes) / len(successes)
        
        elapsed = time.time() - start
        
        # Deve processar em menos de 1 segundo
        assert elapsed < 1.0
        assert avg > 0
        assert len(successes) == 5000


if __name__ == '__main__':
    pytest.main([__file__, '-v', '-m', 'performance'])
