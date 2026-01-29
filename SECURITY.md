# Security Policy

## Handling API Credentials

FlickrFrame handles sensitive OAuth credentials. Please follow these security best practices:

### Never Commit Credentials

❌ **DO NOT** commit to version control:
- API keys or secrets
- OAuth tokens
- Token cache files (`.flickr/`, `oauth-tokens.json`, etc.)
- Any configuration files containing credentials

The `.gitignore` file is configured to prevent this, but always double-check.

### Storing Credentials

✅ **Recommended approaches:**

1. **Environment Variables** (Best for CI/CD and servers):
   ```bash
   export FLICKR_API_KEY="your_key"
   export FLICKR_API_SECRET="your_secret"
   export FLICKR_TOKEN_CACHE="/secure/path/tokens.json"
   ```

2. **Configuration Files** (Best for local development):
   - Store in `~/.flickr/` or `/etc/flickr/` (excluded by `.gitignore`)
   - Use restrictive file permissions: `chmod 600 ~/.flickr/oauth-tokens.json`

3. **Secrets Management** (Best for production):
   - Use tools like HashiCorp Vault, AWS Secrets Manager, etc.
   - Load secrets at runtime only

### File Permissions

Always set restrictive permissions on token files:

```bash
# For user-level tokens
chmod 600 ~/.flickr/oauth-tokens.json

# For system-wide tokens
sudo chmod 600 /etc/flickr/oauth-tokens.json
sudo chown root:root /etc/flickr/oauth-tokens.json
```

### OAuth Token Security

- OAuth tokens are long-lived but can be revoked at https://www.flickr.com/services/auth/list.gne
- Tokens are stored in JSON format with full access credentials
- Never share token files or commit them to repositories
- Regenerate tokens if compromised

### API Key Management

Your Flickr API keys can be managed at:
- https://www.flickr.com/services/apps/

If you suspect your API key is compromised:
1. Generate a new key immediately
2. Update all applications using the old key
3. Delete the compromised key from Flickr

## Reporting Security Issues

If you discover a security vulnerability in FlickrFrame, please report it by:

1. **DO NOT** open a public GitHub issue
2. Email the maintainer directly (if contact info is available)
3. Or use GitHub's private security advisory feature

Please include:
- Description of the vulnerability
- Steps to reproduce
- Potential impact
- Suggested fix (if available)

## Security Best Practices for Users

### For Digital Photo Frames

If running on Raspberry Pi or similar:

1. **Secure your device:**
   - Change default passwords
   - Keep system updated
   - Use firewall rules

2. **Limit permissions:**
   - Use read-only OAuth permissions when possible
   - Don't run as root unless necessary

3. **Network security:**
   - Use secure WiFi
   - Consider VPN for sensitive locations

### For Cron Jobs

1. **Log security:**
   - Ensure log files don't contain tokens
   - Set restrictive permissions on log files: `chmod 600 /var/log/flickr.log`

2. **Script permissions:**
   - Make scripts readable only by necessary users
   - Use absolute paths in cron jobs

3. **Monitoring:**
   - Monitor API usage on Flickr dashboard
   - Watch for unexpected API calls

## Dependency Security

FlickrFrame has **minimal external dependencies** to reduce supply chain risks:

- **Pillow** (Python Imaging Library) - Required for image processing
  - Well-maintained and widely audited library
  - Keep updated: `pip install --upgrade Pillow`
  - Monitor security advisories: https://pillow.readthedocs.io/
  - Check CVEs: https://github.com/python-pillow/Pillow/security/advisories
  
- **termcolor** - Required for colored terminal output
  - Lightweight library with minimal security risk
  - Keep updated: `pip install --upgrade termcolor`
  - Source: https://github.com/termcolor/termcolor
  
All other functionality uses Python standard library only.

### Keeping Dependencies Secure

```bash
# Update all dependencies regularly
pip install --upgrade Pillow termcolor

# Check for vulnerabilities (optional, requires pip-audit)
pip install pip-audit
pip-audit
```

## Updates and Patches

Security updates will be released as needed. Watch the repository for:
- Security advisories
- Tagged releases
- `SECURITY.md` updates

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| Latest  | ✅ Yes             |
| Older   | ❌ Please upgrade  |

## Additional Resources

- [Flickr API Terms of Service](https://www.flickr.com/services/api/tos/)
- [OAuth 1.0a Security Best Practices](https://oauth.net/core/1.0a/)
- [OWASP API Security](https://owasp.org/www-project-api-security/)
