from pydantic import BaseModel


class ChatRequest(BaseModel):
    question: str | None = None
    user_id: str
    conversation_id: int | None = None
    media_info: dict | None = None
    sender_email_id: str | None = None


class ChatResponse(BaseModel):
    message: str
    type: str = "TEXT"
    urls: list[str]
