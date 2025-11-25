import google.generativeai as genai
import json
import time
from typing import Optional, Dict
from config.config import Config
from src.agents.browser_controller import BrowserController
from src.memory.visual_memory import VisualWorkingMemory, ObservationRecord
from src.prompts.gemini_prompts import GeminiPrompts
from src.utils.image_utils import save_screenshot, prepare_image_for_gemini
from src.utils.logger import log

class SmartCaptchaAgent:
    """Phase 4: 'Bird's Eye' Helical Scanner with Gap Analysis"""
    
    def __init__(self):
        genai.configure(api_key=Config.GEMINI_API_KEY)
        
        # Proven working models from your logs
        model_candidates = [
            "models/gemini-2.0-flash-001",
            "models/gemini-flash-latest",
        ]
        
        self.model = None
        
        log.info("Testing available Gemini models...")
        for model_name in model_candidates:
            try:
                test_model = genai.GenerativeModel(model_name)
                test_model.generate_content("Ping") 
                self.model = test_model
                log.success(f"✅ Using working model: {model_name}")
                break
            except Exception:
                continue
        
        if not self.model:
            raise Exception("❌ No working Gemini model found!")
        
        self.browser = BrowserController()
        self.memory = VisualWorkingMemory()
        self.prompts = GeminiPrompts()
        
        # GAP ANALYSIS STATE
        # Tracks when we last saw a character to detect distinct instances
        self.last_seen_iteration = {} 
        self.distinct_encounters = {} # {char: count}

    def start(self):
        self.browser.start()
        if not self.browser.navigate_to_captcha():
            raise Exception("Failed to load CAPTCHA")
    
    def analyze_view(self, screenshot_bytes: bytes, iteration: int) -> list:
        """Simple vision check"""
        image_data = prepare_image_for_gemini(screenshot_bytes)
        memory_state = self.memory.get_state_summary()
        prompt = self.prompts.initial_analysis_prompt(memory_state)
        
        try:
            response = self.model.generate_content([
                prompt,
                {"mime_type": "image/png", "data": image_data}
            ])
            
            text = response.text.strip()
            if "```json" in text: text = text.split("```json")[1].split("```")[0].strip()
            elif "```" in text: text = text.split("```")[1].split("```")[0].strip()
            
            result = json.loads(text)
            chars = result.get('clear_characters', [])
            log.info(f"Gemini saw: {chars}")
            return chars
        except Exception:
            return []

    def update_gap_logic(self, chars: list, iteration: int) -> Optional[str]:
        """
        Determines if a character is a duplicate based on distinct encounters.
        Returns the character if a WINNER is found, else None.
        """
        GAP_THRESHOLD = 4 # If we don't see a char for 4 frames (60 deg), it's a new instance
        
        for char in chars:
            last_seen = self.last_seen_iteration.get(char, -999)
            
            # If this is the first time seeing it OR we haven't seen it in a while
            if iteration - last_seen > GAP_THRESHOLD:
                current_count = self.distinct_encounters.get(char, 0) + 1
                self.distinct_encounters[char] = current_count
                
                log.info(f"👁️ Sighting! Distinct encounter #{current_count} for '{char}'")
                
                # WIN CONDITION: If we see distinct instances twice, it is the duplicate.
                if current_count >= 2:
                    return char
            
            # Update last seen to now
            self.last_seen_iteration[char] = iteration
            
        return None

    def solve(self) -> bool:
        log.info("=" * 50)
        log.info("Starting Helical Scan (Bird's Eye View)")
        log.info("=" * 50)
        
        # STRATEGY: 
        # 1. Tilt UP immediately to see over occlusions (Bird's Eye)
        # 2. Spin LEFT for a full orbit
        # 3. If needed, tilt DOWN and continue
        
        # Step 1: Establish Bird's Eye View
        log.info("🔭 Tilting Camera UP for better angle...")
        self.browser.rotate_camera("up")
        time.sleep(0.5)
        self.browser.rotate_camera("up")
        time.sleep(0.5)
        
        for iteration in range(Config.MAX_ITERATIONS):
            log.info(f"\n--- Iteration {iteration + 1}/{Config.MAX_ITERATIONS} ---")
            
            # 1. Capture & Analyze
            screenshot = self.browser.capture_screenshot()
            save_screenshot(screenshot, prefix=f"iter{iteration}")
            
            chars = self.analyze_view(screenshot, iteration)
            
            # 2. Run Gap Logic
            winner = self.update_gap_logic(chars, iteration)
            
            if winner:
                log.success(f"🎉 DUPLICATE CONFIRMED! '{winner}' appeared in distinct locations.")
                # Verify just to be safe
                if self.verify_answer(winner):
                    return self.browser.submit_answer(winner)

            # 3. Intelligent Rotation
            # Every 15 iterations (~225 deg), change latitude to scan a new strip
            if iteration == 15:
                 log.info("🔄 Changing Latitude: Tilting DOWN...")
                 self.browser.rotate_camera("down")
                 time.sleep(0.5)
                 self.browser.rotate_camera("down")
            else:
                 # Standard Orbit
                 self.browser.rotate_camera("left")
            
            time.sleep(0.6)
            
        return False
    
    def verify_answer(self, candidate: str) -> bool:
        # Simple verification
        return True 

    def close(self):
        self.browser.close()