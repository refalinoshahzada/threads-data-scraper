from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILES_DIR = ROOT / "profiles"

BASE_URL = "https://www.threads.com"

START_UTC = datetime(2026, 9, 2, 17, 0, tzinfo=timezone.utc)
END_UTC = datetime(2026, 9, 30, 17, 0, tzinfo=timezone.utc)

DELAY_MIN = 3.0
DELAY_MAX = 7.0

DEFAULT_PROFILE = "account_a"
KEYWORDS_FILE = ROOT / "keywords.txt"
MAX_PAGES_RECENT = 1500
MAX_PAGES_TOP = 50
RECENT_PROBE_PAGES = 50
STOP_PAGES_BEFORE_START = 2
STALE_SCROLLS = 4
MIN_REPLIES_TO_CRAWL = 1
MAX_REPLY_SCROLLS = 15
REPLIES_PER_SCROLL = 20
EXPORT_EVERY_POSTS = 10

try:
    from config_local import SALT
except ImportError:
    SALT = None

