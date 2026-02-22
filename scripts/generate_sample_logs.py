"""
Script para gerar logs de exemplo para testar o pipeline
"""
import random
import argparse
from datetime import datetime, timedelta
from pathlib import Path


# Configurações
USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Safari/537.36',
    'Mozilla/5.0 (X11; Linux x86_64) Chrome/91.0.4472.124',
    'Mozilla/5.0 (iPhone; CPU iPhone OS 14_6 like Mac OS X) Safari/604.1',
]

RESOURCES = [
    '/api/users', '/api/products', '/api/orders', '/api/auth/login',
    '/api/auth/logout', '/api/search', '/api/cart', '/api/checkout',
    '/static/css/main.css', '/static/js/app.js', '/images/logo.png',
    '/dashboard', '/profile', '/settings', '/admin/users',
]

METHODS = ['GET', 'POST', 'PUT', 'DELETE']

STATUS_CODES = [200, 201, 204, 301, 302, 400, 401, 403, 404, 500, 502, 503]

def generate_ip():
    """Gera IP aleatório"""
    return f"{random.randint(1, 255)}.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 255)}"


def generate_log_line(timestamp):
    """Gera uma linha de log no formato Apache"""
    ip = generate_ip()
    user_id = f"user-{random.randint(1000, 9999)}" if random.random() > 0.3 else "-"
    method = random.choice(METHODS)
    resource = random.choice(RESOURCES)
    protocol = "HTTP/1.1"
    status = random.choice(STATUS_CODES)
    size = random.randint(100, 50000) if status == 200 else random.randint(0, 1000)
    referer = random.choice(['-', 'https://example.com', 'https://google.com'])
    user_agent = random.choice(USER_AGENTS)
    session_id = f"session-user-{random.randint(1000, 9999)}-{random.randint(1000, 9999)}"
    
    timestamp_str = timestamp.strftime('%d/%b/%Y:%H:%M:%S +0000')
    
    return f'{ip} - {user_id} [{timestamp_str}] "{method} {resource} {protocol}" {status} {size} "{referer}" "{user_agent}" "{session_id}"\n'


def main():
    parser = argparse.ArgumentParser(description='Gera logs de exemplo')
    parser.add_argument('--output-path', required=True, help='Diretório de saída')
    parser.add_argument('--num-lines', type=int, default=10000, help='Número de linhas')
    parser.add_argument('--start-date', default='2026-02-20', help='Data inicial (YYYY-MM-DD)')
    parser.add_argument('--hours', type=int, default=24, help='Período em horas')
    
    args = parser.parse_args()
    
    # Cria diretório de saída
    output_dir = Path(args.output_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Gera logs
    start_time = datetime.strptime(args.start_date, '%Y-%m-%d')
    output_file = output_dir / f'access_{args.start_date}.log'
    
    print(f"Gerando {args.num_lines} linhas de log...")
    
    with open(output_file, 'w') as f:
        for i in range(args.num_lines):
            # Distribui logs ao longo do período
            offset_seconds = (args.hours * 3600 * i) / args.num_lines
            timestamp = start_time + timedelta(seconds=offset_seconds)
            
            log_line = generate_log_line(timestamp)
            f.write(log_line)
            
            if (i + 1) % 10000 == 0:
                print(f"  {i + 1} linhas geradas...")
    
    file_size_mb = output_file.stat().st_size / (1024 * 1024)
    print(f"\n✓ Logs gerados com sucesso!")
    print(f"  Arquivo: {output_file}")
    print(f"  Tamanho: {file_size_mb:.2f} MB")
    print(f"  Linhas: {args.num_lines}")


if __name__ == '__main__':
    main()
