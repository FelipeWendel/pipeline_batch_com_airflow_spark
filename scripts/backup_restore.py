"""
Script para backup e restore do pipeline
"""
import os
import sys
import argparse
import subprocess
from datetime import datetime
from pathlib import Path
import json


def backup_postgres(output_dir: str, host: str = "localhost", 
                    port: int = 5432, user: str = "airflow", 
                    database: str = "airflow"):
    """
    Faz backup do banco PostgreSQL (metadados Airflow)
    
    Args:
        output_dir: Diretório para salvar backup
        host: Host do PostgreSQL
        port: Porta do PostgreSQL
        user: Usuário do PostgreSQL
        database: Nome do database
    """
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_file = Path(output_dir) / f"airflow_metadata_{timestamp}.sql"
    
    print(f"Backing up PostgreSQL database to {backup_file}...")
    
    cmd = [
        "docker-compose", "exec", "-T", "postgres",
        "pg_dump", "-U", user, database
    ]
    
    try:
        with open(backup_file, 'w') as f:
            subprocess.run(cmd, stdout=f, check=True)
        
        print(f"✓ PostgreSQL backup completed: {backup_file}")
        return backup_file
    except subprocess.CalledProcessError as e:
        print(f"✗ Backup failed: {e}")
        return None


def restore_postgres(backup_file: str, host: str = "localhost",
                     port: int = 5432, user: str = "airflow",
                     database: str = "airflow"):
    """
    Restaura backup do PostgreSQL
    
    Args:
        backup_file: Arquivo de backup SQL
        host: Host do PostgreSQL
        port: Porta do PostgreSQL
        user: Usuário do PostgreSQL
        database: Nome do database
    """
    print(f"Restoring PostgreSQL database from {backup_file}...")
    
    cmd = [
        "docker-compose", "exec", "-T", "postgres",
        "psql", "-U", user, database
    ]
    
    try:
        with open(backup_file, 'r') as f:
            subprocess.run(cmd, stdin=f, check=True)
        
        print(f"✓ PostgreSQL restore completed")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ Restore failed: {e}")
        return False


def backup_dags(output_dir: str, dags_dir: str = "./dags"):
    """
    Faz backup dos arquivos DAG
    
    Args:
        output_dir: Diretório para salvar backup
        dags_dir: Diretório com DAGs
    """
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_file = Path(output_dir) / f"dags_backup_{timestamp}.tar.gz"
    
    print(f"Backing up DAGs to {backup_file}...")
    
    cmd = ["tar", "-czf", str(backup_file), dags_dir]
    
    try:
        subprocess.run(cmd, check=True)
        print(f"✓ DAGs backup completed: {backup_file}")
        return backup_file
    except subprocess.CalledProcessError as e:
        print(f"✗ Backup failed: {e}")
        return None


def backup_scripts(output_dir: str, scripts_dir: str = "./scripts"):
    """
    Faz backup dos scripts PySpark
    
    Args:
        output_dir: Diretório para salvar backup
        scripts_dir: Diretório com scripts
    """
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_file = Path(output_dir) / f"scripts_backup_{timestamp}.tar.gz"
    
    print(f"Backing up scripts to {backup_file}...")
    
    cmd = ["tar", "-czf", str(backup_file), scripts_dir]
    
    try:
        subprocess.run(cmd, check=True)
        print(f"✓ Scripts backup completed: {backup_file}")
        return backup_file
    except subprocess.CalledProcessError as e:
        print(f"✗ Backup failed: {e}")
        return None


def backup_config(output_dir: str, config_dir: str = "./config"):
    """
    Faz backup das configurações
    
    Args:
        output_dir: Diretório para salvar backup
        config_dir: Diretório com configurações
    """
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_file = Path(output_dir) / f"config_backup_{timestamp}.tar.gz"
    
    print(f"Backing up config to {backup_file}...")
    
    cmd = ["tar", "-czf", str(backup_file), config_dir]
    
    try:
        subprocess.run(cmd, check=True)
        print(f"✓ Config backup completed: {backup_file}")
        return backup_file
    except subprocess.CalledProcessError as e:
        print(f"✗ Backup failed: {e}")
        return None


def full_backup(output_dir: str = "./backups"):
    """
    Faz backup completo do pipeline
    
    Args:
        output_dir: Diretório para salvar backups
    """
    # Cria diretório de backup
    backup_dir = Path(output_dir)
    backup_dir.mkdir(exist_ok=True)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    session_dir = backup_dir / f"full_backup_{timestamp}"
    session_dir.mkdir(exist_ok=True)
    
    print("="*80)
    print("FULL BACKUP - PIPELINE BATCH")
    print("="*80)
    print(f"Backup directory: {session_dir}")
    print("")
    
    manifest = {
        "timestamp": timestamp,
        "datetime": datetime.now().isoformat(),
        "files": {}
    }
    
    # Backup PostgreSQL
    pg_backup = backup_postgres(str(session_dir))
    if pg_backup:
        manifest["files"]["postgres"] = str(pg_backup)
    
    # Backup DAGs
    dags_backup = backup_dags(str(session_dir))
    if dags_backup:
        manifest["files"]["dags"] = str(dags_backup)
    
    # Backup Scripts
    scripts_backup = backup_scripts(str(session_dir))
    if scripts_backup:
        manifest["files"]["scripts"] = str(scripts_backup)
    
    # Backup Config
    config_backup = backup_config(str(session_dir))
    if config_backup:
        manifest["files"]["config"] = str(config_backup)
    
    # Salva manifest
    manifest_file = session_dir / "manifest.json"
    with open(manifest_file, 'w') as f:
        json.dump(manifest, f, indent=2)
    
    print("")
    print("="*80)
    print("BACKUP COMPLETED")
    print("="*80)
    print(f"Manifest: {manifest_file}")
    print("")
    
    return session_dir


def list_backups(backup_dir: str = "./backups"):
    """
    Lista backups disponíveis
    
    Args:
        backup_dir: Diretório com backups
    """
    backup_path = Path(backup_dir)
    
    if not backup_path.exists():
        print("No backups found")
        return
    
    backups = sorted([d for d in backup_path.iterdir() if d.is_dir()], reverse=True)
    
    print("="*80)
    print("AVAILABLE BACKUPS")
    print("="*80)
    
    for backup in backups:
        manifest_file = backup / "manifest.json"
        if manifest_file.exists():
            with open(manifest_file, 'r') as f:
                manifest = json.load(f)
            
            print(f"\n📦 {backup.name}")
            print(f"   Date: {manifest.get('datetime', 'unknown')}")
            print(f"   Files:")
            for file_type, file_path in manifest.get('files', {}).items():
                print(f"      - {file_type}: {Path(file_path).name}")
    
    print("")


def main():
    """Função principal"""
    parser = argparse.ArgumentParser(description='Backup and Restore Pipeline')
    parser.add_argument('action', choices=['backup', 'restore', 'list'],
                       help='Action to perform')
    parser.add_argument('--output-dir', default='./backups',
                       help='Backup directory (default: ./backups)')
    parser.add_argument('--backup-file', help='Backup file for restore')
    
    args = parser.parse_args()
    
    if args.action == 'backup':
        full_backup(args.output_dir)
    
    elif args.action == 'list':
        list_backups(args.output_dir)
    
    elif args.action == 'restore':
        if not args.backup_file:
            print("Error: --backup-file required for restore")
            sys.exit(1)
        
        restore_postgres(args.backup_file)
    
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
