# import undetected_chromedriver as uc
try:
    import undetected_chromedriver as uc
except ModuleNotFoundError:
    # Fallback to regular selenium if undetected-chromedriver fails
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options as ChromeOptions
    
    class uc:
        """Selenium fallback"""
        ChromeOptions = ChromeOptions
        
        @staticmethod
        def Chrome(options=None):
            return webdriver.Chrome(options=options)
        
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import time
import random
from config.config import Config
from src.utils.logger import log

class BrowserController:
    """Manages browser automation with Selenium"""
    
    def __init__(self):
        self.driver = None
        self.wait = None
    
    def start(self):
        """Initialize browser"""
        options = uc.ChromeOptions()
        
        if Config.HEADLESS:
            options.add_argument('--headless')
        
        options.add_argument(f'--window-size={Config.WINDOW_SIZE}')
        options.add_argument('--disable-blink-features=AutomationControlled')
        
        self.driver = uc.Chrome(options=options)
        self.wait = WebDriverWait(self.driver, 10)
        
        log.info("Browser started successfully")
    
    def navigate_to_captcha(self):
        """Navigate to CAPTCHA page"""
        log.info(f"Navigating to {Config.CAPTCHA_URL}")
        self.driver.get(Config.CAPTCHA_URL)
        
        # Wait for CAPTCHA to load
        time.sleep(2)
        
        try:
            self.wait.until(EC.presence_of_element_located((By.ID, "captcha-image")))
            log.info("CAPTCHA loaded successfully")
            return True
        except TimeoutException:
            log.error("CAPTCHA failed to load")
            return False
    
    def capture_screenshot(self) -> bytes:
        """Capture current page screenshot"""
        return self.driver.get_screenshot_as_png()
    
    def rotate_camera(self, direction: str):
        """
        Rotate the 3D CAPTCHA camera
        direction: "up", "down", "left", "right"
        """
        button_id = f"{direction}-btn"
        
        try:
            button = self.wait.until(EC.element_to_be_clickable((By.ID, button_id)))
            
            # Human-like delay before clicking
            time.sleep(random.uniform(Config.HUMAN_DELAY_MIN, Config.HUMAN_DELAY_MAX))
            
            button.click()
            log.info(f"Rotated camera: {direction}")
            
            # Wait for render
            time.sleep(Config.ROTATION_DELAY)
            
            return True
        except (TimeoutException, NoSuchElementException) as e:
            log.error(f"Failed to rotate {direction}: {e}")
            return False
    
    def submit_answer(self, answer: str) -> bool:
        """Submit CAPTCHA answer"""
        try:
            # Find input field
            input_field = self.wait.until(
                EC.presence_of_element_located((By.ID, "captcha-input"))
            )
            
            # Human-like typing
            time.sleep(random.uniform(0.5, 1.5))
            input_field.clear()
            input_field.send_keys(answer.upper())
            
            log.info(f"Entered answer: {answer}")
            
            # Find and click verify button
            time.sleep(random.uniform(0.8, 1.5))
            verify_btn = self.driver.find_element(By.ID, "verify-btn")
            verify_btn.click()
            
            log.info("Submitted answer")
            
            # Wait for response
            time.sleep(2)
            
            return self.check_success()
        except Exception as e:
            log.error(f"Failed to submit answer: {e}")
            return False
    
    def check_success(self) -> bool:
        """Check if CAPTCHA was solved successfully"""
        try:
            # Look for success message
            message_el = self.driver.find_element(By.ID, "message")
            message_text = message_el.text.lower()
            
            if "success" in message_text:
                log.success("✅ CAPTCHA SOLVED!")
                return True
            else:
                log.warning(f"❌ CAPTCHA FAILED: {message_text}")
                return False
        except NoSuchElementException:
            log.error("Could not find result message")
            return False
    
    def close(self):
        """Close browser"""
        if self.driver:
            self.driver.quit()
            log.info("Browser closed")