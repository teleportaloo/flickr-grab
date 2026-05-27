"""Tests for nested_json.py — the chained JSON config loader."""

import json
import os
import pytest

from nested_json import get_dict_from_nested_json


class TestSingleFile:
    """Test loading keys from a single JSON file."""

    def test_key_found(self, tmp_path):
        config = tmp_path / "config.json"
        config.write_text(json.dumps({
            "env": {"width": 1920, "height": 1080}
        }))
        result = get_dict_from_nested_json(str(config), "env")
        assert result == {"width": 1920, "height": 1080}

    def test_key_not_found_returns_none(self, tmp_path):
        config = tmp_path / "config.json"
        config.write_text(json.dumps({"env": {"width": 1920}}))
        result = get_dict_from_nested_json(str(config), "albums")
        assert result is None

    def test_string_value(self, tmp_path):
        config = tmp_path / "config.json"
        config.write_text(json.dumps({"name": "test"}))
        result = get_dict_from_nested_json(str(config), "name")
        assert result == "test"

    def test_list_value(self, tmp_path):
        config = tmp_path / "config.json"
        config.write_text(json.dumps({"albums": [{"name": "a"}, {"name": "b"}]}))
        result = get_dict_from_nested_json(str(config), "albums")
        assert len(result) == 2
        assert result[0]["name"] == "a"


class TestNextPointerString:
    """Test following a 'next' pointer (single string)."""

    def test_key_in_chained_file(self, tmp_path):
        secrets = tmp_path / "secrets.json"
        secrets.write_text(json.dumps({
            "flickr_keys": {"flickr_key": "abc123", "flickr_secret": "xyz"}
        }))
        config = tmp_path / "config.json"
        config.write_text(json.dumps({
            "env": {"width": 1920},
            "next": str(secrets)
        }))
        result = get_dict_from_nested_json(str(config), "flickr_keys")
        assert result["flickr_key"] == "abc123"

    def test_key_in_first_file_not_chained(self, tmp_path):
        """If key is in the first file, don't follow next."""
        secrets = tmp_path / "secrets.json"
        secrets.write_text(json.dumps({"env": {"width": 800}}))
        config = tmp_path / "config.json"
        config.write_text(json.dumps({
            "env": {"width": 1920},
            "next": str(secrets)
        }))
        result = get_dict_from_nested_json(str(config), "env")
        assert result["width"] == 1920


class TestNextPointerList:
    """Test following a 'next' list (multiple files)."""

    def test_key_found_in_second_file(self, tmp_path):
        keys = tmp_path / "keys.json"
        keys.write_text(json.dumps({
            "flickr_keys": {"flickr_key": "k1"}
        }))
        tags = tmp_path / "tags.json"
        tags.write_text(json.dumps({
            "tags": {"by": {"default": "Andy"}}
        }))
        config = tmp_path / "config.json"
        config.write_text(json.dumps({
            "env": {"width": 1920},
            "next": [str(keys), str(tags)]
        }))
        result = get_dict_from_nested_json(str(config), "tags")
        assert result["by"]["default"] == "Andy"

    def test_first_match_wins(self, tmp_path):
        """When key exists in multiple chained files, first wins."""
        file_a = tmp_path / "a.json"
        file_a.write_text(json.dumps({"env": {"width": 100}}))
        file_b = tmp_path / "b.json"
        file_b.write_text(json.dumps({"env": {"width": 200}}))
        config = tmp_path / "config.json"
        config.write_text(json.dumps({
            "next": [str(file_a), str(file_b)]
        }))
        result = get_dict_from_nested_json(str(config), "env")
        assert result["width"] == 100

    def test_three_levels_deep(self, tmp_path):
        """Chain: config -> middle -> secrets."""
        secrets = tmp_path / "secrets.json"
        secrets.write_text(json.dumps({
            "flickr_keys": {"flickr_key": "deep"}
        }))
        middle = tmp_path / "middle.json"
        middle.write_text(json.dumps({
            "tags": {"by": {}},
            "next": str(secrets)
        }))
        config = tmp_path / "config.json"
        config.write_text(json.dumps({
            "env": {"width": 1920},
            "next": str(middle)
        }))
        result = get_dict_from_nested_json(str(config), "flickr_keys")
        assert result["flickr_key"] == "deep"


class TestLoopDetection:
    """Test that circular references don't cause infinite loops."""

    def test_two_file_loop(self, tmp_path):
        file_a = tmp_path / "a.json"
        file_b = tmp_path / "b.json"
        file_a.write_text(json.dumps({"next": str(file_b)}))
        file_b.write_text(json.dumps({"next": str(file_a)}))
        result = get_dict_from_nested_json(str(file_a), "missing_key")
        assert result is None

    def test_self_referencing(self, tmp_path):
        config = tmp_path / "config.json"
        config.write_text(json.dumps({"next": str(config)}))
        result = get_dict_from_nested_json(str(config), "missing_key")
        assert result is None


class TestDepthLimit:
    """Test depth limiting (>10 files)."""

    def test_exceeds_depth_limit(self, tmp_path):
        """Create a chain of 15 files — should stop at depth 10."""
        files = []
        for i in range(15):
            f = tmp_path / f"config_{i}.json"
            files.append(f)

        # Write each file pointing to the next
        for i in range(14):
            files[i].write_text(json.dumps({"next": str(files[i + 1])}))
        # Last file has the key we're looking for
        files[14].write_text(json.dumps({"target": "found"}))

        # Should NOT find it because depth limit kicks in
        result = get_dict_from_nested_json(str(files[0]), "target")
        assert result is None


class TestMissingFile:
    """Test behavior with missing files."""

    def test_missing_file_raises(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            get_dict_from_nested_json(str(tmp_path / "nonexistent.json"), "env")

    def test_missing_chained_file_returns_none(self, tmp_path):
        """A missing file in a 'next' chain is silently ignored (returns None)."""
        config = tmp_path / "config.json"
        config.write_text(json.dumps({
            "next": str(tmp_path / "missing.json")
        }))
        # The bare except in nested_json swallows FileNotFoundError
        result = get_dict_from_nested_json(str(config), "missing_key")
        assert result is None
