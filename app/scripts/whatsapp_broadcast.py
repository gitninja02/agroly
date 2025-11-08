import csv
import logging
from datetime import date

from app.services.chatwoot_service import ChatwootService
from app.utilities.whatsapp_template_manager import WhatsAppTemplateManager

# Load
from app.logger import get_logger

logging = get_logger()


chatwoot = ChatwootService()
template_manager = WhatsAppTemplateManager()


def normalize_phone(number: str) -> str:
    number = number.replace(" ", "").replace("-", "")
    if not number.startswith("+"):
        number = "+91" + number.lstrip("0")
    return number


async def broadcast_template(csv_path: str, template_name: str):
    template = await template_manager.get_template(template_name)
    
    if not template:
        logging.error(f"Template '{template_name}' not found")
        return
    
    logging.info(f"Using template: {template_name}")
    logging.info(f"Variables: {template.get('variables', [])}")
    logging.info(f"Buttons: {len(template.get('buttons', []))}")

    with open(csv_path, newline="") as csvfile:
        reader = csv.DictReader(csvfile)

        for row in reader:
            name = row.get("Name", "").strip() or "there"
            phone_number = row.get("Phone number", "").strip()

            if not phone_number:
                continue

            phone_number = normalize_phone(phone_number)

            components = [
                {
                    "type": "body",
                    "parameters": [
                        {"type": "text", "text": name},
                    ],
                },
            ]
            
            if template.get("buttons"):
                button = template["buttons"][0]
                if button.get("type") == "URL":
                    components.append({
                        "type": "button",
                        "sub_type": "url",
                        "index": 0,
                        "parameters": [{"type": "text", "text": ""}],
                    })

            await chatwoot.send_whatsapp_template(
                phone_number=phone_number,
                template_name=template_name,
                components=components,
            )
            
            logging.info(f"Sent to {name} ({phone_number})")


async def preview_template(template_name: str, sample_variables: list[str] | None = None):
    template = await template_manager.get_template(template_name)
    
    if not template:
        logging.error(f"Template '{template_name}' not found")
        return
    
    logging.info(f"\n{'='*60}")
    logging.info(f"Template: {template_name}")
    logging.info(f"{'='*60}")
    logging.info(f"Category: {template.get('category')}")
    logging.info(f"Language: {template.get('language')}")
    logging.info(f"Variables: {template.get('variables', [])}")
    
    content = await template_manager.get_template_content(template_name)
    logging.info(f"\nRaw Content:\n{content}")
    
    if sample_variables:
        content = await template_manager.get_template_content(template_name, sample_variables)
        logging.info(f"\nSubstituted Content:\n{content}")
    
    buttons = await template_manager.get_template_buttons(template_name)
    if buttons:
        logging.info(f"\nButtons:")
        for i, button in enumerate(buttons, 1):
            logging.info(f"  {i}. {button.get('text')} ({button.get('type')})")
    
    logging.info(f"{'='*60}\n")


async def send_single_template():
    """Send agroly_hello_v2 template to a single hardcoded contact."""
    
    # Hardcoded values
    template_name = "agroly_hello_v2"
    contact_name = "John Doe"
    phone_number = "+918076828929"  # Replace with actual phone number
    
    # Template has only one variable: {{1}} for name
    components = [
        {
            "type": "body",
            "parameters": [
                {"type": "text", "text": contact_name},
            ],
        },
    ]
    
    logging.info(f"Sending template '{template_name}' to {contact_name} ({phone_number})")
    
    try:
        await chatwoot.send_whatsapp_template(
            phone_number=phone_number,
            template_name=template_name,
            components=components,
            contact_name=contact_name,
        )
        logging.info(f"✅ Successfully sent to {contact_name} ({phone_number})")
    except Exception as e:
        logging.error(f"❌ Failed to send: {e}")


async def main():
    # Send the hardcoded template
    await send_single_template()
    
    # Uncomment to preview template first
    # await preview_template(
    #     template_name="agroly_hello_v2",
    #     sample_variables=["John Doe"]
    # )
    
    # Uncomment to broadcast from CSV
    # await broadcast_template("contacts.csv", "agroly_hello_v2")


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())