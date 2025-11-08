AGROLY_WEEKLY_PRODUCTS = {
    "name": "agroly_weekly_products",
    "language": {"code": "en"},
    "components": [
        {"type": "HEADER", "format": "TEXT", "text": "🌾 This Week's Fresh Picks"},
        {
            "type": "BODY",
            "text": (
                "👋 Hi {{1}}!\n\n"
                "Welcome to *Agroly* — India's 1st Community-Based Vegetable Platform!\n\n"
                "🛒 *Available This Week ({{2}}):*\n"
                "{{3}}\n\n"  # Product list as single formatted string
                "💰 *Save up to 50%* vs retail prices!\n"
                "🚚 *Free Saturday delivery* — no minimum order.\n\n"
                "👨‍👩‍👧‍👦 *Community ordering = Zero waste + Fair prices*\n\n"
                "Order now by chatting with our AI Agent 👇"
            ),
            "parameters": [
                {"type": "text"},  # {{1}} -> Customer Name
                {"type": "text"},  # {{2}} -> Week Date
                {"type": "text"},  # {{3}} -> Full Product List (formatted)
            ],
        },
        {
            "type": "BUTTONS",
            "buttons": [
                {
                    "type": "URL",
                    "text": "Order Now",
                    "url": "https://wa.me/{{4}}",  # {{4}} -> Agent Number
                }
            ],
        },
    ],
}
