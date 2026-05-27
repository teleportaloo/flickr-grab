#!/usr/bin/env python3
"""
PhotoDownloader class to handle downloading and processing Flickr photos.
"""

import os
import urllib.request
from typing import Dict, Optional
from PIL import Image, ImageColor, ImageDraw, ImageFont, ImageFilter, ImageOps

from flickr_photo import FlickrPhoto, PhotoSize, PhotoSizeSelector, truncate_text, resize_canvas
from counters import counter_add_to_counter, CounterType


def _find_font(name):
    """Search common system font directories for a font by name.

    Args:
        name: Font name (e.g. "DejaVu Sans", "Helvetica")

    Returns:
        Full path to matching .ttf/.otf file, or None if not found.
    """
    search_dirs = [
        '/usr/share/fonts/',
        '/usr/local/share/fonts/',
        '/System/Library/Fonts/',
        '/Library/Fonts/',
        os.path.expanduser('~/Library/Fonts/'),
        'C:\\Windows\\Fonts\\',
    ]
    name_lower = name.lower().replace(' ', '')
    for font_dir in search_dirs:
        if not os.path.isdir(font_dir):
            continue
        for dirpath, _, filenames in os.walk(font_dir):
            for fn in filenames:
                if fn.lower().endswith(('.ttf', '.otf')):
                    base = os.path.splitext(fn)[0].lower().replace(' ', '')
                    if name_lower in base or base in name_lower:
                        return os.path.join(dirpath, fn)
    return None


