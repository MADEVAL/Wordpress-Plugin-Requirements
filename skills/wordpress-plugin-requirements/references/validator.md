# Readme Validator

The official readme validator is a gate. A fatal error blocks the readme; a warning means a field was ignored or a directory rule is at risk; a note is optional. Checked 2026-12-11.

- Official page: https://wordpress.org/plugins/developers/readme-validator/
- Standard template: https://wordpress.org/plugins/readme.txt
- Local script: `scripts/readme_check.py`
- Directory behavior: https://developer.wordpress.org/plugins/wordpress-org/how-your-readme-txt-works/

## How The Validator Works

Paste the readme into the form, or submit a URL. The result has three classes:

| Class | Meaning in this skill | Report severity |
|---|---|---|
| Fatal Errors | The readme is rejected until fixed | `BLOCKER` |
| Warnings | A field is ignored, missing, or at risk | `FIX`, or `BLOCKER` when the license is missing |
| Notes | Optional sections, unused tags, donate link | `NOTE` |

The validator checks the readme text only. It does not read the plugin header, the zip, the code, the SVN layout, the assets, the license compatibility, or the truth of a marketing claim.

## Observed Checks

The behavior below was observed on 2026-12-04. Treat it as evidence, not a complete specification.

| Check | Result |
|---|---|
| Display name contains `WordPress` | Fatal error: restricted term in display name and permalink |
| Display name contains `Plugin` | Fatal error: restricted term in display name and permalink |
| License header missing | Warning, but a directory blocker under G1 |
| `Tested up to` is not a released version | Warning: field ignored |
| More than 5 tags | Warning: extra tags ignored |
| Tag not used by other plugins | Note: tag will not be shown |
| Missing FAQ, Changelog, Upgrade Notice, Screenshots | Note |
| No donate link | Note |

The validator says a valid `Tested up to` looks like `7.1` or `7.2` at the time of the check. Use the current major version at submission time. Never go above the current release candidate.

The restricted-term rule is stricter than the older FAQ wording. The validator is the gate, so remove `WordPress` and `Plugin` from the display name even if a FAQ page says they are allowed.

## Classification In The Source

From `class-validator.php` in the WordPress.org plugin-directory source (checked 2026-12-11):

| Class | Triggers |
|---|---|
| Error | No plugin name in the `=== Name ===` line; restricted or trademarked term in the name; **invalid license** (a license string that is clearly not GPL-compatible) |
| Warning | `Requires at least`, `Tested up to`, or `Requires PHP` ignored for bad format; `Tested up to` missing; `Stable tag` missing, `trunk`, or invalid; contributors ignored (not WordPress.org usernames); license missing; more than 5 tags; tags not permitted; short description trimmed (over 150 characters); a section truncated (over 2,500 words, or 5,000 for FAQ and Changelog) |
| Note | Contributors missing; license could not be validated (may still be compatible); tags not widely used; `Requires at least` or `Requires PHP` missing; no short description; FAQ, Changelog, Upgrade Notice, or Screenshots missing; no donate link |

The import parser adds release-time messages that never show in the web validator:

- `Stable tag` points to an SVN tag that does not exist: trunk is used instead (`SVN-STABLE-TAG-MISSING`).
- `Version` contains characters other than digits and dots (`HEADER-VERSION`).
- `Version` in the tag does not match the tag name: the release is not imported (`SVN-TAG-VERSION`).
- `Update URI` set on a WordPress.org plugin: invalid (`HEADER-UPDATE-URI`).
- `Requires Plugins` lists a slug that cannot be resolved (`HEADER-REQUIRES-HOSTED`).

## What The Validator Does Not Check

Run these checks separately:

- `Stable tag` against `Version` in the main plugin file.
- `Requires at least` and `Requires PHP` against the plugin header.
- Main file name against the slug.
- `Text Domain` against the slug.
- License compatibility and third-party asset licensing.
- Code security, prefixing, nonces, capabilities, SQL, escaping, uploads.
- SVN `trunk/`, `tags/`, `assets/`, tag readmes, and image dimensions.
- Automated security review status.
- Legal-compliance claims and unverifiable superlatives.
- External services, opt-in consent, and privacy disclosures.

## Readme Parsing

The directory reads `readme.txt` in a specific order:

