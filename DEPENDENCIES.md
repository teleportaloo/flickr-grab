# Dependencies Documentation

## Required Dependencies

### Pillow (PIL - Python Imaging Library)

**Version:** 9.0.0 or higher  
**Purpose:** Image processing and manipulation  
**Install:** `pip install Pillow`

#### What Pillow is Used For:

FlickrFrame uses Pillow for several image processing tasks:

1. **Image Loading and Saving**
   - Opening downloaded JPEG images
   - Saving processed images

2. **Image Resizing**
   - Resizing photos to fit display dimensions
   - Maintaining aspect ratios
   - Creating thumbnails

3. **Canvas Operations**
   - Creating blank canvases for centering images
   - Padding images with margins
   - Compositing images onto backgrounds

4. **Text Overlay**
   - Drawing text on images (titles, metadata)
   - Using custom fonts (TrueType fonts via ImageFont)
   - Text positioning and alignment
   - Creating text boxes with backgrounds

5. **Image Transformations**
   - Rotation
   - Flipping (ImageOps)
   - Color adjustments
   - Format conversions

#### Files Using Pillow:

- **`flickr_photo.py`** - Core photo manipulation functions
  ```python
  from PIL import Image, ImageDraw, ImageFont, ImageOps
  ```

- **`photo_downloader.py`** - Photo download and processing pipeline
  ```python
  from PIL import Image, ImageDraw, ImageFont, ImageOps
  ```

- **`flickr_sync_manager.py`** - Sync manager uses PIL for image checks
  ```python
  from PIL import Image
  ```

### termcolor

**Version:** 2.0.0 or higher  
**Purpose:** Colored terminal output for better readability  
**Install:** `pip install termcolor`

#### What termcolor is Used For:

FlickrFrame uses termcolor to provide color-coded console output:

1. **Status Messages**
   - Red for important messages/errors
   - Green for success
   - Cyan for informational messages
   - Yellow for warnings

2. **Progress Reporting**
   - Makes sync progress easier to read
   - Highlights important statistics
   - Color-codes different album/set names

#### Files Using termcolor:

- **`flickr_sync_manager.py`** - Sync progress and status messages
  ```python
  from termcolor import colored
  
  # Used in formatting helpers:
  colored(text, "red")    # Important messages
  colored(text, "green")  # Success messages
  colored(text, "cyan")   # Info messages
  colored(text, "yellow") # Warnings
  ```

- **`multiple_flickr_sets.py`** - Multi-set sync with colored output
  ```python
  from termcolor import colored, cprint
  
  # Used for album headers and statistics
  cprint("===== " + colored(f"{album.name}", "red"))
  ```

#### Installation

**Standard Installation:**
```bash
pip install Pillow termcolor
```

Or install from requirements.txt:
```bash
pip install -r requirements.txt
```

**Raspberry Pi / Debian:**
```bash
# Install system dependencies first (optional, for better performance)
sudo apt-get install libjpeg-dev zlib1g-dev

# Then install Python packages
pip3 install Pillow termcolor
```

**macOS:**
```bash
# Should work out of the box
pip3 install Pillow termcolor
```

**Verify Installation:**
```python
python3 -c "from PIL import Image; print(f'Pillow: {Image.__version__}')"
python3 -c "from termcolor import colored; print(colored('termcolor works!', 'green'))"
```

#### Security Considerations

**Pillow** handles image parsing, which can be a security concern:

- ✅ **Keep Pillow Updated** - Security patches are released regularly
- ✅ **Monitor CVEs** - Check https://github.com/python-pillow/Pillow/security
- ✅ **Validate Sources** - Only process images from trusted sources (your Flickr account)
- ✅ **Resource Limits** - Large images can consume significant memory

**termcolor** is a simple library with minimal security concerns:

- ✅ **Keep Updated** - Update periodically: `pip install --upgrade termcolor`
- ✅ **Low Risk** - Only handles ANSI color codes for terminal output

**Update Both Regularly:**
```bash
pip install --upgrade Pillow termcolor
```

#### Performance Notes

- **Memory Usage:** Processing large images requires significant RAM
- **Speed:** Image operations can be CPU-intensive on Raspberry Pi
- **Optimization:** Consider using smaller image sizes for better performance

## Python Standard Library Dependencies

FlickrFrame also uses these built-in Python modules (no installation needed):

- **urllib** - HTTP requests to Flickr API
- **xml.etree.ElementTree** - Parsing Flickr's XML responses
- **json** - OAuth token storage
- **threading** - Rate limiter thread safety
- **time** - Timestamps and delays
- **pathlib** - File path handling
- **os** - File system operations
- **hashlib** - OAuth signature generation
- **hmac** - OAuth cryptographic signing
- **base64** - OAuth encoding
- **typing** - Type hints

## Optional Development Dependencies

For testing and development (not required for normal use):

```bash
pip install pytest pytest-cov
```

### termcolor

**Purpose:** Colored terminal output  
**Required:** No (optional, but recommended for better UX)  
**Install:** `pip install termcolor`

**Note:** While termcolor is imported in the main sync scripts, you could modify the code to work without it by removing or conditionally importing it. However, it's recommended to install it for the best user experience with color-coded output.

### matplotlib

**Purpose:** Font discovery utility  
**Required:** No (only for `py_fonts.py` utility)  
**Install:** `pip install matplotlib`

This is **only needed** if you want to run `py_fonts.py` to list all fonts on your system. It's not used by the main FlickrFrame sync functionality.

```bash
# Only install if you need to discover system fonts
pip install matplotlib
python3 py_fonts.py  # Lists all TrueType fonts on your system
```

## Minimal Installation

If you only need the OAuth and API wrapper (no image processing):

You can use just the core modules:
- `flickr_oauth.py`
- `flickr_api_wrapper.py`

These have **zero external dependencies** and work with Python stdlib only.

However, most users will want the full feature set including image processing, which requires Pillow.

## Docker Installation (Example)

If deploying in Docker:

```dockerfile
FROM python:3.9-slim

# Install system dependencies for Pillow
RUN apt-get update && apt-get install -y \
    libjpeg-dev \
    zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . /app
WORKDIR /app
```

## Virtual Environment Setup

Recommended for local development:

```bash
# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt
```

## System Requirements

- **Python:** 3.6 or higher (3.8+ recommended)
- **RAM:** Minimum 512MB (1GB+ recommended for image processing)
- **Disk:** Space for downloaded photos (varies by use case)
- **Network:** Internet connection for Flickr API

## Troubleshooting

### "No module named 'PIL'"

```bash
pip install Pillow
# If that doesn't work:
pip3 install Pillow
# Or with --user flag:
pip3 install --user Pillow
```

### Permission Errors

```bash
# Install for current user only
pip3 install --user Pillow

# Or use sudo (not recommended)
sudo pip3 install Pillow
```

### Raspberry Pi Issues

```bash
# Update pip first
pip3 install --upgrade pip

# Install system dependencies
sudo apt-get update
sudo apt-get install python3-pil python3-pillow

# Or build from source (slower but more control)
pip3 install Pillow --no-binary :all:
```
