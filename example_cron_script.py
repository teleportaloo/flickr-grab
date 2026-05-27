#!/usr/bin/env python3
"""
Example cron-safe Flickr script.
Works whether run interactively or via cron, as root or regular user.

Usage:
    # Interactive (will use default token location)
    python3 example_cron_script.py
    
    # Via cron as root (use system-wide tokens)
    sudo crontab -e
    0 2 * * * /usr/bin/python3 /path/to/example_cron_script.py
    
    # Via cron with custom token location
    0 2 * * * FLICKR_TOKEN_CACHE=/opt/tokens.json /usr/bin/python3 /path/to/example_cron_script.py
"""

import os
import sys
import logging
from datetime import datetime
from pathlib import Path

# Setup logging (works in cron)
log_file = os.environ.get('FLICKR_LOG_FILE', '/tmp/flickr-script.log')
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Import Flickr modules
try:
    from flickr_oauth import FlickrAPI
except ImportError as e:
    logger.error(f"Failed to import Flickr modules: {e}")
    logger.error("Make sure flickr-oauth is installed: pip install git+https://github.com/teleportaloo/flickr-oauth.git")
    sys.exit(1)


def get_config():
    """
    Get configuration from environment or config file.
    Checks multiple locations for flexibility.
    """
    config = {}
    
    # API credentials
    config['api_key'] = os.environ.get('FLICKR_API_KEY')
    config['api_secret'] = os.environ.get('FLICKR_API_SECRET')
    
    # Token cache path (multiple options)
    config['token_cache'] = os.environ.get('FLICKR_TOKEN_CACHE')
    
    # If running as root and no explicit path, use system location
    if not config['token_cache'] and os.geteuid() == 0:
        system_token_path = Path('/etc/flickr/oauth-tokens.json')
        if system_token_path.exists():
            config['token_cache'] = str(system_token_path)
            logger.info(f"Running as root, using system tokens: {system_token_path}")
    
    # Try to load from config file if credentials not in environment
    if not config['api_key'] or not config['api_secret']:
        config_paths = [
            '/etc/flickr/config.json',
            Path.home() / '.flickr' / 'config.json',
            Path(__file__).parent / 'config.json'
        ]
        
        for config_path in config_paths:
            config_path = Path(config_path)
            if config_path.exists():
                logger.info(f"Loading config from: {config_path}")
                try:
                    import json
                    with open(config_path) as f:
                        file_config = json.load(f)
                    
                    config['api_key'] = config.get('api_key') or file_config.get('api_key')
                    config['api_secret'] = config.get('api_secret') or file_config.get('api_secret')
                    config['token_cache'] = config.get('token_cache') or file_config.get('token_cache')
                    break
                except Exception as e:
                    logger.warning(f"Failed to load config from {config_path}: {e}")
    
    # Validate
    if not config['api_key'] or not config['api_secret']:
        logger.error("API key and secret not found!")
        logger.error("Set FLICKR_API_KEY and FLICKR_API_SECRET environment variables,")
        logger.error("or create a config file at one of these locations:")
        logger.error("  - /etc/flickr/config.json")
        logger.error("  - ~/.flickr/config.json")
        logger.error("  - ./config.json")
        sys.exit(1)
    
    return config


def main():
    """Main script logic."""
    logger.info("=" * 70)
    logger.info("Starting Flickr script")
    logger.info(f"Running as: {'root' if os.geteuid() == 0 else os.environ.get('USER', 'unknown')}")
    logger.info(f"Working directory: {os.getcwd()}")
    logger.info("=" * 70)
    
    try:
        # Get configuration
        config = get_config()
        
        if config['token_cache']:
            logger.info(f"Token cache: {config['token_cache']}")
        else:
            logger.info("Token cache: Using default location")
        
        # Create API instance
        logger.info("Initializing Flickr API...")
        flickr = FlickrAPI(
            api_key=config['api_key'],
            api_secret=config['api_secret'],
            token_cache_path=config['token_cache'],
            rate_limit=1.0  # Respect Flickr's limits
        )
        
        # Verify authentication
        if not flickr.token_valid(perms='read'):
            logger.error("Authentication failed - tokens are not valid!")
            logger.error("Run setup_flickr_auth.py to authenticate:")
            if os.geteuid() == 0:
                logger.error("  sudo python3 setup_flickr_auth.py --system")
            else:
                logger.error("  python3 setup_flickr_auth.py")
            sys.exit(1)
        
        logger.info("✓ Authentication successful")
        
        # Example: Get user info
        logger.info("Fetching user information...")
        test_result = flickr.oauth.call_method('flickr.test.login')
        user = test_result.find('.//user')
        username = user.attrib.get('username', 'unknown')
        user_id = user.attrib.get('id', 'unknown')
        
        logger.info(f"✓ Logged in as: {username} (ID: {user_id})")
        
        # Example: Walk through photos
        logger.info("Fetching photos...")
        photo_count = 0
        max_photos = 10  # Limit for example
        
        for photo in flickr.walk(user_id='me', per_page=100):
            photo_count += 1
            photo_id = photo.attrib.get('id')
            title = photo.attrib.get('title', 'Untitled')
            
            logger.info(f"  Photo {photo_count}: {title} (ID: {photo_id})")
            
            if photo_count >= max_photos:
                logger.info(f"  ... (stopping at {max_photos} for example)")
                break
        
        logger.info("=" * 70)
        logger.info(f"✓ Script completed successfully")
        logger.info(f"Processed {photo_count} photos")
        logger.info("=" * 70)
        
        return 0
        
    except KeyboardInterrupt:
        logger.info("\n✗ Script interrupted by user")
        return 130
        
    except Exception as e:
        logger.error("=" * 70)
        logger.error("✗ Script failed with error:")
        logger.error(str(e))
        logger.error("=" * 70)
        logger.exception("Full traceback:")
        return 1


if __name__ == '__main__':
    exit_code = main()
    sys.exit(exit_code)
