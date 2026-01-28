# Quick Setup for Root Cron Jobs

## One-Time Setup (Run Once)

```bash
# 1. Authenticate as root
sudo python3 setup_flickr_auth.py --system

# You'll be prompted for:
# - API key (or set FLICKR_API_KEY env var)
# - API secret (or set FLICKR_API_SECRET env var)
# - Browser authorization (you'll get a URL to visit)
# - Verification code (from Flickr after authorizing)

# Tokens saved to: /etc/flickr/oauth-tokens.json
```

## Your Script (`/path/to/your_script.py`)

```python
#!/usr/bin/python3
from flickr_api_wrapper import FlickrAPI

# Specify system-wide token location
flickr = FlickrAPI(
    api_key="YOUR_API_KEY",
    api_secret="YOUR_API_SECRET", 
    token_cache_path="/etc/flickr/oauth-tokens.json"
)

# That's it! No interactive auth needed
for photo in flickr.walk(user_id='me'):
    print(photo.attrib.get('title'))
```

## Add to Root Crontab

```bash
# Edit root's crontab
sudo crontab -e

# Add your scheduled job (example: daily at 2 AM)
0 2 * * * /usr/bin/python3 /path/to/your_script.py >> /var/log/flickr.log 2>&1
```

## Test It

```bash
# Test manually as root
sudo /usr/bin/python3 /path/to/your_script.py

# If it works manually, it will work in cron
```

## Alternative: Environment Variable Method

### Setup

```bash
# Authenticate with custom location
sudo python3 setup_flickr_auth.py --token-path /opt/flickr-tokens.json
```

### Script

```python
#!/usr/bin/python3
import os
from flickr_api_wrapper import FlickrAPI

# Will check FLICKR_TOKEN_CACHE environment variable
flickr = FlickrAPI(
    api_key=os.environ['FLICKR_API_KEY'],
    api_secret=os.environ['FLICKR_API_SECRET']
)

# Uses environment variable for token location
```

### Crontab

```cron
# Set environment variables in cron
0 2 * * * FLICKR_TOKEN_CACHE=/opt/flickr-tokens.json FLICKR_API_KEY=key FLICKR_API_SECRET=secret /usr/bin/python3 /path/to/script.py
```

## That's It!

Three steps:
1. ✅ Authenticate once as root: `sudo python3 setup_flickr_auth.py --system`
2. ✅ Specify token path in your script
3. ✅ Add to crontab

The tokens never expire, so you only need to authenticate once.
