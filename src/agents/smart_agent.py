import google.generativeai as genai
import json
import time
from collections import defaultdict
from typing import Optional, List, Dict
from config.config import Config
from src.agents.browser_controller import BrowserController
from src.utils.image_utils import save_screenshot, prepare_image_for_gemini
from src.utils.logger import log

# =============================================================================
# SPATIAL TRACKER LOGIC
# =============================================================================

class ObjectTracker:
    """
    Tracks 3D objects across frames based on X-axis screen position.
    Uses strict spatial logic instead of temporal "gaps".
    """
    def __init__(self):
        # Stores active tracks: { track_id: {'char': 'A', 'last_x': 0.5, 'missed_frames': 0} }
        self.tracks = {} 
        self.next_track_id = 0
        
    def update(self, detections: list):
        """
        Update tracks with new detections from the current frame.
        detections: list of dicts {'char': 'A', 'x': 0.5, 'confidence': float}
        """
        # Tolerance for object movement between 15-degree rotations.
        # Orthographic shift varies by Z-depth, so we use a generous window (20% of screen).
        MATCH_TOLERANCE = 0.20 
        
        used_detections = set()
        active_track_ids = set()
        
        # 1. Match new detections to existing tracks (Nearest Neighbor)
        for track_id, track in self.tracks.items():
            best_match_idx = -1
            min_dist = 100
            
            for i, det in enumerate(detections):
                if i in used_detections: continue
                if det['char'] != track['char']: continue
                
                # Calculate distance (simple 1D check)
                dist = abs(det['x'] - track['last_x'])
                
                if dist < min_dist and dist < MATCH_TOLERANCE:
                    min_dist = dist
                    best_match_idx = i
            
            if best_match_idx != -1:
                # Update existing track with new position
                self.tracks[track_id]['last_x'] = detections[best_match_idx]['x']
                self.tracks[track_id]['missed_frames'] = 0
                used_detections.add(best_match_idx)
                active_track_ids.add(track_id)
            else:
                # Track lost temporarily (maybe occluded or rotated off-screen)
                self.tracks[track_id]['missed_frames'] += 1
                # Keep memory of the object for 5 frames (~75 degrees)
                if self.tracks[track_id]['missed_frames'] < 5: 
                    active_track_ids.add(track_id)
        
        # 2. Create NEW tracks for unmatched detections
        for i, det in enumerate(detections):
            if i not in used_detections:
                self.tracks[self.next_track_id] = {
                    'char': det['char'], 
                    'last_x': det['x'], 
                    'missed_frames': 0
                }
                log.info(f"🆕 New Object Tracked: '{det['char']}' (ID: {self.next_track_id}) at x={det['x']:.2f}")
                self.next_track_id += 1
        
        # 3. Prune dead tracks (lost for too long)
        self.tracks = {k: v for k, v in self.tracks.items() if v['missed_frames'] < 5}

    def get_winner(self) -> Optional[str]:
        """
        Returns a character if it has >= 2 DISTINCT tracks.
        This proves physically separate instances exist.
        """
        counts = defaultdict(int)
        for t in self.tracks.values():
            counts[t['char']] += 1
            
        for char, count in counts.items():
            if count >= 2:
                return char
        return None

# =============================================================================
# SMART AGENT
# =============================================================================

class SmartCaptchaAgent:
    """Phase 5: Spatial Tracking Agent"""
    
    def __init__(self):
        genai.configure(api_key=Config.GEMINI_API_KEY)
        
        # Prioritize Multimodal models (Flash 2.0 or 1.5)
        model_candidates = [
            "models/gemini-2.0-flash-001",
            "models/gemini-1.5-flash-latest",
            "models/gemini-1.5-pro",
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
        self.tracker = ObjectTracker()

    def start(self):
        self.browser.start()
        if not self.browser.navigate_to_captcha():
            raise Exception("Failed to load CAPTCHA")
    
    def get_spatial_analysis_prompt(self) -> str:
        """
        Specific prompt for the spatial tracker. 
        Requests X-coordinates for every visible character.
        """
        return """You are the vision system for a robot. Analyze this 3D CAPTCHA frame.
        
        Task: Identify every character and its horizontal position (x-axis centroid).
        - x=0.0 is the far left edge of the image.
        - x=1.0 is the far right edge of the image.
        
        Output JSON format (NO markdown, JUST JSON):
        {
          "detections": [
             {"char": "A", "x": 0.15}, 
             {"char": "B", "x": 0.50},
             {"char": "A", "x": 0.85} 
          ]
        }
        
        Rules:
        1. If a character is partially visible but identifiable, include it.
        2. If the SAME character appears twice in this SINGLE image (e.g. left and right), list BOTH entries separately.
        3. Ignore background noise. Focus on the main floating 3D text.
        """

    def analyze_view(self, screenshot_bytes: bytes) -> list:
        """
        Sends image to Gemini and parses the spatial JSON response.
        """
        image_data = prepare_image_for_gemini(screenshot_bytes)
        prompt = self.get_spatial_analysis_prompt()
        
        try:
            response = self.model.generate_content([
                prompt,
                {"mime_type": "image/png", "data": image_data}
            ])
            
            text = response.text.strip()
            # Clean up markdown if present
            if "```json" in text: text = text.split("```json")[1].split("```")[0].strip()
            elif "```" in text: text = text.split("```")[1].split("```")[0].strip()
            
            data = json.loads(text)
            detections = data.get('detections', [])
            log.info(f"👁️ Gemini saw: {len(detections)} objects -> {[d['char'] for d in detections]}")
            return detections
            
        except Exception as e:
            log.warning(f"Gemini analysis failed or empty: {e}")
            return []

    def solve(self) -> bool:
        log.info("=" * 50)
        log.info("Starting Phase 5: Spatial Tracking Scan")
        log.info("=" * 50)
        
        # 1. Initial Setup: Tilt UP to get a "Bird's Eye" view
        # This reduces occlusion significantly.
        log.info("🔭 Tilting Camera UP for better angle...")
        self.browser.rotate_camera("up")
        time.sleep(0.5)
        self.browser.rotate_camera("up")
        time.sleep(0.5)
        
        # 2. Continuous Orbit Loop
        for iteration in range(Config.MAX_ITERATIONS):
            log.info(f"\n--- Scan Iteration {iteration + 1}/{Config.MAX_ITERATIONS} ---")
            
            # A. Capture
            screenshot = self.browser.capture_screenshot()
            save_screenshot(screenshot, prefix=f"iter{iteration}")
            
            # B. Analyze (Get coordinates)
            detections = self.analyze_view(screenshot)
            
            # C. Update Tracker (The Brain)
            self.tracker.update(detections)
            
            # D. Check for Winner
            winner = self.tracker.get_winner()
            if winner:
                log.success(f"🎉 DUPLICATE CONFIRMED! '{winner}' exists as 2 distinct physical objects.")
                return self.browser.submit_answer(winner)

            # E. Intelligent Rotation
            # Change latitude every 15 iterations (~225 deg) to cover blind spots
            if iteration == 15:
                 log.info("🔄 Changing Latitude: Tilting DOWN...")
                 self.browser.rotate_camera("down")
                 time.sleep(0.5)
                 self.browser.rotate_camera("down")
            else:
                 # Standard Orbit (matches ANGLE_STEP=15 in renderer)
                 self.browser.rotate_camera("left")
            
            # Wait for render (essential for valid tracking)
            time.sleep(Config.ROTATION_DELAY)
            
        return False
    
    def close(self):
        self.browser.close()