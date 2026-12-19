# Changelog

All notable changes to WordPress Plugin Requirements are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed

- `SKILL.md` no longer points to another skill for hacked sites; security incident response stays out of scope.

## [0.4.0] - 2026-12-18

### Added

- Pre-review email nuances: G11 scoped admin notices and opt-in/default-off dashboard widgets, request-boundary nonce and capability inventory, stored-data and transient prefixes, live declared URLs and slug-specific WordPress.org links, current stable bundled library versions, and removal of bundled translation files.
- `plugin_scan.py` rules and notes for bundled translation files (`I18N-BUNDLED-FILES`), short and stored-data prefixes (`PREFIX-SHORT`, `PREFIX-DATA`), wrong-slug WordPress.org URLs (`URL-SLUG-MISMATCH`), detected library versions (`LIB-VERSION`), and admin notice/dashboard widget hooks (`PHP-ADMIN-NOTICE-SCOPE`, `PHP-ADMIN-DASHBOARD-WIDGET`); `load_plugin_textdomain()` is now a FIX.
- Eval cases E-36 to E-41 and R-13 for the automated pre-review email patterns.
- Coverage tests for the new scanner rules and a script test for stored-data and short prefixes.
- Upload-gate rules from the WordPress.org upload handler: 2FA, working email, required `Description`/`Version`/`License`, digits-only `Version`, distinct `Plugin URI` and `Author URI`, slug length, reserved slugs, refused file types.
- The exact Plugin Check command the upload form runs, the `ERROR` versus `ERROR_LOW_SEVERITY` verdict, and a map from every `plugin_repo` check to the local rule IDs.
- The Plugin Check trademark list, reserved slugs, discouraged domains, offloading hosts, URL shorteners, core library files, and placeholder contributors as shared constants.
- `plugin_scan.py`: about 40 new static rules, REST `permission_callback` analysis, Plugin Check `file_type` rules, `block.json` checks, full header validation, trademark findings, and every match per rule instead of the first.
- `readme_check.py`: Plugin Check readme rules (template text, placeholder contributors, donate link, license identifier and sync, requirement sync, section word limits, ignored tags, per-version upgrade notice, English check, URL shorteners) and `Tested up to` against the current release via `--wp-version` or `--online`.
- `svn_check.py`: tag `Version` against tag name, missing stable tag folder, asset file-name rules.
- `preflight.py`: readme checks now run on zips; `--wp-version`.
- `tests/test_coverage.py`: one planted violation per rule must fire; a clean plugin must produce no `BLOCKER` or `FIX`.
- Reviewer-handbook rules, validator classification from source, adoption and closure details, and eval cases E-30 to E-35, R-11, R-12.

### Fixed

- The header template in `references/submission.md` recommended `Update URI` and `example.com` URIs; Plugin Check reports both.
- Readme checks were skipped for zip input in `preflight.py`.
- Hidden and VCS folders were invisible to the scanner.

## [0.3.0] - 2026-12-04

### Added

- `maintain` mode: roles, ownership, transfers, adoption, closure, reopening, alerts, support forums, search, security reports, and Block Directory listing.
- `references/maintenance.md`: owner, committer, support rep, and contributor permissions; transfer steps for plugins under and over 10,000 users; the seven-step adoption process; closure and reopening rules; alert types; forum and review handling; search behavior; private security reporting; Block Checker workflow; maintenance cadence; contact and response targets.
- Official WordPress.org MCP server coverage: setup, Validate Readme, Get Plugin Status, Submit Plugin, resources, reserved slugs, application-password rules, and the explicit-confirmation requirement before submitting.
- Add-page details: login requirement, name-derived slug, `-2` suffix on conflicts, one slug change before review, display-name edits through the main file and readme, official organization accounts, the 1 to 10 day review window, and the four fast rejection reasons.
- Readme field mapping: readme name fallback to the header, authors from the header plus `Contributors`, version from the PHP header, optional `Installation`, video placement, and `readme.txt` priority over `readme.md`.
- SVN account details: WordPress.org username, case sensitivity, separate SVN password, access-forbidden retry, and a stronger warning against committing development files.
- Localized asset behavior: full and partial locales, RTL fallback, and no duplicate English artwork.
- Block Directory submission mechanics: Block Checker, block-only versus blocks plus features, and optional listing.
- Audit and maintenance checklist items for roles, transfers, adoption, closure, security reports, previews, Block Checker, forum conduct, and release hygiene.
- Eval cases for maintenance, transfer, adoption, closure, Block Directory, and the display-name conflict between the FAQ and the validator.

### Changed

- `review.md` now points ownership detail to `maintenance.md` and documents the Block Directory submission path and contact response targets.
- `guidelines.md` now lists all checked handbook guides and explains that G1-G18 are review rules, not the whole directory rulebook.
- The skill description, modes, hard stops, constraints, READMEs, and manifests now cover the post-approval lifecycle.
- Version bumped to 0.3.0.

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
