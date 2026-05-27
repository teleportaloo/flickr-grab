#!/usr/bin/env python3
"""
flickr-grab: Incremental Flickr photo downloader.

Downloads photos from Flickr albums, galleries, and favourites. Supports
seasonal albums, text overlay, duplicate detection, and photo processing.
"""

import sys
from datetime import date
from typing import Dict, List, Optional

from flickr_oauth import FlickrAPI
from flickr_sync_manager import FlickrSyncManager, authenticate, get_walker_type
from find_dups import find_dups_with_response
from hook import hook
from nested_json import get_dict_from_nested_json
from termcolor import colored, cprint
from counters import (
    counter_get_prefix,
    counter_get_threshold,
    counter_add_up,
    CounterType
)


class StatsReporter:
    """Handles formatting and displaying statistics."""
    
    def __init__(self):
        self.totals: Dict[str, int] = {}
    
    def add_stats(self, stats: Dict) -> None:
        """Add statistics from a sync operation to the total."""
        counter_add_up(stats, self.totals)
    
    def show_counts(self, title: str, counts: Dict, total: int, 
                   color0: str = "green", color1: str = "cyan", 
                   color2: str = "yellow") -> None:
        """Display formatted count statistics with color coding."""
        cprint(f"----- {title}", "blue")
        for key, value in counts.items():
            color = color2
            if value == 0:
                color = color0
            elif value == 1:
                color = color1
            
            percentage = (float(value) * 100.0) / float(total) if total > 0 else 0
            cprint(f"      {key:<60} {int(value):6d} {percentage:6.2f}%", color)
    
    def show_summary(self) -> None:
        """Display comprehensive summary of all statistics."""
        total = int(self.totals.get("count", 1))
        if total == 0:
            total = 1
        
        # Categorize counters by type
        categorized_counts = [dict() for _ in CounterType]
        other_counts = {}
        
        for key, val in self.totals.items():
            found = False
            for counter_type in CounterType:
                if key.startswith(counter_get_prefix(counter_type)):
                    if val >= counter_get_threshold(counter_type):
                        categorized_counts[counter_type][key] = val
                    found = True
                    break
            
            if not found:
                other_counts[key] = val
        
        # Sort and display each category
        for counter_type in CounterType:
            sorted_counts = dict(sorted(
                categorized_counts[counter_type].items(),
                key=lambda item: item[1]
            ))
            self.show_counts(
                counter_get_prefix(counter_type),
                sorted_counts,
                total,
                "cyan", "cyan", "yellow"
            )
        
        # Display other counts
        self.show_counts("Totals", other_counts, total, "green", "cyan", "cyan")


class SeasonalChecker:
    """Handles seasonal date checking for albums."""
    
    @staticmethod
    def is_today_between(start_md: str, end_md: str) -> bool:
        """
        Return True if today's month/day is between start_md and end_md inclusive.
        
        Args:
            start_md: Start date as "M/D" or "MM/DD" (e.g., "5/1", "12/31")
            end_md: End date as "M/D" or "MM/DD"
            
        Returns:
            True if today falls within the range (handles year wrapping)
            
        Raises:
            ValueError: If date format is invalid
        """
        today = date.today()
        
        start_tuple = SeasonalChecker._parse_month_day(start_md)
        end_tuple = SeasonalChecker._parse_month_day(end_md)
        today_tuple = (today.month, today.day)
        
        # Check if range wraps around year end
        if start_tuple <= end_tuple:
            # Normal (non-wrapping) range: start .. end within same year
            return start_tuple <= today_tuple <= end_tuple
        else:
            # Wrapping range: start .. 12/31 OR 1/1 .. end
            return today_tuple >= start_tuple or today_tuple <= end_tuple
    
    @staticmethod
    def _parse_month_day(md: str) -> tuple:
        """Parse M/D or MM/DD string into (month, day) tuple."""
        parts = md.strip().split('/')
        if len(parts) != 2:
            raise ValueError(f"Invalid month/day string: {md!r}")
        
        month = int(parts[0])
        day = int(parts[1])
        
        if not (1 <= month <= 12):
            raise ValueError(f"Invalid month: {month}")
        if not (1 <= day <= 31):
            raise ValueError(f"Invalid day: {day}")
        
        return (month, day)




