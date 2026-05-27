"""Tests for FlickrPhoto class in flickr_photo.py."""

import pytest
from xml.etree import ElementTree as ET

from flickr_photo import FlickrPhoto


def _make_photo(**kwargs):
    """Create a FlickrPhoto from keyword attributes."""
    defaults = {
        'id': '12345',
        'secret': 'abc',
        'title': 'Sunset over the bay',
        'tags': '',
        'ispublic': '1',
        'count_faves': '0',
        'lastupdate': '1700000000',
        'datetaken': '2024-06-15 14:30:00',
        'farm': '66',
        'server': '65535',
        'owner': '',
        'media': 'photo',
    }
    defaults.update(kwargs)
    elem = ET.Element('photo', defaults)
    owner_name = kwargs.pop('_owner_name', '')
    current_user_id = kwargs.pop('_current_user_id', '')
    return FlickrPhoto(elem, owner_name, current_user_id)


class TestBasicProperties:
    """Test basic property accessors."""

    def test_photo_id(self):
        p = _make_photo(id='99999')
        assert p.photo_id == '99999'

    def test_secret(self):
        p = _make_photo(secret='xyz789')
        assert p.secret == 'xyz789'

    def test_title(self):
        p = _make_photo(title='A lovely day')
        assert p.title == 'A lovely day'

    def test_empty_title_becomes_untitled(self):
        p = _make_photo(title='')
        assert p.title == 'Untitled'

    def test_tags_split(self):
        p = _make_photo(tags='sunset landscape travel')
        assert p.tags == ['sunset', 'landscape', 'travel']

    def test_empty_tags(self):
        p = _make_photo(tags='')
        assert p.tags == []

    def test_is_public_true(self):
        p = _make_photo(ispublic='1')
        assert p.is_public is True

    def test_is_public_false(self):
        p = _make_photo(ispublic='0')
        assert p.is_public is False

    def test_count_faves(self):
        p = _make_photo(count_faves='42')
        assert p.count_faves == 42

    def test_filename_format(self):
        p = _make_photo(id='111', secret='aaa')
        assert p.filename == '111_aaa_b.jpg'


class TestValidate:
    """Test the validate() method."""

    def test_valid_photo_no_issues(self):
        p = _make_photo(title='Good Photo', ispublic='1', tags='')
        assert p.validate(set()) == []

    def test_public_tag_but_not_public(self):
        p = _make_photo(ispublic='0', tags='public', _current_user_id='me', owner='me')
        issues = p.validate(set())
        assert 'not public' in issues

    def test_no_title(self):
        p = _make_photo(title='', _current_user_id='me', owner='me')
        issues = p.validate(set())
        assert 'no title' in issues

    def test_bad_pattern_jpg_in_title(self):
        p = _make_photo(title='DSC_1234.jpg', _current_user_id='me', owner='me')
        issues = p.validate(set())
        assert 'jpg' in issues
        assert 'DSC' in issues
        assert '_' in issues

    def test_bad_pattern_IMG(self):
        p = _make_photo(title='IMG_5678', _current_user_id='me', owner='me')
        issues = p.validate(set())
        assert 'IMG' in issues

    def test_missing_required_tag(self):
        p = _make_photo(tags='landscape', _current_user_id='me', owner='me')
        issues = p.validate({'landscape', 'byken'})
        assert 'missing tag: byken' in issues

    def test_has_all_required_tags(self):
        p = _make_photo(tags='landscape byken', _current_user_id='me', owner='me')
        issues = p.validate({'landscape', 'byken'})
        assert issues == []

    def test_skip_validation_for_other_users_photos(self):
        """Photos not owned by current user should not be validated."""
        p = _make_photo(title='', ispublic='0', tags='public',
                        _current_user_id='me', owner='someone_else')
        issues = p.validate(set())
        assert issues == []


