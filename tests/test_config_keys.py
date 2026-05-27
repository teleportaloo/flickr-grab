"""Tests that config files and AlbumConfig use consistent lowercase keys."""

import json
import os
import pytest

# Path to the FlickrFrame directory
FF_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load_json(filename):
    path = os.path.join(FF_DIR, filename)
    with open(path) as f:
        return json.load(f)


def _all_keys_recursive(obj, prefix=""):
    """Yield all keys in a nested dict/list structure."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            full = f"{prefix}.{k}" if prefix else k
            yield full, k
            yield from _all_keys_recursive(v, full)
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            yield from _all_keys_recursive(item, f"{prefix}[{i}]")


COMMENT_KEYS = {'comment', 'comment2', 'comment3'}


class TestExampleConfig:
    """Test that example_config.json uses all-lowercase keys."""

    def test_all_keys_lowercase(self):
        data = _load_json("example_config.json")
        for path, key in _all_keys_recursive(data):
            if key.startswith('#') or key in COMMENT_KEYS:
                continue
            assert key == key.lower(), f"Key {path!r} is not lowercase"

    def test_album_uses_text_color(self):
        data = _load_json("example_config.json")
        album = data["albums"][0]
        assert "text_color" in album
        assert "fg" not in album

    def test_album_uses_box_color(self):
        data = _load_json("example_config.json")
        album = data["albums"][0]
        assert "box_color" in album
        assert "bg" not in album


class TestExampleConfigAdvanced:
    """Test that example_config_advanced.json uses all-lowercase keys."""

    def test_all_keys_lowercase(self):
        data = _load_json("example_config_advanced.json")
        for path, key in _all_keys_recursive(data):
            if key.startswith('#') or key in COMMENT_KEYS:
                continue
            assert key == key.lower(), f"Key {path!r} is not lowercase"

    def test_env_keys_lowercase(self):
        data = _load_json("example_config_advanced.json")
        env = data["env"]
        for key in env:
            if key.startswith('#'):
                continue
            assert key == key.lower(), f"env key {key!r} should be lowercase"

    def test_albums_use_new_color_keys(self):
        data = _load_json("example_config_advanced.json")
        for album in data["albums"]:
            assert "text_color" in album, f"Album {album.get('name', '?')} missing text_color"
            assert "box_color" in album, f"Album {album.get('name', '?')} missing box_color"
            assert "fg" not in album
            assert "bg" not in album

    def test_tags_structure_is_dict_of_dicts(self):
        """Tags should be dict of dicts, not dict of arrays."""
        data = _load_json("example_config_advanced.json")
        tags = data.get("tags", {})
        for section_name, section in tags.items():
            assert isinstance(section, dict), \
                f"tags.{section_name} should be a dict, got {type(section).__name__}"

    def test_hook_uses_lowercase(self):
        data = _load_json("example_config_advanced.json")
        hook = data.get("hook", {})
        assert "webhook" in hook
        assert "WEBHOOK" not in hook


class TestAlbumConfig:
    """Test that AlbumConfig accepts both old and new key names."""

    def test_new_keys(self):
        from flickr_grab import AlbumConfig
        album = AlbumConfig({
            'name': 'Test',
            'folder': 'test',
            'key': '123',
            'type': 'set',
            'text_color': '#FF0000',
            'box_color': '#00FF00',
        })
        assert album.text_color == '#FF0000'
        assert album.box_color == '#00FF00'

    def test_old_keys_backward_compat(self):
        from flickr_grab import AlbumConfig
        album = AlbumConfig({
            'name': 'Test',
            'folder': 'test',
            'key': '123',
            'type': 'set',
            'fg': '#AABBCC',
            'bg': '#112233',
        })
        assert album.text_color == '#AABBCC'
        assert album.box_color == '#112233'

    def test_defaults(self):
        from flickr_grab import AlbumConfig
        album = AlbumConfig({
            'name': 'Test',
            'folder': 'test',
            'key': '123',
            'type': 'set',
        })
        assert album.text_color == '#FFFFFF'
        assert album.box_color == '#000000'

    def test_seasonal_properties(self):
        from flickr_grab import AlbumConfig
        album = AlbumConfig({
            'name': 'Xmas',
            'folder': 'xmas',
            'key': '456',
            'type': 'set',
            'start_day': '12/1',
            'end_day': '1/6',
        })
        assert album.is_seasonal is True

    def test_not_seasonal(self):
        from flickr_grab import AlbumConfig
        album = AlbumConfig({
            'name': 'Regular',
            'folder': 'reg',
            'key': '789',
            'type': 'set',
        })
        assert album.is_seasonal is False
