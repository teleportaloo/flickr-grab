# Running Flickr Scripts as Root via Cron

## The Problem

When running Python scripts via cron, especially as root, you need to handle OAuth token storage carefully because:

1. **Different home directories**: Root's home (`/root/`) is different from your user's home (`/home/username/`)
2. **Cron environment**: Cron jobs run with minimal environment variables
3. **OAuth tokens**: Need to be authenticated interactively once, then reused
4. **Permissions**: Token files need proper security

## Solution Overview

**Authenticate once interactively, then cron jobs reuse the cached tokens.**

## Method 1: System-Wide Token Location (Recommended for Root)

### Step 1: Authenticate as Root

```bash
# Run the setup script as root
sudo python3 setup_flickr_auth.py --system --api-key YOUR_KEY --api-secret YOUR_SECRET
```

This will:
- Save tokens to `/etc/flickr/oauth-tokens.json`
- Set file permissions to `0600` (root read/write only)
- Guide you through interactive OAuth authorization

### Step 2: Use in Your Scripts

```python
#!/usr/bin/python3
from flickr_api_wrapper import FlickrAPI

# Use explicit system-wide path
flickr = FlickrAPI(
    api_key="YOUR_API_KEY",
    api_secret="YOUR_API_SECRET",
    token_cache_path="/etc/flickr/oauth-tokens.json"
)

# Tokens are automatically loaded - no interactive auth needed
for photo in flickr.walk(user_id='me'):
    print(photo.attrib.get('title'))
```

### Step 3: Add to Root's Crontab

```bash
# Edit root's crontab
sudo crontab -e

# Add your job (runs daily at 2 AM)
0 2 * * * /usr/bin/python3 /path/to/your/script.py >> /var/log/flickr-sync.log 2>&1
```

## Method 2: Environment Variable (Flexible)

### Step 1: Authenticate with Custom Path

```bash
# As root, authenticate and save to custom location
sudo python3 setup_flickr_auth.py \
    --token-path /opt/flickr-tokens.json \
    --api-key YOUR_KEY \
    --api-secret YOUR_SECRET
```

### Step 2: Use Environment Variable in Script

```python
#!/usr/bin/python3
import os
from flickr_api_wrapper import FlickrAPI

# Will use FLICKR_TOKEN_CACHE environment variable if set
flickr = FlickrAPI(
    api_key=os.environ.get('FLICKR_API_KEY'),
    api_secret=os.environ.get('FLICKR_API_SECRET')
)

# Rest of your code...
```

### Step 3: Crontab with Environment Variables

```bash
sudo crontab -e

# Set environment variables, then run script
0 2 * * * FLICKR_TOKEN_CACHE=/opt/flickr-tokens.json FLICKR_API_KEY=your_key FLICKR_API_SECRET=your_secret /usr/bin/python3 /path/to/script.py
```

## Method 3: Default Root Location

### Step 1: Authenticate as Root (Default Location)

```bash
# Authenticate as root (saves to /root/.flickr/)
sudo python3 setup_flickr_auth.py --api-key YOUR_KEY --api-secret YOUR_SECRET
```

### Step 2: Script Uses Default

```python
#!/usr/bin/python3
from flickr_api_wrapper import FlickrAPI

# Uses /root/.flickr/oauth-tokens.json when run as root
flickr = FlickrAPI(api_key="YOUR_KEY", api_secret="YOUR_SECRET")
```

### Step 3: Simple Crontab

```bash
sudo crontab -e

# Simple - uses default location
0 2 * * * /usr/bin/python3 /path/to/your/script.py
```

## Method 4: Authenticate as User, Copy to Root

### Step 1: Authenticate as Your User

```bash
# As your regular user
python3 setup_flickr_auth.py --api-key YOUR_KEY --api-secret YOUR_SECRET
# Tokens saved to ~/.flickr/oauth-tokens.json
```

### Step 2: Copy to Root Location

```bash
# Copy to root's home directory
sudo mkdir -p /root/.flickr
sudo cp ~/.flickr/oauth-tokens.json /root/.flickr/
sudo chmod 600 /root/.flickr/oauth-tokens.json
sudo chown root:root /root/.flickr/oauth-tokens.json
```

### Step 3: Root Cron Uses Copied Tokens

```bash
sudo crontab -e

0 2 * * * /usr/bin/python3 /path/to/your/script.py
```

## Complete Example: Daily Photo Sync

### 1. Create Your Script (`/opt/flickr-sync.py`)

```python
#!/usr/bin/python3
"""
Daily Flickr photo sync - designed for cron.
"""

import sys
import logging
from datetime import datetime
from flickr_api_wrapper import FlickrAPI

# Setup logging
logging.basicConfig(
    filename='/var/log/flickr-sync.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def main():
    logging.info("Starting Flickr sync")
    
    try:
        # Use system-wide token location
        flickr = FlickrAPI(
            api_key="YOUR_API_KEY",
            api_secret="YOUR_API_SECRET",
            token_cache_path="/etc/flickr/oauth-tokens.json",
            rate_limit=1.0  # Respect API limits
        )
        
        # Your sync logic here
        photo_count = 0
        for photo in flickr.walk(user_id='me', per_page=500):
            # Process photo
            photo_count += 1
            if photo_count % 100 == 0:
                logging.info(f"Processed {photo_count} photos")
        
        logging.info(f"Sync complete. Processed {photo_count} photos")
        return 0
        
    except Exception as e:
        logging.error(f"Sync failed: {e}", exc_info=True)
        return 1

if __name__ == '__main__':
    sys.exit(main())
```