class ConfigLoader:
    """Handles loading configuration from nested JSON files."""
    
    def __init__(self, config_path: str):
        self.config_path = config_path
        self.env = None
        self.flickr_keys = None
        self.albums = None
        self.webhook = None
        self.tags = None
    
    def load(self) -> None:
        """Load all configuration sections."""
        cprint(f"----- Reading Nested JSON config files starting with {self.config_path}", "cyan")
        
        self.env = get_dict_from_nested_json(self.config_path, 'env')
        self.flickr_keys = get_dict_from_nested_json(self.config_path, 'flickr_keys')
        self.albums = get_dict_from_nested_json(self.config_path, 'albums')
        self.tags = get_dict_from_nested_json(self.config_path, 'tags')
        
        hookdict = get_dict_from_nested_json(self.config_path, 'hook')
        self.webhook = hookdict.get("webhook", hookdict.get("WEBHOOK")) if hookdict else ""
        
        self._print_config_info()
    
    def _print_config_info(self) -> None:
        """Print basic configuration information."""
        name = self.env.get('name', self.env.get('NAME', 'Unnamed'))
        cprint(f"----- Name: {name}", "blue")

        width = self.env.get("width", self.env.get("WIDTH", "unknown"))
        height = self.env.get("height", self.env.get("HEIGHT", "unknown"))
        cprint(f"----- Screen size {width}x{height}", "cyan")


class AlbumConfig:
    """Represents configuration for a single album."""
    
    def __init__(self, album_dict: Dict):
        self.name: str = album_dict['name']
        self.folder: str = album_dict['folder']
        self.key: str = album_dict['key']
        self.type: str = album_dict['type']
        self.text_color: str = album_dict.get('text_color', album_dict.get('fg', '#FFFFFF'))
        self.box_color: str = album_dict.get('box_color', album_dict.get('bg', '#000000'))
        self.required_tags: List[str] = album_dict.get('required_tags', [])
        self.start_day: Optional[str] = album_dict.get('start_day')
        self.end_day: Optional[str] = album_dict.get('end_day')
    
    @property
    def is_seasonal(self) -> bool:
        """Check if this album has seasonal constraints."""
        return self.start_day is not None and self.end_day is not None
    
    def is_in_season(self) -> bool:
        """Check if current date falls within album's season."""
        if not self.is_seasonal:
            return True
        
        return SeasonalChecker.is_today_between(self.start_day, self.end_day)


class FlickrSyncOrchestrator:
    """Orchestrates syncing multiple Flickr albums and duplicate checking."""
    
    def __init__(self, config: ConfigLoader):
        self.config = config
        self.flickr = self._init_flickr_api()
        self.sync_manager = FlickrSyncManager(self.flickr, config.env)
        self.stats_reporter = StatsReporter()
    
    def _init_flickr_api(self) -> FlickrAPI:
        """Initialize and authenticate Flickr API."""
        flickr = FlickrAPI(
            self.config.flickr_keys.get("flickr_key", self.config.flickr_keys.get("FLICKR_KEY")),
            self.config.flickr_keys.get("flickr_secret", self.config.flickr_keys.get("FLICKR_SECRET")),
            cache=True
        )
        authenticate(flickr)
        return flickr
    
    def sync_all_albums(self) -> None:
        """Sync all configured albums."""
        for album_dict in self.config.albums:
            album = AlbumConfig(album_dict)
            self._sync_single_album(album)
    
    def _sync_single_album(self, album: AlbumConfig) -> None:
        """Sync a single album and update statistics."""
        # Print album header
        season_info = ""
        if album.is_seasonal:
            in_season = album.is_in_season()
            season_info = f" in season? {in_season}"
        
        cprint("===== " + colored(f"{album.name}{season_info}", "red"))
        
        # Perform sync
        update_occurred, stats = self.sync_manager.sync_collection(
            subfolder=album.folder,
            in_season=album.is_in_season(),
            key=album.key,
            walker_type=get_walker_type(album.type),
            text_color=album.text_color,
            box_color=album.box_color,
            tag_actions=self.config.tags,
            required_tags=album.required_tags
        )
        
        # Send webhook notification and update stats
        stats = hook(self.config.webhook, update_occurred, stats)
        self.stats_reporter.add_stats(stats)
    
    def check_duplicates(self) -> None:
        """Check for duplicate photos across all albums."""
        update_occurred, stats = find_dups_with_response(
            self.flickr,
            self.config.env
        )
        
        stats = hook(self.config.webhook, update_occurred, stats)
        self.stats_reporter.add_stats(stats)
    
    def show_summary(self) -> None:
        """Display comprehensive statistics summary."""
        self.stats_reporter.show_summary()


def main():
    """Main entry point for the application."""
    if len(sys.argv) < 2:
        cprint("Usage: flickr_grab.py <config_file>", "red")
        sys.exit(1)
    
    # Load configuration
    config = ConfigLoader(sys.argv[1])
    config.load()
    
    # Create orchestrator and run sync
    orchestrator = FlickrSyncOrchestrator(config)
    orchestrator.sync_all_albums()
    orchestrator.check_duplicates()
    orchestrator.show_summary()


if __name__ == '__main__':
    main()



