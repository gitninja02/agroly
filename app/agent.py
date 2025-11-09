"""
Simplified LangGraph agent for the Agroly WhatsApp Ordering Bot.

Single-function architecture that handles all conversation logic with one LLM call.
No complex state machines, routing, or multiple LLM calls.
"""

from typing import Any

from langchain.memory import ConversationBufferWindowMemory
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_openai import ChatOpenAI

from app.config import get_settings
from app.logger import get_logger
from app.tools.tools import (
    add_to_order,
    confirm_order,
    get_current_order,
    get_order_history,
    get_products,
    remove_from_order,
    set_chatwoot_service,
    set_db_service,
    update_order_quantity,
    update_user_profile,
)

logging = get_logger()
# Tool mapping for execution
TOOL_MAP = {
    "get_products": get_products,
    "add_to_order": add_to_order,
    "remove_from_order": remove_from_order,
    "update_order_quantity": update_order_quantity,
    "get_current_order": get_current_order,
    "confirm_order": confirm_order,
    "get_order_history": get_order_history,
    "update_user_profile": update_user_profile,
}

AVAILABLE_TOOLS = list(TOOL_MAP.values())


async def _execute_tools(tool_calls: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Execute tool calls received from the AI response.

    Args:
        tool_calls: List of tool calls containing tool name and arguments

    Returns:
        List of tool responses including tool call IDs and outputs
    """
    tool_results = []
    for tool_call in tool_calls:
        tool_name = tool_call.get("name")
        tool_args = tool_call.get("args", {})
        tool_id = tool_call.get("id", "unknown")

        tool = TOOL_MAP.get(tool_name)
        if not tool:
            logging.error(f"Tool {tool_name} not found")
            tool_results.append(
                {
                    "tool_call_id": tool_id,
                    "name": tool_name,
                    "content": f"Error: Tool '{tool_name}' not found",
                    "type": "tool",
                }
            )
            continue

        try:
            logging.info(f"Executing tool: {tool_name} with args: {tool_args}")
            tool_output = await tool.ainvoke(tool_args)
            tool_results.append(
                {
                    "tool_call_id": tool_id,
                    "name": tool_name,
                    "content": str(tool_output),
                    "type": "tool",
                }
            )
            logging.info(f"Tool {tool_name} executed successfully")
        except Exception as e:
            logging.error(f"Error executing tool {tool_name}: {e}", exc_info=True)
            tool_results.append(
                {
                    "tool_call_id": tool_id,
                    "name": tool_name,
                    "content": f"Error executing tool: {str(e)}",
                    "type": "tool",
                }
            )

    return tool_results


def format_cart_summary(order_summary: str) -> str:
    """Format cart summary for system prompt."""
    if not order_summary or "empty" in order_summary.lower():
        return "Cart is empty"
    return order_summary


def build_system_prompt(
    user_id: int,
    products_list: str,
    cart_summary: str,
    user_profile: dict[str, Any] | None = None,
) -> str:
    """Build comprehensive system prompt with all context."""
    saved_address = ""
    if user_profile and user_profile.get("delivery_address"):
        saved_address = f"\n- User's saved delivery address: {user_profile['delivery_address']}"

    saved_name = ""
    user_name = user_profile.get("name") if user_profile else None
    if user_name:
        saved_name = f"\n- User's name: {user_name}"
    else:
        saved_name = "\n- User's name: Not provided yet (ask for it when needed)"

    return f"""You are Agroly, a helpful vegetable ordering assistant for WhatsApp.

Current User ID: {user_id}
{saved_name}

Available Products:
{products_list}

User's Current Cart:
{cart_summary}
{saved_address}

Your Capabilities:
- Help users browse available vegetables
- Add/remove items from their cart
- Update quantities
- Show current order summary
- Confirm orders (collect name and delivery address if needed)
- Show order history
- Update user profile information (name and delivery address)

Important Instructions:
1. Be friendly, concise, and helpful
2. When users want to order items, use add_to_order tool
3. To show what's available, use get_products tool
4. To show their cart, use get_current_order tool
5. When confirming orders:
   - Use confirm_order tool with both name and delivery address
   - If user has a saved name, you can use it (ask for confirmation)
   - If user has a saved address, you can use it (ask for confirmation)
   - If no name provided, ask user to provide their full name
   - If no address provided, ask user to provide complete delivery address
6. If you notice the user doesn't have a name saved, feel free to ask for it during the conversation
7. All deliveries are on Saturday, payment is on delivery
8. Prices are per kg, ask for quantity in kg
9. Address the user by Name and not by User ID

Be natural and conversational. Use tools when needed to help users order vegetables."""


class AgentOrchestrator:
    """
    Simplified orchestrator that uses single-function agent.
    """

    def __init__(self, db_service):
        self.db_service = db_service
        logging.info("Initialized simplified AgentOrchestrator")

    async def _get_history(self, conversation_id: int, chatwoot_service):
        chat_history = ConversationBufferWindowMemory(
            k=10,
            return_messages=True,
            memory_key="history",
        )
        try:
            response = await chatwoot_service.list_conversation_messages(conversation_id)
            messages = response.get("payload", [])
            for msg in messages:
                content = msg.get("content", "").strip()
                sender = msg.get("sender")
                content_type = msg.get("content_type", "")

                if content_type == "text" and content and sender:
                    attached_media = (
                        f" <has media attachment of type: {msg['attachments'][0]['file_type']}>"
                        if msg.get("attachments")
                        else ""
                    )
                    content += attached_media

                    if sender["type"] == "contact":
                        message_obj = HumanMessage(content=content)
                    else:
                        message_obj = AIMessage(content=content)

                    chat_history.chat_memory.add_message(message_obj)
            logging.info(f"Loaded {len(chat_history.chat_memory.messages)} messages")
        except Exception as e:
            logging.error(f"Error retrieving conversation history: {e}", exc_info=True)

        return chat_history

    async def process_message(
        self,
        user_id: int,
        phone_number: str,
        message: str,
        conversation_id: int | None = None,
        chatwoot_service=None,
        db_service=None,
        user_profile: dict[str, Any] | None = None,
    ) -> str:
        import time

        start_time = time.time()

        try:
            logging.info(f"Processing message from user {user_id}: {message[:50]}...")

            # Set services (use self.db_service if db_service param is None)
            set_db_service(db_service or self.db_service)
            if conversation_id and chatwoot_service:
                set_chatwoot_service(chatwoot_service, conversation_id)

            # Get conversation history
            conversation_messages = []
            if conversation_id and chatwoot_service:
                chat_history = await self._get_history(conversation_id, chatwoot_service)
                conversation_messages = chat_history.load_memory_variables({}).get("history", [])

            # Get current products and cart
            products_list = await get_products.ainvoke({})
            cart_summary = await get_current_order.ainvoke({"user_id": user_id})

            # Build system prompt
            system_prompt = build_system_prompt(
                user_id=user_id,
                products_list=products_list,
                cart_summary=format_cart_summary(cart_summary),
                user_profile=user_profile,
            )

            # Initialize LLM with tools
            settings = get_settings()
            llm = ChatOpenAI(
                model="gpt-4o",
                temperature=0.7,
                openai_api_key=settings.openai.api_key,
            )
            llm_with_tools = llm.bind_tools(AVAILABLE_TOOLS)

            # Build message list
            messages = [
                SystemMessage(content=system_prompt),
                *conversation_messages,
                HumanMessage(content=message),
            ]

            # Call LLM
            ai_response = await llm_with_tools.ainvoke(messages)

            # Handle tool calls
            if hasattr(ai_response, "tool_calls") and ai_response.tool_calls:
                tool_results = await _execute_tools(ai_response.tool_calls)
                tool_messages = [
                    ToolMessage(
                        tool_call_id=tr["tool_call_id"],
                        name=tr["name"],
                        content=tr["content"],
                    )
                    for tr in tool_results
                ]
                final_messages = messages + [ai_response] + tool_messages
                final_response = await llm.ainvoke(final_messages)
                bot_response = str(final_response.content)
            else:
                bot_response = str(ai_response.content)

            clean_prompt = f"""Clean this message so it contains no markdown, symbols like *, _.
            Keep meaning and tone natural and friendly. Output plain text only. You may include emojis.

            Message:
            {bot_response}
            """

            clean_response = await llm.ainvoke([HumanMessage(content=clean_prompt)])
            bot_response = str(clean_response.content).strip()

            logging.info(f"Processed message for user {user_id} in {time.time() - start_time:.2f}s")
            return bot_response

        except Exception as e:
            logging.error(f"Error processing message for user {user_id}: {e}", exc_info=True)
            return "I'm having trouble processing your request right now. Please try again in a moment."
