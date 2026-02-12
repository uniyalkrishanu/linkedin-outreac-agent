"""
Utility functions for the LinkedIn Outreach Agent
"""
import yaml
import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_config(config_path: str = "config/config.yaml") -> Dict[str, Any]:
    """Load configuration from YAML file"""
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        logger.info(f"Configuration loaded from {config_path}")
        return config
    except Exception as e:
        logger.error(f"Error loading config: {e}")
        raise


def load_prompt_template(prompt_name: str) -> str:
    """Load a prompt template from the prompts directory"""
    prompt_path = Path(f"prompts/{prompt_name}")
    try:
        with open(prompt_path, 'r', encoding='utf-8') as f:
            template = f.read()
        logger.info(f"Loaded prompt template: {prompt_name}")
        return template
    except Exception as e:
        logger.error(f"Error loading prompt {prompt_name}: {e}")
        raise


def save_json(data: Dict[str, Any], filepath: str) -> None:
    """Save data as JSON file"""
    try:
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
        logger.info(f"Saved JSON to {filepath}")
    except Exception as e:
        logger.error(f"Error saving JSON to {filepath}: {e}")
        raise


def load_json(filepath: str) -> Dict[str, Any]:
    """Load data from JSON file"""
    try:
        with open(filepath, 'r') as f:
            data = json.load(f)
        logger.info(f"Loaded JSON from {filepath}")
        return data
    except Exception as e:
        logger.error(f"Error loading JSON from {filepath}: {e}")
        raise


def format_timestamp() -> str:
    """Get current timestamp as formatted string"""
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def validate_api_key(api_key: str) -> bool:
    """Validate Anthropic API key format"""
    if not api_key or api_key == "your-api-key-here":
        logger.error("Invalid or missing API key in config")
        return False
    if not api_key.startswith("sk-ant-"):
        logger.warning("API key format looks unusual")
    return True


def clean_linkedin_url(url: str) -> str:
    """Clean and standardize LinkedIn profile URL"""
    url = url.strip()
    # Remove tracking parameters
    if '?' in url:
        url = url.split('?')[0]
    # Ensure it ends without trailing slash
    url = url.rstrip('/')
    return url


def extract_profile_name_from_url(url: str) -> str:
    """Extract profile identifier from LinkedIn URL"""
    # Example: https://www.linkedin.com/in/john-doe/ -> john-doe
    parts = url.rstrip('/').split('/')
    if 'in' in parts:
        idx = parts.index('in')
        if idx + 1 < len(parts):
            return parts[idx + 1]
    return "unknown"


def calculate_personalization_score(message: str, profile_data: str) -> int:
    """
    Simple heuristic to calculate personalization score
    This is a basic implementation - you can make it more sophisticated
    """
    score = 5  # Base score
    
    # Check for template phrases (lower score)
    template_phrases = [
        "i hope this message finds you well",
        "i was impressed by your profile",
        "i'd love to connect",
        "touching base",
        "circle back",
        "synergy"
    ]
    
    message_lower = message.lower()
    for phrase in template_phrases:
        if phrase in message_lower:
            score -= 2
    
    # Check for specific references (higher score)
    if len(message) > 200 and len(message) < 600:
        score += 1  # Good length
    
    if '"' in message or '"' in message:
        score += 1  # Includes a quote or specific reference
        
    # Check for questions
    if '?' in message:
        score += 1
        
    return max(1, min(10, score))


class RateLimiter:
    """Simple rate limiter for API calls"""
    
    def __init__(self, max_per_minute: int = 10):
        self.max_per_minute = max_per_minute
        self.calls = []
    
    def wait_if_needed(self):
        """Wait if rate limit would be exceeded"""
        import time
        now = time.time()
        
        # Remove calls older than 1 minute
        self.calls = [t for t in self.calls if now - t < 60]
        
        if len(self.calls) >= self.max_per_minute:
            sleep_time = 60 - (now - self.calls[0])
            if sleep_time > 0:
                logger.info(f"Rate limit reached. Waiting {sleep_time:.1f}s")
                time.sleep(sleep_time)
        
        self.calls.append(now)


def sanitize_for_csv(text: str) -> str:
    """Sanitize text for CSV export"""
    # Remove or escape problematic characters
    text = text.replace('\n', ' ').replace('\r', '')
    text = text.replace('"', '""')  # Escape quotes for CSV
    return text


def create_output_filename(base_name: str, extension: str = "csv") -> str:
    """Create timestamped output filename"""
    timestamp = format_timestamp()
    return f"{base_name}_{timestamp}.{extension}"
