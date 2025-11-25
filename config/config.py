import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # API Configuration
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    # GEMINI_MODEL = "gemini-1.5-pro"  # Or gemini-2.0-flash-exp for Gemini 3
    
    # CAPTCHA Configuration
    CAPTCHA_URL = os.getenv("CAPTCHA_URL", "https://group4.kokax.com/")
    # GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-latest")
    GEMINI_MODEL = "models/gemini-2.0-flash-001"
    
    # Agent Parameters
    MAX_ITERATIONS = int(os.getenv("MAX_ITERATIONS", 10))
    CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", 0.85))
    ROTATION_DELAY = float(os.getenv("ROTATION_DELAY", 0.8))
    HUMAN_DELAY_MIN = float(os.getenv("HUMAN_DELAY_MIN", 1.2))
    HUMAN_DELAY_MAX = float(os.getenv("HUMAN_DELAY_MAX", 2.5))
    
    # Logging
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    SAVE_SCREENSHOTS = os.getenv("SAVE_SCREENSHOTS", "true").lower() == "true"
    
    # Paths
    SCREENSHOTS_DIR = "screenshots"
    LOGS_DIR = "logs"
    
    # Selenium Configuration
    HEADLESS = False  # Set to True for production
    WINDOW_SIZE = "1920,1080"