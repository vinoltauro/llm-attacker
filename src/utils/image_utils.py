from PIL import Image
import io
import base64
import os
from datetime import datetime
from config.config import Config

def save_screenshot(screenshot_bytes, prefix="capture", subfolder=None):
    """
    Save screenshot with timestamp.
    If subfolder is provided, saves to screenshots/subfolder/
    """
    if not Config.SAVE_SCREENSHOTS:
        return None
    
    # Determine target directory
    target_dir = Config.SCREENSHOTS_DIR
    if subfolder:
        target_dir = os.path.join(target_dir, subfolder)
    
    # Ensure directory exists
    os.makedirs(target_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    filename = os.path.join(target_dir, f"{prefix}_{timestamp}.png")
    
    try:
        img = Image.open(io.BytesIO(screenshot_bytes))
        img.save(filename)
        return filename
    except Exception as e:
        print(f"Error saving screenshot: {e}")
        return None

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