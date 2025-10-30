from typing import Any

from clients.chatwoot.whatsapp_template import WhatsAppTemplateManager
from constants import (
    STATE_CONTACT_MAP,
    TEMPLATE_AUCTION_CLOSED,
    TEMPLATE_AUCTION_LAST_HOUR_REMINDER,
    TEMPLATE_AUCTION_LAST_TEN_MIN_REMINDER,
    TEMPLATE_AUCTIONS_LIVE_REMINDER,
    TEMPLATE_DEALZZZ_WELCOME_MSG,
)
from databases.dap_auction_bid import DAPAuctionBidRepo
from databases.dap_auction_lead import DAPAuctionRepo
from databases.vehicles import VehicleRepo
from enums import BidStatus
from logger import get_logger
from utilities.utils import format_indian_currency

logging = get_logger()


class AuctionMessageGenerator:
    """
    A class to generate various auction-related messages dynamically.
    """

    @staticmethod
    def format_vehicle_summary(vehicle_details: dict) -> str:
        make = vehicle_details.get("make", "N/A")
        model = vehicle_details.get("model", "N/A")
        year = vehicle_details.get("manufactured_year", "N/A")

        return f"{make} {model}, MFG-{year}"

    @staticmethod
    async def generate_auction_live_message(
        auction_id: int,
        vehicle_details: dict,
    ) -> tuple:
        """
        Generates an auction live message listing the available vehicles.

        Args:
            vehicles (List[Dict[str, str]]):
            A list of dictionaries containing 'make_model' and 'auction_id'.

        Returns:
            str: Formatted auction live message.
        """
        # Get the template
        template = await WhatsAppTemplateManager().get_template(
            TEMPLATE_AUCTIONS_LIVE_REMINDER,
        )
        if not template:
            raise ValueError("Template 'auction_live' not found")
        processed_params = {
            "1": AuctionMessageGenerator().format_vehicle_summary(
                vehicle_details,
            ),
            "2": str(auction_id),
            "3": f"{vehicle_details.get('vehicle_city', '')}",
            "4": f"{vehicle_details.get('kms_driven', 'N/A')}",
            "5": f"{vehicle_details.get('ownership_status', 'N/A')}",
        }
        # Create the template parameters
        template_params = {
            "name": template.get("name"),
            "category": template.get("category"),
            "language": template.get("language"),
            "processed_params": processed_params,
        }

        # Process the content by replacing placeholders
        content = template.get("content", "")
        for key, value in processed_params.items():
            content = content.replace(f"{{{{{key}}}}}", value)
        return content, template_params

    @staticmethod
    async def generate_auction_ending_in_10_mins_message(
        auction_id: int,
        vehicle_details: dict,
    ) -> tuple:
        """
        Generates an auction ending in 10 mins.

        Args:
            vehicles (List[Dict[str, str]]):
            A list of dictionaries containing 'make_model' and 'auction_id'.

        Returns:
            str: Formatted auction ending in 10 mins message.
        """
        # Get the template
        template = await WhatsAppTemplateManager().get_template(
            TEMPLATE_AUCTION_LAST_TEN_MIN_REMINDER,
        )
        if not template:
            raise ValueError(
                f"Template {TEMPLATE_AUCTION_LAST_TEN_MIN_REMINDER} not found",
            )
        processed_params = {
            "1": f"{vehicle_details.get('make', 'N/A')} {vehicle_details.get('model', 'N/A')}, MFG-{vehicle_details.get('manufactured_year')}",
            "2": str(auction_id),
        }
        # Create the template parameters
        template_params = {
            "name": template.get("name"),
            "category": template.get("category"),
            "language": template.get("language"),
            "processed_params": processed_params,
        }

        # Process the content by replacing placeholders
        content = template.get("content", "")
        for key, value in processed_params.items():
            content = content.replace(f"{{{{{key}}}}}", value)
        return content, template_params

    async def auction_ending_soon_reminder(
        self,
        auction_ids: list,
        time_remaining: str,
    ) -> str:
        """
        Generates a reminder message for auctions where the user is currently trailing.

        Args:
            auction_ids (list): A list of auction IDs the user is trailing in.
            remaining_time (str): The remaining time before the auction ends.

        Returns:
            str: A formatted reminder message.
        """

        message = "You are currently losing in these auctions:\n"
        trailing_auctions = []
        unique_auction_id = []
        for auction_id in auction_ids:
            if auction_id in unique_auction_id:
                logging.warning(f"Skipping duplicate auction id-{auction_id}")
                continue
            unique_auction_id.append(auction_id)
            auction_record = DAPAuctionRepo().get_record(
                field_values={"id": auction_id},
            )
            if not auction_record:
                continue

            # Fetch vehicle metadata
            vehicle_metadata = VehicleRepo().get_vehicle_metadata(
                auction_record["procurement_lead"],
            )
            if not vehicle_metadata:
                logging.info(f"No vehicle information found for auction {auction_id}.")
                continue

            vehicle_name = " ".join(
                filter(
                    None,
                    [
                        vehicle_metadata.get("make", ""),
                        vehicle_metadata.get("model", ""),
                    ],
                ),
            )

            # Fetch highest bid
            highest_bid = DAPAuctionBidRepo().get_max_bid_amount(
                field_values={
                    "auction_id": auction_id,
                    "status": BidStatus.VALID.value,
                },
            )
            highest_bid_amount = highest_bid.get("max_bid", "No bids yet")

            # Append to list
            trailing_auctions.append(
                f"{len(trailing_auctions) + 1}. "
                f"{vehicle_name} with Auction ID {auction_id} - "
                f"Highest Bid: {highest_bid_amount}",
            )

        if not trailing_auctions:
            return None

        message += "\n".join(trailing_auctions)
        message += f"\nAuctions end in {time_remaining}. Place your bid now!"

        return message

    @staticmethod
    async def generate_auction_reminder_message_template() -> str:
        """
        Generates a reminder message for an ongoing auction.

        Args:
            auction_id (str): The ID of the auction.
            end_time (str): The end time of the auction.

        Returns:
            str: Formatted auction reminder message.
        """
        template = await WhatsAppTemplateManager().get_template(
            TEMPLATE_AUCTION_LAST_HOUR_REMINDER,
        )

        if not template:
            raise ValueError("Template 'auction_ending_reminder_1_hr' not found")
        # Create the template parameters
        template_params = {
            "name": template.get("name"),
            "category": template.get("category"),
            "language": template.get("language"),
            "processed_params": {},
        }

        # Process the content by replacing placeholders
        content = template.get("content", "")
        logging.info(f"{content=}\n\n\n{template_params=}")
        return content, template_params

    @staticmethod
    def generate_daily_auction_summary(
        leading_count: int,
        trailing_count: int,
    ) -> str:
        """
        Generate a personalized daily summary message for active
        bidders showing their auction status.

        Args:
            dealer_mobile: Dealer's mobile number
            leading_count: Number of auctions where the dealer is the
            highest bidder.
            trailing_count: Number of auctions where the dealer is not
            the highest bidder.
            total_auctions: Total number of auctions the dealer participated in.

        Returns:
            str: Formatted daily auction summary message.
        """
        return f"You are leading on {leading_count} auctions and trailing on {trailing_count}."

    @staticmethod
    async def generate_inactive_dealers_message() -> tuple:
        """
        Generate a message for inactive dealers who missed auctions today.

        Returns:
            str: Formatted inactive dealers message
        """
        template = await WhatsAppTemplateManager().get_template(TEMPLATE_AUCTION_CLOSED)
        if not template:
            raise ValueError("Template 'inactive_dealers' not found")
        template_params = {
            "name": template.get("name"),
            "category": template.get("category"),
            "language": template.get("language"),
            "processed_params": {},
        }

        content = template.get("content", "")
        logging.info(f"{content=}\n\n\n{template_params=}")
        return content, template_params

    @staticmethod
    async def generate_winning_message(auctions: list[dict[str, Any]]) -> str:
        """
        Generate a message for dealer when they have won auction(s)

        Args:
            auctions (list[dict[str, Any]]): List of auctions the dealer has won

        Returns:
            str: Winning message
        """
        base_message = "Great News, we have received your bid as the highest bids for the following vehicles:\n\n"
        auction_details = []

        contact_number = ""

        for auction_info in auctions:
            auction_id = auction_info["auction_id"]
            procurement_lead_id = auction_info["procurement_lead_id"]
            final_price = auction_info["final_price"]

            vehicle_detail = VehicleRepo().get_vehicle_metadata(
                procurement_lead_id,
                is_live_auction=True,
            )

            if not vehicle_detail:
                logging.warning(
                    f"Vehicle details not found for auction {auction_id}, "
                    f"procurement lead {procurement_lead_id}",
                )
                vehicle_detail = {}

            make = vehicle_detail.get("make", "")
            model = vehicle_detail.get("model", "Vehicle")

            reg_number = vehicle_detail.get("registration_number", "")
            if reg_number:
                state_prefix = reg_number[:2].upper()
                if (
                    state_prefix in STATE_CONTACT_MAP
                    and STATE_CONTACT_MAP[state_prefix].upper() != ""
                ):
                    contact_number = STATE_CONTACT_MAP[state_prefix]

            formatted_price = format_indian_currency(final_price)

            auction_details.append(
                f"• {make} {model} - ₹{formatted_price} (Auction ID: {auction_id})",
            )

        formatted_details = "\n".join(auction_details)

        contact_info = f"\n\nFor more details, contact: {contact_number}" if contact_number else ""

        return f"{base_message}{formatted_details}{contact_info}"

    @staticmethod
    async def generate_welcome_message(dealer_name: str) -> str:
        # Get the template
        template = await WhatsAppTemplateManager().get_template(
            TEMPLATE_DEALZZZ_WELCOME_MSG,
        )
        if not template:
            raise ValueError("Template 'auction_live' not found")
        processed_params = {"1": dealer_name}
        # Create the template parameters
        template_params = {
            "name": template.get("name"),
            "category": template.get("category"),
            "language": template.get("language"),
            "processed_params": processed_params,
        }

        # Process the content by replacing placeholders
        content = template.get("content", "")
        for key, value in processed_params.items():
            content = content.replace(f"{{{{{key}}}}}", value)
        return content, template_params

    def generate_auction_bid_message(
        self,
        auction_id: int,
        vehicle_name: str,
        dealer_last_bid_amount: int,
        new_bid_amount: int,
    ) -> str:
        """
        Generates a formatted notification message for a dealer who has been
        outbid in an auction.
        Returns:
            str: A formatted message notifying the dealer that they've been
            outbid.
        """
        dealer_last_bid_amount = format_indian_currency(dealer_last_bid_amount)
        new_bid_amount = format_indian_currency(new_bid_amount)
        return f"""🚨 You're Just One Bid Away from the Top - {vehicle_name} (Auction Id: {auction_id})

📝 Last bid you placed: ₹{dealer_last_bid_amount}
📈 New highest bid: ₹{new_bid_amount}

🏁 Don't let someone else take it — raise your bid now!"""

    def generate_overtaken_bid_message(
        self,
        auction_id: int,
        latest_bid_amount: int,
        current_highest_bid: int,
        vehicle_name: str,
    ) -> str:
        """
        Generates a notification message for a dealer whose leading bid has
        been overtaken.

        Args:
            auction_id (int): The ID of the auction.
            vehicle_name (str): The name of the vehicle being auctioned.
            previous_bid_amount (int): The amount of the dealer's previous
                leading bid.
            new_bid_amount (int): The new highest bid that has overtaken the
            previous bid.

        Returns:
            str: A formatted notification message alerting the dealer they
            have been outbid.
        """
        new_bid_amount = format_indian_currency(latest_bid_amount)
        previous_bid_amount = format_indian_currency(current_highest_bid)
        return f"""🔥 Outbid! Just One Step Away from Winning {vehicle_name} (Auction Id: {auction_id})

    ⏱️ Your last bid: ₹{previous_bid_amount}
    📈 New highest bid: ₹{new_bid_amount}

    🏁 Bid now — vehicles move fast. Don't miss your shot!"""

    def generate_message_for_reserve_bid(
        self,
        latest_bid_amount: int,
        current_highest_bid: int,
    ):
        """
        Generating message if dealer place lower bid than current highest
        """
        return f""""Your bid of ₹{latest_bid_amount} has been recorded.
👉 However, the current highest bid is ₹{current_highest_bid}.
Your bid will be treated as a reserve bid and considered only
if higher bids are withdrawn or invalidated."""

    def generate_private_message(self, current_highest_bid: int):
        """
        Generate notification message for bid placed through private message
        """
        return f""""📢 Auction Update

⚡ There's been a change in the top bid!
🏆 Current Highest Bid: ₹{current_highest_bid}
Stay ahead and place your bid to get on top!"""

    @staticmethod
    def generate_message_for_procured_vehicle(
        dealer_name: str,
        vehicle_name: str,
        auction_lead_id: int,
        price: int,
        contact_details: str,
    ):
        """
        Generate a WhatsApp/SMS message for the winning dealer
        after successful vehicle procurement.
        """

        return f"""Hi {dealer_name}, 🎉

You're the winning bidder for {vehicle_name} in Auction #{auction_lead_id} for ₹{price}.
We've procured the vehicle for you.
For next steps or assistance, please connect with {contact_details}

    -Team Dealzzz"""
