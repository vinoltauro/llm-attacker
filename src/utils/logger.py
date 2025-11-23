from loguru import logger
import sys
from config.config import Config

def setup_logger():
    """Configure loguru logger"""
    logger.remove()  # Remove default handler
    
    # Console handler
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
        level=Config.LOG_LEVEL
    )
    
    # File handler
    logger.add(
        f"{Config.LOGS_DIR}/attacker_{{time}}.log",
        rotation="500 MB",
        retention="10 days",
        level="DEBUG"
    )
    
    return logger

# Export the logger instance
log = setup_logger()