### 2. Make Script Executable

```bash
sudo chmod +x /opt/flickr-sync.py
```

### 3. Authenticate Once as Root

```bash
sudo python3 setup_flickr_auth.py \
    --system \
    --api-key YOUR_API_KEY \
    --api-secret YOUR_API_SECRET
```

Follow the prompts to authorize via browser.

### 4. Add to Root's Crontab

```bash
sudo crontab -e
```

Add this line:

```cron
# Flickr sync - daily at 2 AM
0 2 * * * /usr/bin/python3 /opt/flickr-sync.py

# Or with explicit environment
0 2 * * * PYTHONPATH=/opt/flickr-scripts /usr/bin/python3 /opt/flickr-sync.py
```

### 5. Test the Cron Job

```bash
# Run manually as root to test
sudo /usr/bin/python3 /opt/flickr-sync.py

# Check the log
sudo tail -f /var/log/flickr-sync.log
```

## Security Best Practices

### 1. Secure File Permissions

```bash
# Token files should be readable only by owner
sudo chmod 600 /etc/flickr/oauth-tokens.json
sudo chown root:root /etc/flickr/oauth-tokens.json

# Directory should be protected
sudo chmod 700 /etc/flickr
```

### 2. Don't Hardcode Secrets

Instead of hardcoding API keys in scripts:

```python
# BAD - hardcoded
api_key = "abc123..."

# GOOD - from environment
import os
api_key = os.environ.get('FLICKR_API_KEY')

# GOOD - from config file
import json
with open('/etc/flickr/config.json') as f:
    config = json.load(f)
api_key = config['api_key']
```

### 3. Separate Config File

Create `/etc/flickr/config.json` (mode 600):

```json
{
  "api_key": "your_api_key_here",
  "api_secret": "your_api_secret_here",
  "token_cache": "/etc/flickr/oauth-tokens.json"
}
```

Use in scripts:

```python
import json

with open('/etc/flickr/config.json') as f:
    config = json.load(f)

flickr = FlickrAPI(
    api_key=config['api_key'],
    api_secret=config['api_secret'],
    token_cache_path=config['token_cache']
)
```

## Troubleshooting

### Problem: "Token not found" in Cron

**Symptom**: Script works when run manually but fails in cron

**Solutions**:
1. Specify explicit `token_cache_path` in your script
2. Check file permissions: `ls -la /etc/flickr/`
3. Verify cron is running as expected user: `whoami` in script
4. Check cron logs: `sudo grep CRON /var/log/syslog`

### Problem: Permission Denied

**Symptom**: `Permission denied: '/etc/flickr/oauth-tokens.json'`

**Solution**:
```bash
# Fix permissions
sudo chown root:root /etc/flickr/oauth-tokens.json
sudo chmod 600 /etc/flickr/oauth-tokens.json

# Ensure directory is accessible
sudo chmod 755 /etc/flickr
```

### Problem: Module Not Found

**Symptom**: `ModuleNotFoundError: No module named 'flickr_oauth'`

**Solutions**:
1. Use absolute path in cron:
   ```cron
   0 2 * * * cd /opt/flickr-scripts && /usr/bin/python3 script.py
   ```

2. Set PYTHONPATH:
   ```cron
   0 2 * * * PYTHONPATH=/opt/flickr-scripts /usr/bin/python3 /opt/script.py
   ```

3. Install as package:
   ```bash
   sudo pip3 install -e /opt/flickr-scripts
   ```

### Problem: Token Invalid After Time

**Symptom**: Tokens stop working after weeks/months

**Solution**: 
Flickr OAuth tokens don't expire, but if they become invalid:

```bash
# Re-authenticate
sudo python3 setup_flickr_auth.py --system --api-key KEY --api-secret SECRET
```

## Checking Token Status

Add this to your script for debugging:

```python
#!/usr/bin/python3
from flickr_oauth import FlickrOAuth

flickr = FlickrOAuth(
    "YOUR_KEY", 
    "YOUR_SECRET",
    token_cache_path="/etc/flickr/oauth-tokens.json"
)

print(f"Token cache path: {flickr.token_cache_path}")
print(f"Token exists: {flickr.token_cache_path.exists()}")
print(f"Token valid: {flickr.token_valid()}")

if flickr.token_valid():
    result = flickr.call_method('flickr.test.login')
    user = result.find('.//user')
    print(f"Logged in as: {user.attrib.get('username')}")
```

## Summary: Quick Reference

| Scenario | Token Location | Crontab User | Notes |
|----------|---------------|--------------|-------|
| Personal use | `~/.flickr/` | Your user | Default, automatic |
| System-wide | `/etc/flickr/` | root | Recommended for root cron |
| Custom path | Anywhere | Any | Most flexible, specify explicitly |
| Shared | `/opt/flickr/` | Any user | Give appropriate permissions |

**Recommended for root cron jobs**: Use `/etc/flickr/oauth-tokens.json` with `--system` flag.
