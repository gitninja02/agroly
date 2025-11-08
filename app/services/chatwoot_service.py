from typing import Any

import httpx

from app.config import get_settings
from app.logger import get_logger

logging = get_logger()
get_settings = get_settings()
api_url = get_settings.chatwoot.api_url
api_key = get_settings.chatwoot.api_key
account_id = get_settings.chatwoot.account_id
inbox_id = get_settings.chatwoot.inbox_id


class ChatwootService:
    """Service for integrating with Chatwoot API.

    This service handles all interactions with Chatwoot including:
    - Creating and updating contacts
    - Managing conversations
    - Logging messages (both user and bot)
    - Adding conversation labels for tracking
    - Sending WhatsApp template messages

    Attributes:
        api_url: Base URL for Chatwoot API
        api_key: API key for authentication
        account_id: Chatwoot account ID
        inbox_id: Chatwoot inbox ID for WhatsApp channel
    """

    def __init__(
        self,
        api_url: str = api_url,
        api_key: str = api_key,
        account_id: str = account_id,
        inbox_id: str = inbox_id,
    ):
        """Initialize Chatwoot service.

        Args:
            api_url: Base URL for Chatwoot API (e.g., https://app.chatwoot.com)
            api_key: API key for authentication
            account_id: Chatwoot account ID
            inbox_id: Chatwoot inbox ID for WhatsApp channel
        """
        self.api_url = api_url.rstrip("/")
        self.api_key = api_key
        self.account_id = account_id
        self.inbox_id = inbox_id
        self._client: httpx.AsyncClient | None = None

    @property
    def client(self) -> httpx.AsyncClient:
        """Get or create async HTTP client with authentication headers.

        Returns:
            httpx.AsyncClient: Configured async HTTP client
        """
        if self._client is None:
            self._client = httpx.AsyncClient(
                headers={
                    "api_access_token": self.api_key,
                    "Content-Type": "application/json",
                },
                timeout=30.0,
            )
        return self._client

    async def close(self) -> None:
        """Close the HTTP client connection."""
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def create_or_update_contact(
        self,
        phone_number: str,
        name: str | None = None,
    ) -> int:
        """Create or update a Chatwoot contact.

        This method searches for an existing contact by phone number.
        If found, it updates the contact. If not found, it creates a new one.

        Args:
            phone_number: WhatsApp phone number (e.g., +1234567890)
            name: Optional contact name

        Returns:
            int: Chatwoot contact ID

        Raises:
            httpx.HTTPError: If API request fails
        """
        try:
            # Search for existing contact
            search_url = f"{self.api_url}/api/v1/accounts/{self.account_id}/contacts/search"
            search_params = {"q": phone_number}

            logging.info(f"Searching for contact with phone: {phone_number}")
            search_response = await self.client.get(search_url, params=search_params)
            search_response.raise_for_status()

            contacts = search_response.json().get("payload", [])

            if contacts:
                # Contact exists, update it
                contact_id = contacts[0]["id"]
                logging.info(f"Found existing contact: {contact_id}")

                if name:
                    update_url = (
                        f"{self.api_url}/api/v1/accounts/{self.account_id}/contacts/{contact_id}"
                    )
                    update_data = {"name": name}

                    update_response = await self.client.put(update_url, json=update_data)
                    update_response.raise_for_status()
                    logging.info(f"Updated contact {contact_id} with name: {name}")

                return int(contact_id)
            else:
                # Contact doesn't exist, create new one
                create_url = f"{self.api_url}/api/v1/accounts/{self.account_id}/contacts"
                create_data = {
                    "inbox_id": self.inbox_id,
                    "phone_number": phone_number,
                }

                if name:
                    create_data["name"] = name

                logging.info(f"Creating new contact for phone: {phone_number}")
                create_response = await self.client.post(create_url, json=create_data)
                create_response.raise_for_status()

                contact_id = create_response.json()["payload"]["contact"]["id"]
                logging.info(f"Created new contact: {contact_id}")

                return int(contact_id)

        except httpx.HTTPError as e:
            logging.error(f"Failed to create/update contact: {e}")
            raise

    async def create_conversation(
        self,
        contact_id: int,
        phone_number: str,
    ) -> int:
        """Create a new conversation in Chatwoot.

        Args:
            contact_id: Chatwoot contact ID
            phone_number: WhatsApp phone number (with or without + prefix)

        Returns:
            int: Chatwoot conversation ID

        Raises:
            httpx.HTTPError: If API request fails
        """
        try:
            # Remove + prefix for source_id (Chatwoot expects digits only)
            source_id = phone_number.lstrip("+")
            
            url = f"{self.api_url}/api/v1/accounts/{self.account_id}/conversations"
            data = {
                "source_id": source_id,
                "inbox_id": self.inbox_id,
                "contact_id": contact_id,
            }

            logging.info(f"Creating conversation for contact: {contact_id}")
            response = await self.client.post(url, json=data)
            response.raise_for_status()

            conversation_id = response.json()["id"]
            logging.info(f"Created conversation: {conversation_id}")

            return int(conversation_id)

        except httpx.HTTPError as e:
            logging.error(f"Failed to create conversation: {e}")
            raise

    async def send_message(
        self,
        conversation_id: int,
        message: str,
        message_type: str = "incoming",
    ) -> None:
        """Log a message to Chatwoot conversation.

        Args:
            conversation_id: Chatwoot conversation ID
            message: Message text to log
            message_type: Type of message - "incoming" for user messages,
                         "outgoing" for bot messages

        Raises:
            httpx.HTTPError: If API request fails
        """
        try:
            url = f"{self.api_url}/api/v1/accounts/{self.account_id}/conversations/{conversation_id}/messages"
            data = {
                "content": message,
                "message_type": message_type,
            }

            logging.debug(f"Sending {message_type} message to conversation {conversation_id}")
            response = await self.client.post(url, json=data)
            response.raise_for_status()

            logging.debug(f"Message logged successfully to conversation {conversation_id}")

        except httpx.HTTPError as e:
            logging.error(f"Failed to send message to Chatwoot: {e}")
            raise

    async def add_conversation_label(
        self,
        conversation_id: int,
        label: str,
    ) -> None:
        """Add a label to a Chatwoot conversation.

        Labels are used to categorize conversations (e.g., "bot", "order_placed",
        "order_confirmed", "needs_human_support").

        Args:
            conversation_id: Chatwoot conversation ID
            label: Label to add to the conversation

        Raises:
            httpx.HTTPError: If API request fails
        """
        try:
            url = f"{self.api_url}/api/v1/accounts/{self.account_id}/conversations/{conversation_id}/labels"
            data = {"labels": [label]}

            logging.debug(f"Adding label '{label}' to conversation {conversation_id}")
            response = await self.client.post(url, json=data)
            response.raise_for_status()

            logging.debug(f"Label '{label}' added successfully")

        except httpx.HTTPError as e:
            logging.error(f"Failed to add label to conversation: {e}")
            raise

    async def send_whatsapp_template(
        self,
        phone_number: str,
        template_name: str,
        components: list,
        contact_name: str | None = None,
        create_conversation: bool = True,
    ) -> Any:
        """
        Send a pre-approved WhatsApp Business template message via Chatwoot.

        This method optionally creates/updates a contact and conversation in Chatwoot
        before sending the template, ensuring the message and any replies are tracked.

        Args:
            phone_number: Recipient's phone number in international format (e.g., +919876543210)
            template_name: Name of the approved WhatsApp template
            components: List of template components (body placeholders, buttons, etc.)
            contact_name: Optional contact name to store in Chatwoot
            create_conversation: If True, creates contact and conversation in Chatwoot for tracking

        Returns:
            dict: Parsed JSON response from the WhatsApp API

        Raises:
            httpx.HTTPError: If API request fails
        """
        try:
            # Step 1: Create/update contact and conversation if tracking is enabled
            if create_conversation:
                contact_id = await self.create_or_update_contact(
                    phone_number=phone_number, name=contact_name
                )
                logging.info(f"Contact created/updated: {contact_id}")

                conversation_id = await self.create_conversation(
                    contact_id=contact_id, phone_number=phone_number
                )
                logging.info(f"Conversation created: {conversation_id}")

                # Add broadcast label for tracking
                await self.add_conversation_label(conversation_id, "broadcast")

            # Step 2: Send WhatsApp template message
            url = f"{self.api_url}/api/v1/accounts/{self.account_id}/conversations/{conversation_id}/messages"

            payload = {
                "message_type": "outgoing",
                "content": f"Sending template: {template_name}",
                "template_params": {
                    "name": template_name,
                    "category": "MARKETING",
                    "language": "en_US",
                    "processed_params": components,
                },
            }

            logging.info(f"Sending WhatsApp template '{template_name}' to {phone_number}")
            response = await self.client.post(url, json=payload)
            response.raise_for_status()
            data = response.json()

            logging.info(f"Template sent successfully to {phone_number}")
            return data

        except httpx.HTTPError as e:
            logging.error(f"Failed to send template to {phone_number}: {e}")
            if hasattr(e, "response") and e.response is not None:
                logging.error(f"Response status: {e.response.status_code}")
                logging.error(f"Response body: {e.response.text}")
            raise
        except Exception as e:
            logging.error(f"Unexpected error sending template to {phone_number}: {e}")
            raise

    async def get_or_create_conversation(
        self,
        phone_number: str,
        name: str | None = None,
    ) -> int:
        """Get existing conversation or create a new one for a phone number.

        This is a convenience method that combines contact and conversation creation.

        Args:
            phone_number: WhatsApp phone number
            name: Optional contact name

        Returns:
            int: Chatwoot conversation ID

        Raises:
            httpx.HTTPError: If API request fails
        """
        try:
            # Create or update contact
            contact_id = await self.create_or_update_contact(
                phone_number=phone_number,
                name=name,
            )

            # Check for existing open conversation
            conversations_url = f"{self.api_url}/api/v1/accounts/{self.account_id}/conversations"
            params = {
                "inbox_id": self.inbox_id,
                "status": "open",
            }

            response = await self.client.get(conversations_url, params=params)
            response.raise_for_status()

            conversations = response.json().get("data", {}).get("payload", [])

            # Look for conversation with this contact
            for conv in conversations:
                if conv.get("meta", {}).get("sender", {}).get("id") == contact_id:
                    logging.info(f"Found existing conversation: {conv['id']}")
                    return int(conv["id"])

            # No existing conversation, create new one
            conversation_id = await self.create_conversation(
                contact_id=contact_id,
                phone_number=phone_number,
            )

            # Add initial "bot" label
            await self.add_conversation_label(conversation_id, "bot")

            return conversation_id

        except httpx.HTTPError as e:
            logging.error(f"Failed to get or create conversation: {e}")
            raise


    async def list_conversation_messages(self, conversation_id: str) -> list[dict]:
        
        url = f"{self.api_url}/api/v1/accounts/{self.account_id}/conversations/{conversation_id}/messages"
        logging.info(f"Fetching messages for conversation {conversation_id} from {url}")
        response = await self.client.get(url)
        response.raise_for_status()

        response_data: list[dict[str, Any]] = response.json()
        logging.info(
                f"Chatwoot API response: {'list response with ' + str(len(response_data)) + ' items' if isinstance(response_data, list) else 'dict response'}"
            )

        return response_data

    async def get_whatsapp_approved_templates(self) -> list[dict]:
        url = f"{self.api_url}/api/v1/accounts/{self.account_id}/inboxes/{self.inbox_id}/whatsapp_templates"
            
        logging.info(f"Fetching WhatsApp approved templates from Chatwoot")
        response = await self.client.get(url)
        response.raise_for_status()
            
        templates = response.json()
        logging.info(f"Successfully fetched {len(templates)} approved templates")
            
        return templates

