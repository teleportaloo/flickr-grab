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

## Examples

### Download Photos from Multiple Sets

```bash
python3 multiple_flickr_sets.py
```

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
├── setup_flickr_auth.py      # One-time authentication setup
├── multiple_flickr_sets.py   # Sync multiple photosets
├── down_sync_flickr_set.py   # Simple sync script
├── find_dups.py              # Duplicate photo finder
├── example_cron_script.py    # Example cron job script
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
