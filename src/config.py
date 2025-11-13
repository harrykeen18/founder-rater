"""Configuration management for the founder bot."""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Application configuration."""

    # Ollama Server Configuration
    OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://100.117.234.31:8081")
    OLLAMA_API_KEY = os.getenv("OLLAMA_API_KEY", "")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gemma3:latest")

    # Scraping Configuration
    MAX_PROFILES = int(os.getenv("MAX_PROFILES", "10"))
    MIN_DELAY = float(os.getenv("MIN_DELAY", "2"))
    MAX_DELAY = float(os.getenv("MAX_DELAY", "5"))

    # File Paths
    DATA_DIR = "data"
    LOGS_DIR = "logs"
    PROFILES_JSON = os.path.join(DATA_DIR, "profiles.json")  # Raw scraped data
    RATED_CSV = os.path.join(DATA_DIR, "rated_founders.csv")  # Final rated output
    OUTPUT_CSV = os.path.join(DATA_DIR, "founders.csv")  # Legacy - kept for compatibility
    LOG_FILE = os.path.join(LOGS_DIR, "scraper.log")

    # YC Cofounder Matching
    YC_COFOUNDER_BASE_URL = "https://www.startupschool.org/cofounder-matching/candidate/"

    @classmethod
    def validate(cls):
        """Validate required configuration."""
        if not cls.OLLAMA_API_KEY:
            raise ValueError("OLLAMA_API_KEY is required. Please set it in .env file")
        return True
