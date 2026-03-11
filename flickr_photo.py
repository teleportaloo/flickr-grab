#!/usr/bin/env python3
"""
FlickrPhoto class to encapsulate photo data and operations.
"""

import os
import time
from typing import Dict, List, Optional, Set, Tuple
from PIL import Image, ImageDraw, ImageFont, ImageOps
import urllib.request
import math


class FlickrPhoto:
    """Represents a Flickr photo with all its metadata and operations."""
    
    UNWANTED_SIZES = {"Original", "Square", "Large Square", "Thumbnail", "Unknown"}
    
    def __init__(self, photo_element, owner_name: str = "", current_user_id: str = ""):
        """
        Initialize from a Flickr API photo element.
        
        Args:
            photo_element: XML element from Flickr API
            owner_name: Owner name (if known)
            current_user_id: Current authenticated user's ID (for validation)
        """
        self.attrib = photo_element.attrib
        self.owner_name = owner_name
        self.current_user_id = current_user_id
        self._element = photo_element
    
    @property
    def photo_id(self) -> str:
        """Get photo ID."""
        return self.attrib['id']
    
    @property
    def secret(self) -> str:
        """Get photo secret."""
        return self.attrib['secret']
    
    @property
    def title(self) -> str:
        """Get photo title."""
        title = self.attrib.get('title', '')
        return title if title else "Untitled"
    
    @property
    def tags(self) -> List[str]:
        """Get photo tags as a list."""
        tags_str = self.attrib.get('tags', '')
        return tags_str.split() if tags_str else []
    
    @property
    def tags_string(self) -> str:
        """Get photo tags as a string."""
        return self.attrib.get('tags', '')
    
    @property
    def last_update(self) -> float:
        """Get last update timestamp."""
        return float(self.attrib.get('lastupdate', 0))
    
    @property
    def date_taken(self) -> str:
        """Get date taken string."""
        return self.attrib.get('datetaken', '')
    
    @property
    def is_public(self) -> bool:
        """Check if photo is public."""
        return int(self.attrib.get('ispublic', 0)) == 1
    
    @property
    def count_faves(self) -> int:
        """Get number of favorites."""
        return int(self.attrib.get('count_faves', 0))
    
    @property
    def filename(self) -> str:
        """Get the filename for this photo."""
        return f"{self.photo_id}_{self.secret}_b.jpg"
    
    @property
    def farm(self) -> str:
        """Get farm ID."""
        return self.attrib.get('farm', '')
    
    @property
    def server(self) -> str:
        """Get server ID."""
        return self.attrib.get('server', '')
    
    @property
    def owner_id(self) -> str:
        """Get owner/user ID from photo attributes."""
        return self.attrib.get('owner', '')
    
    def is_owned_by_current_user(self) -> bool:
        """
        Check if photo is owned by the current authenticated user.
        
        Returns:
            True if photo is owned by current user
        
        Logic:
        - If owner_id is present: compare with current_user_id
        - Otherwise: assume it's from user's own sets/tags (owned by current user)
        """
        
        # If owner_id is present and we know current user, compare
        if self.owner_id and self.current_user_id:
            return self.owner_id == self.current_user_id
        
        # If no owner_name and no owner_id, it's from user's own sets/tags
        # This is the common case for photosets and tag-based collections
        return True
    
    def make_url(self) -> str:
        """
        Generate Flickr photo URL (direct image URL).
        
        Returns:
            URL string for the photo
        """
        return f"http://farm{self.farm}.staticflickr.com/{self.server}/{self.filename}"
    
    def make_web_url(self, owner_id: Optional[str] = None) -> str:
        """
        Generate Flickr web page URL for this photo.
        
        Args:
            owner_id: Optional owner ID. If not provided, uses self.owner_id
        
        Returns:
            Web URL string for the photo page
        """
        # Use provided owner_id, or fall back to self.owner_id
        owner = owner_id if owner_id else self.owner_id
        
        # If we still don't have an owner, we can't create a valid URL
        if not owner:
            return f"https://www.flickr.com/photo.gne?id={self.photo_id}"
        
        return f"https://www.flickr.com/photos/{owner}/{self.photo_id}/"
    
    def has_tag(self, tag: str) -> bool:
        """Check if photo has a specific tag."""
        return tag in self.tags
    
    def get_year_month(self) -> Tuple[Optional[str], Optional[str]]:
        """
        Extract year and month from date taken.
        
        Returns:
            Tuple of (year, month) or (None, None)
        """
        if len(self.date_taken) > 3:
            year = self.date_taken[0:4]
            month = self.date_taken[5:7]
            return year, month
        return None, None
    
    def build_display_title(self, prefix_tags: Optional[Dict[str, str]] = None,
                           year_tags: Optional[Dict[str, str]] = None) -> str:
        """
        Build display title with optional year and prefix modifications.
        
        Args:
            prefix_tags: Dict mapping tags to prefixes to add
            year_tags: Dict mapping tags to year replacement text
        
        Returns:
            Modified title string
        """
        title = self.title
        year_str = ""
        
        # Add prefixes based on tags
        if prefix_tags:
            for tag, prefix in prefix_tags.items():
                if self.has_tag(tag) and tag not in title:
                    title = prefix + title
        
        # Add year/date information
        year, month = self.get_year_month()
        if year:
            if year not in title:
                if self.has_tag('approxdate'):
                    year_str = f"c{year} "
                elif year_tags:
                    year_str = f"{year}.{month.lstrip('0')} "
                    for tag, text in year_tags.items():
                        if self.has_tag(tag) and tag not in title:
                            year_str = text + " "
                            break
                else:
                    year_str = f"{year}.{month.lstrip('0')} "
        
        return year_str + title
    
    def build_owner_display(self) -> str:
        """
        Build owner display string with privacy and faves info.
        
        Returns:
            Owner display string
        """
        display = ""
        
        if self.owner_name:
            display = f"[{self.owner_name}]"
        
        if not self.is_public:
            display += "~"
        
        if self.count_faves > 0:
            display += f"*{self.count_faves}"
        
        if display:
            display += " "
        
        return display
    
    def updated_since_download(self, file_path: str) -> bool:
        """
        Check if photo was updated since last download.
        Note: DOS files do not have second accuracy, so we have to be vague
        
        Args:
            file_path: Path to local file
        
        Returns:
            True if photo was updated on Flickr after download
        """
        if not os.path.exists(file_path):
            return True
        
        file_update = os.path.getmtime(file_path)
        update_time = self.last_update
        
        return (file_update < update_time) and (update_time - file_update) > 5
    
    def update_file_timestamp(self, file_path: str) -> bool:
        """
        Update file timestamp to match photo's last update time.
        
        Args:
            file_path: Path to local file
        
        Returns:
            True if file needed updating, False if already current
        """
        if not os.path.exists(file_path):
            return True
        
        file_update = os.path.getmtime(file_path)
        update_time = self.last_update
        
        if file_update > update_time:
            stinfo = os.stat(file_path)
            os.utime(file_path, (stinfo.st_atime, update_time))
            return False
        elif file_update == update_time:
            return False
        
        return True
    
    def validate(self, required_tags: Set[str]) -> List[str]:
        """
        Validate photo metadata and return list of issues.
        
        Args:
            required_tags: Set of tags that photo must have
        
        Returns:
            List of validation error messages
        """
        issues = []
        
        # Skip validation if photo is not owned by current user
        if not self.is_owned_by_current_user():
            return issues
        
        if not self.is_public and self.has_tag("public"):
            issues.append("not public")
        
        if self.title == "Untitled" or not self.title:
            issues.append("no title")
        
        # Check for problematic filename patterns
        bad_patterns = ["jpg", ".tif", "IMG", "DSC", "Dsc", "_"]
        for pattern in bad_patterns:
            if pattern in self.title:
                issues.append(pattern)
        
        # Check required tags
        for tag in required_tags:
            if not self.has_tag(tag):
                issues.append(f"missing tag: {tag}")
        
        return issues


