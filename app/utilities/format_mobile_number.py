import re


def format_phone_number(mobile_number: str) -> str:
    """
    Format Indian mobile numbers to standard +91 format.

    Args:
        mobile_number: A string containing an Indian mobile number in various formats

    Returns:
        Standardized Indian mobile number in +91XXXXXXXXXX format

    Raises:
        ValueError: If the number doesn't conform to Indian mobile number standards
    """

    if not mobile_number:
        raise ValueError("Mobile number cannot be empty")

    # Use regex to extract digits and handle different formats
    match = re.match(r"^(?:\+91|91|0)?(\d{10})$", mobile_number)
    if not match:
        raise ValueError("Invalid mobile number format")

    # Extract the 10-digit number
    number = match.group(1)

    # Return the formatted number with +91
    return f"+91{number}"
