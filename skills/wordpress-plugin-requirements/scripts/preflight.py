#!/usr/bin/env python3
"""Run the readme, plugin, and SVN checks in one pass.

Usage:
    python preflight.py path/to/plugin --slug my-plugin
    python preflight.py path/to/plugin.zip --slug my-plugin --online
    python preflight.py path/to/svn-checkout --slug my-plugin

Exit codes: 0 no blockers, 1 blocker, 2 fix with --strict.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from _common import Report, configure_stdout, emit, read_text
from plugin_scan import scan_source
from readme_check import check_readme
from svn_check import check_svn


def run(source: Path, slug: str, prefix: str, online: bool, plugin_version: str, wp_version: str = "") -> tuple[Report, list[str]]:
    combined = Report("preflight")
    scopes: list[str] = []
    is_svn = source.is_dir() and (source / "trunk").is_dir()
    if is_svn:
        svn_report, svn_scope = check_svn(source, slug)
        combined.extend(svn_report.findings)
        scopes.append(svn_scope)
        target = source / "trunk"
    else:
        target = source

    plugin_report, plugin_scope = scan_source(
        target, slug=slug, prefix=prefix, folder_is_slug=not is_svn
    )
    combined.extend(plugin_report.findings)
    scopes.append(plugin_scope)

    temp_dir = None
    if target.is_file() and target.suffix.lower() == ".zip":
        import tempfile
        import zipfile

        from plugin_scan import detect_plugin_root

        temp_dir = tempfile.TemporaryDirectory()
        try:
            with zipfile.ZipFile(target) as archive:
                safe = [
                    info for info in archive.infolist()
                    if not Path(info.filename).is_absolute() and ".." not in Path(info.filename).parts
                ]
                archive.extractall(temp_dir.name, members=safe)
            target = detect_plugin_root(Path(temp_dir.name))
        except (OSError, zipfile.BadZipFile):
            target = Path(temp_dir.name)

    if online and not wp_version:
        from readme_check import latest_wordpress_version

        wp_version = latest_wordpress_version()
    if target.is_dir():
        readme = target / "readme.txt"
        if readme.is_file():
            version = plugin_version
            if not version:
                from _common import find_main_file

                main, header = find_main_file(target)
                version = header.get("Version", "")
            readme_report = check_readme(
                read_text(readme),
                location=str(readme),
                plugin_version=version,
                slug=slug,
                plugin_dir=target,
                current_wp=wp_version,
            )
            combined.extend(readme_report.findings)
            scopes.append(f"Readme: {readme}; online validator: {'run' if online else 'not run'}.")
            if online:
                from _common import official_validate

                result = official_validate(read_text(readme))
                if "error" in result:
                    combined.add(
                        "NOTE",
                        "VALIDATOR-ONLINE",
                        str(readme),
                        f"Official validator was not reached: {result['error']}",
                        "Run the validator manually at https://wordpress.org/plugins/developers/readme-validator/.",
                    )
                else:
                    for item in result.get("fatal", []):
                        combined.add("BLOCKER", "VALIDATOR-FATAL", str(readme), item, "Fix the fatal error before submission.")
                    for item in result.get("warnings", []):
                        severity = "BLOCKER" if "license field is missing" in item.lower() else "FIX"
                        combined.add(severity, "VALIDATOR-WARNING", str(readme), item, "Resolve the warning.")
                    for item in result.get("notes", []):
                        combined.add("NOTE", "VALIDATOR-NOTE", str(readme), item, "Optional improvement.")
    if temp_dir:
        temp_dir.cleanup()
    combined.dedupe()
    return combined, scopes


def main() -> int:
    configure_stdout()
    parser = argparse.ArgumentParser(description="Run all WordPress plugin preflight checks.")
    parser.add_argument("source", help="Plugin directory, release zip, or SVN checkout.")
    parser.add_argument("--slug", default="", help="Plugin slug.")
    parser.add_argument("--prefix", default="", help="Expected global symbol prefix, 4-5+ letters.")
    parser.add_argument("--plugin-version", default="", help="Version from the main plugin file.")
    parser.add_argument("--online", action="store_true", help="Submit the readme to the official validator and read the current WordPress version.")
    parser.add_argument("--wp-version", default="", help="Current WordPress version, for example 7.2, to check Tested up to offline.")
    parser.add_argument("--json", action="store_true", help="Print JSON.")
    parser.add_argument("--strict", action="store_true", help="Exit 2 when a FIX remains and no BLOCKER exists.")
    args = parser.parse_args()

    source = Path(args.source)
    if not source.exists():
        print(f"error: source not found: {source}", file=sys.stderr)
        return 2
    slug = args.slug or (source.stem if source.suffix.lower() == ".zip" else source.name)
    report, scopes = run(source, slug=slug, prefix=args.prefix, online=args.online, plugin_version=args.plugin_version, wp_version=args.wp_version)
    return emit(report, " ".join(scopes), as_json=args.json, strict=args.strict)


if __name__ == "__main__":
    raise SystemExit(main())