class PhotoSize:
    """Represents a specific size of a Flickr photo."""
    
    def __init__(self, size_element):
        """Initialize from Flickr API size element."""
        self.attrib = size_element.attrib
        self.label = self.attrib.get('label', 'Unknown')
        self.width = int(self.attrib.get('width', 1))
        self.height = int(self.attrib.get('height', 1))
        self.source_url = self.attrib.get('source', '')
    
    def __repr__(self):
        return f"PhotoSize({self.label}, {self.width}x{self.height})"


class PhotoSizeSelector:
    """Selects the best photo size for a given screen size."""
    
    def __init__(self, screen_width: int, screen_height: int):
        """
        Initialize size selector.
        
        Args:
            screen_width: Target screen width
            screen_height: Target screen height
        """
        self.screen_width = screen_width
        self.screen_height = screen_height
    
    def select_best_size(self, sizes: List[PhotoSize]) -> Optional[PhotoSize]:
        """
        Select the best photo size for the screen.
        
        Strategy:
        1. Avoid unwanted sizes (Original, Square, etc.)
        2. Prefer sizes just larger than screen
        3. If no larger size, prefer largest available
        4. Prefer size closest to screen dimensions
        
        Args:
            sizes: List of available PhotoSize objects
        
        Returns:
            Best PhotoSize or None
        """
        found_size = None
        found_w = 0
        found_h = 0
        
        for size in sizes:
            # Skip unwanted sizes
            if size.label in FlickrPhoto.UNWANTED_SIZES:
                continue
            
            w, h = size.width, size.height
            sw, sh = self.screen_width, self.screen_height
            
            use = False
            
            # First valid size
            if found_size is None:
                use = True
            # Bigger but not bigger than screen
            elif (w > found_w and w <= sw) or (h > found_h and h <= sh):
                use = True
            # Smaller but bigger than screen (when current is over)
            elif (w < found_w and w > sw) or (h < found_h and h >= sh):
                use = True
            # Use if current is smaller than screen but this is bigger
            elif (w > sw and found_w < sw) or (h > sh and found_h < sh):
                use = True
            
            if use:
                found_size = size
                found_w = w
                found_h = h
        
        return found_size
    
    def calculate_scale(self, size: PhotoSize) -> float:
        """
        Calculate scale factor to fit photo on screen.
        
        Args:
            size: PhotoSize to scale
        
        Returns:
            Scale factor (1.0 = no scaling)
        """
        scale_w = self.screen_width / size.width
        scale_h = self.screen_height / size.height
        return min(scale_w, scale_h)


