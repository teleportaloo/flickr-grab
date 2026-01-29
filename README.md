# FlickrFrame

A Python toolkit for syncing and managing Flickr photos, designed for digital photo frames and automated photo management.

## Features

- 🔐 **Modern OAuth 1.0a Authentication** - Secure token-based authentication with caching
- 🚦 **Smart Rate Limiting** - Built-in rate limiter respects Flickr's API limits (3600 requests/hour)
- 📥 **Photo Sync Manager** - Automatically download and sync photos from Flickr photosets
- 🔄 **Cron-Friendly** - Run as scheduled jobs without interactive authentication
- 🖼️ **Digital Frame Support** - Perfect for Raspberry Pi photo frames
- 🎯 **Multiple Sets** - Sync multiple photosets to different directories
- 🧹 **Duplicate Detection** - Find and manage duplicate photos
- 🗂️ **Nested JSON Configuration** - Modular configuration system for organizing settings and secrets

## Quick Start

### Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/FlickrFrame.git
cd FlickrFrame
```

2. Install dependencies:
```bash
# Install required dependencies
pip install -r requirements.txt

# Or install manually
pip install Pillow>=9.0.0 termcolor>=2.0.0
```

3. Get Flickr API credentials:
   - Visit https://www.flickr.com/services/apps/create/
   - Create an app and get your API key and secret

4. Set up configuration files:
```bash
# Copy example configuration
cp example_config.json my_config.json
cp example_secrets.json secrets.json

# Edit secrets.json with your API credentials
nano secrets.json

# Edit my_config.json with your settings
nano my_config.json
```

**Important:** Add `secrets.json` to your `.gitignore` to keep your API keys private!

### Authentication Setup

Run the authentication setup once:

```bash
python3 setup_flickr_auth.py --api-key YOUR_KEY --api-secret YOUR_SECRET
```

Or for system-wide use (cron jobs as root):

```bash
sudo python3 setup_flickr_auth.py --system --api-key YOUR_KEY --api-secret YOUR_SECRET
```

### Basic Usage

```python
from flickr_api_wrapper import FlickrAPI

# Initialize (uses cached tokens)
flickr = FlickrAPI(
    api_key="YOUR_API_KEY",
    api_secret="YOUR_API_SECRET"
)

# Walk through all your photos
for photo in flickr.walk(user_id='me'):
    print(photo.attrib.get('title'))
```

### Sync Photos from a Photoset

Using the nested JSON configuration system (recommended):

```bash
# Create your configuration files
# See NESTED_JSON.md for detailed examples

# Sync all configured photosets
python3 multiple_flickr_sets.py my_config.json
```

Or using the sync manager directly in code:

```python
from flickr_sync_manager import FlickrSyncManager

manager = FlickrSyncManager(
    api_key="YOUR_API_KEY",
    api_secret="YOUR_API_SECRET",
    photoset_id="72177720123456789",
    download_dir="/path/to/photos"
)

# Download all photos
manager.sync()
```

## Documentation

- 📖 [Dependencies Guide](DEPENDENCIES.md) - Detailed dependency information
- 📖 [Quick Setup Guide](QUICK_ROOT_SETUP.md) - Fast setup for root cron jobs
- 📖 [Detailed Cron Setup](CRON_AND_ROOT_SETUP.md) - Complete guide for automated syncing
- 📖 [Rate Limiting Guide](RATE_LIMITING.md) - Understanding and configuring rate limits
- 📖 [Rate Limiter Quickstart](RATE_LIMITER_QUICKSTART.md) - Quick guide to the rate limiter
- 📖 [Nested JSON Configuration](NESTED_JSON.md) - Guide to modular configuration system
- 📖 [Nested JSON Quick Reference](NESTED_JSON_QUICK_REFERENCE.md) - Quick reference for nested JSON

## Examples

### Download Photos from Multiple Sets

```bash
# Using nested JSON configuration
python3 multiple_flickr_sets.py main_config.json
```

The `multiple_flickr_sets.py` script uses the nested JSON configuration system to manage multiple photosets. See [NESTED_JSON.md](NESTED_JSON.md) for configuration details.

### Schedule Daily Sync with Cron

```bash
# Edit crontab
crontab -e

