# Preflight Scripts

Python 3.9+ scripts with no third-party dependencies. They collect evidence for the skill's `audit` and `release` modes. They do not replace Plugin Check, the official readme validator, or a human review.

## Quick Start

```bash
python scripts/preflight.py path/to/plugin --slug my-plugin --prefix myplg
python scripts/preflight.py path/to/plugin.zip --slug my-plugin --online
python scripts/preflight.py path/to/svn-checkout --slug my-plugin
```

Run one check at a time when you need a focused result:

```bash
python scripts/readme_check.py readme.txt --plugin-header my-plugin.php --online
python scripts/plugin_scan.py path/to/plugin.zip --slug my-plugin --prefix myplg
python scripts/svn_check.py path/to/svn-checkout --slug my-plugin
```

Use `--json` for machine-readable output and `--strict` to exit non-zero when a `FIX` remains.

## Exit Codes

| Code | Meaning |
|---|---|
| `0` | No `BLOCKER` and no `FIX` found. |
| `1` | At least one `BLOCKER`. |
| `2` | No `BLOCKER`, but a `FIX` remains with `--strict`, or the input could not be read. |

## What Each Script Checks

| Script | Main checks |
|---|---|
| `readme_check.py` | Header fields, plugin name restricted terms, tags, Stable tag, version sync, license, short description, sections, changelog, size, claims, screenshots, optional official validator. |
| `plugin_scan.py` | Main file and headers, slug and text domain, readme presence, license file, zip layout and size, dev files, archives, binaries, ABSPATH guards, uninstall guard, prefixes, dangerous patterns, external hosts, image dimensions found in the plugin. |
| `svn_check.py` | `trunk/`, `tags/`, `assets/` layout, main file placement, Stable tag and Version sync, numeric tags, tag readmes, banner and icon dimensions, screenshot names and counts, preview blueprint. |
| `preflight.py` | Runs the relevant checks for a plugin directory, release zip, or SVN checkout and merges the findings. |

## Limits

- Static checks are heuristic. A clean run is not a security proof.
- The scripts do not execute the plugin, install it, or call its APIs.
- The official readme validator is only contacted with `--online`.
- `--online` sends the readme text to WordPress.org; do not use it on confidential drafts.
- Plugin Check and a clean WordPress install are still required.
- Asset MIME types in SVN are reported as a manual check because the scripts do not run `svn propset`.

## Offline and CI Use

The default run is offline. In CI, run the scripts without `--online` and upload the JSON output as an artifact. Run the online validator manually before submission or in a scheduled job, because it depends on WordPress.org availability.
