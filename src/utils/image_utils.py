from PIL import Image
import io
import base64
from datetime import datetime
from config.config import Config

def save_screenshot(screenshot_bytes, prefix="capture"):
    """Save screenshot with timestamp"""
    if not Config.SAVE_SCREENSHOTS:
        return None
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    filename = f"{Config.SCREENSHOTS_DIR}/{prefix}_{timestamp}.png"
    
    img = Image.open(io.BytesIO(screenshot_bytes))
    img.save(filename)
    
    return filename

def encode_image_to_base64(image_bytes):
    """Encode image bytes to base64 for Gemini API"""
    return base64.b64encode(image_bytes).decode('utf-8')

def prepare_image_for_gemini(screenshot_bytes):
    """Prepare image in format required by Gemini"""
    img = Image.open(io.BytesIO(screenshot_bytes))
    
    # Optionally resize for faster processing
    # img = img.resize((800, 800), Image.LANCZOS)
    
    # Convert back to bytes
    output = io.BytesIO()
    img.save(output, format='PNG')
    return output.getvalue()