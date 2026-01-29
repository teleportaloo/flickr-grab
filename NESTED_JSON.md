# Nested JSON Configuration System

FlickrFrame uses a flexible nested JSON configuration system that allows you to split configuration across multiple files. This guide explains how it works and how to use it effectively.

## Quick Visual Guide

```
┌─────────────────────────────────────────────┐
│ main_config.json                            │
│                                             │
│ {                                           │
│   "next": ["secrets.json", "display.json"], │ ──┐
│   "albums": [ ... ]                         │   │
│ }                                           │   │
└─────────────────────────────────────────────┘   │
                                                  │
        ┌─────────────────────────────────────────┤
        │                                         │
        ▼                                         ▼
┌──────────────────────┐            ┌──────────────────────┐
│ secrets.json         │            │ display.json         │
│                      │            │                      │
│ {                    │            │ {                    │
│   "flickr_keys": {   │            │   "env": {           │
│     "FLICKR_KEY": …  │            │     "WIDTH": 1920,   │
│   }                  │            │     "HEIGHT": 1080   │
│ }                    │            │   }                  │
└──────────────────────┘            │ }                    │
                                    └──────────────────────┘

When you call:
  get_dict_from_nested_json("main_config.json", "flickr_keys")

The system:
  1. Checks main_config.json (not found)
  2. Follows "next" to secrets.json (found! ✓)
  3. Returns the flickr_keys value
```

## Table of Contents

