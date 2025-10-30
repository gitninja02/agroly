"""
Database service layer for CRUD operations.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.logger import get_logger
from app.models import CartItem, Order, OrderItem, Product, User

logging = get_logger()


class DatabaseConnectionError(Exception):
    """Raised when database connection fails."""

    pass


class DatabaseService:
    """Service class for database operations."""

    def __init__(self, session: AsyncSession):
        """
        Initialize database service with a session.

        Args:
            session: AsyncSession instance for database operations
        """
        self.session = session

    async def get_or_create_user(self, phone_number: str) -> User:
        """
        Get existing user or create new user by phone number.

        Args:
            phone_number: WhatsApp phone number

        Returns:
            User instance

        Raises:
            DatabaseConnectionError: If database operation fails
        """
        try:
            # Try to get existing user
            result = await self.session.execute(
                select(User).where(User.phone_number == phone_number)
            )
            user = result.scalar_one_or_none()

            if user:
                logging.info(f"Found existing user: {phone_number}")
                return user

            # Create new user
            user = User(
                phone_number=phone_number,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )
            self.session.add(user)
            await self.session.commit()
            await self.session.refresh(user)

            logging.info(f"Created new user: {phone_number}")
            return user

        except SQLAlchemyError as e:
            await self.session.rollback()
            logging.error(f"Database error in get_or_create_user: {e}")
            raise DatabaseConnectionError(f"Failed to get or create user: {e}")

    async def update_user_profile(
        self,
        user_id: int,
        name: str | None = None,
        delivery_address: str | None = None,
    ) -> User:
        """
        Update user profile information.

        Args:
            user_id: User ID
            name: User's name (optional)
            delivery_address: Delivery address (optional)

        Returns:
            Updated User instance

        Raises:
            DatabaseConnectionError: If database operation fails
        """
        try:
            result = await self.session.execute(select(User).where(User.id == user_id))
            user = result.scalar_one_or_none()

            if not user:
                raise ValueError(f"User with id {user_id} not found")

            if name is not None:
                user.name = name
            if delivery_address is not None:
                user.delivery_address = delivery_address

            user.updated_at = datetime.utcnow()

            await self.session.commit()
            await self.session.refresh(user)

            logging.info(f"Updated user profile: {user_id}")
            return user

        except SQLAlchemyError as e:
            await self.session.rollback()
            logging.error(f"Database error in update_user_profile: {e}")
            raise DatabaseConnectionError(f"Failed to update user profile: {e}")

    async def get_products(self, available_only: bool = True) -> list[Product]:
        """
        Get list of products.

        Args:
            available_only: If True, return only available products

        Returns:
            List of Product instances

        Raises:
            DatabaseConnectionError: If database operation fails
        """
        try:
            query = select(Product)
            if available_only:
                query = query.where(Product.available)

            result = await self.session.execute(query.order_by(Product.name))
            products = result.scalars().all()

            logging.info(f"Retrieved {len(products)} products")
            return list(products)

        except SQLAlchemyError as e:
            logging.error(f"Database error in get_products: {e}")
            raise DatabaseConnectionError(f"Failed to get products: {e}")

    async def get_product_by_name(self, name: str) -> Product | None:
        """
        Get product by name.

        Args:
            name: Product name

        Returns:
            Product instance or None if not found

        Raises:
            DatabaseConnectionError: If database operation fails
        """
        try:
            result = await self.session.execute(
                select(Product).where(Product.name.ilike(f"%{name}%"))
            )
            product = result.scalar_one_or_none()
            return product

        except SQLAlchemyError as e:
            logging.error(f"Database error in get_product_by_name: {e}")
            raise DatabaseConnectionError(f"Failed to get product: {e}")

    async def create_order(
        self,
        user_id: int,
        items: list[dict[str, Any]],
        delivery_address: str,
        delivery_date: date,
        order_number: str | None = None,
    ) -> Order:
        """
        Create a new order with items.

        Args:
            user_id: User ID
            items: List of dicts with keys: product_id, quantity, price_per_kg, subtotal
            delivery_address: Delivery address
            delivery_date: Delivery date
            order_number: Optional order number (generated if not provided)

        Returns:
            Created Order instance

        Raises:
            DatabaseConnectionError: If database operation fails
        """
        try:
            # Calculate total amount
            total_amount = sum(Decimal(str(item["subtotal"])) for item in items)

            # Generate order number if not provided
            if not order_number:
                timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
                order_number = f"ORD-{user_id}-{timestamp}"

            # Create order
            order = Order(
                user_id=user_id,
                order_number=order_number,
                status="confirmed",
                total_amount=total_amount,
                delivery_address=delivery_address,
                delivery_date=delivery_date,
                payment_method="pay_on_delivery",
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )
            self.session.add(order)
            await self.session.flush()  # Get order.id

            # Create order items
            for item in items:
                order_item = OrderItem(
                    order_id=order.id,
                    product_id=item["product_id"],
                    quantity=Decimal(str(item["quantity"])),
                    price_per_kg=Decimal(str(item["price_per_kg"])),
                    subtotal=Decimal(str(item["subtotal"])),
                )
                self.session.add(order_item)

            await self.session.commit()
            await self.session.refresh(order)

            logging.info(f"Created order: {order_number}")
            return order

        except IntegrityError as e:
            await self.session.rollback()
            logging.error(f"Integrity error in create_order: {e}")
            raise DatabaseConnectionError(f"Failed to create order (duplicate?): {e}")
        except SQLAlchemyError as e:
            await self.session.rollback()
            logging.error(f"Database error in create_order: {e}")
            raise DatabaseConnectionError(f"Failed to create order: {e}")

    async def get_user_orders(self, user_id: int, limit: int | None = None) -> list[Order]:
        """
        Get user's orders with items.

        Args:
            user_id: User ID
            limit: Maximum number of orders to return (optional)

        Returns:
            List of Order instances

        Raises:
            DatabaseConnectionError: If database operation fails
        """
        try:
            query = select(Order).where(Order.user_id == user_id).order_by(Order.created_at.desc())

            if limit:
                query = query.limit(limit)

            result = await self.session.execute(query)
            orders = result.scalars().all()

            logging.info(f"Retrieved {len(orders)} orders for user {user_id}")
            return list(orders)

        except SQLAlchemyError as e:
            logging.error(f"Database error in get_user_orders: {e}")
            raise DatabaseConnectionError(f"Failed to get user orders: {e}")

    async def get_order_by_number(self, order_number: str) -> Order | None:
        """
        Get order by order number.

        Args:
            order_number: Order number

        Returns:
            Order instance or None if not found

        Raises:
            DatabaseConnectionError: If database operation fails
        """
        try:
            result = await self.session.execute(
                select(Order).where(Order.order_number == order_number)
            )
            order = result.scalar_one_or_none()
            return order

        except SQLAlchemyError as e:
            logging.error(f"Database error in get_order_by_number: {e}")
            raise DatabaseConnectionError(f"Failed to get order: {e}")

    async def add_to_cart(
        self,
        user_id: int,
        product_id: int,
        quantity: float,
    ) -> CartItem:
        """
        Add item to user's cart or update quantity if already exists.

        Args:
            user_id: User ID
            product_id: Product ID
            quantity: Quantity in kg

        Returns:
            CartItem instance

        Raises:
            DatabaseConnectionError: If database operation fails
        """
        try:
            # Check if item already in cart
            result = await self.session.execute(
                select(CartItem).where(
                    CartItem.user_id == user_id, CartItem.product_id == product_id
                )
            )
            cart_item = result.scalar_one_or_none()

            if cart_item:
                # Update existing cart item
                cart_item.quantity = Decimal(str(quantity))
                cart_item.updated_at = datetime.utcnow()
                logging.info(f"Updated cart item for user {user_id}, product {product_id}")
            else:
                # Create new cart item
                cart_item = CartItem(
                    user_id=user_id,
                    product_id=product_id,
                    quantity=Decimal(str(quantity)),
                    created_at=datetime.utcnow(),
                    updated_at=datetime.utcnow(),
                )
                self.session.add(cart_item)
                logging.info(f"Added cart item for user {user_id}, product {product_id}")

            await self.session.commit()
            await self.session.refresh(cart_item)
            return cart_item

        except SQLAlchemyError as e:
            await self.session.rollback()
            logging.error(f"Database error in add_to_cart: {e}")
            raise DatabaseConnectionError(f"Failed to add item to cart: {e}")

    async def get_cart_items(self, user_id: int) -> list[CartItem]:
        """
        Get all items in user's cart.

        Args:
            user_id: User ID

        Returns:
            List of CartItem instances with product relationships loaded

        Raises:
            DatabaseConnectionError: If database operation fails
        """
        try:
            result = await self.session.execute(select(CartItem).where(CartItem.user_id == user_id))
            cart_items = result.scalars().all()

            for item in cart_items:
                await self.session.refresh(item, ["product"])

            logging.info(f"Retrieved {len(cart_items)} cart items for user {user_id}")
            return list(cart_items)

        except SQLAlchemyError as e:
            logging.error(f"Database error in get_cart_items: {e}")
            raise DatabaseConnectionError(f"Failed to get cart items: {e}")

    async def remove_from_cart(self, user_id: int, product_id: int) -> bool:
        """
        Remove item from user's cart.

        Args:
            user_id: User ID
            product_id: Product ID

        Returns:
            True if item was removed, False if not found

        Raises:
            DatabaseConnectionError: If database operation fails
        """
        try:
            result = await self.session.execute(
                select(CartItem).where(
                    CartItem.user_id == user_id, CartItem.product_id == product_id
                )
            )
            cart_item = result.scalar_one_or_none()

            if not cart_item:
                logging.warning(f"Cart item not found for user {user_id}, product {product_id}")
                return False

            await self.session.delete(cart_item)
            await self.session.commit()

            logging.info(f"Removed cart item for user {user_id}, product {product_id}")
            return True

        except SQLAlchemyError as e:
            await self.session.rollback()
            logging.error(f"Database error in remove_from_cart: {e}")
            raise DatabaseConnectionError(f"Failed to remove item from cart: {e}")

    async def update_cart_quantity(
        self,
        user_id: int,
        product_id: int,
        quantity: float,
    ) -> CartItem | None:
        """
        Update quantity of item in cart.

        Args:
            user_id: User ID
            product_id: Product ID
            quantity: New quantity in kg

        Returns:
            Updated CartItem instance or None if not found

        Raises:
            DatabaseConnectionError: If database operation fails
        """
        try:
            result = await self.session.execute(
                select(CartItem).where(
                    CartItem.user_id == user_id, CartItem.product_id == product_id
                )
            )
            cart_item = result.scalar_one_or_none()

            if not cart_item:
                logging.warning(f"Cart item not found for user {user_id}, product {product_id}")
                return None

            cart_item.quantity = Decimal(str(quantity))
            cart_item.updated_at = datetime.utcnow()

            await self.session.commit()
            await self.session.refresh(cart_item)

            logging.info(
                f"Updated cart quantity for user {user_id}, product {product_id} to {quantity}kg"
            )
            return cart_item

        except SQLAlchemyError as e:
            await self.session.rollback()
            logging.error(f"Database error in update_cart_quantity: {e}")
            raise DatabaseConnectionError(f"Failed to update cart quantity: {e}")

    async def clear_cart(self, user_id: int) -> int:
        """
        Clear all items from user's cart.

        Args:
            user_id: User ID

        Returns:
            Number of items removed

        Raises:
            DatabaseConnectionError: If database operation fails
        """
        try:
            result = await self.session.execute(select(CartItem).where(CartItem.user_id == user_id))
            cart_items = result.scalars().all()
            count = len(cart_items)

            for item in cart_items:
                await self.session.delete(item)

            await self.session.commit()

            logging.info(f"Cleared {count} items from cart for user {user_id}")
            return count

        except SQLAlchemyError as e:
            await self.session.rollback()
            logging.error(f"Database error in clear_cart: {e}")
            raise DatabaseConnectionError(f"Failed to clear cart: {e}")
