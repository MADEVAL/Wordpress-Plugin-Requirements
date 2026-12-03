# Changelog

All notable changes to WordPress Plugin Requirements are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [0.2.0] - 2026-12-04

### Added

- `references/validator.md`: official readme validator behavior, fatal/warning/note mapping, restricted display-name terms, readme parsing order, and rewrite rules.
- `scripts/`: Python 3.9+ preflight toolkit with `preflight.py`, `readme_check.py`, `plugin_scan.py`, `svn_check.py`, and shared helpers.
- Local readme checks for restricted names, tags, Stable tag, license, sections, claims, size, screenshots, and optional official validator submission.
- Plugin scan for headers, slug and text domain, zip layout and size, dev files, archives, binaries, ABSPATH guards, uninstall guard, prefixes, dangerous patterns, external hosts, and image dimensions.
- SVN check for `trunk/`, `tags/`, `assets/`, tag readmes, banner and icon dimensions, screenshot captions, and preview blueprints.
- `tests/test_scripts.py` and script syntax checks in the structural validator.

### Changed

- Expanded G1, G2, G7, G8, G9, G12, G15, G16, G17, and G18 with the current directory rules.
- Added developer conduct, readme gate, Release Confirmation, previews, alerts, and ownership sections.
- Added the current validator-fatal display-name rule, the 10,000-byte readme limit, tag readme parsing, and the PHP-header source for `Requires at least` and `Requires PHP`.
- Updated the checked date to 2026-12-04 across the skill and references.
- The installer now copies `scripts/`, and the READMEs document the toolkit.

## [0.1.0] - 2026-11-16

### Added

- Initial release of the `wordpress-plugin-requirements` skill.
- Three modes: `audit`, `prepare`, and `release`.
- Severity model with `BLOCKER`, `FIX`, and `NOTE`, mapped to the verdict.
- Output contract with the same sections in every mode.
- `references/guidelines.md`: hard rejects and all 18 Detailed Plugin Guidelines with stable IDs.
- `references/submission.md`: submission mechanics, slug, plugin headers, `readme.txt`, SVN layout, and assets.
- `references/security.md`: input, output, database, files, compatibility, i18n, privacy, and external services.
- `references/review.md`: admin and monetization rules, block plugins, automated security review, Plugin Check, and review lifecycle.
- `references/audit.md`: nine-step audit, legal claim rewrite rules, and the final pre-submit checklist.
- Installer for Claude Code, OpenCode, portable agents, Codex, and project-local installs.
- Validator, unit tests, negative fixture, CI workflow, and eval cases.
