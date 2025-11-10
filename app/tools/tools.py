"""
LangGraph tools for database operations in the Agroly WhatsApp Ordering Bot.
These tools enable the agent to interact with the database for order management.
"""

from datetime import datetime, timedelta
from decimal import Decimal
from difflib import SequenceMatcher
from typing import Any

from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from sqlalchemy import select

from app.config import get_settings
from app.logger import get_logger
from app.models import User
from app.services.db_service import DatabaseService
from app.utilities.agroly_common_info import agroly_qanda

logging = get_logger()

# We'll use database storage for current orders instead of in-memory storage
# to persist across Celery task restarts


async def _format_with_llm(data: dict[str, Any], format_type: str) -> str:
    """
    Use a small LLM to format data into natural, conversational responses.

    Args:
        data: The data to format
        format_type: Type of formatting (order_summary, order_confirmation, etc.)

    Returns:
        Formatted natural language response
    """
    try:
        settings = get_settings()
        llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0.2,
            max_tokens=200,
            timeout=30.0,
            openai_api_key=settings.openai.api_key,
        )

        format_prompts = {
            "order_summary": """Format this order data into a friendly WhatsApp message:
{data}

Requirements:
- Be concise and friendly
- Use emojis sparingly
- Show items, quantities, and prices clearly
- Include total amount
- Mention delivery day (Saturday) and payment (Pay on Delivery)
- Keep it under 200 words""",
            "order_confirmation": """Format this order confirmation into a celebratory WhatsApp message:
{data}

Requirements:
- Be warm and friendly
- Use 1-2 celebratory emojis
- Show order number, total, delivery date, and address
- Mention payment on delivery
- Thank them warmly
- Keep it under 150 words""",
            "order_history": """Format this order history into a clean WhatsApp message:
{data}

Requirements:
- Show most recent orders first
- Include order number, date, total, and status
- Be concise and organized
- Use clear formatting
- Keep it under 250 words""",
        }

        prompt = format_prompts.get(format_type, "Format this data: {data}")
        response = await llm.ainvoke(prompt.format(data=str(data)))
        return str(response.content)

    except Exception as e:
        logging.error(f"Error formatting with LLM: {e}", exc_info=True)
        # Fallback to basic formatting
        return str(data)


def _calculate_similarity(a: str, b: str) -> float:
    """Calculate similarity ratio between two strings."""
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def _find_similar_products(
    product_name: str, available_products: list[Any], threshold: float = 0.6
) -> list[str]:
    """Find similar product names based on string similarity."""
    similarities = [
        (p.name, _calculate_similarity(product_name, p.name))
        for p in available_products
        if _calculate_similarity(product_name, p.name) >= threshold
    ]
    similarities.sort(key=lambda x: x[1], reverse=True)
    return [name for name, _ in similarities[:3]]


# Global database service instance (will be set by the agent)
_db_service: DatabaseService | None = None
_chatwoot_service = None
_conversation_id: int | None = None


def set_db_service(db_service: DatabaseService) -> None:
    """Set the database service for tools to use."""
    global _db_service
    _db_service = db_service


def get_db_service() -> DatabaseService:
    """Get the current database service."""
    if _db_service is None:
        raise RuntimeError("Database service not set. Call set_db_service() first.")
    return _db_service


def set_chatwoot_service(chatwoot_service, conversation_id: int) -> None:
    """Set the Chatwoot service and conversation ID for tools to use."""
    global _chatwoot_service, _conversation_id
    _chatwoot_service = chatwoot_service
    _conversation_id = conversation_id


def get_chatwoot_service():
    """Get the current Chatwoot service and conversation ID."""
    if _chatwoot_service is None or _conversation_id is None:
        raise RuntimeError("Chatwoot service not set. Call set_chatwoot_service() first.")
    return _chatwoot_service, _conversation_id


# Removed get_conversation_order_history - use get_current_order instead which uses DB


@tool
async def get_products() -> str:
    """Get list of available vegetables with prices."""
    db_service = get_db_service()
    products = await db_service.get_products(available_only=True)

    if not products:
        return "No products are currently available. Please check back later."

    product_list = [f"- {p.name}: ₹{p.price_per_kg}/kg" for p in products]
    return "Available vegetables:\n" + "\n".join(product_list)


@tool
async def add_to_order(user_id: int, product_name: str, quantity: float) -> str:
    """Add an item to the user's cart with product validation."""
    try:
        if quantity <= 0:
            return "Quantity must be greater than 0."

        db_service = get_db_service()
        products = await db_service.get_products(available_only=True)

        product = next((p for p in products if p.name.lower() == product_name.lower()), None)

        if not product:
            similar = _find_similar_products(product_name, products)
            if similar:
                return f"I couldn't find '{product_name}'. Did you mean: {', '.join(similar)}?"
            return f"I couldn't find '{product_name}' in our catalog."

        # Add to cart in database
        await db_service.add_to_cart(user_id=user_id, product_id=product.id, quantity=quantity)

        subtotal = float(product.price_per_kg) * quantity
        return f"Added {product.name} - {quantity}kg @ ₹{product.price_per_kg}/kg (Subtotal: ₹{subtotal:.2f})"

    except Exception as e:
        logging.error(f"Error adding to cart: {e}", exc_info=True)
        return f"Sorry, I couldn't add {product_name} to your cart. Please try again."


