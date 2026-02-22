"""
Sistema de alertas e notificações para o pipeline
"""
import json
import requests
from typing import Dict, Any, List, Optional
from datetime import datetime
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart


class NotificationChannel:
    """Classe base para canais de notificação"""
    
    def send(self, title: str, message: str, severity: str = "INFO") -> bool:
        """Envia notificação"""
        raise NotImplementedError


class EmailNotification(NotificationChannel):
    """Notificação por Email"""
    
    def __init__(self, smtp_host: str, smtp_port: int, 
                 smtp_user: str, smtp_password: str,
                 from_email: str, to_emails: List[str]):
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.smtp_user = smtp_user
        self.smtp_password = smtp_password
        self.from_email = from_email
        self.to_emails = to_emails
    
    def send(self, title: str, message: str, severity: str = "INFO") -> bool:
        """Envia email"""
        try:
            msg = MIMEMultipart()
            msg['From'] = self.from_email
            msg['To'] = ', '.join(self.to_emails)
            msg['Subject'] = f"[{severity}] {title}"
            
            body = f"""
            <html>
            <body>
                <h2 style="color: {'red' if severity == 'ERROR' else 'orange' if severity == 'WARNING' else 'green'};">
                    {title}
                </h2>
                <p><strong>Severity:</strong> {severity}</p>
                <p><strong>Time:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                <hr>
                <div>{message}</div>
            </body>
            </html>
            """
            
            msg.attach(MIMEText(body, 'html'))
            
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)
            
            return True
        except Exception as e:
            print(f"Failed to send email: {e}")
            return False


