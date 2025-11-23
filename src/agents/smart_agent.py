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
    """Phase 3: Smart Active Vision Agent with Gemini 3 Reasoning"""
    
    def __init__(self):
        # Configure Gemini
        genai.configure(api_key=Config.GEMINI_API_KEY)
        
        # List of models to try in order of preference
        model_candidates = [
            "gemini-1.5-flash",           # Most stable
            "gemini-1.5-flash-latest",    
            "gemini-1.5-pro",
            "gemini-1.5-pro-latest",
            "gemini-2.0-flash-exp",
            "models/gemini-1.5-flash",
            "models/gemini-1.5-flash-latest",
            "models/gemini-1.5-pro-latest",
        ]
        
        self.model = None
        working_model = None
        
        log.info("Testing available Gemini models...")
        
        for model_name in model_candidates:
            try:
                log.info(f"Trying model: {model_name}")
                test_model = genai.GenerativeModel(model_name)
                
                # Test with a simple prompt
                test_response = test_model.generate_content("Say OK")
                
                # If we got here, it works!
                self.model = test_model
                working_model = model_name
                log.success(f"✅ Using working model: {model_name}")
                break
                
            except Exception as e:
                log.warning(f"❌ Model {model_name} failed: {str(e)[:60]}")
                continue
        
        if not self.model:
            raise Exception("❌ No working Gemini model found! Check your API key.")
        
        # Initialize other components
        self.browser = BrowserController()
        self.memory = VisualWorkingMemory()
        self.prompts = GeminiPrompts()
        
        log.info(f"✅ SmartCaptchaAgent initialized with: {working_model}")


    def start(self):
        """Start the agent"""
        self.browser.start()
        success = self.browser.navigate_to_captcha()
        
        if not success:
            raise Exception("Failed to load CAPTCHA")
    
    def analyze_view(self, screenshot_bytes: bytes, iteration: int, rotation: str) -> Dict:
        """
        Analyze current view using Gemini 3
        Returns: {characters: [...], confidence: float}
        """
        log.info(f"Analyzing view (iteration {iteration}, rotation: {rotation})")
        
        # Prepare image
        image_data = prepare_image_for_gemini(screenshot_bytes)
        
        # Build prompt
        memory_state = self.memory.get_state_summary()
        prompt = self.prompts.initial_analysis_prompt(memory_state)
        
        try:
            # Call Gemini API
            response = self.model.generate_content([
                prompt,
                {"mime_type": "image/png", "data": image_data}
            ])
            
            # Parse JSON response
            response_text = response.text.strip()
            
            # Clean markdown code blocks if present
            if response_text.startswith("```json"):
                response_text = response_text.split("```json")[1].split("```")[0].strip()
            elif response_text.startswith("```"):
                response_text = response_text.split("```")[1].split("```")[0].strip()
            
            result = json.loads(response_text)
            
            log.info(f"Gemini identified: {result['clear_characters']}")
            
            return result
        except json.JSONDecodeError as e:
            log.error(f"Failed to parse Gemini response: {e}")
            log.error(f"Raw response: {response.text}")
            return {"clear_characters": [], "ambiguous_characters": [], "total_count": 0}
        except Exception as e:
            log.error(f"Gemini API error: {e}")
            return {"clear_characters": [], "ambiguous_characters": [], "total_count": 0}
    
    def make_decision(self, iteration: int) -> Dict:
        """
        Use Gemini 3 reasoning to decide: solve or explore more
        Returns: {decision: "solve"/"explore", confidence: float, candidate: str, next_rotation: str}
        """
        log.info(f"Making decision at iteration {iteration}")
        
        memory_state = self.memory.get_state_summary()
        prompt = self.prompts.reasoning_prompt(memory_state, iteration)
        
        try:
            response = self.model.generate_content(prompt)
            response_text = response.text.strip()
            
            # Clean markdown
            if response_text.startswith("```json"):
                response_text = response_text.split("```json")[1].split("```")[0].strip()
            elif response_text.startswith("```"):
                response_text = response_text.split("```")[1].split("```")[0].strip()
            
            decision = json.loads(response_text)
            
            log.info(f"Decision: {decision['decision']} (confidence: {decision['confidence']})")
            log.info(f"Reasoning: {decision.get('reasoning', 'N/A')}")
            
            return decision
        except Exception as e:
            log.error(f"Decision making error: {e}")
            # Fallback: use simple heuristic
            return self._fallback_decision(iteration)
    
    def _fallback_decision(self, iteration: int) -> Dict:
        """Fallback decision logic if Gemini fails"""
        confidence = self.memory.get_confidence_level()
        candidate = self.memory.get_most_common_character()
        
        if confidence >= Config.CONFIDENCE_THRESHOLD or iteration >= Config.MAX_ITERATIONS - 1:
            return {
                "decision": "solve",
                "confidence": confidence,
                "candidate_duplicate": candidate,
                "reasoning": "Fallback heuristic"
            }
        else:
            # Random exploration
            directions = ["up", "down", "left", "right"]
            return {
                "decision": "explore",
                "confidence": confidence,
                "candidate_duplicate": candidate,
                "next_rotation": directions[iteration % len(directions)]
            }
    
    def verify_answer(self, candidate: str) -> bool:
        """Final verification before submitting"""
        log.info(f"Verifying candidate answer: {candidate}")
        
        memory_state = self.memory.get_state_summary()
        prompt = self.prompts.final_verification_prompt(candidate, memory_state)
        
        try:
            response = self.model.generate_content(prompt)
            response_text = response.text.strip()
            
            # Clean markdown
            if response_text.startswith("```json"):
                response_text = response_text.split("```json")[1].split("```")[0].strip()
            elif response_text.startswith("```"):
                response_text = response_text.split("```")[1].split("```")[0].strip()
            
            verification = json.loads(response_text)
            
            log.info(f"Verification result: {verification['verified']} (confidence: {verification['confidence']})")
            
            return verification['verified']
        except Exception as e:
            log.error(f"Verification error: {e}")
            return True  # Proceed anyway
    
    def solve(self) -> bool:
        """Main solving loop"""
        log.info("=" * 50)
        log.info("Starting Smart Active Vision Agent")
        log.info("=" * 50)
        
        rotations = ["initial", "up", "right", "down", "left"]
        
        for iteration in range(Config.MAX_ITERATIONS):
            log.info(f"\n--- Iteration {iteration + 1}/{Config.MAX_ITERATIONS} ---")
            
            # Capture current view
            screenshot = self.browser.capture_screenshot()
            screenshot_path = save_screenshot(screenshot, prefix=f"iter{iteration}")
            
            # Analyze with Gemini
            if iteration == 0:
                rotation = "initial"
            else:
                rotation = rotations[iteration % len(rotations)]
            
            analysis = self.analyze_view(screenshot, iteration, rotation)
            
            # Store in memory
            observation = ObservationRecord(
                iteration=iteration,
                rotation=rotation,
                characters=analysis['clear_characters'],
                confidence=analysis.get('total_count', 0) / max(len(analysis['clear_characters']), 1),
                screenshot_path=screenshot_path
            )
            self.memory.add_observation(observation)
            
            # Make decision
            decision = self.make_decision(iteration)
            
            if decision['decision'] == 'solve' or iteration == Config.MAX_ITERATIONS - 1:
                # Time to solve!
                candidate = decision.get('candidate_duplicate')
                
                if not candidate:
                    candidate = self.memory.get_most_common_character()
                
                if not candidate:
                    log.error("No candidate found! Cannot solve.")
                    return False
                
                # Verify answer
                verified = self.verify_answer(candidate)
                
                if verified:
                    log.success(f"Final answer: {candidate}")
                    success = self.browser.submit_answer(candidate)
                    return success
                else:
                    log.warning("Verification failed, but submitting anyway...")
                    success = self.browser.submit_answer(candidate)
                    return success
            else:
                # Explore more
                next_rotation = decision.get('next_rotation', 'right')
                log.info(f"Exploring: rotating {next_rotation}")
                self.browser.rotate_camera(next_rotation)
                time.sleep(0.5)
        
        log.error("Max iterations reached without solution")
        return False
    
    def close(self):
        """Cleanup"""
        self.browser.close()