# Preflight Scripts

Python 3.9+ scripts with no third-party dependencies. They collect evidence for the skill's `audit` and `release` modes. They do not replace Plugin Check, the official readme validator, or a human review.

## Quick Start

```bash
python scripts/preflight.py path/to/plugin --slug my-plugin --prefix myplg
python scripts/preflight.py path/to/plugin.zip --slug my-plugin --online
python scripts/preflight.py path/to/plugin.zip --slug my-plugin --wp-version 7.2
python scripts/preflight.py path/to/svn-checkout --slug my-plugin
```

Run one check at a time when you need a focused result:

```bash
python scripts/readme_check.py readme.txt --plugin-header my-plugin.php --online
python scripts/plugin_scan.py path/to/plugin.zip --slug my-plugin --prefix myplg
python scripts/svn_check.py path/to/svn-checkout --slug my-plugin
```

Use `--json` for machine-readable output and `--strict` to exit non-zero when a `FIX` remains. `--wp-version` sets the current WordPress release for the `Tested up to` check offline; `--online` fetches it from api.wordpress.org.

## Exit Codes

| Code | Meaning |
|---|---|
| `0` | No `BLOCKER` and no `FIX` found. |
| `1` | At least one `BLOCKER`. |
| `2` | No `BLOCKER`, but a `FIX` remains with `--strict`, or the input could not be read. |

## What Each Script Checks

| Script | Main checks |
|---|---|
| `readme_check.py` | Header fields, plugin name restricted terms and trademarks, tags (including ignored `plugin`/`wordpress`), Stable tag, version sync, license identifier and sync, short description, sections and word limits, changelog, upgrade notice per version, size, claims, URL shorteners, English check, template text, placeholder contributors, donate link, `Tested up to` against the current release, screenshots, optional official validator. |
| `plugin_scan.py` | Upload-gate header fields (Name, Description, Version digits only, License GPL-compatible, URIs distinct and not placeholders, no `Update URI`), header formats, slug length, reserved slugs, the Plugin Check trademark list, text domain, readme presence, license file, zip layout and size, Plugin Check file-type rules (VCS, AI-tool and hidden folders, refused and application file types, bad names, case duplicates, core libraries, root Markdown), ABSPATH guards, uninstall guard and callback, global and stored-data prefixes (short prefixes, options, transients, meta), bundled translation files, admin notice and dashboard widget hooks for G11 review, WordPress.org URL slug mismatches, detected bundled library versions for a freshness check, static patterns (every match reported, capped at 20 per rule and file), REST `permission_callback`, `block.json`, external and offloaded hosts, image dimensions. |
| `svn_check.py` | `trunk/`, `tags/`, `assets/` layout, main file placement, Stable tag and Version sync, missing stable tag folder, tag `Version` against tag name, numeric tags, tag readmes, asset file names, banner and icon dimensions, screenshot names and counts, preview blueprint. |
| `preflight.py` | Runs the relevant checks for a plugin directory, release zip (extracted safely to a temporary folder), or SVN checkout and merges the findings. |

## Limits

- Static checks are heuristic. A clean run is not a security proof.
- Escaping, nonce coverage, and SQL preparation need token-level analysis. The scripts flag the obvious cases; Plugin Check and a manual pass cover the rest.
- Declared URL status and latest library versions are checked offline as notes and slug mismatches; verify every URL returns HTTP 200 and compare library versions with the npm registry or upstream release manually or in the audit.
- `PREFIX-DATA` sees literal keys only; dynamic transient or option keys must contain a prefixed literal.
- Every reported match should be read at the cited line: patterns can also hit strings and comments.
- Files over 2 MB are skipped with a `SCAN-SKIPPED` note. Minified files are only scanned for obfuscation, localhost, ads, and CDN rules.

## Coverage Test

`tests/test_coverage.py` builds a plugin with one planted violation per rule and fails if any rule does not fire. It also builds a clean plugin that must produce no `BLOCKER` or `FIX`. Add a planted case whenever you add a rule.
- The scripts do not execute the plugin, install it, or call its APIs.
- The official readme validator is only contacted with `--online`.
- `--online` sends the readme text to WordPress.org; do not use it on confidential drafts.
- Plugin Check and a clean WordPress install are still required.
- Asset MIME types in SVN are reported as a manual check because the scripts do not run `svn propset`.

## Offline and CI Use

The default run is offline. In CI, run the scripts without `--online` and upload the JSON output as an artifact. Run the online validator manually before submission or in a scheduled job, because it depends on WordPress.org availability.