class SlackNotification(NotificationChannel):
    """Notificação via Slack"""
    
    def __init__(self, webhook_url: str, channel: str = "#data-pipeline"):
        self.webhook_url = webhook_url
        self.channel = channel
    
    def send(self, title: str, message: str, severity: str = "INFO") -> bool:
        """Envia mensagem para Slack"""
        colors = {
            "INFO": "#36a64f",
            "WARNING": "#ff9900",
            "ERROR": "#ff0000"
        }
        
        payload = {
            "channel": self.channel,
            "username": "Pipeline Monitor",
            "icon_emoji": ":robot_face:",
            "attachments": [
                {
                    "color": colors.get(severity, "#36a64f"),
                    "title": title,
                    "text": message,
                    "footer": "Data Pipeline",
                    "footer_icon": "https://platform.slack-edge.com/img/default_application_icon.png",
                    "ts": int(datetime.now().timestamp())
                }
            ]
        }
        
        try:
            response = requests.post(
                self.webhook_url,
                json=payload,
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            return response.status_code == 200
        except Exception as e:
            print(f"Failed to send Slack notification: {e}")
            return False


class TeamsNotification(NotificationChannel):
    """Notificação via Microsoft Teams"""
    
    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url
    
    def send(self, title: str, message: str, severity: str = "INFO") -> bool:
        """Envia mensagem para Teams"""
        colors = {
            "INFO": "0078D4",
            "WARNING": "FF8C00",
            "ERROR": "D13438"
        }
        
        payload = {
            "@type": "MessageCard",
            "@context": "https://schema.org/extensions",
            "summary": title,
            "themeColor": colors.get(severity, "0078D4"),
            "title": f"{severity}: {title}",
            "sections": [
                {
                    "activityTitle": "Pipeline Batch - Airflow + Spark",
                    "activitySubtitle": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    "text": message
                }
            ]
        }
        
        try:
            response = requests.post(
                self.webhook_url,
                json=payload,
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            return response.status_code == 200
        except Exception as e:
            print(f"Failed to send Teams notification: {e}")
            return False


class PagerDutyNotification(NotificationChannel):
    """Notificação via PagerDuty"""
    
    def __init__(self, integration_key: str):
        self.integration_key = integration_key
        self.api_url = "https://events.pagerduty.com/v2/enqueue"
    
    def send(self, title: str, message: str, severity: str = "INFO") -> bool:
        """Envia evento para PagerDuty"""
        if severity != "ERROR":
            # Só envia para PagerDuty em caso de erro
            return True
        
        payload = {
            "routing_key": self.integration_key,
            "event_action": "trigger",
            "payload": {
                "summary": title,
                "severity": "error",
                "source": "pipeline-batch-airflow",
                "custom_details": {
                    "message": message,
                    "timestamp": datetime.now().isoformat()
                }
            }
        }
        
        try:
            response = requests.post(
                self.api_url,
                json=payload,
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            return response.status_code == 202
        except Exception as e:
            print(f"Failed to send PagerDuty notification: {e}")
            return False


class AlertManager:
    """Gerenciador centralizado de alertas"""
    
    def __init__(self):
        self.channels: List[NotificationChannel] = []
    
    def add_channel(self, channel: NotificationChannel):
        """Adiciona canal de notificação"""
        self.channels.append(channel)
    
    def send_alert(self, title: str, message: str, 
                   severity: str = "INFO",
                   metadata: Optional[Dict[str, Any]] = None) -> Dict[str, bool]:
        """
        Envia alerta para todos os canais configurados
        
        Args:
            title: Título do alerta
            message: Mensagem do alerta
            severity: INFO, WARNING, ERROR
            metadata: Dados adicionais
        
        Returns:
            Dicionário com status de envio por canal
        """
        results = {}
        
        # Enriquece mensagem com metadata
        if metadata:
            message += f"\n\n**Metadata:**\n```json\n{json.dumps(metadata, indent=2)}\n```"
        
        for i, channel in enumerate(self.channels):
            channel_name = channel.__class__.__name__
            try:
                success = channel.send(title, message, severity)
                results[f"{channel_name}_{i}"] = success
            except Exception as e:
                print(f"Error sending to {channel_name}: {e}")
                results[f"{channel_name}_{i}"] = False
        
        return results
    
    def dag_failure_alert(self, dag_id: str, run_id: str, error: str):
        """Alerta de falha de DAG"""
        title = f"DAG Failure: {dag_id}"
        message = f"""
        **DAG ID:** {dag_id}
        **Run ID:** {run_id}
        **Error:** {error}
        
        Por favor, investigue e corrija o problema.
        """
        
        metadata = {
            "dag_id": dag_id,
            "run_id": run_id,
            "error": error,
            "timestamp": datetime.now().isoformat()
        }
        
        return self.send_alert(title, message, "ERROR", metadata)
    
    def task_failure_alert(self, dag_id: str, task_id: str, error: str):
        """Alerta de falha de task"""
        title = f"Task Failure: {dag_id}.{task_id}"
        message = f"""
        **DAG ID:** {dag_id}
        **Task ID:** {task_id}
        **Error:** {error}
        
        A task falhou após todas as tentativas de retry.
        """
        
        metadata = {
            "dag_id": dag_id,
            "task_id": task_id,
            "error": error,
            "timestamp": datetime.now().isoformat()
        }
        
        return self.send_alert(title, message, "ERROR", metadata)
    
    def sla_miss_alert(self, dag_id: str, task_id: str, expected: int, actual: int):
        """Alerta de SLA não cumprido"""
        title = f"SLA Miss: {dag_id}.{task_id}"
        message = f"""
        **DAG ID:** {dag_id}
        **Task ID:** {task_id}
        **Expected Duration:** {expected} minutes
        **Actual Duration:** {actual} minutes
        
        A task excedeu o SLA definido.
        """
        
        metadata = {
            "dag_id": dag_id,
            "task_id": task_id,
            "expected_minutes": expected,
            "actual_minutes": actual,
            "timestamp": datetime.now().isoformat()
        }
        
        return self.send_alert(title, message, "WARNING", metadata)
    
    def data_quality_alert(self, check_name: str, details: Dict[str, Any]):
        """Alerta de qualidade de dados"""
        title = f"Data Quality Issue: {check_name}"
        message = f"""
        **Check:** {check_name}
        **Status:** Failed
        
        Um check de qualidade de dados falhou. Verifique os dados antes de prosseguir.
        """
        
        return self.send_alert(title, message, "WARNING", details)
    
    def pipeline_success_alert(self, dag_id: str, run_id: str, duration: int, 
                              records_processed: int):
        """Alerta de sucesso do pipeline"""
        title = f"Pipeline Success: {dag_id}"
        message = f"""
        **DAG ID:** {dag_id}
        **Run ID:** {run_id}
        **Duration:** {duration} minutes
        **Records Processed:** {records_processed:,}
        
        Pipeline executado com sucesso! ✅
        """
        
        metadata = {
            "dag_id": dag_id,
            "run_id": run_id,
            "duration_minutes": duration,
            "records_processed": records_processed,
            "timestamp": datetime.now().isoformat()
        }
        
        return self.send_alert(title, message, "INFO", metadata)


# Exemplo de uso
def create_alert_manager_from_env():
    """Cria AlertManager a partir de variáveis de ambiente"""
    import os
    
    manager = AlertManager()
    
    # Email
    if os.getenv('SMTP_HOST'):
        email = EmailNotification(
            smtp_host=os.getenv('SMTP_HOST'),
            smtp_port=int(os.getenv('SMTP_PORT', 587)),
            smtp_user=os.getenv('SMTP_USER'),
            smtp_password=os.getenv('SMTP_PASSWORD'),
            from_email=os.getenv('SMTP_FROM'),
            to_emails=os.getenv('ALERT_EMAILS', '').split(',')
        )
        manager.add_channel(email)
    
    # Slack
    if os.getenv('SLACK_WEBHOOK_URL'):
        slack = SlackNotification(
            webhook_url=os.getenv('SLACK_WEBHOOK_URL'),
            channel=os.getenv('SLACK_CHANNEL', '#data-pipeline')
        )
        manager.add_channel(slack)
    
    # Teams
    if os.getenv('TEAMS_WEBHOOK_URL'):
        teams = TeamsNotification(
            webhook_url=os.getenv('TEAMS_WEBHOOK_URL')
        )
        manager.add_channel(teams)
    
    # PagerDuty
    if os.getenv('PAGERDUTY_INTEGRATION_KEY'):
        pagerduty = PagerDutyNotification(
            integration_key=os.getenv('PAGERDUTY_INTEGRATION_KEY')
        )
        manager.add_channel(pagerduty)
    
    return manager