@tool
async def remove_from_order(user_id: int, product_name: str) -> str:
    """Remove an item from the user's cart."""
    try:
        db_service = get_db_service()
        products = await db_service.get_products(available_only=True)

        product = next((p for p in products if p.name.lower() == product_name.lower()), None)
        if not product:
            return f"I couldn't find '{product_name}' in our catalog."

        # Remove from cart in database
        removed = await db_service.remove_from_cart(user_id=user_id, product_id=product.id)

        if removed:
            return f"Removed {product.name} from your cart."
        else:
            return f"{product.name} is not in your cart."

    except Exception as e:
        logging.error(f"Error removing from cart: {e}", exc_info=True)
        return f"Sorry, I couldn't remove {product_name} from your cart. Please try again."


@tool
async def update_order_quantity(user_id: int, product_name: str, quantity: float) -> str:
    """Update quantity for an item in the user's cart."""
    try:
        if quantity <= 0:
            return "Quantity must be greater than 0. Use remove_from_order to remove items."

        db_service = get_db_service()
        products = await db_service.get_products(available_only=True)

        product = next((p for p in products if p.name.lower() == product_name.lower()), None)
        if not product:
            return f"I couldn't find '{product_name}' in our catalog."

        # Update cart quantity in database
        cart_item = await db_service.update_cart_quantity(
            user_id=user_id, product_id=product.id, quantity=quantity
        )

        if cart_item:
            subtotal = float(product.price_per_kg) * quantity
            return f"Updated {product.name} to {quantity}kg (₹{subtotal:.2f})"
        else:
            return f"{product.name} is not in your cart. Use add_to_order to add it first."

    except Exception as e:
        logging.error(f"Error updating cart quantity: {e}", exc_info=True)
        return f"Sorry, I couldn't update {product_name}. Please try again."


@tool
async def get_current_order(user_id: int) -> str:
    """Get the current cart/order summary from database with total calculation."""
    try:
        db_service = get_db_service()

        # Get cart items from database
        cart_items = await db_service.get_cart_items(user_id=user_id)

        if not cart_items:
            return "Your cart is empty. Start adding items to create an order!"

        # Build order summary with items and totals
        items_data = []
        total_amount = Decimal("0")

        for cart_item in cart_items:
            product = cart_item.product
            subtotal = cart_item.quantity * product.price_per_kg
            total_amount += subtotal

            items_data.append(
                {
                    "name": product.name,
                    "quantity": cart_item.quantity,
                    "price_per_kg": product.price_per_kg,
                    "subtotal": subtotal,
                }
            )

        # Get user for delivery address
        user = (
            await db_service.session.execute(select(User).where(User.id == user_id))
        ).scalar_one_or_none()

        order_summary = {
            "items": items_data,
            "total_amount": total_amount,
            "delivery_day": "Saturday",
            "payment_method": "Pay on Delivery",
            "delivery_address": user.delivery_address if user and user.delivery_address else None,
        }

        # Format using LLM for natural response
        formatted_response = await _format_with_llm(order_summary, "order_summary")
        return formatted_response

    except Exception as e:
        logging.error(f"Error getting current order: {e}", exc_info=True)
        return "Unable to retrieve your cart. Please try again."


