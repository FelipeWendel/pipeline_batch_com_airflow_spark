"""
Logging estruturado e observabilidade
"""
import logging
import json
import sys
from datetime import datetime
from typing import Any, Dict, Optional
from pythonjsonlogger import jsonlogger  # type: ignore


class StructuredLogger:
    """Logger estruturado com contexto"""
    
    def __init__(self, name: str, level: int = logging.INFO):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(level)
        self.context: Dict[str, Any] = {}
        
        # Remove handlers existentes
        self.logger.handlers = []
        
        # Handler para stdout (JSON)
        stdout_handler = logging.StreamHandler(sys.stdout)
        formatter = jsonlogger.JsonFormatter(
            '%(timestamp)s %(level)s %(name)s %(message)s %(context)s'
        )
        stdout_handler.setFormatter(formatter)
        self.logger.addHandler(stdout_handler)
    
    def set_context(self, **kwargs):
        """Define contexto para todos os logs"""
        self.context.update(kwargs)
    
    def clear_context(self):
        """Limpa contexto"""
        self.context = {}
    
    def _log(self, level: str, message: str, **kwargs):
        """Log interno com contexto"""
        log_data = {
            'timestamp': datetime.now().isoformat(),
            'message': message,
            'context': {**self.context, **kwargs}
        }
        
        log_func = getattr(self.logger, level)
        log_func(json.dumps(log_data))
    
    def info(self, message: str, **kwargs):
        """Log INFO"""
        self._log('info', message, **kwargs)
    
    def warning(self, message: str, **kwargs):
        """Log WARNING"""
        self._log('warning', message, **kwargs)
    
    def error(self, message: str, **kwargs):
        """Log ERROR"""
        self._log('error', message, **kwargs)
    
    def debug(self, message: str, **kwargs):
        """Log DEBUG"""
        self._log('debug', message, **kwargs)


class MetricsCollector:
    """Coletor de métricas customizadas"""
    
    def __init__(self):
        self.metrics: Dict[str, list] = {}
    
    def record(self, metric_name: str, value: float, 
               tags: Optional[Dict[str, str]] = None):
        """
        Registra métrica
        
        Args:
            metric_name: Nome da métrica
            value: Valor
            tags: Tags adicionais
        """
        if metric_name not in self.metrics:
            self.metrics[metric_name] = []
        
        self.metrics[metric_name].append({
            'timestamp': datetime.now().isoformat(),
            'value': value,
            'tags': tags or {}
        })
    
    def get_metric(self, metric_name: str) -> list:
        """Retorna valores de uma métrica"""
        return self.metrics.get(metric_name, [])
    
    def get_summary(self, metric_name: str) -> Dict[str, float]:
        """Retorna sumário estatístico de uma métrica"""
        values = [m['value'] for m in self.get_metric(metric_name)]
        
        if not values:
            return {}
        
        return {
            'count': len(values),
            'min': min(values),
            'max': max(values),
            'avg': sum(values) / len(values),
            'sum': sum(values)
        }
    
    def export_prometheus(self) -> str:
        """Exporta métricas no formato Prometheus"""
        lines = []
        
        for metric_name, records in self.metrics.items():
            # Help text
            lines.append(f'# HELP {metric_name} Custom metric from pipeline')
            lines.append(f'# TYPE {metric_name} gauge')
            
            # Valores
            for record in records:
                tags_str = ','.join([
                    f'{k}="{v}"' 
                    for k, v in record['tags'].items()
                ])
                
                if tags_str:
                    lines.append(f'{metric_name}{{{tags_str}}} {record["value"]}')
                else:
                    lines.append(f'{metric_name} {record["value"]}')
        
        return '\n'.join(lines)


class PerformanceMonitor:
    """Monitor de performance"""
    
    def __init__(self):
        self.metrics = MetricsCollector()
        self.logger = StructuredLogger('performance')
    
    def track_duration(self, operation: str):
        """Decorator para tracking de duração"""
        import time
        from functools import wraps
        
        def decorator(func):
            @wraps(func)
            def wrapper(*args, **kwargs):
                start = time.time()
                
                try:
                    result = func(*args, **kwargs)
                    duration = time.time() - start
                    
                    self.metrics.record(
                        f'{operation}_duration_seconds',
                        duration,
                        tags={'status': 'success', 'operation': operation}
                    )
                    
                    self.logger.info(
                        f'{operation} completed',
                        duration_seconds=duration,
                        status='success'
                    )
                    
                    return result
                
                except Exception as e:
                    duration = time.time() - start
                    
                    self.metrics.record(
                        f'{operation}_duration_seconds',
                        duration,
                        tags={'status': 'failure', 'operation': operation}
                    )
                    
                    self.logger.error(
                        f'{operation} failed',
                        duration_seconds=duration,
                        status='failure',
                        error=str(e)
                    )
                    
                    raise
            
            return wrapper
        return decorator


# Instâncias globais
structured_logger = StructuredLogger('pipeline')
metrics_collector = MetricsCollector()
performance_monitor = PerformanceMonitor()


# Funções de conveniência
def log_info(message: str, **kwargs):
    """Log INFO estruturado"""
    structured_logger.info(message, **kwargs)


def log_error(message: str, **kwargs):
    """Log ERROR estruturado"""
    structured_logger.error(message, **kwargs)


def record_metric(name: str, value: float, **tags):
    """Registra métrica"""
    metrics_collector.record(name, value, tags)
