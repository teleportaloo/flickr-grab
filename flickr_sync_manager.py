#!/usr/bin/env python3
"""
FlickrSyncManager class to manage syncing Flickr albums/sets to local folders.
"""

import os
import time
from typing import Dict, List, Set, Optional, Tuple
from enum import Enum
from termcolor import colored
from PIL import Image

from flickr_photo import FlickrPhoto
from photo_downloader import PhotoDownloader
from counters import counter_add_to_counter, counter_add_up, CounterType


class WalkerType(Enum):
    """Type of Flickr collection to sync."""
    SET = 0
    GALLERY = 1
    TAG = 2
    FAVES = 3


class FlickrSyncManager:
    """Manages syncing Flickr photos to local folders."""
    
    EXTRAS = "media,tags,last_update,date_taken,count_faves"
    EXTRAS_WITH_OWNER = "media,tags,last_update,date_taken,owner_name,count_faves"
    PER_PAGE = 500
    MEDIA = "photos"
    
    def __init__(self, flickr_api, environment: Dict):
        """
        Initialize sync manager.
        
        Args:
            flickr_api: FlickrAPI instance
            environment: Configuration dictionary
        """
        self.flickr = flickr_api
        self.env = environment
        self.downloader = PhotoDownloader(flickr_api, environment)
        self._current_user_id = None
    
    def get_current_user_id(self) -> str:
        """
        Get the current authenticated user's ID.
        
        Returns:
            User ID (nsid) of authenticated user
        """
        if self._current_user_id is None:
            try:
                # Call flickr.test.login to get authenticated user info
                response = self.flickr.test.login()
                user_elem = response.find('user')
                if user_elem is not None:
                    self._current_user_id = user_elem.get('id', '')
                else:
                    self._current_user_id = ''
            except Exception:
                self._current_user_id = ''
        return self._current_user_id
    
    def sync_collection(self, subfolder: str, in_season: bool, key: str,
                       walker_type: WalkerType, text_color: str, box_color: str,
                       tag_actions: Optional[Dict] = None,
                       required_tags: Optional[List[str]] = None) -> Tuple[bool, Dict]:
        """
        Sync a Flickr collection to a local folder.
        
        Args:
            subfolder: Subfolder name under base path
            in_season: Whether collection is in season (skip if False)
            key: Flickr ID or tag to sync
            walker_type: Type of collection (set, gallery, tag, faves)
            text_color: Text overlay color
            box_color: Text box background color
            tag_actions: Optional tag-based actions
            required_tags: Optional list of required tags for validation
        
        Returns:
            Tuple of (update_occurred, statistics_dict)
        """
        required_tags = required_tags or []
        tag_actions = tag_actions or {}
        
        # Statistics
        stats = {
            'folder': subfolder,
            'count': 0,
            'deleted': 0,
            'updated': 0,
            'new': 0,
            'downloaded': 0,
            'corrupted': 0,
            'scaled': 0,
            'needs checking': 0
        }
        
        counters = {}
        validation_failed = set()
        update_occurred = False
        
        # Create folder
        folder = os.path.expanduser(os.path.join(
            self.env.get('path', self.env.get('PATH')), subfolder))
        if not os.path.exists(folder):
            os.makedirs(folder)
        
        start_time = time.time()
        
        # Process photos if in season
        if in_season:
          for attempt in range(1, 4):
            print(self._fmt_info(f" ---> Requesting photos for {subfolder} {key} {walker_type.name}"))
            
            walker = self._get_walker(walker_type, key)
            
            for idx, photo_elem in enumerate(walker, 1):
                stats['count'] += 1
                
                # Extract owner name if available
                owner_name = photo_elem.attrib.get('ownername', '')
                if not owner_name and tag_actions.get('by'):
                    owner_name = self._determine_owner_name(
                        photo_elem.attrib.get('tags', '').split(),
                        tag_actions['by']
                    )
                
                # Get current user ID for validation
                current_user_id = self.get_current_user_id()
                
                photo = FlickrPhoto(photo_elem, owner_name, current_user_id)
                
                # Progress indicator
                if stats['count'] % 100 == 0:
                    print(self._fmt_ok(f"\r..... {stats['count']} done"), end='')
                
                # Track counters
                self._update_counters(photo, counters, tag_actions)
                
                # Validate
                issues = photo.validate(set(required_tags))
                if issues:
                    validation_failed.add(photo.filename)
                    print(self._fmt_important(f"\n      Issues found for {photo.title}: {', '.join(issues)}"))
                
                # Check if download needed
                output_path = os.path.join(folder, photo.filename)
                
                try:
                    download_reason = self._check_download_needed(photo, output_path)
                    
                    if download_reason:
                        print(f"\n ---> #{stats['count']} {output_path} ({download_reason})")
                        
                        scaled = self.downloader.download_and_process(
                            photo, output_path, text_color, box_color,
                            tag_actions, counters
                        )
                        
                        stats['downloaded'] += 1
                        if scaled:
                            stats['scaled'] += 1
                        
                        if download_reason == "new":
                            stats['new'] += 1
                        elif download_reason == "updated":
                            stats['updated'] += 1
                        elif download_reason == "corrupted":
                            stats['corrupted'] += 1
                        
                        update_occurred = True
                
                except Exception as e:
                    print(self._fmt_important(f"!!!!! Error processing {photo.title}: {e}"))

            # Retry if empty set
            if stats['count'] == 0:
                if attempt < 3:
                    print(self._fmt_important(f"***** WARNING - empty set not expected, retrying ({attempt}/3)..."))
                    time.sleep(10)
                    continue
            break
        else:
            print(self._fmt_warn(f" ---> Skipping {subfolder} (out of season)"))
        
        # Summary
        print(self._fmt_info(f"\n***** Total count: {stats['count']}"))
        
        # Show validation issues
        if validation_failed:
            print(self._fmt_important("!!!!! Some photos need checking:"))
            self._show_urls(validation_failed)
            stats['needs checking'] = len(validation_failed)
            update_occurred = True
        
        # Warn if empty set when in season (after retries)
        if stats['count'] == 0 and in_season:
            print(self._fmt_important("***** WARNING - empty set after 3 attempts"))
        
        # Clean up files not in collection
        cleanup_stats = self._cleanup_folder(folder, walker_type, key, in_season, stats['count'])
        stats['deleted'] = cleanup_stats['deleted']
        if cleanup_stats['updated']:
            update_occurred = True
        
        # Combine stats with counters
        stats = counter_add_up(counters, stats)
        
        elapsed = time.time() - start_time
        print(self._fmt_info(f"***** Completed in {elapsed:.1f}s"))
        
        return update_occurred, stats
    
    def _get_walker(self, walker_type: WalkerType, key: str):
        """Get appropriate walker for collection type."""
        if walker_type == WalkerType.GALLERY:
            flickr_walker = self.flickr.data_walker(
                self.flickr.galleries_getPhotos,
                gallery_id=key,
                per_page=self.PER_PAGE,
                extras=self.EXTRAS_WITH_OWNER
            )
            # Filter out videos
            return [p for p in flickr_walker if p.attrib.get("media") == 'photo']
        
        elif walker_type == WalkerType.SET:
            return self.flickr.walk_set(
                key,
                per_page=self.PER_PAGE,
                media=self.MEDIA,
                extras=self.EXTRAS
            )
        
        elif walker_type == WalkerType.TAG:
            return self.flickr.walk(
                user_id='me',
                tags=key,
                per_page=self.PER_PAGE,
                media=self.MEDIA,
                extras=self.EXTRAS
            )
        
        elif walker_type == WalkerType.FAVES:
            flickr_walker = self.flickr.data_walker(
                self.flickr.favorites_getList,
                user_id=key,
                per_page=self.PER_PAGE,
                extras=self.EXTRAS_WITH_OWNER
            )
            # Filter out videos
            return [p for p in flickr_walker if p.attrib.get("media") == 'photo']
        
        raise ValueError(f"Unknown walker type: {walker_type}")
    
    def _determine_owner_name(self, tags: List[str], by_tags: Dict[str, str]) -> str:
        """Determine owner name from tags."""
        for tag in tags:
            if tag in by_tags:
                return by_tags[tag]
        return by_tags.get("default", "")
    
    def _update_counters(self, photo: FlickrPhoto, counters: Dict,
                        tag_actions: Optional[Dict]):
        """Update various counters for statistics."""
        # Tag counters
        for tag in photo.tags:
            counter_add_to_counter(counters, CounterType.TAG, tag, 1)
        
        # Owner counter
        if photo.owner_name:
            counter_add_to_counter(counters, CounterType.OWNER, photo.owner_name, 1)
        
        # Privacy counter
        privacy = "public" if photo.is_public else "private"
        counter_add_to_counter(counters, CounterType.PRIVACY, privacy, 1)
    
    def _check_download_needed(self, photo: FlickrPhoto, output_path: str) -> Optional[str]:
        """
        Check if photo needs to be downloaded.
        
        Returns:
            Reason string if download needed, None otherwise
        """
        # Force download for private photos if configured
        if int(self.env.get("force_private", 0)) == 1 and not photo.is_public:
            return "private"
        
        # Force download for photos with faves if configured
        if int(self.env.get("force_faves", 0)) == 1 and photo.count_faves > 0:
            return "has faves"
        
        # Check if new or updated
        if not os.path.exists(output_path):
            return "new"
        elif photo.updated_since_download(output_path):
            return "updated"
            
        # Check if corrupted
        try:
            # Verify integrity (reopen since we closed it)
            im = Image.open(output_path)
            im.verify()
            im.close()
            
        except Exception:
            print(self._fmt_important(f" ---> {output_path} corrupted"))
            return "corrupted"
            
            
        # Open and get dimensions
        im = Image.open(output_path)
        actual_w, actual_h = im.size
        im.close()
            
        # Check size mismatch (only if force_center is enabled)
        if int(self.env.get('force_center', self.env.get('FORCE_CENTER', 0))) == 1:
            expected_w = self.downloader.screen_width
            expected_h = self.downloader.screen_height
                
            if actual_w != expected_w or actual_h != expected_h:
                print(self._fmt_important(f" ---> {output_path} SIZE wrong! Expected {expected_w}x{expected_h}, got {actual_w}x{actual_h}"))
                return "corrupted"
        
        return None
    
    def _cleanup_folder(self, folder: str, walker_type: WalkerType, key: str,
                       in_season: bool, photo_count: int) -> Dict:
        """Remove files not in collection."""
        stats = {'deleted': 0, 'updated': False}
        
        filelist = os.listdir(folder)
        
        # Delete all if out of season
        if not in_season:
            for filename in filelist:
                print(self._fmt_warn(f" ---> Deleting seasonal {filename}"))
                os.remove(os.path.join(folder, filename))
                stats['deleted'] += 1
                stats['updated'] = True
            return stats
        
        # Delete files not in collection
        if photo_count < len(filelist) and photo_count != 0:
            print(" ---> Removing photos not in collection")
            
            # Get current photo set
            walker = self._get_walker(walker_type, key)
            pics_in_set = set()
            
            for photo_elem in walker:
                photo = FlickrPhoto(photo_elem)
                pics_in_set.add(photo.filename)
            
            # Delete files not in set
            for filename in filelist:
                if filename not in pics_in_set:
                    print(self._fmt_warn(f" ---> Deleting {filename}"))
                    os.remove(os.path.join(folder, filename))
                    stats['deleted'] += 1
                    stats['updated'] = True
            
            print(" ---> Finished removing")
        
        return stats
    
    def _show_urls(self, filenames: Set[str]):
        """Show Flickr URLs for photos that need checking."""
        for filename in filenames:
            split = filename.split('_')
            if len(split) >= 2:
                try:
                    info = self.flickr.photos.getInfo(photo_id=split[0], secret=split[1])
                    photo = next(iter(info.findall('photo')))
                    urls = next(iter(photo.findall('urls')))
                    url = next(iter(urls.findall('url')))
                    print(self._fmt_important(f"      {url.text}"))
                except Exception as e:
                    print(self._fmt_important(f"      Error getting URL for {filename}: {e}"))
    
    # Formatting helpers
    def _fmt_important(self, text: str) -> str:
        return colored(text, "red")
    
    def _fmt_ok(self, text: str) -> str:
        return colored(text, "green")
    
    def _fmt_info(self, text: str) -> str:
        return colored(text, "cyan")
    
    def _fmt_warn(self, text: str) -> str:
        return colored(text, "magenta")


def authenticate(flickr):
    """Authenticate with Flickr if needed."""
    if not flickr.token_valid(perms='read'):
        flickr.get_request_token(oauth_callback='oob')
        authorize_url = flickr.auth_url(perms='read')
        print("Log into Flickr then load up this URL:")
        print(authorize_url)
        verifier = str(input('Verifier code: '))
        flickr.get_access_token(verifier)


def get_walker_type(name: str) -> WalkerType:
    """Convert string name to WalkerType enum."""
    name_lower = name.lower()
    
    if name_lower == 'gallery':
        return WalkerType.GALLERY
    elif name_lower == 'tag':
        return WalkerType.TAG
    elif name_lower == 'faves':
        return WalkerType.FAVES
    else:
        return WalkerType.SET


# Compatibility function for old code
def flickr_down_sync(flickr, env, tag_actions, subfolder, in_season, key,
                    walker_type, text_col, box_col, required_tags):
    """
    Legacy compatibility function.
    
    Creates a FlickrSyncManager and calls sync_collection.
    """
    manager = FlickrSyncManager(flickr, env)
    return manager.sync_collection(
        subfolder, in_season, key, walker_type,
        text_col, box_col, tag_actions, required_tags
    )
