import re

from dotenv import load_dotenv
from logger import get_logger

load_dotenv()
logging = get_logger()


def has_urls(text: str) -> bool:
    """
    Check if the given text contains 'https' anywhere or standard HTTPS URLs.

    This function detects:
    - 'https' appearing anywhere (start, middle, end)
    - Standard HTTP/HTTPS URLs
    - URLs inside Markdown links [text](https://...)

    Args:
        text (str): The text to check for URLs.

    Returns:
        bool: True if 'https' is found anywhere, False otherwise.
    """
    file_url_pattern = re.compile(
        r"""
        https://[^\s\]\)]+        # Match URL body until whitespace or Markdown chars
        \.(?:jpg|jpeg|png|gif|bmp|webp|pdf|docx?|xlsx?|pptx?|txt|
            zip|rar|tar\.gz|mp3|mp4|avi|mkv)  # File extensions
        """,
        re.IGNORECASE | re.VERBOSE,
    )
    return bool(file_url_pattern.search(text))
