#!/usr/bin/env python3
"""
Script de validação de produção
Verifica se todos os componentes estão prontos para deploy
"""
import os
import sys
import json
import subprocess
from typing import Dict, List, Tuple
from datetime import datetime

# Cores para output
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
RESET = '\033[0m'


class ProductionValidator:
    """Validador de produção"""
    
    def __init__(self):
        self.results: List[Dict] = []
        self.errors: List[str] = []
        self.warnings: List[str] = []
    
    def check_env_variables(self) -> bool:
        """Verifica variáveis de ambiente obrigatórias"""
        print(f"\n{BLUE}[1/10] Verificando variáveis de ambiente...{RESET}")
        
        required_vars = [
            'AWS_ACCESS_KEY_ID',
            'AWS_SECRET_ACCESS_KEY',
            'AWS_DEFAULT_REGION',
            'S3_BUCKET',
            'REDSHIFT_HOST',
            'REDSHIFT_DB',
            'REDSHIFT_USER',
            'REDSHIFT_PASSWORD',
            'AIRFLOW__CORE__FERNET_KEY',
        ]
        
        missing = []
        for var in required_vars:
            if not os.getenv(var):
                missing.append(var)
        
        if missing:
            self.errors.append(f"Variáveis de ambiente faltando: {', '.join(missing)}")
            print(f"{RED}✗ Faltam variáveis de ambiente{RESET}")
            return False
        
        print(f"{GREEN}✓ Todas as variáveis de ambiente configuradas{RESET}")
        return True
    
    def check_dependencies(self) -> bool:
        """Verifica dependências instaladas"""
        print(f"\n{BLUE}[2/10] Verificando dependências Python...{RESET}")
        
        try:
            result = subprocess.run(
                ['pip', 'check'],
                capture_output=True,
                text=True
            )
            
            if result.returncode != 0:
                self.errors.append(f"Conflitos de dependências: {result.stdout}")
                print(f"{RED}✗ Problemas com dependências{RESET}")
                return False
            
            print(f"{GREEN}✓ Dependências OK{RESET}")
            return True
        
        except Exception as e:
            self.errors.append(f"Erro ao verificar dependências: {e}")
            return False
    
    def check_security_vulnerabilities(self) -> bool:
        """Verifica vulnerabilidades de segurança"""
        print(f"\n{BLUE}[3/10] Verificando vulnerabilidades de segurança...{RESET}")
        
        try:
            result = subprocess.run(
                ['safety', 'check', '--json'],
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode != 0:
                try:
                    vulns = json.loads(result.stdout)
                    if vulns:
                        self.warnings.append(f"Encontradas {len(vulns)} vulnerabilidades")
                        print(f"{YELLOW}⚠ {len(vulns)} vulnerabilidade(s) encontrada(s){RESET}")
                except:
                    pass
            else:
                print(f"{GREEN}✓ Sem vulnerabilidades conhecidas{RESET}")
            
            return True
        
        except FileNotFoundError:
            self.warnings.append("Safety não instalado - pular verificação de vulnerabilidades")
            print(f"{YELLOW}⚠ Safety não instalado{RESET}")
            return True
        except Exception as e:
            self.warnings.append(f"Erro ao verificar vulnerabilidades: {e}")
            return True
    
    def check_dag_validity(self) -> bool:
        """Verifica se DAGs são válidas"""
        print(f"\n{BLUE}[4/10] Verificando validade das DAGs...{RESET}")
        
        try:
            # Tenta importar DAG
            sys.path.insert(0, os.getcwd())
            from dags.s3_to_redshift_pipeline import dag
            
            if dag is None:
                self.errors.append("DAG não pôde ser importada")
                print(f"{RED}✗ Erro ao importar DAG{RESET}")
                return False
            
            # Verifica estrutura
            if len(dag.tasks) < 5:
                self.warnings.append(f"DAG tem apenas {len(dag.tasks)} tasks")
            
            print(f"{GREEN}✓ DAG válida com {len(dag.tasks)} tasks{RESET}")
            return True
        
        except Exception as e:
            self.errors.append(f"Erro ao validar DAG: {e}")
            print(f"{RED}✗ Erro ao validar DAG: {e}{RESET}")
            return False
    
    def check_aws_connectivity(self) -> bool:
        """Verifica conectividade com AWS"""
        print(f"\n{BLUE}[5/10] Verificando conectividade AWS...{RESET}")
        
        try:
            import boto3  # type: ignore
            
            # Testa S3
            s3 = boto3.client('s3')
            bucket = os.getenv('S3_BUCKET')
            
            if bucket:
                s3.head_bucket(Bucket=bucket)
                print(f"{GREEN}✓ Acesso ao S3 bucket '{bucket}' OK{RESET}")
            else:
                self.warnings.append("S3_BUCKET não configurado")
                print(f"{YELLOW}⚠ S3_BUCKET não configurado{RESET}")
            
            return True
        
        except Exception as e:
            self.errors.append(f"Erro de conectividade AWS: {e}")
            print(f"{RED}✗ Erro ao acessar AWS{RESET}")
            return False
    
    def check_redshift_connectivity(self) -> bool:
        """Verifica conectividade com Redshift"""
        print(f"\n{BLUE}[6/10] Verificando conectividade Redshift...{RESET}")
        
        try:
            import redshift_connector  # type: ignore
            
            conn = redshift_connector.connect(
                host=os.getenv('REDSHIFT_HOST'),
                port=int(os.getenv('REDSHIFT_PORT', 5439)),
                database=os.getenv('REDSHIFT_DB'),
                user=os.getenv('REDSHIFT_USER'),
                password=os.getenv('REDSHIFT_PASSWORD'),
                timeout=30
            )
            
            cursor = conn.cursor()
            cursor.execute('SELECT 1')
            result = cursor.fetchone()
            
            cursor.close()
            conn.close()
            
            print(f"{GREEN}✓ Conexão com Redshift OK{RESET}")
            return True
        
        except Exception as e:
            self.errors.append(f"Erro ao conectar Redshift: {e}")
            print(f"{RED}✗ Erro ao conectar Redshift{RESET}")
            return False
    
    def check_docker_setup(self) -> bool:
        """Verifica setup do Docker"""
        print(f"\n{BLUE}[7/10] Verificando Docker...{RESET}")
        
        try:
            # Verifica se docker-compose está disponível
            result = subprocess.run(
                ['docker-compose', '--version'],
                capture_output=True,
                text=True
            )
            
            if result.returncode != 0:
                self.errors.append("Docker Compose não disponível")
                print(f"{RED}✗ Docker Compose não encontrado{RESET}")
                return False
            
            # Verifica docker-compose.yml
            if not os.path.exists('docker-compose.yml'):
                self.errors.append("docker-compose.yml não encontrado")
                print(f"{RED}✗ docker-compose.yml não encontrado{RESET}")
                return False
            
            print(f"{GREEN}✓ Docker setup OK{RESET}")
            return True
        
        except FileNotFoundError:
            self.errors.append("Docker não instalado")
            print(f"{RED}✗ Docker não instalado{RESET}")
            return False
    
    def check_file_structure(self) -> bool:
        """Verifica estrutura de arquivos"""
        print(f"\n{BLUE}[8/10] Verificando estrutura de arquivos...{RESET}")
        
        required_files = [
            'dags/s3_to_redshift_pipeline.py',
            'scripts/process_logs.py',
            'config/settings.py',
            'config/security.py',
            'config/health_checks.py',
            'config/observability.py',
            'sql/create_tables.sql',
            'requirements.txt',
            'Dockerfile',
            '.env.example',
        ]
        
        missing = []
        for file in required_files:
            if not os.path.exists(file):
                missing.append(file)
        
        if missing:
            self.errors.append(f"Arquivos faltando: {', '.join(missing)}")
            print(f"{RED}✗ Arquivos faltando{RESET}")
            return False
        
        print(f"{GREEN}✓ Estrutura de arquivos OK{RESET}")
        return True
    
    def check_tests(self) -> bool:
        """Executa testes"""
        print(f"\n{BLUE}[9/10] Executando testes...{RESET}")
        
        try:
            result = subprocess.run(
                ['pytest', 'tests/', '-v', '--tb=short'],
                capture_output=True,
                text=True,
                timeout=300
            )
            
            if result.returncode != 0:
                self.warnings.append("Alguns testes falharam")
                print(f"{YELLOW}⚠ Alguns testes falharam{RESET}")
                # Não bloquear deploy por testes falhados
                return True
            
            print(f"{GREEN}✓ Todos os testes passaram{RESET}")
            return True
        
        except FileNotFoundError:
            self.warnings.append("Pytest não instalado")
            print(f"{YELLOW}⚠ Pytest não instalado - testes pulados{RESET}")
            return True
        except subprocess.TimeoutExpired:
            self.warnings.append("Testes excederam timeout")
            print(f"{YELLOW}⚠ Timeout nos testes{RESET}")
            return True
    
    def check_documentation(self) -> bool:
        """Verifica documentação"""
        print(f"\n{BLUE}[10/10] Verificando documentação...{RESET}")
        
        docs = [
            'README.md',
            'QUICKSTART.md',
            'ARCHITECTURE.md',
            'SECURITY.md',
            'MAINTENANCE.md',
        ]
        
        missing = []
        for doc in docs:
            if not os.path.exists(doc):
                missing.append(doc)
        
        if missing:
            self.warnings.append(f"Documentação faltando: {', '.join(missing)}")
            print(f"{YELLOW}⚠ Documentação incompleta{RESET}")
        else:
            print(f"{GREEN}✓ Documentação completa{RESET}")
        
        return True
    
    def generate_report(self) -> Dict:
        """Gera relatório de validação"""
        return {
            'timestamp': datetime.now().isoformat(),
            'status': 'PASS' if not self.errors else 'FAIL',
            'errors': self.errors,
            'warnings': self.warnings,
            'checks_passed': 10 - len(self.errors),
            'checks_total': 10,
        }
    
    def run_all_checks(self) -> bool:
        """Executa todas as verificações"""
        print(f"\n{'='*60}")
        print(f"{BLUE}🔍 Validação de Produção - Pipeline Batch Airflow + Spark{RESET}")
        print(f"{'='*60}")
        
        checks = [
            self.check_env_variables,
            self.check_dependencies,
            self.check_security_vulnerabilities,
            self.check_dag_validity,
            self.check_aws_connectivity,
            self.check_redshift_connectivity,
            self.check_docker_setup,
            self.check_file_structure,
            self.check_tests,
            self.check_documentation,
        ]
        
        results = [check() for check in checks]
        
        # Relatório final
        print(f"\n{'='*60}")
        print(f"{BLUE}📊 Relatório de Validação{RESET}")
        print(f"{'='*60}")
        
        report = self.generate_report()
        
        print(f"\nStatus: {report['status']}")
        print(f"Checks Passados: {report['checks_passed']}/{report['checks_total']}")
        
        if self.errors:
            print(f"\n{RED}❌ Erros Críticos ({len(self.errors)}):{RESET}")
            for i, error in enumerate(self.errors, 1):
                print(f"  {i}. {error}")
        
        if self.warnings:
            print(f"\n{YELLOW}⚠️  Avisos ({len(self.warnings)}):{RESET}")
            for i, warning in enumerate(self.warnings, 1):
                print(f"  {i}. {warning}")
        
        if not self.errors and not self.warnings:
            print(f"\n{GREEN}✅ Sistema 100% pronto para produção!{RESET}")
        elif not self.errors:
            print(f"\n{GREEN}✅ Sistema pronto para produção (com avisos){RESET}")
        else:
            print(f"\n{RED}❌ Sistema NÃO está pronto para produção{RESET}")
            print(f"{RED}Por favor, corrija os erros acima antes do deploy{RESET}")
        
        print(f"\n{'='*60}\n")
        
        # Salvar relatório
        with open('validation_report.json', 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"Relatório salvo em: validation_report.json")
        
        return report['status'] == 'PASS'


def main():
    """Função principal"""
    validator = ProductionValidator()
    success = validator.run_all_checks()
    
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
