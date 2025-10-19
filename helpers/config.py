"""
Configuration Helper

Loads environment variables with sensible defaults.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file from project root
PROJECT_ROOT = Path(__file__).parent.parent
ENV_FILE = PROJECT_ROOT / '.env'

if ENV_FILE.exists():
    load_dotenv(ENV_FILE)


def get_int_env(key: str, default: int) -> int:
    """Get integer environment variable with default"""
    try:
        return int(os.getenv(key, default))
    except (ValueError, TypeError):
        return default


def get_float_env(key: str, default: float) -> float:
    """Get float environment variable with default"""
    try:
        return float(os.getenv(key, default))
    except (ValueError, TypeError):
        return default


# Rate Limiting Configuration
# More conservative defaults to avoid quota issues
BATCH_SIZE = get_int_env('BATCH_SIZE', 30)  # Reduced from 50
BATCH_DELAY_SECONDS = get_float_env('BATCH_DELAY_SECONDS', 2.0)  # Increased from 1.2
MAX_RETRIES = get_int_env('MAX_RETRIES', 2)  # Reduced from 3 (retries count against quota!)
RETRY_DELAY_SECONDS = get_float_env('RETRY_DELAY_SECONDS', 5.0)  # Increased from 2.0

# Validate configuration
if not 1 <= BATCH_SIZE <= 100:
    BATCH_SIZE = 50
if BATCH_DELAY_SECONDS < 0:
    BATCH_DELAY_SECONDS = 1.2
if MAX_RETRIES < 0:
    MAX_RETRIES = 3
if RETRY_DELAY_SECONDS < 0:
    RETRY_DELAY_SECONDS = 2.0