# Add daily sync at 2 AM
0 2 * * * /usr/bin/python3 /path/to/down_sync_flickr_set.py >> /var/log/flickr.log 2>&1
```

### Use with Shell Script

```bash
./frame_auto.sh
```

## Project Structure

```
FlickrFrame/
├── flickr_oauth.py           # OAuth 1.0a authentication
├── flickr_api_wrapper.py     # Main API wrapper with rate limiting
├── flickr_sync_manager.py    # Photo sync manager
├── photo_downloader.py       # Photo download utilities
├── flickr_photo.py           # Photo metadata handling
├── nested_json.py            # Nested JSON configuration loader
├── setup_flickr_auth.py      # One-time authentication setup
├── multiple_flickr_sets.py   # Sync multiple photosets
├── down_sync_flickr_set.py   # Simple sync script
├── find_dups.py              # Duplicate photo finder
├── example_cron_script.py    # Example cron job script
├── example_config.json       # Example configuration file
├── example_secrets.json      # Example secrets file
└── frame_auto.sh             # Shell wrapper script
```

## Requirements

- Python 3.6+
- **Pillow** (Python Imaging Library) - Required for image processing and manipulation
- **termcolor** - Required for colored terminal output in sync scripts

**Optional:**
- **matplotlib** - Only for font discovery utility script (`py_fonts.py`)

All other functionality uses Python standard library only!

## Use Cases

- 🖼️ **Digital Photo Frames** - Automatically sync photos to Raspberry Pi or similar devices
- 📱 **Photo Management** - Batch download and organize photos from Flickr
- 🔄 **Automated Backups** - Schedule regular photo backups
- 🎨 **Photo Curation** - Sync specific photosets for different purposes

## Configuration

### Nested JSON Configuration System

FlickrFrame uses a **nested JSON configuration system** that allows you to organize configuration into multiple files. This is particularly useful for:
- **Separating secrets** from general configuration
- **Reusing common settings** across multiple configurations
- **Organizing complex setups** with multiple photosets

#### How It Works

The nested JSON system works by following a `"next"` key to include other JSON files:

```json
{
    "next": "another_config.json",
    "env": {
        "NAME": "My Photo Frame",
        "WIDTH": 1920,
        "HEIGHT": 1080
    }
}
```

When you request a key (e.g., `"flickr_keys"`), the system:
1. Checks the current file for the key
2. If not found, follows the `"next"` pointer to another file
3. Continues searching until the key is found or all files are checked
4. Prevents infinite loops by tracking visited files (max 10 files)

#### Single File Reference

```json
{
    "next": "secrets.json",
    "env": {
        "PATH": "/photos/frame"
    }
}
```

#### Multiple File References

```json
{
    "next": ["secrets.json", "common_settings.json"],
    "albums": [
        {
            "name": "Family Photos",
            "folder": "family",
            "key": "72177720123456789",
            "type": "set"
        }
    ]
}
```

#### Example Configuration Structure

**main_config.json** - Your main configuration:
```json
{
    "next": ["secrets.json", "screen_settings.json"],
    "albums": [
        {
            "name": "Vacation Photos",
            "folder": "vacation",
            "key": "72177720123456789",
            "type": "set",
            "fg": "white",
            "bg": "rgba(0,0,0,0.6)",
            "required_tags": []
        },
        {
            "name": "Holiday Photos",
            "folder": "holidays",
            "key": "72177720987654321",
            "type": "set",
            "fg": "white",
            "bg": "rgba(0,0,0,0.6)",
            "start_day": "11/15",
            "end_day": "1/15"
        }
    ],
    "tags": {
        "prefix": ["pfx_"],
        "year": ["yr_"]
    }
}
```

**secrets.json** - Keep your API keys separate and secure:
```json
{
    "flickr_keys": {
        "FLICKR_KEY": "your_api_key_here",
        "FLICKR_SECRET": "your_api_secret_here"
    },
    "hook": {
        "WEBHOOK": "https://your-webhook-url.com/endpoint"
    }
}
```

**screen_settings.json** - Shared display settings:
```json
{
    "env": {
        "NAME": "Living Room Frame",
        "WIDTH": 1920,
        "HEIGHT": 1080,
        "MARGIN": 30,
        "FONT": "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "FONT_SIZE": 20,
        "Y_OFFSET": 46,
        "W_BOX_MARGIN": 12,
        "T_BOX_MARGIN": 5,
        "B_BOX_MARGIN": 2,
        "PATH": "~/photos/frame",
        "FORCE_CENTER": 1
    }
}
```

#### Using Nested JSON in Your Code

```python
from nested_json import get_dict_from_nested_json

