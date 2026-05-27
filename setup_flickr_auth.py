#!/usr/bin/env python3
"""
Setup script for Flickr OAuth authentication.
Use this to authenticate once, then the tokens can be reused by cron jobs.

Usage:
    # For regular user (tokens saved to ~/.flickr/)
    python3 setup_flickr_auth.py
    
    # For root/system-wide (recommended for cron jobs)
    sudo python3 setup_flickr_auth.py --system
    
    # Custom location
    python3 setup_flickr_auth.py --token-path /path/to/tokens.json
    
    # With API keys as arguments
    python3 setup_flickr_auth.py --api-key YOUR_KEY --api-secret YOUR_SECRET
"""

import argparse
import sys
import os
from pathlib import Path

# Try to import the flickr modules
try:
    from flickr_oauth import FlickrOAuth
except ImportError:
    print("Error: Could not import flickr_oauth package.")
    print("Install it: pip install git+https://github.com/teleportaloo/flickr-oauth.git")
    sys.exit(1)


def setup_auth(api_key: str, api_secret: str, token_path: str = None, perms: str = 'read'):
    """
    Setup Flickr OAuth authentication.
    
    Args:
        api_key: Flickr API key
        api_secret: Flickr API secret
        token_path: Path to save tokens (None for default)
        perms: Permission level ('read', 'write', or 'delete')
    """
    print("=" * 70)
    print("Flickr OAuth Setup")
    print("=" * 70)
    
    # Create OAuth instance
    flickr = FlickrOAuth(api_key, api_secret, token_cache_path=token_path)
    
    # Determine token path
    if token_path:
        actual_path = Path(token_path)
    else:
        actual_path = flickr.token_cache_path
    
    print(f"\nToken cache path: {actual_path}")
    print(f"Permissions: {perms}")
    
    # Check if already authenticated
    if flickr.token_valid(perms):
        print("\n✓ Already authenticated!")
        print(f"  Tokens are cached at: {actual_path}")
        
        # Test the connection
        try:
            result = flickr.call_method('flickr.test.login')
            user = result.find('.//user')
            username = user.attrib.get('username', 'unknown')
            print(f"  Logged in as: {username}")
        except Exception as e:
            print(f"  Warning: Could not verify login: {e}")
        
        return True
    
    # Need to authenticate
    print("\n" + "-" * 70)
    print("Authentication required")
    print("-" * 70)
    
    try:
        # Get request token
        print("\nStep 1: Getting request token...")
        flickr.get_request_token(oauth_callback='oob')
        print("✓ Request token obtained")
        
        # Get authorization URL
        auth_url = flickr.get_authorize_url(perms)
        
        print("\nStep 2: Authorize the application")
        print("-" * 70)
        print("\nPlease visit this URL in your browser:")
        print(f"\n  {auth_url}\n")
        print("After authorizing, Flickr will give you a verification code.")
        
        # Get verifier from user
        verifier = input("\nEnter the verification code: ").strip()
        
        if not verifier:
            print("\n✗ Error: No verification code provided")
            return False
        
        # Exchange for access token
        print("\nStep 3: Getting access token...")
        flickr.get_access_token(verifier)
        print("✓ Access token obtained")
        
        # Verify authentication
        print("\nStep 4: Verifying authentication...")
        result = flickr.call_method('flickr.test.login')
        user = result.find('.//user')
        username = user.attrib.get('username', 'unknown')
        
        print("\n" + "=" * 70)
        print("✓ AUTHENTICATION SUCCESSFUL!")
        print("=" * 70)
        print(f"\nLogged in as: {username}")
        print(f"Tokens saved to: {actual_path}")
        print(f"Permissions: {perms}")
        
        # Show file permissions
        if actual_path.exists():
            stat_info = actual_path.stat()
            mode = oct(stat_info.st_mode)[-3:]
            print(f"File permissions: {mode} (owner: {stat_info.st_uid})")
        
        print("\n" + "=" * 70)
        print("NEXT STEPS:")
        print("=" * 70)
        
        if token_path:
            print(f"\n1. Your tokens are saved at: {actual_path}")
            print("\n2. Use this path in your scripts:")
            print(f"\n   flickr = FlickrOAuth(API_KEY, API_SECRET,")
            print(f"                        token_cache_path='{actual_path}')")
        else:
            print("\n1. Your tokens are saved at: {actual_path}")
            print("\n2. Your scripts will automatically use these tokens")
        
        # Cron job instructions
        current_user = os.environ.get('USER', 'current')
        if os.geteuid() == 0:  # Running as root
            print("\n3. For cron jobs as root, add to your crontab:")
            print("\n   # Run daily at 2 AM")
            print(f"   0 2 * * * FLICKR_TOKEN_CACHE={actual_path} /path/to/your/script.py")
        else:
            print(f"\n3. For cron jobs as {current_user}, add to your crontab:")
            print("\n   # Run daily at 2 AM")
            print(f"   0 2 * * * FLICKR_TOKEN_CACHE={actual_path} /path/to/your/script.py")
            print("\n   Or just use the default location (no environment variable needed)")
        
        return True
        
    except KeyboardInterrupt:
        print("\n\n✗ Authentication cancelled")
        return False
    except Exception as e:
        print(f"\n✗ Error during authentication: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description='Setup Flickr OAuth authentication for scripts and cron jobs',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Setup for current user (default location)
  python3 setup_flickr_auth.py
  
  # Setup for root/system-wide
  sudo python3 setup_flickr_auth.py --system
  
  # Custom token location
  python3 setup_flickr_auth.py --token-path /etc/flickr/tokens.json
  
  # Specify API keys
  python3 setup_flickr_auth.py --api-key YOUR_KEY --api-secret YOUR_SECRET
  
  # Read-write permissions
  python3 setup_flickr_auth.py --perms write
        """
    )
    
    parser.add_argument('--api-key', 
                       help='Flickr API key (or set FLICKR_API_KEY environment variable)')
    parser.add_argument('--api-secret',
                       help='Flickr API secret (or set FLICKR_API_SECRET environment variable)')
    parser.add_argument('--token-path',
                       help='Path to save OAuth tokens')
    parser.add_argument('--system', action='store_true',
                       help='Use system-wide location (/etc/flickr/oauth-tokens.json)')
    parser.add_argument('--perms', default='read',
                       choices=['read', 'write', 'delete'],
                       help='Permission level (default: read)')
    
    args = parser.parse_args()
    
    # Get API key and secret
    api_key = args.api_key or os.environ.get('FLICKR_API_KEY')
    api_secret = args.api_secret or os.environ.get('FLICKR_API_SECRET')
    
    if not api_key or not api_secret:
        print("Error: API key and secret required")
        print("\nProvide them via:")
        print("  1. Command line: --api-key KEY --api-secret SECRET")
        print("  2. Environment: FLICKR_API_KEY and FLICKR_API_SECRET")
        print("  3. Edit this script to include default values")
        sys.exit(1)
    
    # Determine token path
    token_path = args.token_path
    
    if args.system:
        if os.geteuid() != 0:
            print("Error: --system requires root privileges")
            print("Run with: sudo python3 setup_flickr_auth.py --system")
            sys.exit(1)
        token_path = '/etc/flickr/oauth-tokens.json'
        # Ensure directory exists
        os.makedirs('/etc/flickr', mode=0o700, exist_ok=True)
    
    # Run setup
    success = setup_auth(api_key, api_secret, token_path, args.perms)
    
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
