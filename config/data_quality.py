"""
Validações de qualidade de dados para o pipeline
"""
from typing import Dict, Any, List, Tuple
import logging

logger = logging.getLogger(__name__)


class DataQualityCheck:
    """Classe base para checks de qualidade"""
    
    def __init__(self, name: str, threshold: float = 1.0):
        self.name = name
        self.threshold = threshold
    
    def check(self, df) -> Tuple[bool, Dict[str, Any]]:
        """
        Executa o check de qualidade
        
        Returns:
            Tuple[bool, dict]: (passou, métricas)
        """
        raise NotImplementedError


class NullCheck(DataQualityCheck):
    """Verifica percentual de nulos em colunas"""
    
    def __init__(self, columns: List[str], max_null_pct: float = 5.0):
        super().__init__("NullCheck", max_null_pct)
        self.columns = columns
    
    def check(self, df) -> Tuple[bool, Dict[str, Any]]:
        """Verifica nulos em colunas especificadas"""
        total_rows = df.count()
        results = {}
        passed = True
        
        for col in self.columns:
            null_count = df.filter(df[col].isNull()).count()
            null_pct = (null_count / total_rows) * 100 if total_rows > 0 else 0
            
            results[col] = {
                "null_count": null_count,
                "null_pct": round(null_pct, 2),
                "passed": null_pct <= self.threshold
            }
            
            if null_pct > self.threshold:
                passed = False
                logger.warning(
                    f"Column '{col}' has {null_pct:.2f}% nulls "
                    f"(threshold: {self.threshold}%)"
                )
        
        return passed, results


class DuplicateCheck(DataQualityCheck):
    """Verifica duplicatas"""
    
    def __init__(self, columns: List[str], max_duplicate_pct: float = 1.0):
        super().__init__("DuplicateCheck", max_duplicate_pct)
        self.columns = columns
    
    def check(self, df) -> Tuple[bool, Dict[str, Any]]:
        """Verifica registros duplicados"""
        total_rows = df.count()
        distinct_rows = df.select(self.columns).distinct().count()
        duplicate_count = total_rows - distinct_rows
        duplicate_pct = (duplicate_count / total_rows) * 100 if total_rows > 0 else 0
        
        passed = duplicate_pct <= self.threshold
        
        results = {
            "total_rows": total_rows,
            "distinct_rows": distinct_rows,
            "duplicate_count": duplicate_count,
            "duplicate_pct": round(duplicate_pct, 2),
            "passed": passed
        }
        
        if not passed:
            logger.warning(
                f"Found {duplicate_pct:.2f}% duplicates "
                f"(threshold: {self.threshold}%)"
            )
        
        return passed, results


class RangeCheck(DataQualityCheck):
    """Verifica se valores estão dentro de um range"""
    
    def __init__(self, column: str, min_value: Any = None, max_value: Any = None):
        super().__init__("RangeCheck")
        self.column = column
        self.min_value = min_value
        self.max_value = max_value
    
    def check(self, df) -> Tuple[bool, Dict[str, Any]]:
        """Verifica valores fora do range"""
        from pyspark.sql.functions import col, min as spark_min, max as spark_max
        
        total_rows = df.count()
        out_of_range = 0
        
        # Filtra valores fora do range
        filtered_df = df
        if self.min_value is not None:
            filtered_df = filtered_df.filter(col(self.column) >= self.min_value)
        if self.max_value is not None:
            filtered_df = filtered_df.filter(col(self.column) <= self.max_value)
        
        valid_rows = filtered_df.count()
        out_of_range = total_rows - valid_rows
        out_of_range_pct = (out_of_range / total_rows) * 100 if total_rows > 0 else 0
        
        # Obtém min/max reais
        stats = df.agg(
            spark_min(self.column).alias('min'),
            spark_max(self.column).alias('max')
        ).collect()[0]
        
        passed = out_of_range == 0
        
        results = {
            "column": self.column,
            "expected_min": self.min_value,
            "expected_max": self.max_value,
            "actual_min": stats['min'],
            "actual_max": stats['max'],
            "out_of_range_count": out_of_range,
            "out_of_range_pct": round(out_of_range_pct, 2),
            "passed": passed
        }
        
        if not passed:
            logger.warning(
                f"Column '{self.column}' has {out_of_range} values out of range "
                f"[{self.min_value}, {self.max_value}]"
            )
        
        return passed, results


class SchemaCheck(DataQualityCheck):
    """Verifica schema do DataFrame"""
    
    def __init__(self, expected_columns: List[str]):
        super().__init__("SchemaCheck")
        self.expected_columns = set(expected_columns)
    
    def check(self, df) -> Tuple[bool, Dict[str, Any]]:
        """Verifica se schema está correto"""
        actual_columns = set(df.columns)
        
        missing = self.expected_columns - actual_columns
        extra = actual_columns - self.expected_columns
        
        passed = len(missing) == 0 and len(extra) == 0
        
        results = {
            "expected_columns": sorted(list(self.expected_columns)),
            "actual_columns": sorted(list(actual_columns)),
            "missing_columns": sorted(list(missing)),
            "extra_columns": sorted(list(extra)),
            "passed": passed
        }
        
        if not passed:
            if missing:
                logger.error(f"Missing columns: {missing}")
            if extra:
                logger.warning(f"Extra columns: {extra}")
        
        return passed, results


class DataQualityValidator:
    """Orquestrador de checks de qualidade"""
    
    def __init__(self, checks: List[DataQualityCheck]):
        self.checks = checks
    
    def validate(self, df, fail_on_error: bool = True) -> Dict[str, Any]:
        """
        Executa todos os checks
        
        Args:
            df: DataFrame PySpark
            fail_on_error: Lança exceção se algum check falhar
        
        Returns:
            Dicionário com resultados de todos os checks
        """
        results = {
            "total_checks": len(self.checks),
            "passed_checks": 0,
            "failed_checks": 0,
            "checks": {}
        }
        
        logger.info(f"Running {len(self.checks)} data quality checks...")
        
        for check in self.checks:
            logger.info(f"Executing: {check.name}")
            passed, check_results = check.check(df)
            
            results["checks"][check.name] = {
                "passed": passed,
                "results": check_results
            }
            
            if passed:
                results["passed_checks"] += 1
                logger.info(f"✓ {check.name} passed")
            else:
                results["failed_checks"] += 1
                logger.error(f"✗ {check.name} failed")
        
        results["all_passed"] = results["failed_checks"] == 0
        
        # Log sumário
        logger.info("="*80)
        logger.info("DATA QUALITY VALIDATION SUMMARY")
        logger.info("="*80)
        logger.info(f"Total Checks: {results['total_checks']}")
        logger.info(f"Passed: {results['passed_checks']}")
        logger.info(f"Failed: {results['failed_checks']}")
        logger.info("="*80)
        
        if not results["all_passed"] and fail_on_error:
            raise ValueError(
                f"Data quality validation failed: "
                f"{results['failed_checks']} check(s) failed"
            )
        
        return results


# Exemplo de uso
def create_default_validator():
    """Cria validator com checks padrão para logs"""
    checks = [
        SchemaCheck([
            'timestamp', 'user_id', 'action', 'resource', 
            'status_code', 'response_size', 'ip_address'
        ]),
        NullCheck(['timestamp', 'ip_address'], max_null_pct=1.0),
        RangeCheck('status_code', min_value=100, max_value=599),
        RangeCheck('response_size', min_value=0, max_value=100000000),
        DuplicateCheck(['timestamp', 'ip_address', 'session_id'], max_duplicate_pct=0.1),
    ]
    
    return DataQualityValidator(checks)
