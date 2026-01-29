# Nested JSON Quick Reference

Quick reference guide for FlickrFrame's nested JSON configuration system.

## Basic Syntax

### Single File Reference
```json
{
    "next": "other_file.json"
}
```

### Multiple File References
```json
{
    "next": ["file1.json", "file2.json", "file3.json"]
}
```

## How It Works

```
Request: get_dict_from_nested_json("config.json", "flickr_keys")

Step 1: Check config.json for "flickr_keys"
        └─> Not found

Step 2: Follow "next" pointer to secrets.json
        └─> Check secrets.json for "flickr_keys"
            └─> Found! Return the value

Result: Returns the flickr_keys dictionary from secrets.json
```

## Key Precedence

**Current file always wins!**

```json
// main.json
{
    "next": "base.json",
    "env": {
        "NAME": "Main",      // ← This value wins
        "WIDTH": 1920        // ← This value wins
    }
}

// base.json
{
    "env": {
        "NAME": "Base",      // ← Ignored (main.json has NAME)
        "HEIGHT": 1080       // ← Used (main.json doesn't have HEIGHT)
    }
}

Result:
{
    "NAME": "Main",     // From main.json
    "WIDTH": 1920,      // From main.json
    "HEIGHT": 1080      // From base.json
}
```

## Common Configuration Keys

### env (Environment Settings)
```json
{
    "env": {
        "NAME": "Frame Name",
        "WIDTH": 1920,
        "HEIGHT": 1080,
        "PATH": "~/photos",
        "MARGIN": 30,
        "FONT": "/path/to/font.ttf",
        "FONT_SIZE": 20
    }
}
```

### flickr_keys (API Credentials)
```json
{
    "flickr_keys": {
        "FLICKR_KEY": "your_api_key",
        "FLICKR_SECRET": "your_api_secret"
    }
}
```

### albums (Photoset Configuration)
```json
{
    "albums": [
        {
            "name": "Album Name",
            "folder": "subfolder",
            "key": "72177720123456789",
            "type": "set",
            "fg": "white",
            "bg": "rgba(0,0,0,0.6)"
        }
    ]
}
```

### tags (Tag Processing)
```json
{
    "tags": {
        "prefix": ["pfx_"],
        "year": ["yr_"]
    }
}
```

### hook (Webhook Notifications)
```json
{
    "hook": {
        "WEBHOOK": "https://your-webhook-url.com"
    }
}
```

## Usage Patterns

### Pattern 1: Separate Secrets
```
main_config.json ──┐
                   ├─> secrets.json (gitignored)
                   └─> display.json (committed)
```

### Pattern 2: Shared Settings
```
kitchen.json ──┐
               ├─> secrets.json
               └─> common_display.json
bedroom.json ──┤
               ├─> secrets.json
               └─> common_display.json
```

### Pattern 3: Modular Components
```
main.json ──┐
            ├─> secrets.json
            ├─> display.json
            ├─> family_albums.json
            ├─> vacation_albums.json
            └─> seasonal_albums.json
```

## Command Line Usage

```bash
# Sync with configuration file
python3 multiple_flickr_sets.py my_config.json

# Find duplicates
python3 find_dups.py my_config.json
```

## Python API

```python
from nested_json import get_dict_from_nested_json

# Load configuration sections
env = get_dict_from_nested_json("config.json", "env")
keys = get_dict_from_nested_json("config.json", "flickr_keys")
albums = get_dict_from_nested_json("config.json", "albums")

# Use the values
print(f"Screen: {env['WIDTH']}x{env['HEIGHT']}")
```

## Common Errors

### ❌ Loop Detected
```
!!!!! Loop avoidance: file was already checked
```
**Fix:** Remove circular references (A→B→A)

### ❌ Too Many Files
```
!!!!! Too many nested JSON files - that doesn't seem right
```
**Fix:** Reduce nesting depth (max 10 files)

### ❌ Key Not Found
```python
result = None
```
**Fix:** Ensure the key exists in one of the referenced files

## Security Best Practices

### ✅ DO
```bash
# Keep secrets separate
secrets.json (chmod 600)

# Add to .gitignore
echo "secrets.json" >> .gitignore

# Use environment variables
FLICKR_API_KEY=xxx python3 script.py
```

### ❌ DON'T
```bash
# DON'T commit secrets
git add secrets.json  # ❌

# DON'T use world-readable permissions
chmod 644 secrets.json  # ❌

# DON'T hardcode in main config
{
  "flickr_keys": {
    "FLICKR_KEY": "abc123"  # ❌
  }
}
```

## Validation

```bash
# Validate JSON syntax
python3 -m json.tool config.json

# Pretty print
cat config.json | python3 -m json.tool

# Check file paths
python3 -c "
from pathlib import Path
import os
p = Path(os.path.expanduser('config.json')).absolute()
print(f'Full path: {p}')
print(f'Exists: {p.exists()}')
"
```

## Example Setup

### Directory Structure
```
photo-frame/
├── configs/
│   ├── main.json          # Main config (committed)
│   ├── secrets.json       # API keys (.gitignore)
│   └── display.json       # Display settings (committed)
└── scripts/
    └── sync.sh
```

### main.json
```json
{
    "next": ["secrets.json", "display.json"],
    "env": {
        "NAME": "My Frame",
        "PATH": "~/photos"
    },
    "albums": [
        {
            "name": "Favorites",
            "folder": "fav",
            "key": "72177720123456789",
            "type": "set",
            "fg": "white",
            "bg": "rgba(0,0,0,0.6)"
        }
    ]
}
```

### secrets.json (gitignored)
```json
{
    "flickr_keys": {
        "FLICKR_KEY": "0123456789abcdef0123456789abcdef",
        "FLICKR_SECRET": "0123456789abcdef"
    }
}
```

### display.json
```json
{
    "env": {
        "WIDTH": 1920,
        "HEIGHT": 1080,
        "MARGIN": 30,
        "FONT": "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "FONT_SIZE": 20,
        "FORCE_CENTER": 1
    }
}
```

### sync.sh
```bash
#!/bin/bash
python3 multiple_flickr_sets.py configs/main.json
```

## Seasonal Albums

Add time-based filtering with `start_day` and `end_day`:

```json
{
    "albums": [
        {
            "name": "Christmas",
            "start_day": "12/1",   
            "end_day": "12/31"
        },
        {
            "name": "Summer",
            "start_day": "6/1",
            "end_day": "8/31"
        },
        {
            "name": "Winter (wraps year)",
            "start_day": "11/15",
            "end_day": "2/28"
        }
    ]
}
```

## Debugging

Enable debug output by uncommenting in `nested_json.py`:

```python
def get_dict_from_nested_json_with_history(path, key, history):
    print(f"      Searching config {path} for key {key}")  # Uncomment
    # ...
```

Output:
```
      Searching config main.json for key flickr_keys
      Searching config secrets.json for key flickr_keys
      Read config flickr_keys from secrets.json
```

## Full Documentation

See [NESTED_JSON.md](NESTED_JSON.md) for complete documentation with advanced examples.