1. It reads `Stable tag` from `trunk/readme.txt`.
2. It looks for `/tags/<stable-tag>/`.
3. If the tag exists, it reads the readme from that tag. Changes to `trunk/readme.txt` after the tag are not used for the public page.
4. The version shown on the page comes from the plugin header in the main PHP file, not from the tag folder name or the readme.

Consequences:

- The tag folder must contain a complete `readme.txt` with the correct `Stable tag`.
- A readme-only change must be committed to both `trunk` and the current tag if the tag readme is what the directory reads.
- If Release Confirmation is enabled, a tagged release is immutable, including the readme. Release a new version for changes.
- `Stable tag: trunk` is not supported for new plugins and breaks rollbacks.

## Readme Format

- First line: `=== Plugin Name ===`.
- Header fields before the short description: `Contributors`, optional `Donate link`, `Tags`, `Requires at least`, `Tested up to`, `Stable tag`, `Requires PHP`, `License`, `License URI`.
- `Contributors`: case-sensitive WordPress.org usernames, comma separated. Add developers, not inspirations.
- `Tags`: 1 to 5. Only the first five are used. Tags unique to the plugin are not shown.
- `Tested up to`: numbers only, major version, never above the current release candidate.
- `Requires PHP` and `Requires at least`: numbers only. Since WordPress 5.8 the directory reads requirements from the main PHP file, but the readme fields are still expected.
- `Stable tag`: numbers and periods only. Must equal `Version` in the main plugin file.
- `License` and `License URI`: same in the header and the readme.
- Short description: one plain-text line, 150 characters maximum, no markup.
- Sections: `== Description ==`, `== Installation ==`, `== Frequently Asked Questions ==`, `== Screenshots ==`, `== Changelog ==`, `== Upgrade Notice ==`.
- Screenshots: one caption line per `screenshot-N` file.
- Changelog: keep the current major release and one major version back. Move older entries to `changelog.txt`.
- Upgrade Notice: 300 characters per version.
- Videos: a YouTube or Vimeo URL on its own line. VideoPress uses the `wpvideo` shortcode.
- Custom sections: allowed in moderation.
- File size: the handbook says a readme larger than 10,000 bytes may cause errors.

## Local Script

Run the local checks first, then the official validator:

```bash
python scripts/readme_check.py readme.txt --plugin-header my-plugin.php
python scripts/readme_check.py readme.txt --plugin-header my-plugin.php --online
```

`--online` sends the readme text to WordPress.org. Do not use it on a confidential draft.

What the local script covers:

- Restricted display-name terms and the full Plugin Check trademark list.
- Plugin Check readme rules: default template text, placeholder contributors, donate link domain, license identifier, header sync, `Tested up to` against the current release (`--wp-version` or `--online`), English-language check, section word limits, ignored tags, upgrade notice length per version.
- Header fields, tags, versions, stable tag, license, short description.
- Section presence, changelog entry, upgrade notice length.
- Readme size, BOM, CRLF.
- Legal-compliance claims, "no data leaves", "no PII", affiliate wording.
- Screenshot captions against local image files.
- Optional official validator result, including fatal, warning, and note text.

What it does not cover:

- Whether the claims are true.
- Whether the code sends data, loads remote code, or gates features.
- Whether the tag folder and SVN layout are correct.
- Whether the license is compatible with every bundled asset.

## Mapping To The Report

- Fatal error: `BLOCKER`, rule `VALIDATOR-FATAL`.
- Missing license: `BLOCKER`, rule `VALIDATOR-WARNING` or `README-LICENSE`.
- Other warning: `FIX`, rule `VALIDATOR-WARNING`.
- Note: `NOTE`, rule `VALIDATOR-NOTE`.
- Local script finding: keep its specific rule ID.

Do not write "validator passed" from the local script alone. Write "local checks passed" and record the official validator result separately.

## Rewrites

| Bad | Better |
|---|---|
| `100% GDPR compliant` | `Designed to support your GDPR compliance work` |
| `No data leaves your server` | `Sends [fields] to [service] only when [trigger]` |
| `Guaranteed ADA compliance` | `Helps improve accessibility; no plugin can guarantee legal compliance` |
| `No PII` | `Processes limited technical request data that can include personal data` |

See `audit.md` for the full rewrite rules.