class PhotoDownloader:
    """Handles downloading and processing Flickr photos."""
    
    def __init__(self, flickr_api, environment: Dict, rate_limit_downloads: bool = True):
        """
        Initialize photo downloader.
        
        Args:
            flickr_api: FlickrAPI instance
            environment: Configuration environment dictionary
            rate_limit_downloads: If True, rate limit image downloads (default: True)
        """
        self.flickr = flickr_api
        self.env = environment
        self.rate_limit_downloads = rate_limit_downloads
        
        # Extract commonly used config (lowercase keys, with defaults)
        self.screen_width = environment.get('width', environment.get('WIDTH'))
        self.screen_height = environment.get('height', environment.get('HEIGHT'))
        self.margin = environment.get('margin', environment.get('MARGIN', 30))
        self.font_path = environment.get('font', environment.get('FONT', ''))
        self.font_size = environment.get('font_size', environment.get('FONT_SIZE', 20))
        self.force_center = int(environment.get('force_center', environment.get('FORCE_CENTER', 0)))
        self.y_offset = environment.get('y_offset', environment.get('Y_OFFSET', 46))

        # Text box margins
        self.w_box_margin = environment.get('w_box_margin', environment.get('W_BOX_MARGIN', 12))
        self.t_box_margin = environment.get('t_box_margin', environment.get('T_BOX_MARGIN', 5))
        self.b_box_margin = environment.get('b_box_margin', environment.get('B_BOX_MARGIN', 2))

        # Box appearance
        self.box_opacity = int(environment.get('box_opacity', environment.get('BOX_OPACITY', 255)))
        self.box_blur = int(environment.get('box_blur', environment.get('BOX_BLUR', 0)))

        # Initialize size selector
        self.size_selector = PhotoSizeSelector(self.screen_width, self.screen_height)
    
    def download_and_process(self, photo: FlickrPhoto, output_path: str,
                            text_color: str, box_color: str,
                            tag_actions: Optional[Dict] = None,
                            counters: Optional[Dict] = None) -> bool:
        """
        Download photo and process it with scaling and text overlay.
        
        Args:
            photo: FlickrPhoto object to download
            output_path: Path to save processed photo
            text_color: Color for text overlay
            box_color: Color for text box background
            tag_actions: Optional tag-based actions (prefix, year, etc.)
            counters: Optional counters dictionary to update
        
        Returns:
            True if photo was scaled, False otherwise
        """
        # Get available sizes from Flickr
        sizes_response = self.flickr.photos.getSizes(
            photo_id=photo.photo_id,
            secret=photo.secret
        )
        
        # Parse sizes
        sizes = []
        top = sizes_response.findall('sizes')
        for sizes_elem in top:
            for size_elem in sizes_elem:
                if size_elem.attrib:
                    sizes.append(PhotoSize(size_elem))
        
        # Select best size
        best_size = self.size_selector.select_best_size(sizes)
        
        if not best_size:
            raise Exception("No suitable size found")
        
        # Track shape
        if counters:
            if best_size.width > best_size.height:
                counter_add_to_counter(counters, CounterType.SHAPE, "landscape", 1)
            elif best_size.width < best_size.height:
                counter_add_to_counter(counters, CounterType.SHAPE, "portrait", 1)
            else:
                counter_add_to_counter(counters, CounterType.SHAPE, "square", 1)
        
        # Download to temporary file
        folder = os.path.dirname(output_path)
        temp_file = os.path.join(folder, "tmp.jpg")
        
        print(f" ---> Downloading {best_size.source_url}")
        print(f"      Title: {photo.title}")
        
        # Rate limit image downloads to be a good citizen
        # (Note: Image CDN has different limits than API, but we still rate limit)
        if self.rate_limit_downloads and hasattr(self.flickr, 'rate_limiter'):
            self.flickr.rate_limiter.acquire()
        
        urllib.request.urlretrieve(best_size.source_url, temp_file)
        
        # Scale and process image
        scaled = self._process_image(
            temp_file, 
            best_size,
            photo, 
            text_color, 
            box_color,
            tag_actions
        )
        
        # Update timestamp and move to final location
        photo.update_file_timestamp(temp_file)
        os.rename(temp_file, output_path)
        
        return scaled
    
    def _process_image(self, image_path: str, size: PhotoSize, photo: FlickrPhoto,
                      text_color: str, box_color: str,
                      tag_actions: Optional[Dict] = None) -> bool:
        """
        Process image: scale, add text overlay, and save.
        
        Args:
            image_path: Path to image file
            size: PhotoSize information
            photo: FlickrPhoto object
            text_color: Text color
            box_color: Box color
            tag_actions: Tag-based actions
        
        Returns:
            True if image was scaled
        """
        img = Image.open(image_path)
        img = ImageOps.exif_transpose(img)
        
        scaled = False
        
        # Scale if needed
        scale = self.size_selector.calculate_scale(size)
        if scale != 1.0:
            actual_w, actual_h = img.size
            new_w = int(float(actual_w) * scale)
            new_h = int(float(actual_h) * scale)
            
            print(f"      Scaling '{size.label}' {size.width}x{size.height} "
                  f"by {scale:.2f} -> {new_w}x{new_h}")
            
            img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
            scaled = True
            
        # Force center if configured
        if self.force_center:
            img = resize_canvas(img, self.screen_width, self.screen_height)
            print(f"      Centered to {self.screen_width}x{self.screen_height}")
        
        # Add text overlay
        self._add_text_overlay(img, photo, text_color, box_color, tag_actions)
        
        # Save
        img.save(image_path, 'jpeg', quality=95)
        
        return scaled
    
    def _add_text_overlay(self, img: Image.Image, photo: FlickrPhoto,
                         text_color: str, box_color: str,
                         tag_actions: Optional[Dict] = None):
        """
        Add text overlay to image.
        
        Args:
            img: PIL Image to modify
            photo: FlickrPhoto object
            text_color: Text color
            box_color: Box background color
            tag_actions: Optional tag actions for title modification
        """
        canvas = ImageDraw.Draw(img)
        if self.font_path:
            font_path = self.font_path
            if os.sep not in font_path and '/' not in font_path:
                font_path = _find_font(font_path) or font_path
            font = ImageFont.truetype(font_path, self.font_size)
        else:
            font = ImageFont.load_default()
        
        actual_w, actual_h = img.size
        
        # Build display text
        prefix_tags = None
        year_tags = None
        
        if tag_actions:
            prefix_tags = tag_actions.get('prefix')
            year_tags = tag_actions.get('year')
        
        title = photo.build_display_title(prefix_tags, year_tags)
        owner_display = photo.build_owner_display()
        
        full_text = owner_display + title
        
        # Truncate if needed
        text = truncate_text(full_text, font, actual_w - self.margin * 2)
        
        # Calculate position
        y_pos = actual_h - self.y_offset
        
        # Draw semi-transparent background box with soft edges
        bbox = canvas.textbbox((self.margin, y_pos), text, font=font)
        bbox = (
            bbox[0] - self.w_box_margin,
            bbox[1] - self.t_box_margin,
            bbox[2] + self.w_box_margin * 2,
            bbox[3] + self.b_box_margin + self.t_box_margin
        )

        # Parse box_color and apply opacity
        try:
            rgb = ImageColor.getrgb(box_color)
        except ValueError:
            rgb = (0, 0, 0)
        rgba = rgb + (self.box_opacity,)

        # Draw on transparent overlay and composite
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        overlay_draw = ImageDraw.Draw(overlay)
        overlay_draw.rounded_rectangle(bbox, fill=rgba, radius=8)

        # Blur the overlay for soft edges
        if self.box_blur > 0:
            overlay = overlay.filter(ImageFilter.GaussianBlur(radius=self.box_blur))

        # Composite onto image
        img_rgba = img.convert("RGBA")
        img_rgba = Image.alpha_composite(img_rgba, overlay)
        img.paste(img_rgba.convert("RGB"))

        # Draw text on final image
        canvas = ImageDraw.Draw(img)
        canvas.text((self.margin, y_pos), text, fill=text_color, font=font)
        print(f"      Text: {text}")
