import requests
import uuid
import time
import os
import concurrent.futures
from urllib.parse import urljoin
from src.agents.smart_agent import SmartCaptchaAgent
from src.utils.logger import log
from src.utils.image_utils import save_screenshot
from config.config import Config

class FastCaptchaAgent(SmartCaptchaAgent):
    """
    A high-speed attacker that bypasses Selenium/Browser completely.
    It fetches images directly from the API in parallel and uses Gemini to solve.
    """
    
    def __init__(self):
        super().__init__()
        self.session_id = None
        self.fingerprint = f"fp_{uuid.uuid4().hex[:16]}"
        
        base = Config.CAPTCHA_URL
        if not base.endswith('/'): base += '/'
        self.api_base = urljoin(base, "api/captcha/")

    def start(self):
        log.info(f"Starting FAST Attack on {self.api_base}")
        abs_log_path = os.path.abspath(Config.LOGS_DIR)
        log.info(f"Full execution logs are being saved to: {abs_log_path}")
        
        try:
            log.info("Attempting to create CAPTCHA session via API...")
            resp = requests.post(
                urljoin(self.api_base, "create"), 
                json={"fingerprint": self.fingerprint},
                timeout=10
            )
            
            if resp.status_code != 200:
                raise Exception(f"API Error: {resp.text}")
                
            data = resp.json()
            self.session_id = data['sessionId']
            log.info(f"Session successfully created. Session ID: {self.session_id}")
            
        except Exception as e:
            log.error(f"Failed to initialize session: {e}")
            raise

    def fetch_angle(self, rot_x, rot_y):
        """Fetches a single image angle from the API"""
        try:
            url = urljoin(self.api_base, f"image/{self.session_id}")
            params = {'rotX': rot_x, 'rotY': rot_y, 't': int(time.time() * 1000)}
            
            resp = requests.get(url, params=params, timeout=5)
            
            if resp.status_code == 200:
                return (resp.content, rot_y)
            else:
                log.warning(f"Failed to fetch angle {rot_y}. Status Code: {resp.status_code}")
                return None
        except Exception as e:
            log.warning(f"Exception while fetching angle {rot_y}: {e}")
            return None

    def solve(self):
        log.info("Starting parallel image acquisition routine...")
        
        # Define the scan path (Standard orbit)
        angles_to_scan = [0, 15, 30, 45, 60, 75, 90, 105]
        frame_buffer = []

        log.info(f"Target angles for scan: {angles_to_scan}")

        start_time = time.time()
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
            future_to_angle = {
                executor.submit(self.fetch_angle, 0, angle): angle 
                for angle in angles_to_scan
            }
            
            for future in concurrent.futures.as_completed(future_to_angle):
                result = future.result()
                if result:
                    frame_buffer.append(result)

        elapsed = time.time() - start_time
        log.info(f"Acquisition complete. Downloaded {len(frame_buffer)} images in {elapsed:.2f} seconds.")

        frame_buffer.sort(key=lambda x: x[1])

        # Analysis
        for image_bytes, angle in frame_buffer:
            # --- UPDATED: Save to Session Folder ---
            save_screenshot(image_bytes, prefix=f"angle_{angle}", subfolder=self.session_id)
            # ---------------------------------------

            log.info(f"--- Analyzing frame at angle {angle} degrees ---")
            
            detections = self.analyze_view(image_bytes)
            
            # Simple Logs (Logic reverted to core)
            if detections:
                log.info(f"Gemini Vision Output (Angle {angle}):")
                for i, det in enumerate(detections):
                    log.info(f"  Object {i+1}: '{det['char']}' found at X={det['x']}")
            else:
                log.warning(f"Gemini Vision Output (Angle {angle}): No objects detected.")

            self.tracker.update(detections)
            
            winner = self.tracker.get_winner()
            if winner:
                log.info("Object Tracker State: Duplicate confirmed via spatial persistence.")
                log.info(f"Target identified: '{winner}'")
                return self.submit_answer(winner)
        
        log.error("Scan complete. No duplicate could be confirmed with high confidence.")
        return False

    def submit_answer(self, answer):
        """Direct API Submission (No Mouse Spoofing - Reverted to Core)"""
        log.info(f"Submitting answer '{answer}' to API...")
        
        payload = {
            "sessionId": self.session_id,
            "userInput": answer,
            "fingerprint": self.fingerprint,
            # Empty mouse data triggers the "fail-open" policy
            "mouseData": {
                "events": [],
                "startTime": time.time() * 1000,
                "sessionId": self.session_id
            }
        }
        
        try:
            resp = requests.post(
                urljoin(self.api_base, "verify"),
                json=payload,
                timeout=5
            )
            result = resp.json()
            
            log.info(f"Full Server Response: {result}")
            
            if result.get('success'):
                log.success(f"VERIFICATION SUCCESSFUL. Server Message: {result.get('message')}")
                return True
            else:
                log.error(f"VERIFICATION FAILED. Server Message: {result.get('message')}")
                return False
                
        except Exception as e:
            log.error(f"Submission error: {e}")
            return False
            
    def close(self):
        pass 

if __name__ == "__main__":
    agent = FastCaptchaAgent()
    try:
        agent.start()
        agent.solve()
    except KeyboardInterrupt:
        log.warning("Process interrupted by user")
    except Exception as e:
        log.exception(f"Fatal execution error: {e}")