# Load configuration sections
env = get_dict_from_nested_json("main_config.json", "env")
flickr_keys = get_dict_from_nested_json("main_config.json", "flickr_keys")
albums = get_dict_from_nested_json("main_config.json", "albums")
tags = get_dict_from_nested_json("main_config.json", "tags")

# Use the loaded configuration
print(f"Screen size: {env['WIDTH']}x{env['HEIGHT']}")
print(f"API Key: {flickr_keys['FLICKR_KEY'][:10]}...")
```

#### Configuration Keys Reference

**Required Environment (`env`) Keys:**
- `NAME` - Display name for your configuration
- `WIDTH` - Screen width in pixels
- `HEIGHT` - Screen height in pixels
- `PATH` - Base path for downloaded photos
- `MARGIN` - Text margin from edge (pixels)
- `FONT` - Path to TrueType font file
- `FONT_SIZE` - Font size for overlay text

**Optional Environment Keys:**
- `FORCE_CENTER` - Center images on canvas (1 or 0, default: 0)
- `Y_OFFSET` - Text Y position offset from bottom (default: 46)
- `W_BOX_MARGIN` - Text box horizontal padding (default: varies)
- `T_BOX_MARGIN` - Text box top padding (default: varies)
- `B_BOX_MARGIN` - Text box bottom padding (default: varies)

**Album Configuration Keys:**
- `name` - Display name for the album
- `folder` - Subfolder name for downloads
- `key` - Flickr photoset/collection ID
- `type` - Type of collection (`"photoset"`, `"collection"`, etc.)
- `fg` - Foreground/text color
- `bg` - Background/box color (supports rgba)
- `required_tags` - List of required tags (optional)
- `start_day` - Seasonal start date `"M/D"` format (optional)
- `end_day` - Seasonal end date `"M/D"` format (optional)

#### Benefits

✅ **Security**: Keep API keys in a separate file that's excluded from version control  
✅ **Reusability**: Share common settings across multiple configurations  
✅ **Modularity**: Organize complex setups into logical sections  
✅ **Flexibility**: Override settings as needed in specific configurations  

See [NESTED_JSON.md](NESTED_JSON.md) for more details and advanced examples.

### Rate Limiting

Control API request rates to stay within Flickr's limits:

```python
flickr = FlickrAPI(
    api_key=API_KEY,
    api_secret=API_SECRET,
    rate_limit=1.0,      # 1 request per second (default)
    burst_size=2         # Allow bursts of 2 requests
)
```

### Token Cache Location

Customize where OAuth tokens are stored:

```python
flickr = FlickrAPI(
    api_key=API_KEY,
    api_secret=API_SECRET,
    token_cache_path="/custom/path/tokens.json"
)
```

Or use environment variable:
```bash
export FLICKR_TOKEN_CACHE=/path/to/tokens.json
```

## Security Notes

⚠️ **Never commit the following to version control:**
- API keys and secrets
- OAuth tokens (`.flickr/`, `oauth-tokens.json`, etc.)
- Any configuration files containing credentials

The `.gitignore` file is configured to exclude these by default.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

[Specify your license here - e.g., MIT, GPL, etc.]

## Acknowledgments

- Built for the Flickr API
- Designed with digital photo frames in mind
- Uses OAuth 1.0a for secure authentication

## Support

For issues, questions, or contributions, please open an issue on GitHub.

---

**Note:** This project is not affiliated with or endorsed by Flickr or SmugMug.
