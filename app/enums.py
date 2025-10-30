from enum import Enum


class MessageSenderType(Enum):
    CONTACT = "Contact"  # This is user
    USER = "User"  # This is agent
    UNKNOWN = "unknown"


class DealerCategoryChoices(Enum):
    DAP = "DAP"


class LeadStatusChoices(Enum):
    NOT_SHARED = "NOT_SHARED"
    SHARED = "SHARED"
    PROCURED = "PROCURED"


class AuctionStatusChoices(Enum):
    SCHEDULED = "SCHEDULED"
    LIVE = "LIVE"
    AUCTION_ENDED = "AUCTION_ENDED"
    AWAITING_WINNER_SELECTION = "AWAITING_WINNER_SELECTION"
    WINNER_SELECTED = "WINNER_SELECTED"
    REJECTED_BY_WINNER = "REJECTED_BY_WINNER"
    NO_BIDS = "NO_BIDS"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"
    AGREED_BY_WINNER = "AGREED_BY_WINNER"
    SOLD = "SOLD"
    AUCTION_ENDED_INITIATED = "AUCTION_ENDED_INITIATED"


class ChatwootEventType(Enum):
    MESSAGE_CREATED = "message_created"
    MESSAGE_UPDATED = "message_updated"
    CONVERSATION_CREATED = "conversation_created"


class IndianStates(Enum):
    ANDHRA_PRADESH = "AP"
    ARUNACHAL_PRADESH = "AR"
    ASSAM = "AS"
    BIHAR = "BR"
    CHHATTISGARH = "CG"
    GOA = "GA"
    GUJARAT = "GJ"
    HARYANA = "HR"
    HIMACHAL_PRADESH = "HP"
    JHARKHAND = "JH"
    KARNATAKA = "KA"
    KERALA = "KL"
    MADHYA_PRADESH = "MP"
    MAHARASHTRA = "MH"
    MANIPUR = "MN"
    MEGHALAYA = "ML"
    MIZORAM = "MZ"
    NAGALAND = "NL"
    ODISHA = "OR"
    PUNJAB = "PB"
    RAJASTHAN = "RJ"
    SIKKIM = "SK"
    TAMIL_NADU = "TN"
    TELANGANA = "TS"
    TRIPURA = "TR"
    UTTAR_PRADESH = "UP"
    UTTARAKHAND = "UK"
    WEST_BENGAL = "WB"

    # Union Territories
    ANDAMAN_AND_NICOBAR_ISLANDS = "AN"
    CHANDIGARH = "CH"
    DADRA_NAGAR_HAVELI_DAMAN_DIU = "DN"
    DELHI = "DL"
    LAKSHADWEEP = "LD"
    PUDUCHERRY = "PY"
    LADAKH = "LA"
    JAMMU_AND_KASHMIR = "JK"

    @classmethod
    def get_state_code(cls, state_name: str):
        """Returns the state code for a given state name."""
        normalized_name = state_name.replace(" ", "_").upper()
        return cls.__members__.get(normalized_name, None)

    @classmethod
    def get_all_states(cls):
        """Returns a dictionary of all states and their codes."""
        return {state.name.replace("_", " ").title(): state.value for state in cls}


class WhatsappAvailabilityType(Enum):
    IN_STOCK = "in stock"
    OUT_OF_STOCK = "out of stock"


class VehicleConditionType(Enum):
    USED = "used"


class WhatsappCatalogCityType(Enum):
    BANGALORE = "Bangalore"
    CHENNAI = "Chennai"
    PUDUCHERRY = "Puducherry"


class WhatsappCustomLabelType(Enum):
    KARNATAKA = "Karnataka"
    TAMILNADU = "Tamil Nadu"
    PUDUCHERRY = "Puducherry"


class MetaCatalogStatusType(Enum):
    STARTED = "started"
    FINISHED = "finished"


class ProcurementPartnerCategory(Enum):
    NBFC = "NBFC"
    EXCHANGE = "EXCHANGE"
    DAP = "DAP"


