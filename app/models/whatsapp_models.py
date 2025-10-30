"""
Pydantic models for WhatsApp webhook data validation.

This module defines the data models for validating incoming WhatsApp webhook
payloads. It handles the complex nested structure of WhatsApp Business API
webhooks and provides graceful error handling for malformed data.
"""

from typing import Any

from pydantic import BaseModel, Field, field_validator


class WhatsAppProfile(BaseModel):
    """WhatsApp user profile information."""

    name: str | None = None


class WhatsAppText(BaseModel):
    """Text message content."""

    body: str = Field(..., description="Message text content")


class WhatsAppMessage(BaseModel):
    """
    WhatsApp message model.

    Represents a single message from a WhatsApp user, containing the message
    content, sender information, and metadata.
    """

    from_number: str = Field(..., alias="from", description="Sender's phone number")
    id: str = Field(..., description="Message ID")
    timestamp: str = Field(..., description="Message timestamp")
    type: str = Field(..., description="Message type (text, image, etc.)")
    text: WhatsAppText | None = Field(None, description="Text message content")

    class Config:
        populate_by_name = True

    @field_validator("from_number")
    @classmethod
    def validate_phone_number(cls, v: str) -> str:
        """Validate that phone number is not empty."""
        if not v or not v.strip():
            raise ValueError("Phone number cannot be empty")
        return v.strip()

    @field_validator("type")
    @classmethod
    def validate_message_type(cls, v: str) -> str:
        """Validate message type."""
        allowed_types = [
            "text",
            "image",
            "audio",
            "video",
            "document",
            "location",
            "contacts",
            "button",
            "interactive",
        ]
        if v not in allowed_types:
            # Log warning but don't fail - WhatsApp may add new types
            pass
        return v

    def get_text_content(self) -> str | None:
        """
        Extract text content from the message.

        Returns:
            Message text or None if not a text message
        """
        if self.type == "text" and self.text:
            return self.text.body
        return None


class WhatsAppContact(BaseModel):
    """WhatsApp contact information."""

    profile: WhatsAppProfile | None = None
    wa_id: str = Field(..., description="WhatsApp ID (phone number)")


class WhatsAppMetadata(BaseModel):
    """Metadata about the WhatsApp Business phone number."""

    display_phone_number: str = Field(..., description="Display phone number")
    phone_number_id: str = Field(..., description="Phone number ID")


class WhatsAppValue(BaseModel):
    """
    Value object containing the actual webhook data.

    This contains the messages, contacts, and metadata from the webhook.
    """

    messaging_product: str = Field(..., description="Messaging product (whatsapp)")
    metadata: WhatsAppMetadata = Field(..., description="Phone number metadata")
    contacts: list[WhatsAppContact] | None = Field(None, description="Contact information")
    messages: list[WhatsAppMessage] | None = Field(None, description="Messages received")
    statuses: list[dict[str, Any]] | None = Field(None, description="Message status updates")

    @field_validator("messaging_product")
    @classmethod
    def validate_messaging_product(cls, v: str) -> str:
        """Validate that this is a WhatsApp webhook."""
        if v != "whatsapp":
            raise ValueError("Only WhatsApp webhooks are supported")
        return v


class WhatsAppChange(BaseModel):
    """Change object containing the value."""

    value: WhatsAppValue = Field(..., description="Webhook value data")
    field: str = Field(..., description="Field that changed (messages)")


class WhatsAppEntry(BaseModel):
    """
    Entry object in the webhook payload.

    Each entry represents a batch of changes from a single WhatsApp Business Account.
    """

    id: str = Field(..., description="WhatsApp Business Account ID")
    changes: list[WhatsAppChange] = Field(..., description="List of changes")


class WhatsAppWebhook(BaseModel):
    """
    Main WhatsApp webhook payload model.

    This is the top-level model for validating incoming webhook requests
    from the WhatsApp Business API.

    Example webhook structure:
    {
        "object": "whatsapp_business_account",
        "entry": [{
            "id": "WHATSAPP_BUSINESS_ACCOUNT_ID",
            "changes": [{
                "value": {
                    "messaging_product": "whatsapp",
                    "metadata": {
                        "display_phone_number": "PHONE_NUMBER",
                        "phone_number_id": "PHONE_NUMBER_ID"
                    },
                    "contacts": [{
                        "profile": {"name": "NAME"},
                        "wa_id": "PHONE_NUMBER"
                    }],
                    "messages": [{
                        "from": "PHONE_NUMBER",
                        "id": "MESSAGE_ID",
                        "timestamp": "TIMESTAMP",
                        "type": "text",
                        "text": {"body": "MESSAGE_CONTENT"}
                    }]
                },
                "field": "messages"
            }]
        }]
    }
    """

    object: str = Field(..., description="Object type (whatsapp_business_account)")
    entry: list[WhatsAppEntry] = Field(..., description="List of entries")

    @field_validator("object")
    @classmethod
    def validate_object_type(cls, v: str) -> str:
        """Validate object type."""
        if v != "whatsapp_business_account":
            raise ValueError("Invalid webhook object type")
        return v

    @field_validator("entry")
    @classmethod
    def validate_entry_not_empty(cls, v: list[WhatsAppEntry]) -> list[WhatsAppEntry]:
        """Validate that entry list is not empty."""
        if not v:
            raise ValueError("Webhook entry list cannot be empty")
        return v

    def get_messages(self) -> list[WhatsAppMessage]:
        """
        Extract all messages from the webhook payload.

        Returns:
            List of WhatsAppMessage objects
        """
        messages = []
        for entry in self.entry:
            for change in entry.changes:
                if change.value.messages:
                    messages.extend(change.value.messages)
        return messages

    def get_first_message(self) -> WhatsAppMessage | None:
        """
        Get the first message from the webhook.

        Returns:
            First WhatsAppMessage or None if no messages
        """
        messages = self.get_messages()
        return messages[0] if messages else None

    def get_contacts(self) -> list[WhatsAppContact]:
        """
        Extract all contacts from the webhook payload.

        Returns:
            List of WhatsAppContact objects
        """
        contacts = []
        for entry in self.entry:
            for change in entry.changes:
                if change.value.contacts:
                    contacts.extend(change.value.contacts)
        return contacts


class WhatsAppVerification(BaseModel):
    """
    Model for WhatsApp webhook verification request.

    When setting up a webhook, WhatsApp sends a GET request with these
    query parameters to verify the endpoint.
    """

    mode: str = Field(..., alias="hub.mode", description="Verification mode")
    token: str = Field(..., alias="hub.verify_token", description="Verification token")
    challenge: str = Field(..., alias="hub.challenge", description="Challenge string")

    class Config:
        populate_by_name = True

    @field_validator("mode")
    @classmethod
    def validate_mode(cls, v: str) -> str:
        """Validate that mode is 'subscribe'."""
        if v != "subscribe":
            raise ValueError("Invalid verification mode")
        return v
