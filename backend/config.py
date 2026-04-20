import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file
load_dotenv(override=True)

# Base directory
BASE_DIR = Path(__file__).resolve().parent

# Pinata Configuration
PINATA_JWT = os.getenv("PINATA_JWT", "")
PINATA_GATEWAY = os.getenv("PINATA_GATEWAY", "gateway.pinata.cloud")
PINATA_UPLOAD_URL = "https://uploads.pinata.cloud/v3/files"

# Download directory
DOWNLOAD_DIR = Path(os.getenv("DOWNLOAD_DIR", str(BASE_DIR / ".." / "downloads")))
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Database
DATABASE_PATH = BASE_DIR / "vault.db"