class ProcurementPartnerPreferredLanguage(Enum):
    HINDI = "Hindi"
    ENGLISH = "English"
    GUJARATI = "Gujarati"
    MARATHI = "Marathi"
    KANNADA = "Kannada"
    TAMIL = "Tamil"
    TELUGU = "Telugu"
    BENGALI = "Bengali"
    MALAYALAM = "Malayalam"
    PUNJABI = "Punjabi"
    ODIA = "Odia"
    ASSAMESE = "Assamese"
    URDU = "Urdu"


class PresignedUrlOperationType(Enum):
    GET = "get"
    PUT = "put"

    @classmethod
    def values(cls):
        return [item.value for item in cls]


class CityChoices(Enum):
    BANGALORE = "Bangalore"
    CHENNAI = "Chennai"
    COIMBATORE = "Coimbatore"
    TIRUPPUR = "Tiruppur"
    SALEM = "Salem"
    PUDUCHERRY = "Puducherry"
    ERODE = "Erode"
    MADURAI = "Madurai"
    MYSURU = "Mysuru"
    BIDADI = "Bidadi"
    CHIKMAGALUR = "Chikmangalur"
    CHITRADURGA = "Chitradurga"
    DAKSHINA_KANNADA = "Dakshina Kannada"
    DAVANAGERE = "Davanagere"
    HASSAN = "Hassan"
    HAVERI = "Haveri"
    HUBLI = "Hubli"
    MANGALORE = "Mangalore"
    RAMANAGARA = "Ramanagara"
    SHIMOGA = "Shimoga"
    TUMKUR = "Tumkur"
    UDUPI = "Udupi"
    CHENGALPET = "Chengalpet"
    CHIDAMBARAM = "Chidambaram"
    DHARAPURAM = "Dharapuram"
    DINDUKAL = "Dindukal"
    GOBICHETTIPALAYAM = "Gobichettipalayam"
    HOSUR = "Hosur"
    KALLAKURICHI = "Kallakurichi"
    KANCHIPURAM = "Kanchipuram"
    KARAIKUDI = "Karaikudi"
    KARUR = "Karur"
    KRISHNAGIRI = "Krishnagiri"
    KUMBAKONAM = "Kumbakonam"
    MANDYA = "Mandya"
    NAGERCOIL = "Nagercoil"
    NAPATTINAM = "Napattinam"
    PARAMAKUDI = "Paramakudi"
    PERAMBALUR = "Perambalur"
    PUDUKOTTAI = "Pudukottai"
    RAMANATHAPURAM = "Ramanathapuram"
    SIVAGANGA = "Sivaganga"
    SIVASKASI = "Sivaskasi"
    SRIRANGAM = "Srirangam"
    TANJORE = "Tanjore"
    TENKASI = "Tenkasi"
    THANJAVUR = "Thanjavur"
    THENI = "Theni"
    THIRUNELVELI = "Thirunelveli"
    THIRUVALLUR = "Thiruvallur"
    TIRUPATTUR = "Tirupattur"
    TIRUVANAMALAI = "Tiruvanamalai"
    TRICHY = "Trichy"
    TUTICORIN = "Tuticorin"
    VANIYAMBADI = "Vaniyambadi"
    VELLORE = "Vellore"
    VILLUPURAM = "Villupuram"

    @classmethod
    def values(cls) -> set:
        return {city.value for city in cls}

    @classmethod
    def names(cls) -> set:
        return {city.name for city in cls}

    @classmethod
    def has_value(cls, value: str) -> bool:
        return value in cls._value2member_map_

    @classmethod
    def normalize(cls, value: str) -> str:
        """Return Enum member if value is valid, else raise ValueError."""
        for member in cls:
            if member.value.lower() == value.lower() or member.name.lower() == value.lower():
                return member
        raise ValueError(f"{value} is not a valid city choice.")


class VehicleMediaTypes(Enum):
    IMAGE = "images"
    VIDEO = "videos"


class AlertStatus(Enum):
    SUCCESS = "successful"
    FAILED = "failed"


class BidStatus(Enum):
    VALID = "Valid"  # Bid meets auction rules
    INVALID = "Invalid"  # Bid rejected due to rule violation
    RESERVED = "Reserved"  # Provisional / awaiting confirmation
    REVISED = "Revised"  # Bid updated/revised by admin
    DELETED = "Deleted"  # Bid deleted by admin