@tool
async def confirm_order(
    user_id: int, delivery_address: str | None = None, name: str | None = None
) -> str:
    """Confirm order and save to database using cart data from DB.

    Args:
        user_id: The user's ID
        delivery_address: Complete delivery address (required if not saved)
        name: User's full name (required if not saved)

    Note: Both name and delivery address are required to confirm an order.
    If either is missing and not saved in the user profile, the user will be prompted to provide them.
    """
    try:
        db_service = get_db_service()

        # Get user information
        user = (
            await db_service.session.execute(select(User).where(User.id == user_id))
        ).scalar_one_or_none()
        if not user:
            return "User not found."

        cart_items = await db_service.get_cart_items(user_id=user_id)
        if not cart_items:
            logging.warning(f"No cart items found for user {user_id}")
            return "Your cart is empty. Please add items before confirming your order."

        # Handle missing or new name
        final_name = name or user.name
        if not final_name:
            return "I need your full name to complete the order. Could you please share your name with me?"

        # Handle missing or new delivery address
        final_address = delivery_address or user.delivery_address
        if not final_address:
            return "I need a delivery address to complete your order. Please share your complete address with street name, house number, and any landmarks."

        # Update name/address in DB if new
        if (name and name != user.name) or (
            delivery_address and delivery_address != user.delivery_address
        ):
            await db_service.update_user_profile(
                user_id=user_id,
                name=name if name else user.name,
                delivery_address=delivery_address if delivery_address else user.delivery_address,
            )
            logging.info(f"Updated profile for user {user_id}: name/address changed")

        # Prepare items for order creation from cart
        items = []
        total_amount = Decimal("0")
        for cart_item in cart_items:
            product = cart_item.product
            subtotal = cart_item.quantity * product.price_per_kg
            total_amount += subtotal

            items.append(
                {
                    "product_id": product.id,
                    "product_name": product.name,
                    "quantity": cart_item.quantity,
                    "price_per_kg": product.price_per_kg,
                    "subtotal": subtotal,
                }
            )
            logging.info(
                f"Cart item: {product.name} - {cart_item.quantity}kg @ ₹{product.price_per_kg}/kg"
            )

        # Calculate delivery date (next Saturday)
        today = datetime.now().date()
        days_until_saturday = (5 - today.weekday()) % 7 or 7
        delivery_date = today + timedelta(days=days_until_saturday)

        # Create order in database
        order = await db_service.create_order(
            user_id=user_id,
            items=items,
            delivery_address=final_address,
            delivery_date=delivery_date,
        )

        await db_service.clear_cart(user_id=user_id)
        logging.info(f"Order {order.order_number} created and cart cleared for user {user_id}")

        order_data = {
            "order_number": order.order_number,
            "total_amount": order.total_amount,
            "delivery_date": delivery_date.strftime("%A, %B %d, %Y"),
            "delivery_address": final_address,
            "customer_name": final_name,
            "items": items,
            "payment_method": "Pay on Delivery",
        }

        formatted_response = await _format_with_llm(order_data, "order_confirmation")
        return formatted_response

    except Exception as e:
        logging.error(f"Error confirming order: {e}", exc_info=True)
        return "Sorry, there was an error confirming your order. Please try again."


@tool
async def get_order_history(user_id: int, limit: int = 5) -> str:
    """Get user's past orders from database with formatted details."""
    try:
        db_service = get_db_service()
        orders = await db_service.get_user_orders(user_id=user_id, limit=limit)

        if not orders:
            return "You haven't placed any orders yet. Start shopping to create your first order!"

        # Build order history data
        orders_data = []
        for order in orders:
            await db_service.session.refresh(order, ["order_items"])
            orders_data.append(
                {
                    "order_number": order.order_number,
                    "date": order.created_at.strftime("%B %d, %Y"),
                    "status": order.status.title(),
                    "items_count": len(order.order_items),
                    "total_amount": order.total_amount,
                    "delivery_date": order.delivery_date.strftime("%B %d, %Y"),
                }
            )

        history_data = {"orders": orders_data, "total_orders": len(orders)}

        # Format using LLM for natural response
        formatted_response = await _format_with_llm(history_data, "order_history")
        return formatted_response

    except Exception as e:
        logging.error(f"Error getting order history: {e}", exc_info=True)
        return "Unable to retrieve your order history. Please try again."


@tool
async def update_user_profile(
    user_id: int, name: str | None = None, delivery_address: str | None = None
) -> str:
    """Update user profile information like name and delivery address.

    Use this tool to save the user's name and/or delivery address when they provide it
    during the conversation. This makes future orders more convenient.

    Args:
        user_id: The user's ID
        name: User's full name (optional)
        delivery_address: Complete delivery address (optional)
    """
    if not name and not delivery_address:
        return "Please provide at least one field to update."

    db_service = get_db_service()
    await db_service.update_user_profile(
        user_id=user_id, name=name, delivery_address=delivery_address
    )

    updates = []
    if name:
        updates.append(f"Name: {name}")
    if delivery_address:
        updates.append(f"Delivery Address: {delivery_address}")

    return "✅ Profile updated successfully!\n" + "\n".join(updates)

@tool
async def get_agroly_info(query: str) -> str:
    """Use an LLM to provide Agroly's common information in a conversational format.

    Answers from Agroly’s Q&A knowledge base (delivery, payments, about, etc.).
    Returns a friendly fallback if no relevant info is found.
    """
    try:
        settings = get_settings()
        llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0.3,
            max_tokens=250,
            timeout=20.0,
            openai_api_key=settings.openai.api_key,
        )

        context_text = "\n\n".join(
            [f"Q: {item['question']}\nA: {item['answer']}" for item in agroly_qanda]
        )

        prompt = f"""
        You are Agroly’s helpful assistant. 
        Use the context below (Agroly's internal Q&A data) to answer the user's question.
        If the question doesn't match any of the Q&As closely, reply with a short, friendly generic line about Agroly instead of saying you don't know.
        
        Context:
        {context_text}
        
        User query:
        {query}
        
        Requirements:
        - Be concise, natural, and WhatsApp-friendly (under 120 words)
        - Use emojis sparingly (max 2)
        - Never hallucinate new facts beyond the given context
        - If no clear match, reply generically about Agroly’s service
        """

        response = await llm.ainvoke(prompt)
        return response.content.strip()

    except Exception as e:
        logging.error(f"Error in get_agroly_info: {e}", exc_info=True)
        # graceful fallback
        return (
            "Agroly connects local farmers with communities in Bangalore 🌱 — "
            "fresh, chemical-free vegetables delivered every Saturday, always cheaper than the market!"
        )