def truncate_text(text: str, font: ImageFont.FreeTypeFont, max_width: int) -> str:
    """
    Truncate text to fit within max_width, adding ellipsis if needed.
    
    Args:
        text: Text to truncate
        font: Font to use for measurement
        max_width: Maximum width in pixels
    
    Returns:
        Truncated text with ellipsis if needed
    """
    left, top, right, bottom = font.getbbox(text)
    width = right - left
    
    if width <= max_width:
        return text
    
    truncated = text
    ellipsis = "..."
    
    while truncated and truncated != ' ':
        words = truncated.rsplit(' ', 1)
        if len(words) == 1:
            break
        truncated = words[0]
        
        left, top, right, bottom = font.getbbox(truncated + ellipsis)
        if right - left <= max_width:
            return truncated + ellipsis
    
    return text[:1] + ellipsis  # Fallback


def resize_canvas(img: Image.Image, target_width: int, target_height: int) -> Image.Image:
    """
    Resize canvas to target size, centering the image.
    
    Args:
        img: Source image
        target_width: Target canvas width
        target_height: Target canvas height
    
    Returns:
        New image with resized canvas
    """
    old_width, old_height = img.size
    
    # Center the image
    x1 = int(math.floor((target_width - old_width) / 2))
    y1 = int(math.floor((target_height - old_height) / 2))
    
    mode = img.mode
    if len(mode) == 1:  # L, 1
        new_background = 0
    elif len(mode) == 3:  # RGB
        new_background = (0, 0, 0)
    elif len(mode) == 4:  # RGBA, CMYK
        new_background = (0, 0, 0, 255)
    else:
        new_background = 0
    
    new_image = Image.new(mode, (target_width, target_height), new_background)
    new_image.paste(img, (x1, y1, x1 + old_width, y1 + old_height))
    
    return new_image
