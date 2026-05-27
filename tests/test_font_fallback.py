"""Tests for font loading logic in photo_downloader.py."""

import os
import pytest
from unittest.mock import patch, MagicMock

from photo_downloader import _find_font, PhotoDownloader


class TestFindFont:
    """Test the _find_font() helper."""

    def test_returns_none_for_nonexistent(self):
        result = _find_font("ThisFontDoesNotExist12345")
        assert result is None

    def test_finds_font_on_system(self):
        """Test that a common system font can be found.
        Skip if no fonts installed (CI environments)."""
        # Try some common fonts across platforms
        for name in ["DejaVu", "Helvetica", "Arial", "Liberation"]:
            result = _find_font(name)
            if result is not None:
                assert result.endswith(('.ttf', '.otf'))
                assert os.path.isfile(result)
                return
        pytest.skip("No common system fonts found")

    def test_case_insensitive(self):
        """Font search should be case insensitive."""
        for name in ["dejavu", "DEJAVU", "DejaVu"]:
            result = _find_font(name)
            if result is not None:
                assert os.path.isfile(result)
                return
        pytest.skip("DejaVu font not found")


class TestPhotoDownloaderInit:
    """Test PhotoDownloader initialization with various font configs."""

    def _make_downloader(self, env_overrides=None):
        """Create a PhotoDownloader with a mock flickr API."""
        env = {
            'width': 1920,
            'height': 1080,
        }
        if env_overrides:
            env.update(env_overrides)
        mock_flickr = MagicMock()
        return PhotoDownloader(mock_flickr, env, rate_limit_downloads=False)

    def test_default_font_is_empty(self):
        dl = self._make_downloader()
        assert dl.font_path == ''

    def test_explicit_font_path(self):
        dl = self._make_downloader({'font': '/usr/share/fonts/test.ttf'})
        assert dl.font_path == '/usr/share/fonts/test.ttf'

    def test_default_font_size(self):
        dl = self._make_downloader()
        assert dl.font_size == 20

    def test_custom_font_size(self):
        dl = self._make_downloader({'font_size': 24})
        assert dl.font_size == 24

    def test_default_margin(self):
        dl = self._make_downloader()
        assert dl.margin == 30

    def test_backward_compat_uppercase_keys(self):
        """Old UPPER_CASE env keys still work via fallback."""
        env = {
            'WIDTH': 800,
            'HEIGHT': 600,
            'FONT': '/path/to/font.ttf',
            'FONT_SIZE': 16,
            'MARGIN': 20,
        }
        mock_flickr = MagicMock()
        dl = PhotoDownloader(mock_flickr, env, rate_limit_downloads=False)
        # New lowercase keys not present, should fall back to uppercase
        assert dl.screen_width == 800
        assert dl.screen_height == 600
        assert dl.font_path == '/path/to/font.ttf'
        assert dl.font_size == 16
        assert dl.margin == 20

    def test_lowercase_keys_take_precedence(self):
        """When both old and new keys present, lowercase wins."""
        dl = self._make_downloader({
            'width': 1920,
            'WIDTH': 800,
            'font_size': 22,
            'FONT_SIZE': 16,
        })
        assert dl.screen_width == 1920
        assert dl.font_size == 22

    def test_box_margin_defaults(self):
        dl = self._make_downloader()
        assert dl.w_box_margin == 12
        assert dl.t_box_margin == 5
        assert dl.b_box_margin == 2

    def test_box_opacity_default(self):
        dl = self._make_downloader()
        assert dl.box_opacity == 255

    def test_box_blur_default(self):
        dl = self._make_downloader()
        assert dl.box_blur == 0

    def test_force_center_default(self):
        dl = self._make_downloader()
        assert dl.force_center == 0

    def test_force_center_set(self):
        dl = self._make_downloader({'force_center': 1})
        assert dl.force_center == 1


class TestAddTextOverlayFont:
    """Test that _add_text_overlay uses the right font strategy."""

    def _make_downloader(self, font_path=''):
        env = {
            'width': 1920,
            'height': 1080,
            'font': font_path,
            'font_size': 20,
        }
        mock_flickr = MagicMock()
        return PhotoDownloader(mock_flickr, env, rate_limit_downloads=False)

    @patch('photo_downloader.ImageFont')
    @patch('photo_downloader.ImageDraw')
    def test_no_font_uses_default(self, mock_draw, mock_font):
        """When font_path is empty, load_default() should be called."""
        from PIL import Image
        from xml.etree import ElementTree as ET
        from flickr_photo import FlickrPhoto

        dl = self._make_downloader(font_path='')

        # Create a test image and photo
        img = Image.new('RGB', (1920, 1080))
        elem = ET.Element('photo', {
            'id': '1', 'secret': 'a', 'title': 'Test',
            'tags': '', 'ispublic': '1', 'count_faves': '0',
            'lastupdate': '0', 'datetaken': '', 'farm': '1',
            'server': '1', 'owner': '', 'media': 'photo'
        })
        photo = FlickrPhoto(elem)

        # Mock the drawing internals
        mock_canvas = MagicMock()
        mock_draw.Draw.return_value = mock_canvas
        mock_default_font = MagicMock()
        mock_default_font.getbbox.return_value = (0, 0, 50, 20)
        mock_font.load_default.return_value = mock_default_font
        mock_canvas.textbbox.return_value = (10, 10, 100, 30)

        dl._add_text_overlay(img, photo, '#FFFFFF', '#000000')

        mock_font.load_default.assert_called_once()
        mock_font.truetype.assert_not_called()

    @patch('photo_downloader.ImageFont')
    @patch('photo_downloader.ImageDraw')
    def test_full_path_used_directly(self, mock_draw, mock_font):
        """When font_path contains a path separator, use truetype directly."""
        from PIL import Image
        from xml.etree import ElementTree as ET
        from flickr_photo import FlickrPhoto

        dl = self._make_downloader(font_path='/usr/share/fonts/test.ttf')

        img = Image.new('RGB', (1920, 1080))
        elem = ET.Element('photo', {
            'id': '1', 'secret': 'a', 'title': 'Test',
            'tags': '', 'ispublic': '1', 'count_faves': '0',
            'lastupdate': '0', 'datetaken': '', 'farm': '1',
            'server': '1', 'owner': '', 'media': 'photo'
        })
        photo = FlickrPhoto(elem)

        mock_canvas = MagicMock()
        mock_draw.Draw.return_value = mock_canvas
        mock_canvas.textbbox.return_value = (10, 10, 100, 30)
        mock_truetype_font = MagicMock()
        mock_truetype_font.getbbox.return_value = (0, 0, 50, 20)
        mock_font.truetype.return_value = mock_truetype_font

        dl._add_text_overlay(img, photo, '#FFFFFF', '#000000')

        mock_font.truetype.assert_called_once_with('/usr/share/fonts/test.ttf', 20)
        mock_font.load_default.assert_not_called()
