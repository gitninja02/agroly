#!/usr/bin/env python3
"""
Script to seed the database with vegetable products.
"""

import asyncio
from decimal import Decimal

from app.config import get_settings
from app.config.database import get_db_session, init_db
from app.logger import get_logger
from app.models.models import Product
from app.services.db_service import DatabaseService

logging = get_logger()

# Sample vegetable products with Indian pricing (in ₹ per kg)
VEGETABLE_PRODUCTS = [
    {
        "name": "Potato",
        "price_per_kg": Decimal("30.00"),
        "description": "Fresh potatoes, perfect for cooking various dishes",
        "available": True,
    },
    {
        "name": "Onion",
        "price_per_kg": Decimal("40.00"),
        "description": "Fresh red onions, essential for Indian cooking",
        "available": True,
    },
    {
        "name": "Tomato",
        "price_per_kg": Decimal("50.00"),
        "description": "Fresh ripe tomatoes, great for curries and salads",
        "available": True,
    },
    {
        "name": "Carrot",
        "price_per_kg": Decimal("60.00"),
        "description": "Fresh orange carrots, rich in vitamins",
        "available": True,
    },
    {
        "name": "Cabbage",
        "price_per_kg": Decimal("35.00"),
        "description": "Fresh green cabbage, perfect for sabzi and salads",
        "available": True,
    },
    {
        "name": "Cauliflower",
        "price_per_kg": Decimal("45.00"),
        "description": "Fresh cauliflower, great for gobi dishes",
        "available": True,
    },
    {
        "name": "Green Beans",
        "price_per_kg": Decimal("80.00"),
        "description": "Fresh green beans, perfect for stir-fry",
        "available": True,
    },
    {
        "name": "Spinach",
        "price_per_kg": Decimal("25.00"),
        "description": "Fresh spinach leaves, rich in iron",
        "available": True,
    },
    {
        "name": "Brinjal",
        "price_per_kg": Decimal("55.00"),
        "description": "Fresh eggplant/brinjal, perfect for baingan dishes",
        "available": True,
    },
    {
        "name": "Okra",
        "price_per_kg": Decimal("70.00"),
        "description": "Fresh okra/bhindi, great for Indian curries",
        "available": True,
    },
    {
        "name": "Bell Pepper",
        "price_per_kg": Decimal("90.00"),
        "description": "Fresh colorful bell peppers, perfect for stir-fry",
        "available": True,
    },
    {
        "name": "Cucumber",
        "price_per_kg": Decimal("40.00"),
        "description": "Fresh cucumbers, great for salads and raita",
        "available": True,
    },
    {
        "name": "Bitter Gourd",
        "price_per_kg": Decimal("65.00"),
        "description": "Fresh bitter gourd/karela, healthy and nutritious",
        "available": True,
    },
    {
        "name": "Bottle Gourd",
        "price_per_kg": Decimal("35.00"),
        "description": "Fresh bottle gourd/lauki, perfect for curry",
        "available": True,
    },
    {
        "name": "Ridge Gourd",
        "price_per_kg": Decimal("50.00"),
        "description": "Fresh ridge gourd/turai, great for Indian dishes",
        "available": True,
    },
    {
        "name": "Pumpkin",
        "price_per_kg": Decimal("30.00"),
        "description": "Fresh pumpkin/kaddu, perfect for curry and sweets",
        "available": True,
    },
    {
        "name": "Green Chili",
        "price_per_kg": Decimal("100.00"),
        "description": "Fresh green chilies, essential for spicy dishes",
        "available": True,
    },
    {
        "name": "Ginger",
        "price_per_kg": Decimal("150.00"),
        "description": "Fresh ginger, essential for Indian cooking",
        "available": True,
    },
    {
        "name": "Garlic",
        "price_per_kg": Decimal("200.00"),
        "description": "Fresh garlic cloves, essential for flavoring",
        "available": True,
    },
    {
        "name": "Coriander Leaves",
        "price_per_kg": Decimal("80.00"),
        "description": "Fresh coriander/dhania leaves for garnishing",
        "available": True,
    },
]


async def seed_products():
    """Seed the database with vegetable products."""
    try:
        # Initialize database
        settings = get_settings()
        await init_db(settings.database.url, echo=True)

        logging.info("Starting product seeding...")

        async for session in get_db_session():
            db_service = DatabaseService(session)

            # Check if products already exist
            existing_products = await db_service.get_products()
            if existing_products:
                logging.info(f"Found {len(existing_products)} existing products")
                response = input("Products already exist. Do you want to clear and reseed? (y/N): ")
                if response.lower() != "y":
                    logging.info("Seeding cancelled")
                    return

                # Clear existing products
                for product in existing_products:
                    await session.delete(product)
                await session.commit()
                logging.info("Cleared existing products")

            # Add new products
            added_count = 0
            for product_data in VEGETABLE_PRODUCTS:
                try:
                    product = Product(
                        name=product_data["name"],
                        price_per_kg=product_data["price_per_kg"],
                        description=product_data["description"],
                        available=product_data["available"],
                    )
                    session.add(product)
                    added_count += 1
                    logging.info(
                        f"Added: {product_data['name']} - ₹{product_data['price_per_kg']}/kg"
                    )
                except Exception as e:
                    logging.error(f"Error adding {product_data['name']}: {e}")

            await session.commit()
            logging.info(f"Successfully seeded {added_count} products!")

            # Verify the seeding
            products = await db_service.get_products(available_only=True)
            logging.info(f"Verification: Found {len(products)} available products in database")

            break  # Exit the async generator

    except Exception as e:
        logging.error(f"Error seeding products: {e}")
        raise


async def list_products():
    """List all products in the database."""
    try:
        settings = get_settings()
        await init_db(settings.database.url, echo=False)

        async for session in get_db_session():
            db_service = DatabaseService(session)
            products = await db_service.get_products()

            if not products:
                print("No products found in database")
                return

            print(f"\n📦 Found {len(products)} products:")
            print("-" * 60)
            for product in products:
                status = "✅ Available" if product.available else "❌ Unavailable"
                print(f"{product.name:<20} ₹{product.price_per_kg}/kg {status}")
                if product.description:
                    print(f"  {product.description}")
                print()

            break

    except Exception as e:
        logging.error(f"Error listing products: {e}")
        raise


if __name__ == "__main__":
    import sys

    logging.basicConfig(level=logging.INFO)

    if len(sys.argv) > 1 and sys.argv[1] == "list":
        asyncio.run(list_products())
    else:
        asyncio.run(seed_products())
