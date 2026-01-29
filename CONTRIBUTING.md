# Contributing to FlickrFrame

Thank you for your interest in contributing to FlickrFrame! This document provides guidelines for contributing to the project.

## Getting Started

1. **Fork the repository** on GitHub
2. **Clone your fork** locally:
   ```bash
   git clone https://github.com/yourusername/FlickrFrame.git
   cd FlickrFrame
   ```
3. **Create a branch** for your changes:
   ```bash
   git checkout -b feature/your-feature-name
   ```

## Development Setup

FlickrFrame has no external dependencies! You can start developing immediately:

```bash
# Test your changes
python3 -m pytest  # If you add tests

# Or run the scripts directly
python3 flickr_api_wrapper.py
```

### Getting Test Credentials

To test with real API calls, you'll need Flickr API credentials:
1. Go to https://www.flickr.com/services/apps/create/
2. Create a test app
3. Get your API key and secret
4. Store them securely (never commit them!)

## Code Style

- Follow [PEP 8](https://pep8.org/) style guidelines
- Use meaningful variable and function names
- Add docstrings to all functions, classes, and modules
- Keep functions focused and single-purpose
- Prefer Python standard library over external dependencies

### Example Code Style

```python
def sync_photos(photoset_id: str, download_dir: str) -> int:
    """
    Sync photos from a Flickr photoset to local directory.
    
    Args:
        photoset_id: Flickr photoset ID
        download_dir: Local directory to download photos
    
    Returns:
        Number of photos synced
    
    Raises:
        ValueError: If photoset_id is invalid
        IOError: If download_dir is not writable
    """
    # Implementation...
    pass
```

## Making Changes

### What to Contribute

We welcome contributions including:

- 🐛 **Bug fixes** - Fix issues or edge cases
- ✨ **New features** - Add useful functionality
- 📚 **Documentation** - Improve docs, guides, or examples
- 🧪 **Tests** - Add test coverage
- 🎨 **Code quality** - Refactoring, optimization, cleanup
- 💡 **Examples** - New usage examples or scripts

### Before You Start

- **Check existing issues** - Someone might already be working on it
- **Open an issue first** for major changes to discuss the approach
- **Keep changes focused** - One feature/fix per pull request

## Testing

When adding new features:

1. **Test manually** with real Flickr API calls
2. **Consider edge cases** - Rate limiting, network errors, invalid inputs
3. **Add tests** if appropriate (we appreciate test contributions!)

### Manual Testing Checklist

- [ ] Works with fresh authentication
- [ ] Works with cached tokens
- [ ] Handles rate limiting correctly
- [ ] Handles API errors gracefully
- [ ] Works in cron/non-interactive environments

## Commit Guidelines

Write clear, descriptive commit messages:

```bash
# Good
git commit -m "Add support for video downloads in sync manager"
git commit -m "Fix rate limiter token refill calculation"
git commit -m "Update README with installation instructions"

# Less good
git commit -m "Fixed bug"
git commit -m "Update"
git commit -m "Changes"
```

### Commit Message Format

```
<type>: <short summary>

<optional detailed description>

<optional footer>
```

Types:
- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation changes
- `style:` Code style/formatting
- `refactor:` Code refactoring
- `test:` Adding tests
- `chore:` Maintenance tasks

## Pull Request Process

1. **Update documentation** if you've changed functionality
2. **Update the README** if you've added features
3. **Test thoroughly** - Make sure everything works
4. **Create a pull request** with a clear description:
   - What does this PR do?
   - Why is this change needed?
   - How has it been tested?
   - Any breaking changes?

### PR Description Template

```markdown
## Description
Brief description of what this PR does.

## Motivation
Why is this change needed? What problem does it solve?

## Changes Made
- Change 1
- Change 2
- Change 3

## Testing
How has this been tested?
- [ ] Manual testing with real API
- [ ] Tested in cron environment
- [ ] Added unit tests

## Breaking Changes
Does this introduce any breaking changes?

## Screenshots (if applicable)
Add screenshots for visual changes.
```

## Security Considerations

When contributing:

- **Never commit credentials** - API keys, tokens, or secrets
- **Follow SECURITY.md** guidelines
- **Report security issues privately** - Don't open public issues
- **Validate user input** - Prevent injection attacks
- **Handle errors securely** - Don't expose sensitive info in errors

## Documentation

Good documentation is as important as good code:

- Update docstrings for changed functions
- Update README.md for new features
- Add examples for complex features
- Update guides if workflow changes

## Questions?

- Open an issue for questions about contributing
- Check existing issues and PRs for similar discussions
- Be patient - this is a community project!

## Code of Conduct

Be respectful and professional:

- ✅ Be welcoming and inclusive
- ✅ Focus on constructive feedback
- ✅ Accept criticism gracefully
- ✅ Be patient with newcomers
- ❌ No harassment or trolling
- ❌ No offensive language
- ❌ No personal attacks

## Recognition

Contributors will be recognized in:
- GitHub contributors list
- Release notes (for significant contributions)
- Project acknowledgments

Thank you for contributing to FlickrFrame! 🎉
