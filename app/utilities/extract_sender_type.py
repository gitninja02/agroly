from datetime import datetime

from constants import INDIAN_TIMEZONE
from enums import ChatwootEventType, MessageSenderType
from logger import get_logger
from schemas.chatwoot import ChatwootWebhookPayload

logging = get_logger()

SENDER_MAPPING = {
    "incoming": MessageSenderType.CONTACT.value,  # Customer
    "outgoing": MessageSenderType.USER.value,  # Agent / Us
}


def get_message_sender_type(payload: ChatwootWebhookPayload) -> MessageSenderType:
    """
    Extracts the sender_type from the first message in the conversation.

    :param payload: Chatwoot webhook payload
    :return: Sender type (MessageSenderType)
    """
    if payload.event == ChatwootEventType.MESSAGE_CREATED and payload.conversation:
        messages = payload.conversation.messages
        if messages:
            return messages[0].sender_type

    # incase first method fails, we return based on message_type
    return SENDER_MAPPING.get(payload.message_type, MessageSenderType.UNKNOWN.value)


def is_conversation_assigned(conversation_data: dict) -> bool:
    """
    Check if a conversation is assigned to an agent.

    Args:
        conversation_data (dict): The conversation JSON data.

    Returns:
        bool: True if assigned, False if unassigned.
    """
    conversation = conversation_data.get("conversation", {})
    assignee_id = conversation.get("messages", [])[0].get("conversation", {}).get("assignee_id")
    logging.info(f"{assignee_id=}")

    return assignee_id is not None and assignee_id != "None"


def get_session_id(user_id: str) -> str:
    """
    Generate a session ID by hashing user_id + today's date.
    Args:
        user_id (str): The user ID to generate session for
    Returns:
        str: Hashed session ID
    """
    today = datetime.now(tz=INDIAN_TIMEZONE).date()
    session_string = f"{user_id}:{today}"
    return str(hash(session_string))


def get_whatsapp_message_id(request: ChatwootWebhookPayload) -> str:
    return request.conversation.messages[0].source_id
