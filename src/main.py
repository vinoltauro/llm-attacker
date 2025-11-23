#!/usr/bin/env python3
"""
Phase 3: Smart Active Vision CAPTCHA Attacker
Entry point
"""

import sys
from src.agents.smart_agent import SmartCaptchaAgent
from src.utils.logger import log
from config.config import Config

def main():
    """Main execution"""
    log.info("=" * 60)
    log.info("Smart Active Vision CAPTCHA Attacker - Phase 3")
    log.info("=" * 60)
    log.info(f"Target: {Config.CAPTCHA_URL}")
    # log.info(f"Model: {Config.GEMINI_MODEL}")
    log.info(f"Max Iterations: {Config.MAX_ITERATIONS}")
    log.info(f"Confidence Threshold: {Config.CONFIDENCE_THRESHOLD}")
    log.info("=" * 60)
    
    agent = SmartCaptchaAgent()
    
    try:
        # Start agent
        agent.start()
        
        # Solve CAPTCHA
        success = agent.solve()
        
        if success:
            log.success("🎉 CAPTCHA DEFEATED!")
            return 0
        else:
            log.error("😞 CAPTCHA FAILED")
            return 1
    
    except KeyboardInterrupt:
        log.warning("Interrupted by user")
        return 130
    
    except Exception as e:
        log.exception(f"Fatal error: {e}")
        return 1
    
    finally:
        agent.close()

if __name__ == "__main__":
    sys.exit(main())