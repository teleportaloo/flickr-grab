# flickr-grab

Incremental Flickr photo downloader with photo processing — for digital photo frames, screensavers, and photo archiving.

> **⚠️ Mirror sync warning:** flickr-grab mirrors your Flickr albums locally. When a photo is removed from a Flickr album, it is **deleted** from the local folder too. Seasonal albums delete **all** local files when out of season. Your local folder is not an archive — it is a live mirror of the album. If you need to keep photos permanently, back up the download folder separately.

## What it does

flickr-grab downloads photos from your Flickr albums, galleries, and favourites into local folders. It runs incrementally — only downloading new or updated photos. Downloaded images are resized to your screen dimensions with an optional text overlay showing the title, photographer, and date.

**Key features:**
- Albums, galleries, favourites, and tag-based collections
- Seasonal albums (e.g. Christmas photos only in December)
- Text overlay with configurable fonts, colours, and positioning
- Duplicate detection across collections
- Tag validation (flag photos missing required tags)
- Webhook notifications (e.g. Home Assistant)
- Cron-friendly for unattended operation

## Installation

```bash
git clone https://github.com/teleportaloo/flickr-grab.git
cd flickr-grab

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Get Flickr API credentials at https://www.flickr.com/services/apps/create/

## Quick start

1. Copy and edit the config files:
```bash
cp example_config.json my_config.json
cp example_secrets.json secrets.json
# Edit secrets.json with your API key and secret
# Edit my_config.json with your album ID
```

2. Authenticate (one-time):
```bash
python3 setup_flickr_auth.py --api-key YOUR_KEY --api-secret YOUR_SECRET
```

3. Run:
```bash
python3 flickr_grab.py my_config.json
```

## Configuration

flickr-grab uses a nested JSON configuration system. Config files can reference other files via a `"next"` key, so you can separate secrets from settings and share common config across setups.

**Minimal config** (`my_config.json`):
```json
{
    "next": "secrets.json",
    "env": {
        "name": "My Photo Frame",
        "width": 1920,
        "height": 1080,
        "path": "~/photos/frame"
    },
    "albums": [
        {
            "name": "My Album",
            "folder": "album",
            "key": "72177720123456789",
            "type": "set",
            "text_color": "#FFFFFF",
            "box_color": "#000000"
        }
    ]
}
```

**Secrets** (`secrets.json` — add to `.gitignore`):
```json
{
    "flickr_keys": {
        "flickr_key": "your_api_key",
        "flickr_secret": "your_api_secret"
    }
}
```

See `example_config_advanced.json` for all options including fonts, margins, seasonal albums, tag processing, and webhooks.

Full configuration documentation: [docs/NESTED_JSON.md](docs/NESTED_JSON.md)

### Collection types

| `type` value | What it syncs |
|---|---|
| `set` | A Flickr album/photoset |
| `faves` | A user's favourites |
| `gallery` | A Flickr gallery |

### Seasonal albums

Albums with `start_day` and `end_day` fields only sync during that date range. Outside the season, all local files in that folder are deleted. Dates use `M/D` format and can wrap across year boundaries (e.g. `"12/1"` to `"1/6"`).

### Text overlay

If no `font` is specified, Pillow's built-in default font is used. You can specify a font name (searched in system font directories) or a full path to a `.ttf`/`.otf` file.

### Fonts

The `py_fonts.py` utility lists available system fonts:
```bash
python3 py_fonts.py
```

## Automation

Schedule daily syncs with cron:

```bash
crontab -e
# Add:
0 6 * * * cd /path/to/flickr-grab && venv/bin/python flickr_grab.py my_config.json >> sync.log 2>&1
```

For root cron jobs or system-wide setups, see [docs/CRON_AND_ROOT_SETUP.md](docs/CRON_AND_ROOT_SETUP.md).

## Documentation

- [Nested JSON Configuration](docs/NESTED_JSON.md) — full config system guide
- [Nested JSON Quick Reference](docs/NESTED_JSON_QUICK_REFERENCE.md)
- [Cron and Root Setup](docs/CRON_AND_ROOT_SETUP.md)
- [Quick Root Setup](docs/QUICK_ROOT_SETUP.md)
- [Rate Limiting](docs/RATE_LIMITING.md)
- [Dependencies](docs/DEPENDENCIES.md)

## Dependencies

- [flickr-oauth](https://github.com/teleportaloo/flickr-oauth) — Flickr OAuth 1.0a authentication and API wrapper
- [Pillow](https://python-pillow.org/) — image processing, resizing, text overlay
- [termcolor](https://pypi.org/project/termcolor/) — coloured terminal output

## Related projects

- [flickr-oauth](https://github.com/teleportaloo/flickr-oauth) — the authentication library used by flickr-grab
- [flickr-plate-solve](https://github.com/teleportaloo/flickr-plate-solve) — plate-solve astrophotography on Flickr

## License

MIT — see [LICENSE](LICENSE).