- [Why Use Nested JSON?](#why-use-nested-json)
- [How It Works](#how-it-works)
- [Basic Usage](#basic-usage)
- [Configuration Structure](#configuration-structure)
- [Advanced Patterns](#advanced-patterns)
- [Security Best Practices](#security-best-practices)
- [Troubleshooting](#troubleshooting)

## Why Use Nested JSON?

The nested JSON system solves several common problems:

### 1. **Separate Secrets from Configuration**

Keep API keys and webhooks in a separate file that's excluded from version control:

```
my-config/
├── main_config.json          # Committed to git
├── secrets.json              # In .gitignore
└── screen_settings.json      # Committed to git
```

### 2. **Reuse Common Settings**

Share display settings across multiple photo frame configurations:

```json
// kitchen_config.json
{
    "next": ["secrets.json", "common_display.json"],
    "albums": [ /* kitchen-specific albums */ ]
}

// bedroom_config.json
{
    "next": ["secrets.json", "common_display.json"],
    "albums": [ /* bedroom-specific albums */ ]
}
```

### 3. **Organize Complex Setups**

Break large configurations into logical, manageable pieces:

```json
{
    "next": [
        "secrets.json",
        "display_settings.json",
        "tag_definitions.json",
        "seasonal_albums.json"
    ]
}
```

## How It Works

### The `next` Key

The nested JSON system uses a special `"next"` key to reference other JSON files:

```json
{
    "next": "other_file.json",
    "my_key": "my_value"
}
```

When you request a configuration key using `get_dict_from_nested_json()`:

1. **Search the current file** for the requested key
2. **If found**, return the value immediately
3. **If not found**, follow the `"next"` pointer to another file
4. **Repeat** the search in the next file
5. **Continue** until the key is found or all files are exhausted

**Important:** The system searches the current file **first** before following `"next"` pointers. This means keys in the current file take precedence over keys in referenced files, allowing you to override settings.

### Loop Prevention

The system prevents infinite loops by:
- Tracking all visited files in a history set
- Refusing to visit the same file twice
- Limiting the maximum chain depth to 10 files

```python
# From nested_json.py
history = set()  # Tracks visited files
if fullPath in history:
    print("!!!!! Loop avoidance: file was already checked")
    return None
```

### Multiple File References

You can reference multiple files in two ways:

**Single file:**
```json
{
    "next": "secrets.json"
}
```

**Multiple files (checked in order):**
```json
{
    "next": ["secrets.json", "common.json", "overrides.json"]
}
```

When searching multiple files, the system:
1. Tries each file in order
2. Returns the first match found
3. Continues to the next file if not found

## Basic Usage

### Python API

```python
from nested_json import get_dict_from_nested_json

# Load a configuration key from a nested JSON structure
env = get_dict_from_nested_json("main_config.json", "env")
flickr_keys = get_dict_from_nested_json("main_config.json", "flickr_keys")
albums = get_dict_from_nested_json("main_config.json", "albums")

# Access the loaded data
print(f"Screen size: {env['WIDTH']}x{env['HEIGHT']}")
print(f"Download path: {env['PATH']}")
```

### Command Line Usage

Many FlickrFrame scripts accept a configuration file as the first argument:

```bash
# Sync multiple photosets
python3 multiple_flickr_sets.py main_config.json

# Find duplicates
python3 find_dups.py main_config.json
```

The script will automatically follow the nested JSON references to load all required configuration.

## Configuration Structure

### Standard Configuration Keys

FlickrFrame expects these top-level keys in your configuration:

#### 1. `env` - Environment Settings

Display and processing configuration:

```json
{
    "env": {
        "NAME": "Living Room Frame",
        "WIDTH": 1920,
        "HEIGHT": 1080,
        "PATH": "~/photos/frame",
        "MARGIN": 30,
        "FONT": "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "FONT_SIZE": 20,
        "Y_OFFSET": 46,
        "W_BOX_MARGIN": 12,
        "T_BOX_MARGIN": 5,
        "B_BOX_MARGIN": 2,
        "FORCE_CENTER": 1
    }
}
```

**Required fields:**
- `NAME` - Display name for this configuration
- `WIDTH` - Screen width in pixels
- `HEIGHT` - Screen height in pixels  
- `PATH` - Base directory for downloaded photos
- `MARGIN` - Text margin from screen edge
- `FONT` - Path to TrueType font file
- `FONT_SIZE` - Font size for text overlays

**Optional fields:**
- `FORCE_CENTER` - Center images on canvas (1 or 0)
- `Y_OFFSET` - Text vertical position offset from bottom
- `W_BOX_MARGIN` - Text box horizontal padding
- `T_BOX_MARGIN` - Text box top padding
- `B_BOX_MARGIN` - Text box bottom padding

#### 2. `flickr_keys` - API Credentials

Flickr API authentication:

```json
{
    "flickr_keys": {
        "FLICKR_KEY": "your_api_key_here",
        "FLICKR_SECRET": "your_api_secret_here"
    }
}
```

⚠️ **Security Note:** This should be in a separate file excluded from version control!

#### 3. `albums` - Photoset Configuration

Array of album/photoset definitions:

```json
{
    "albums": [
        {
            "name": "Family Photos",
            "folder": "family",
            "key": "72177720123456789",
            "type": "set",
            "fg": "white",
            "bg": "rgba(0,0,0,0.6)",
            "required_tags": ["family", "approved"]
        },
        {
            "name": "Holiday Photos",
            "folder": "holidays",
            "key": "72177720987654321",
            "type": "set",
            "fg": "white",
            "bg": "rgba(200,0,0,0.7)",
            "start_day": "11/15",
            "end_day": "1/15"
        }
    ]
}
```

**Album fields:**
- `name` - Display name for the album
- `folder` - Subdirectory name for downloads
- `key` - Flickr photoset/collection ID
- `type` - Collection type (`"photoset"`, `"collection"`, `"favorites"`, etc.)
- `fg` - Foreground/text color (CSS color string)
- `bg` - Background/box color (CSS color string, supports rgba)
- `required_tags` - Array of required tags (optional)
- `start_day` - Seasonal start date in `"M/D"` format (optional)
- `end_day` - Seasonal end date in `"M/D"` format (optional)

**Seasonal Albums:**

For albums that should only be synced during certain times of year (e.g., holidays):

```json
{
    "name": "Christmas Photos",
    "start_day": "12/1",    // December 1st
    "end_day": "12/31"      // December 31st
}
```

The date range handles year wrapping, so this works across New Year:
```json
{
    "name": "Winter Photos", 
    "start_day": "11/15",   // November 15th
    "end_day": "2/28"       // February 28th
}
```

#### 4. `tags` - Tag Processing Rules

Configuration for special tag handling:

```json
{
    "tags": {
        "prefix": ["pfx_", "pre_"],
        "year": ["yr_", "year_"]
    }
}
```

- `prefix` - Tags that should be displayed as prefixes to the title
- `year` - Tags that represent years to be displayed

#### 5. `hook` - Webhook Configuration

Optional webhook for notifications:

```json
{
    "hook": {
        "WEBHOOK": "https://your-webhook-url.com/endpoint"
    }
}
```

## Advanced Patterns

### Pattern 1: Multi-Environment Setup

Manage different photo frames with shared secrets:

**Structure:**
```
configs/
├── secrets.json              # Shared secrets (in .gitignore)
├── living_room.json          # Living room specific config
├── bedroom.json              # Bedroom specific config
└── display_1920x1080.json   # Shared display settings
```

**secrets.json:**
```json
{
    "flickr_keys": {
        "FLICKR_KEY": "your_api_key",
        "FLICKR_SECRET": "your_api_secret"
    },
    "hook": {
        "WEBHOOK": "https://webhook.site/your-endpoint"
    }
}
```

**display_1920x1080.json:**
```json
{
    "env": {
        "WIDTH": 1920,
        "HEIGHT": 1080,
        "MARGIN": 30,
        "FONT": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "FONT_SIZE": 22,
        "Y_OFFSET": 50,
        "W_BOX_MARGIN": 15,
        "T_BOX_MARGIN": 8,
        "B_BOX_MARGIN": 5,
        "FORCE_CENTER": 1
    }
}
```

**living_room.json:**
```json
{
    "next": ["secrets.json", "display_1920x1080.json"],
    "env": {
        "NAME": "Living Room Frame",
        "PATH": "~/photos/living_room"
    },
    "albums": [
        {
            "name": "Family Moments",
            "folder": "family",
            "key": "72177720123456789",
            "type": "set",
            "fg": "white",
            "bg": "rgba(0,0,0,0.6)"
        },
        {
            "name": "Vacation Memories",
            "folder": "vacation",
            "key": "72177720987654321",
            "type": "set",
            "fg": "white",
            "bg": "rgba(0,100,200,0.6)"
        }
    ]
}
```

**bedroom.json:**
```json
{
    "next": ["secrets.json", "display_1920x1080.json"],
    "env": {
        "NAME": "Bedroom Frame",
        "PATH": "~/photos/bedroom"
    },
    "albums": [
        {
            "name": "Nature Photos",
            "folder": "nature",
            "key": "72177720555555555",
            "type": "set",
            "fg": "white",
            "bg": "rgba(0,0,0,0.6)"
        }
    ]
}
```

**Usage:**
```bash
# Sync living room frame
python3 multiple_flickr_sets.py configs/living_room.json

# Sync bedroom frame
python3 multiple_flickr_sets.py configs/bedroom.json
```

### Pattern 2: Override Chain

Create a chain where later files override earlier settings:

**base_config.json:**
```json
{
    "next": "secrets.json",
    "env": {
        "NAME": "Base Config",
        "WIDTH": 1920,
        "HEIGHT": 1080,
        "FONT_SIZE": 20,
        "PATH": "~/photos"
    }
}
```

**custom_config.json:**
```json
{
    "next": "base_config.json",
    "env": {
        "NAME": "Custom Config",
        "FONT_SIZE": 24
    }
}
```

When loading `custom_config.json`:
- `NAME` comes from `custom_config.json` ("Custom Config")
- `FONT_SIZE` comes from `custom_config.json` (24)
- `WIDTH`, `HEIGHT`, `PATH` come from `base_config.json`
- `flickr_keys` comes from `secrets.json`

⚠️ **Note:** Keys in the current file always take precedence over keys in referenced files.

### Pattern 3: Modular Component Library

Build a library of reusable configuration components:

```
configs/
├── components/
│   ├── screen_1920x1080.json
│   ├── screen_1024x768.json
│   ├── font_small.json
│   ├── font_large.json
│   └── seasonal_holidays.json
├── secrets.json
└── main.json
```

**components/screen_1920x1080.json:**
```json
{
    "env": {
        "WIDTH": 1920,
        "HEIGHT": 1080,
        "FORCE_CENTER": 1
    }
}
```

**components/font_large.json:**
```json
{
    "env": {
        "FONT_SIZE": 24,
        "MARGIN": 40,
        "Y_OFFSET": 60
    }
}
```

**components/seasonal_holidays.json:**
```json
{
    "albums": [
        {
            "name": "Christmas",
            "folder": "christmas",
            "key": "72177720111111111",
            "type": "set",
            "fg": "white",
            "bg": "rgba(200,0,0,0.7)",
            "start_day": "12/1",
            "end_day": "12/31"
        },
        {
            "name": "Halloween",
            "folder": "halloween",
            "key": "72177720222222222",
            "type": "set",
            "fg": "orange",
            "bg": "rgba(0,0,0,0.8)",
            "start_day": "10/1",
            "end_day": "10/31"
        }
    ]
}
```

**main.json:**
```json
{
    "next": [
        "secrets.json",
        "components/screen_1920x1080.json",
        "components/font_large.json",
        "components/seasonal_holidays.json"
    ],
    "env": {
        "NAME": "Holiday Frame",
        "PATH": "~/photos/holidays"
    }
}
```

### Pattern 4: Development vs Production

Maintain separate configurations for testing and production:

**production.json:**
```json
{
    "next": ["prod_secrets.json", "common.json"],
    "env": {
        "NAME": "Production Frame",
        "PATH": "/mnt/photos/production"
    }
}
```

**development.json:**
```json
{
    "next": ["dev_secrets.json", "common.json"],
    "env": {
        "NAME": "Development Frame",
        "PATH": "~/dev/photos/test"
    }
}
```

**common.json:**
```json
{
    "env": {
        "WIDTH": 1920,
        "HEIGHT": 1080,
        "MARGIN": 30,
        "FONT": "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "FONT_SIZE": 20
    },
    "albums": [
        // Shared album configurations
    ]
}
```

## Security Best Practices

### 1. Separate Secrets

Always keep API keys and webhooks in a separate file:

```bash
# Create secrets file
cat > secrets.json << EOF
{
    "flickr_keys": {
        "FLICKR_KEY": "your_key_here",
        "FLICKR_SECRET": "your_secret_here"
    }
}
EOF

# Set restrictive permissions
chmod 600 secrets.json

# Add to .gitignore
echo "secrets.json" >> .gitignore
```

### 2. Use Environment Variables

For maximum security, avoid storing secrets in files at all:

```python
import os
from nested_json import get_dict_from_nested_json

# Load non-secret config from file
env = get_dict_from_nested_json("config.json", "env")

# Get secrets from environment
api_key = os.environ.get('FLICKR_API_KEY')
api_secret = os.environ.get('FLICKR_API_SECRET')
```

### 3. File Permissions

Set appropriate permissions on configuration files:

```bash
# Secrets: owner read/write only
chmod 600 secrets.json

# Config files: owner read/write, group/others read
chmod 644 config.json

# Directories: restrict access
chmod 700 ~/photos/
```

### 4. Git Security

Ensure secrets never get committed:

**.gitignore:**
```
# Secrets
secrets.json
*_secrets.json
prod_secrets.json

# API keys
api_keys.json
credentials.json

# OAuth tokens
.flickr/
oauth-tokens.json
*.token

# Local configs
local_*.json
```

## Troubleshooting

### Key Not Found

**Problem:** Configuration key returns `None`

**Debug:**
```python
# The system prints messages when it finds keys
env = get_dict_from_nested_json("config.json", "env")
# Output: "      Read config env from config.json"
```

**Solutions:**
1. Check that the key exists in one of the referenced files
2. Verify the JSON syntax is valid
3. Ensure file paths in `"next"` are correct (relative to current file)

### Loop Detection

**Problem:** `"!!!!! Loop avoidance: file was already checked"`

**Cause:** Circular reference in your configuration chain

**Example of circular reference:**
```json
// file_a.json
{"next": "file_b.json"}

// file_b.json  
{"next": "file_a.json"}  // ← Circular!
```

**Solution:** Restructure your configuration to avoid circular references

### File Not Found

**Problem:** Referenced file doesn't exist

**Cause:** Incorrect path in `"next"` reference

**Solutions:**
1. Use absolute paths: `"/home/user/config/secrets.json"`
2. Use paths relative to the current file
3. Use home directory expansion: `"~/configs/secrets.json"`

### Too Many Nested Files

**Problem:** `"!!!!! Too many nested JSON files - that doesn't seem right"`

**Cause:** Chain exceeds 10 files

**Solution:** Simplify your configuration structure. If you legitimately need more than 10 files, consider consolidating some configurations.

### JSON Syntax Errors

**Problem:** Python JSON parsing errors

**Validation:**
```bash
# Validate JSON syntax
python3 -m json.tool config.json

# Pretty print and validate
cat config.json | python3 -m json.tool
```

**Common issues:**
- Trailing commas: `{"key": "value",}` ❌
- Missing quotes: `{key: "value"}` ❌
- Single quotes: `{'key': 'value'}` ❌
- Comments: `{"key": "value" // comment}` ❌

### Debugging Tips

**Print all loaded values:**
```python
import json
from nested_json import get_dict_from_nested_json

config = get_dict_from_nested_json("config.json", "env")
print(json.dumps(config, indent=2))
```

**Check file resolution:**
```python
from pathlib import Path
import os

config_path = "config.json"
full_path = Path(os.path.expanduser(config_path)).absolute()
print(f"Looking for: {full_path}")
print(f"Exists: {full_path.exists()}")
```

**Trace the search:**

Edit `nested_json.py` temporarily to enable debug output:

```python
def get_dict_from_nested_json_with_history(path, key, history):
    print(f"      Searching config {path} for key {key}")  # Uncomment this line
    # ... rest of function
```

## Complete Example

Here's a complete, production-ready configuration setup:

**Directory structure:**
```
photo-frame/
├── configs/
│   ├── main.json
│   ├── secrets.json          # .gitignore
│   ├── display.json
│   └── albums/
│       ├── family.json
│       ├── vacation.json
│       └── seasonal.json
└── scripts/
    └── sync.sh
```

**configs/main.json:**
```json
{
    "next": [
        "secrets.json",
        "display.json",
        "albums/family.json",
        "albums/vacation.json",
        "albums/seasonal.json"
    ],
    "env": {
        "NAME": "Family Room Photo Frame",
        "PATH": "~/photos/family-room"
    },
    "tags": {
        "prefix": ["pfx_"],
        "year": ["yr_"]
    }
}
```

**configs/secrets.json:**
```json
{
    "flickr_keys": {
        "FLICKR_KEY": "0123456789abcdef0123456789abcdef",
        "FLICKR_SECRET": "0123456789abcdef"
    },
    "hook": {
        "WEBHOOK": "https://hooks.example.com/notify"
    }
}
```

**configs/display.json:**
```json
{
    "env": {
        "WIDTH": 1920,
        "HEIGHT": 1080,
        "MARGIN": 30,
        "FONT": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "FONT_SIZE": 22,
        "Y_OFFSET": 50,
        "W_BOX_MARGIN": 15,
        "T_BOX_MARGIN": 8,
        "B_BOX_MARGIN": 5,
        "FORCE_CENTER": 1
    }
}
```

**configs/albums/family.json:**
```json
{
    "albums": [
        {
            "name": "Family Favorites",
            "folder": "family",
            "key": "72177720123456789",
            "type": "set",
            "fg": "white",
            "bg": "rgba(0,0,0,0.6)",
            "required_tags": ["family", "approved"]
        }
    ]
}
```

**configs/albums/vacation.json:**
```json
{
    "albums": [
        {
            "name": "Beach Vacation 2025",
            "folder": "vacation",
            "key": "72177720987654321",
            "type": "set",
            "fg": "white",
            "bg": "rgba(0,100,200,0.6)"
        }
    ]
}
```

**configs/albums/seasonal.json:**
```json
{
    "albums": [
        {
            "name": "Christmas Memories",
            "folder": "christmas",
            "key": "72177720111111111",
            "type": "set",
            "fg": "white",
            "bg": "rgba(200,0,0,0.7)",
            "start_day": "12/1",
            "end_day": "12/31"
        },
        {
            "name": "Summer Fun",
            "folder": "summer",
            "key": "72177720222222222",
            "type": "set",
            "fg": "yellow",
            "bg": "rgba(0,0,100,0.6)",
            "start_day": "6/1",
            "end_day": "8/31"
        }
    ]
}
```

**scripts/sync.sh:**
```bash
#!/bin/bash
cd /home/user/photo-frame
python3 multiple_flickr_sets.py configs/main.json >> logs/sync.log 2>&1
```

**Add to crontab:**
```bash
# Sync photos daily at 2 AM
0 2 * * * /home/user/photo-frame/scripts/sync.sh
```

## Summary

The nested JSON configuration system provides:

✅ **Modularity** - Split large configs into manageable pieces  
✅ **Security** - Separate secrets from regular configuration  
✅ **Reusability** - Share common settings across multiple setups  
✅ **Flexibility** - Mix and match configuration components  
✅ **Maintainability** - Update one file to affect multiple configurations  

By organizing your configuration thoughtfully, you can create a robust, secure, and maintainable photo frame setup that's easy to extend and modify over time.
