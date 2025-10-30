from clients.alert.alert import AlertWebhookClient
from constants import ENVIRONMENT
from enums import AlertStatus
from logger import get_logger

logging = get_logger()


def send_google_chat_alert(
    service: str,
    error_message: str,
    alert_status: AlertStatus,
) -> None:
    """
    Sends an alert message to a configured Google Chat group via webhook.

    Args:
        service (str): Name of the service where the error occurred.
        error_message (str): Error message or alert content.
    """
    try:
        AlertWebhookClient().trigger_webhook_alert(
            service=service,
            error=f"Environment - {ENVIRONMENT}\n\n{error_message}",
            alert_status=alert_status,
        )
        logging.info(
            f"Alert message - {error_message} for Service - {service} has been \
                sent successfully",
        )
    except Exception as e:  # noqa: BLE001
        # Optional: Log to fallback logger if needed
        logging.error(f"Failed to send Google Chat alert: {e}")