class TestBuildDisplayTitle:
    """Test build_display_title() with various tag actions."""

    def test_plain_title_no_date(self):
        p = _make_photo(title='Beach Day', datetaken='')
        assert p.build_display_title() == 'Beach Day'

    def test_with_date(self):
        p = _make_photo(title='Beach Day', datetaken='2024-06-15 14:30:00')
        result = p.build_display_title()
        assert result == '2024.6 Beach Day'

    def test_with_approxdate_tag(self):
        p = _make_photo(title='Old Photo', tags='approxdate',
                        datetaken='1985-03-01 00:00:00')
        result = p.build_display_title()
        assert result == 'c1985 Old Photo'

    def test_year_already_in_title(self):
        p = _make_photo(title='London 2024', datetaken='2024-06-15 14:30:00')
        result = p.build_display_title()
        assert result == 'London 2024'

    def test_prefix_tag(self):
        p = _make_photo(title='Family Album', tags='kenscan',
                        datetaken='')
        result = p.build_display_title(prefix_tags={'kenscan': 'Scan: '})
        assert result == 'Scan: Family Album'

    def test_prefix_tag_not_duplicated(self):
        """If tag name is already in title, don't add prefix."""
        p = _make_photo(title='kenscan stuff', tags='kenscan',
                        datetaken='')
        result = p.build_display_title(prefix_tags={'kenscan': 'Scan: '})
        assert result == 'kenscan stuff'

    def test_year_tag_override(self):
        p = _make_photo(title='Old Photo', tags='1980s',
                        datetaken='1985-03-01 00:00:00')
        result = p.build_display_title(
            year_tags={'1980s': 'c1980s', '1970s': 'c1970s'}
        )
        assert result == 'c1980s Old Photo'

    def test_year_tag_with_no_match_shows_date(self):
        p = _make_photo(title='Old Photo', tags='landscape',
                        datetaken='1985-03-01 00:00:00')
        result = p.build_display_title(
            year_tags={'1980s': 'c1980s'}
        )
        assert result == '1985.3 Old Photo'


class TestBuildOwnerDisplay:
    """Test build_owner_display() method."""

    def test_no_owner(self):
        p = _make_photo(_owner_name='')
        assert p.build_owner_display() == ''

    def test_with_owner(self):
        p = _make_photo(_owner_name='Andy')
        assert p.build_owner_display() == '[Andy] '

    def test_private_marker(self):
        p = _make_photo(ispublic='0', _owner_name='')
        assert p.build_owner_display() == '~ '

    def test_faves_marker(self):
        p = _make_photo(count_faves='5', _owner_name='')
        assert p.build_owner_display() == '*5 '

    def test_owner_private_and_faves(self):
        p = _make_photo(_owner_name='Ken', ispublic='0', count_faves='3')
        result = p.build_owner_display()
        assert '[Ken]' in result
        assert '~' in result
        assert '*3' in result
        assert result.endswith(' ')


class TestOwnership:
    """Test is_owned_by_current_user()."""

    def test_own_photo(self):
        p = _make_photo(owner='12345@N00', _current_user_id='12345@N00')
        assert p.is_owned_by_current_user() is True

    def test_other_user_photo(self):
        p = _make_photo(owner='99999@N00', _current_user_id='12345@N00')
        assert p.is_owned_by_current_user() is False

    def test_no_owner_assumes_own(self):
        """Photos from own sets/tags have no owner attr — assume owned."""
        p = _make_photo(owner='', _current_user_id='12345@N00')
        assert p.is_owned_by_current_user() is True


class TestGetYearMonth:
    """Test get_year_month() extraction."""

    def test_normal_date(self):
        p = _make_photo(datetaken='2024-06-15 14:30:00')
        assert p.get_year_month() == ('2024', '06')

    def test_empty_date(self):
        p = _make_photo(datetaken='')
        assert p.get_year_month() == (None, None)

    def test_short_date(self):
        p = _make_photo(datetaken='20')
        assert p.get_year_month() == (None, None)
