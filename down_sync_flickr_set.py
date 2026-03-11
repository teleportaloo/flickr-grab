#!/usr/bin/env python3
"""
Legacy compatibility module for down_sync_flickr_set.

This module now uses the refactored class-based architecture:
- FlickrPhoto: Represents a photo with all metadata
- PhotoDownloader: Handles downloading and processing
- FlickrSyncManager: Manages the sync process

The original functions are maintained for backward compatibility.
"""

from flickr_api_wrapper import FlickrAPI
from flickr_sync_manager import (
    FlickrSyncManager, 
    WalkerType, 
    authenticate, 
    get_walker_type,
    flickr_down_sync  # Re-export compatibility function
)
import sys


# Legacy module - all functionality moved to class-based architecture
# Functions are now re-exported from flickr_sync_manager for compatibility

# Re-export the main types and functions
__all__ = [
    'FlickrAPI',
    'WalkerType',
    'authenticate',
    'get_walker_type',
    'flickr_down_sync'
]


# Command-line interface (if run directly)
if __name__ == '__main__':
    print("This module has been refactored to use class-based architecture.")
    print("Main functionality is now in:")
    print("  - flickr_photo.py: FlickrPhoto class")
    print("  - photo_downloader.py: PhotoDownloader class")
    print("  - flickr_sync_manager.py: FlickrSyncManager class")
    print("\nFor backward compatibility, use flickr_down_sync() function.")
    print("Or use the new FlickrSyncManager.sync_collection() method directly.")
    sys.exit(1)

