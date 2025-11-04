"""
WhatsApp Business API service for sending messages.

This module provides functionality to send messages via the WhatsApp Business API,
with error handling and retry queue support for failed messages.
"""

from typing import Any

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.config import get_settings
from app.logger import get_logger

logging = get_logger()


class WhatsAppAPIError(Exception):
    """Raised when WhatsApp API request fails."""

    pass


class WhatsAppService:
    """
    Service class for WhatsApp Business API operations.

    This class handles sending messages through the WhatsApp Business API
    with proper authentication and error handling.
    """

    def __init__(self):
        """Initialize WhatsApp service with configuration from settings."""
        settings = get_settings()
        self.api_url = settings.whatsapp.api_url
        self.phone_number_id = settings.whatsapp.phone_number_id
        self.access_token = settings.whatsapp.access_token
        self.base_url = f"{self.api_url}/{self.phone_number_id}/messages"

        # Create HTTP client with timeout
        self.client = httpx.AsyncClient(
            timeout=30.0,
            headers={
                "Authorization": f"Bearer {self.access_token}",
                "Content-Type": "application/json",
            },
        )

        logging.info("Initialized WhatsApp service")

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(httpx.HTTPError),
        reraise=True,
    )
    async def mark_message_as_read(self, message_id: str) -> dict[str, Any]:
        """
        Mark a message as read.

        Args:
            message_id: WhatsApp message ID to mark as read

        Returns:
            API response dict

        Raises:
            WhatsAppAPIError: If the API request fails
        """
        try:
            payload = {"messaging_product": "whatsapp", "status": "read", "message_id": message_id}

            logging.debug(f"Marking message {message_id} as read")

            response = await self.client.post(self.base_url, json=payload)

            response.raise_for_status()
            response_data: dict[str, Any] = response.json()

            logging.debug(f"Successfully marked message {message_id} as read")
            return response_data

        except httpx.HTTPError as e:
            logging.error(f"Failed to mark message as read: {e}")
            raise WhatsAppAPIError(f"Failed to mark message as read: {e}") from e


# Global WhatsApp service instance
_whatsapp_service: WhatsAppService | None = None


def get_whatsapp_service() -> WhatsAppService:
    """
    Get or create the global WhatsApp service instance.

    Returns:
        WhatsAppService instance
    """
    global _whatsapp_service
    if _whatsapp_service is None:
        _whatsapp_service = WhatsAppService()
    return _whatsapp_service
