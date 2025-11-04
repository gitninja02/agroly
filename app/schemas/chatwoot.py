from enum import IntEnum
from typing import Any, Literal

from pydantic import BaseModel


class Account(BaseModel):
    id: int
    name: str


class ContactInbox(BaseModel):
    id: int
    contact_id: int
    inbox_id: int
    source_id: str
    created_at: str
    updated_at: str
    hmac_verified: bool
    pubsub_token: str


class Sender(BaseModel):
    id: int
    name: str
    type: str | None = None

    # Optional fields (Chatwoot sometimes omits these)
    account: Account | None = None
    email: str | None = None
    phone_number: str | None = None
    identifier: str | None = None
    available_name: str | None = None
    availability_status: str | None = None
    avatar: str | None = None
    avatar_url: str | None = None
    thumbnail: str | None = None
    additional_attributes: dict[str, Any] = {}
    custom_attributes: dict[str, Any] = {}


class MessageConversation(BaseModel):
    assignee_id: Any | None = None
    unread_count: int | None = None
    last_activity_at: int | None = None
    contact_inbox: dict[str, str] | None = None


class MessageSentiment(BaseModel):
    pass


class Message(BaseModel):
    id: int
    account_id: int
    inbox_id: int
    conversation_id: int
    message_type: int  # int in payload
    created_at: int | str
    updated_at: str
    private: bool
    status: str
    sender_type: str
    sender_id: int

    # Optional fields
    content: str | None = None
    source_id: str | None = None
    content_type: str | None = None
    content_attributes: dict[str, Any] = {}
    external_source_ids: dict[str, Any] = {}
    additional_attributes: dict[str, Any] = {}
    processed_message_content: str | None = None
    sentiment: MessageSentiment | None = None
    conversation: MessageConversation | None = None
    sender: Sender | None = None


class ConversationMeta(BaseModel):
    sender: Sender
    assignee: Sender | None = None
    team: Any | None = None
    hmac_verified: bool


class Inbox(BaseModel):
    id: int
    name: str


class Conversation(BaseModel):
    id: int
    inbox_id: int
    can_reply: bool
    channel: str
    contact_inbox: ContactInbox
    meta: ConversationMeta
    status: str
    unread_count: int
    waiting_since: int
    agent_last_seen_at: int
    contact_last_seen_at: int
    last_activity_at: int
    timestamp: int
    created_at: int

    # Optional
    messages: list[Message] = []
    labels: list[Any] = []
    additional_attributes: dict[str, Any] = {}
    custom_attributes: dict[str, Any] = {}
    snoozed_until: str | None = None
    first_reply_created_at: str | None = None
    priority: Any | None = None


class MediaAttachments(BaseModel):
    id: int
    message_id: int
    file_type: str
    account_id: int
    extension: str | None = None
    data_url: str
    thumb_url: str
    file_size: int
    width: int | None = None
    height: int | None = None


class ChatwootWebhookPayload(BaseModel):
    account: Account
    conversation: Conversation
    inbox: Inbox
    sender: Sender

    content_type: str
    message_type: str | int  # handle both
    private: bool
    created_at: str
    id: int
    event: str

    # Optional
    content: str | None = None
    source_id: str | None = None
    attachments: list[MediaAttachments] = []
    additional_attributes: dict[str, Any] = {}
    content_attributes: dict[str, Any] = {}


class MessageType(IntEnum):
    INCOMING = 0  # Message from contact
    OUTGOING = 1  # Message sent by agent
    ACTIVITY = 2  # Activity messages like "Conversation was assigned to X"
    TEMPLATE = 3  # Template messages


# Define the literals as types
MessageContentType = Literal[
    "text",
    "image",
    "audio",
    "video",
    "file",
    "location",
    "card",
    "form",
]
MessageStatus = Literal["sent", "delivered", "read", "failed"]


class MessageSender(BaseModel):
    id: int
    name: str
    available_name: str
    avatar_url: str = ""
    type: str  # "user" or "bot" or other sender types
    availability_status: str | None = None  # "online", "offline", "busy"
    thumbnail: str = ""


class ChatwootMessageResponse(BaseModel):
    id: int
    content: str
    inbox_id: int
    conversation_id: int
    message_type: MessageType  # Using the enum for improved type safety
    content_type: MessageContentType = "text"
    status: MessageStatus = "sent"
    content_attributes: dict[str, Any] = {}
    created_at: int  # Unix timestamp
    private: bool = False
    source_id: str | None = None
    sender: MessageSender

    class Config:
        use_enum_values = True  # Serialize enum values rather than the enum objects


class LensWebhookPayload(BaseModel):
    status: str
    unique_id: int
    blurred_files: dict[str, str] = {}
    task_id: str | None = None
    timestamp: str | None = None
    s3_key: str | None = None
    s3_url: str | None = None
    download_url: str | None = None
    filename: str | None = None
    content_type: str | None = None
