#!/usr/bin/env python3
"""Scan a WordPress plugin directory or release zip for common review blockers.

Usage:
    python plugin_scan.py path/to/plugin
    python plugin_scan.py path/to/plugin.zip --slug my-plugin --prefix myplg
    python plugin_scan.py path/to/plugin --json --strict

This is a static, heuristic scan. It does not execute the plugin. Use Plugin
Check and a clean WordPress install for runtime evidence.
"""

from __future__ import annotations

import argparse
import re
import shutil
import tempfile
import zipfile
from pathlib import Path
from urllib.parse import urlparse

from _common import (
    Report,
    compact,
    configure_stdout,
    emit,
    find_main_file,
    format_bytes,
    image_size,
    is_semver,
    is_version,
    iter_plugin_files,
    parse_plugin_header,
    parse_readme,
    read_text,
)

DEV_DIRS = {
    ".github",
    ".gitlab",
    ".idea",
    ".vscode",
    "tests",
    "test",
    "docs",
    "demo",
    "demos",
    "examples",
    "node_modules",
    "bower_components",
    "__MACOSX",
}
DEV_FILES = {
    ".travis.yml",
    ".gitlab-ci.yml",
    "gruntfile.js",
    "gulpfile.js",
    "webpack.config.js",
    "rollup.config.js",
    "vite.config.js",
    "phpunit.xml",
    "phpunit.xml.dist",
    "phpcs.xml",
    "phpcs.xml.dist",
    "package-lock.json",
    "yarn.lock",
}
SECRET_FILES = {".env", ".env.local", "auth.json", ".htpasswd"}
ARCHIVE_SUFFIXES = {".zip", ".tar", ".gz", ".rar", ".7z", ".tgz", ".bz2"}
EXECUTABLE_SUFFIXES = {".exe", ".dll", ".so", ".dylib", ".phar", ".bin", ".com", ".bat", ".cmd", ".msi"}
ALLOWED_EXTERNAL = {
    "wordpress.org",
    "www.wordpress.org",
    "developer.wordpress.org",
    "make.wordpress.org",
    "plugins.svn.wordpress.org",
    "wordpress.com",
    "wordpressfoundation.org",
    "gnu.org",
    "www.gnu.org",
    "opensource.org",
    "www.opensource.org",
    "w3.org",
    "www.w3.org",
    "schema.org",
    "example.com",
    "www.example.com",
    "localhost",
    "127.0.0.1",
    "0.0.0.0",
}

PATTERNS = [
    ("PHP-UNFILTERED", r"ALLOW_UNFILTERED_UPLOADS", "BLOCKER", "Remove ALLOW_UNFILTERED_UPLOADS; use wp_handle_upload() and the upload_mimes filter."),
    ("PHP-HEREDOC", r"<<<\s*['\"]?[A-Za-z_]\w*", "BLOCKER", "Replace HEREDOC or NOWDOC with escaped output; code sniffers miss escaping inside them."),
    ("PHP-SHORT-TAG", r"<\?(?!php|=|xml)", "FIX", "Use full '<?php' tags; short tags are not permitted."),
    ("PHP-SHORT-ECHO", r"<\?=", "FIX", "Use '<?php echo ... ?>' so escaping is visible to code sniffers."),
    ("PHP-INI", r"\bini_set\s*\(", "BLOCKER", "Do not change PHP settings globally; scope the change to one operation if it is unavoidable."),
    ("PHP-ERROR-REPORTING", r"\berror_reporting\s*\(", "BLOCKER", "Remove error_reporting() from production plugin code."),
    ("PHP-TIMEZONE", r"\bdate_default_timezone_set\s*\(", "BLOCKER", "Do not change the default timezone; use WordPress date functions."),
    ("PHP-EVAL", r"\beval\s*\(", "BLOCKER", "Remove eval(); it is arbitrary code execution."),
    ("PHP-EXEC", r"\b(?:system|exec|shell_exec|passthru|popen|proc_open)\s*\(", "BLOCKER", "Remove shell execution; use WordPress APIs or a documented safe alternative."),
    ("PHP-DECODE", r"\b(?:base64_decode|gzinflate|gzuncompress|str_rot13)\s*\(", "FIX", "Do not obfuscate or decode executable payloads; ship readable source."),
    ("PHP-UPLOAD", r"\bmove_uploaded_file\s*\(", "FIX", "Use wp_handle_upload() instead of move_uploaded_file()."),
    ("PHP-CURL", r"\bcurl_(?:init|exec|setopt)\s*\(", "FIX", "Use the WordPress HTTP API instead of curl in plugin code."),
    ("PHP-FSOCK", r"\bfsockopen\s*\(", "FIX", "Use the WordPress HTTP API instead of raw sockets."),
    ("PHP-QUERY-POSTS", r"\bquery_posts\s*\(", "FIX", "Use WP_Query instead of query_posts()."),
    ("PHP-PARSE-STR", r"\bparse_str\s*\(\s*[^,)]*\)", "FIX", "Pass the second argument to parse_str() so it does not overwrite local variables."),
    ("PHP-JSON", r"\bjson_encode\s*\(", "NOTE", "Prefer wp_json_encode() for WordPress output."),
    ("PHP-RAND", r"\b(?:mt_)?rand\s*\(", "NOTE", "Prefer wp_rand() for random values."),
    ("PHP-HASH", r"\b(?:md5|sha1)\s*\(", "NOTE", "Do not use md5() or sha1() for passwords or security tokens."),
    ("PHP-UNSERIALIZE", r"\bunserialize\s*\(", "NOTE", "Avoid unserialize() on untrusted data; prefer JSON and explicit validation."),
    ("PHP-EXTRACT", r"\bextract\s*\(", "NOTE", "Avoid extract(); it creates hard-to-review variable scope."),
    ("PHP-REQUEST", r"\$_REQUEST\b", "NOTE", "Prefer $_GET, $_POST, or $_COOKIE and read only the keys you need."),
    ("PHP-ERROR-SUPPRESS", r"@\w+\s*\(", "NOTE", "Do not suppress errors with @; handle the failure explicitly."),
    ("PHP-IFRAME", r"<iframe\b", "FIX", "Do not use iframes for admin screens; use the WordPress APIs."),
    ("PHP-HEADER-LOCATION", r"\bheader\s*\(\s*['\"]Location:", "FIX", "Use wp_safe_redirect() for redirects."),
    ("PHP-FILE-WRITE", r"\bfile_put_contents\s*\(", "NOTE", "Use WP_Filesystem for user-facing file writes where applicable."),
    ("PHP-COOKIE", r"\bsetcookie\s*\(", "NOTE", "Use WordPress cookie APIs and document cookies."),
    ("PHP-SESSION", r"\bsession_start\s*\(", "NOTE", "Avoid PHP sessions; use WordPress options, transients, or user meta."),
    ("PHP-VARDUMP", r"\b(?:var_dump|print_r)\s*\(", "NOTE", "Remove debug output from production code."),
    ("PHP-ERROR-LOG", r"\berror_log\s*\(", "NOTE", "Do not log personal data; check retention and access."),
    ("PHP-CHMOD", r"\b(?:chmod|chown)\s*\(", "NOTE", "Avoid changing file ownership or permissions at runtime."),
    ("PHP-WPDB-INPUT", r"\$wpdb->(?:query|get_var|get_row|get_results|get_col)\s*\([^;]*\$_", "FIX", "Use $wpdb->prepare() for every dynamic query."),
    ("PHP-CUSTOM-UPDATE", r"(?:PucFactory|plugin-update-checker|pre_set_site_transient_update_plugins|site_transient_update_plugins)", "FIX", "Remove custom update checkers; WordPress.org distributes updates for hosted plugins."),
    ("JS-TELEMETRY", r"\b(?:gtag|mixpanel|segment|analytics|telemetry)\b", "FIX", "Remove or document telemetry; require explicit opt-in."),
    ("JS-CDN", r"wp_(?:enqueue|register)_(?:script|style)\s*\([^;]*https?://", "FIX", "Serve JavaScript and CSS locally; third-party CDNs are not permitted except GPL-compatible fonts."),
    ("ADMIN-CREDITS", r"powered\s+by", "NOTE", "Credit links must be optional and off by default."),
    ("LICENSE-GATE", r"\b(?:Freemius|edd_|license_key|is_licensed|premium_only|upgrade_to_unlock)\b", "NOTE", "Review monetization: no locked local code, no license-only service, no third-party update server."),
]


def scan_source(source: Path, slug: str, prefix: str, folder_is_slug: bool = True) -> tuple[Report, str]:
    report = Report("plugin")
    temp_dir = None
    if source.is_file() and source.suffix.lower() == ".zip":
        temp_dir = tempfile.TemporaryDirectory()
        root = Path(temp_dir.name)
        report.extend(scan_zip(source, root))
        plugin_root = detect_plugin_root(root)
        scope = f"Zip: {source}; extracted to a temporary directory."
    elif source.is_dir():
        plugin_root = detect_plugin_root(source)
        scope = f"Directory: {source}."
    else:
        report.add("BLOCKER", "SOURCE", str(source), "Source is not a directory or zip file.", "Pass a plugin directory or a release zip.")
        return report, "Invalid source."

    if not plugin_root.is_dir():
        report.add("BLOCKER", "SOURCE", str(source), "Could not find a plugin root.", "Pass the folder that contains the main plugin PHP file.")
        return report, scope

    main, header = find_main_file(plugin_root)
    if not main:
        report.add(
            "BLOCKER",
            "HEADER-MAIN",
            str(plugin_root),
            "No PHP file with a 'Plugin Name:' header was found.",
            "Add the required plugin header to the main plugin file.",
        )
        return report, scope

    root_mains = []
    for candidate in sorted(plugin_root.glob("*.php")):
        if parse_plugin_header(read_text(candidate)).get("Plugin Name"):
            root_mains.append(candidate)
    if len(root_mains) > 1:
        report.add(
            "FIX",
            "HEADER-MULTIPLE",
            str(plugin_root),
            f"{len(root_mains)} PHP files in the plugin root have a Plugin Name header.",
            "Keep the plugin header in one main file only; add-on entrypoints must not repeat it.",
        )

    files = iter_plugin_files(plugin_root)
    total_size = sum(path.stat().st_size for path in files)
    scope = (
        f"{scope} Root: {plugin_root}; main file: {main.name}; files: {len(files)}; "
        f"uncompressed size: {format_bytes(total_size)}; slug: {slug or 'not supplied'}; "
        f"prefix: {prefix or 'not supplied'}."
    )

    report.extend(check_header(plugin_root, main, header, slug, folder_is_slug))
    report.extend(check_readme(plugin_root, main, header))
    report.extend(check_hygiene(plugin_root, files, total_size))
    report.extend(check_uninstall(plugin_root, files))
    report.extend(check_guards(plugin_root, files, main))
    report.extend(check_prefix(plugin_root, files, prefix))
    report.extend(check_static(plugin_root, files))
    report.extend(check_images(plugin_root, files))

    if temp_dir:
        temp_dir.cleanup()
    return report, scope


def scan_zip(source: Path, destination: Path) -> list:
    from _common import Finding

    findings: list[Finding] = []
    try:
        with zipfile.ZipFile(source) as archive:
            infos = archive.infolist()
            files = [info for info in infos if not info.is_dir()]
            total = sum(info.file_size for info in files)
            if total > 10 * 1024 * 1024:
                findings.append(
                    Finding(
                        "BLOCKER",
                        "ZIP-SIZE",
                        str(source),
                        f"Uncompressed size is {format_bytes(total)}, over the 10 MB submission limit.",
                        "Remove tests, docs, demos, node_modules, unused vendor, and build caches.",
                    )
                )
            if len(files) > 2500:
                findings.append(
                    Finding(
                        "NOTE",
                        "ZIP-FILES",
                        str(source),
                        f"{len(files)} files in the zip.",
                        "Confirm every file is needed at runtime; large file counts slow review.",
                    )
                )
            tops = {info.filename.split("/")[0] for info in files if "/" in info.filename}
            root_files = [info.filename for info in files if "/" not in info.filename]
            if len(tops) > 1:
                findings.append(
                    Finding(
                        "FIX",
                        "ZIP-LAYOUT",
                        str(source),
                        f"Multiple top-level directories: {', '.join(sorted(tops))}.",
                        "Ship one top-level plugin folder that matches the slug.",
                    )
                )
            if root_files:
                findings.append(
                    Finding(
                        "FIX",
                        "ZIP-LAYOUT",
                        str(source),
                        f"{len(root_files)} file(s) are at the zip root.",
                        "Wrap the plugin in a single folder named after the slug so Upload Plugin installs it cleanly.",
                    )
                )
            for info in files:
                name = info.filename
                lower = name.lower()
                if "/.git/" in lower or lower.startswith(".git/"):
                    findings.append(Finding("BLOCKER", "ZIP-VCS", name, "Git metadata is inside the zip.", "Export a clean release, not the repository."))
                if "node_modules/" in lower or "bower_components/" in lower:
                    findings.append(Finding("FIX", "ZIP-DEV", name, "Development dependencies are inside the zip.", "Remove node_modules and bower_components."))
                if lower.endswith(tuple(ARCHIVE_SUFFIXES)):
                    findings.append(Finding("BLOCKER", "ZIP-ARCHIVE", name, "Compressed archive inside the plugin.", "Remove nested archives; SVN stores individual files."))
                if lower.endswith(tuple(EXECUTABLE_SUFFIXES)):
                    findings.append(Finding("BLOCKER", "ZIP-BINARY", name, "Executable or application file inside the plugin.", "Remove it unless it is provably required and documented."))
                if "__macosx/" in lower or lower.endswith(".ds_store"):
                    findings.append(Finding("NOTE", "ZIP-JUNK", name, "macOS metadata file.", "Remove it from the release."))
            for info in files:
                name = info.filename
                target = destination / name
                if not str(target.resolve()).startswith(str(destination.resolve())):
                    findings.append(Finding("BLOCKER", "ZIP-PATH", name, "Zip entry escapes the extraction directory.", "Rebuild the zip with safe relative paths."))
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(info) as handle, target.open("wb") as out:
                    shutil.copyfileobj(handle, out)
    except (OSError, zipfile.BadZipFile) as error:
        findings.append(Finding("BLOCKER", "ZIP-READ", str(source), f"Could not read zip: {error}", "Rebuild the release zip."))
    return findings


def detect_plugin_root(root: Path) -> Path:
    direct = False
    for path in root.glob("*.php"):
        if parse_plugin_header(read_text(path)).get("Plugin Name"):
            direct = True
            break
    if direct:
        return root
    children = [path for path in root.iterdir() if path.is_dir()]
    if len(children) == 1 and find_main_file(children[0])[0]:
        return children[0]
    for child in children:
        if find_main_file(child)[0]:
            return child
    return root


def check_header(root: Path, main: Path, header: dict, slug: str, folder_is_slug: bool = True) -> list:
    from _common import Finding

    findings: list[Finding] = []
    location = str(main.relative_to(root))
    required = {
        "Plugin Name": "BLOCKER",
        "Version": "BLOCKER",
        "License": "BLOCKER",
        "Text Domain": "FIX",
        "Requires at least": "FIX",
        "Requires PHP": "FIX",
    }
    for field, severity in required.items():
        if not header.get(field):
            findings.append(
                Finding(
                    severity,
                    "HEADER-FIELD",
                    location,
                    f"{field} header is missing.",
                    f"Add the {field} header to the main plugin file.",
                )
            )
    plugin_name = header.get("Plugin Name", "")
    if re.search(r"\bwordpress\b", plugin_name, re.I):
        findings.append(
            Finding("BLOCKER", "HEADER-NAME-RESTRICTED", location, f"Plugin Name '{plugin_name}' contains 'WordPress'.", "Remove 'WordPress' from the display name; the official validator treats it as fatal.")
        )
    if re.search(r"\bplugin\b", plugin_name, re.I):
        findings.append(
            Finding("BLOCKER", "HEADER-NAME-RESTRICTED", location, f"Plugin Name '{plugin_name}' contains 'Plugin'.", "Remove 'Plugin' from the display name; the official validator treats it as fatal.")
        )
    version = header.get("Version", "")
    if version and not is_semver(version) and not is_version(version):
        findings.append(
            Finding("FIX", "HEADER-VERSION", location, f"Version '{version}' is not numeric.", "Use a numeric version such as 1.2.3.")
        )
    description = header.get("Description", "")
    if len(description) > 140:
        findings.append(
            Finding("NOTE", "HEADER-DESC", location, f"Description is {len(description)} characters.", "Keep the header description under 140 characters.")
        )
    plugin_uri = header.get("Plugin URI", "")
    if "wordpress.org" in plugin_uri:
        findings.append(
            Finding("FIX", "HEADER-URI", location, "Plugin URI points to WordPress.org.", "Use a unique URL for this plugin, preferably on your own site.")
        )
    update_uri = header.get("Update URI", "")
    if update_uri:
        findings.append(
            Finding(
                "NOTE",
                "HEADER-UPDATE-URI",
                location,
                f"Update URI is set to {update_uri}.",
                "Confirm this is not a custom update checker; WordPress.org must distribute updates for hosted plugins.",
            )
        )
    requires_plugins = header.get("Requires Plugins", "")
    if "/" in requires_plugins:
        findings.append(
            Finding("FIX", "HEADER-REQUIRES", location, f"Requires Plugins is '{requires_plugins}'.", "Use WordPress.org slugs, not file paths.")
        )
    if slug:
        if folder_is_slug and main.parent.name != slug:
            findings.append(
                Finding("FIX", "HEADER-SLUG", location, f"Plugin folder is '{main.parent.name}', slug is '{slug}'.", "Keep the plugin folder, main file, and slug aligned.")
            )
        if main.name != f"{slug}.php":
            findings.append(
                Finding("BLOCKER", "HEADER-MAIN", location, f"Main file is '{main.name}', expected '{slug}.php'.", "Rename the main plugin file to match the slug.")
            )
        text_domain = header.get("Text Domain", "")
        if text_domain and text_domain != slug:
            findings.append(
                Finding("FIX", "HEADER-I18N", location, f"Text Domain '{text_domain}' does not match slug '{slug}'.", "Set Text Domain to the slug, lowercase with dashes.")
            )
    return findings


def check_readme(root: Path, main: Path, header: dict) -> list:
    from _common import Finding

    findings: list[Finding] = []
    readme = root / "readme.txt"
    if not readme.is_file():
        findings.append(
            Finding("BLOCKER", "README-MISSING", "readme.txt", "readme.txt is missing.", "Ship a readme.txt in the plugin root and in trunk.")
        )
        if (root / "readme.md").is_file():
            findings.append(
                Finding("FIX", "README-MD", "readme.md", "Only readme.md was found.", "Add readme.txt; readme.md has lower priority and the review may require txt.")
            )
        return findings
    text = read_text(readme)
    parsed = parse_readme(text)
    fields = parsed["fields"]
    version = header.get("Version", "")
    header_name = header.get("Plugin Name", "")
    readme_name = parsed["name"]
    if header_name and readme_name and header_name != readme_name:
        findings.append(
            Finding("FIX", "README-NAME", "readme.txt", f"Readme name '{readme_name}' does not match header name '{header_name}'.", "Use the same display name in both places.")
        )
    stable = fields.get("Stable tag", "")
    if stable and version and stable != version:
        findings.append(
            Finding("BLOCKER", "README-STABLE", "readme.txt", f"Stable tag '{stable}' does not match Version '{version}'.", "Synchronize the readme Stable tag and the main file Version.")
        )
    header_license = header.get("License", "")
    readme_license = fields.get("License", "")
    if header_license and readme_license and header_license != readme_license:
        findings.append(
            Finding("BLOCKER", "README-LICENSE", "readme.txt", f"Header license '{header_license}' differs from readme license '{readme_license}'.", "Declare the same license in both places.")
        )
    if len(text.encode("utf-8")) > 10000:
        findings.append(
            Finding("FIX", "README-SIZE", "readme.txt", f"Readme is {len(text.encode('utf-8'))} bytes.", "Keep the readme below 10k; move old changelog entries to changelog.txt.")
        )
    return findings


def check_hygiene(root: Path, files: list[Path], total_size: int) -> list:
    from _common import Finding

    findings: list[Finding] = []
    if total_size > 10 * 1024 * 1024:
        findings.append(
            Finding("BLOCKER", "PLUGIN-SIZE", str(root), f"Uncompressed size is {format_bytes(total_size)}.", "Remove development files to get under 10 MB.")
        )
    has_vendor = any("vendor" in path.relative_to(root).parts and path.suffix == ".php" for path in files)
    if has_vendor and not (root / "composer.json").is_file():
        findings.append(
            Finding("FIX", "PLUGIN-COMPOSER", "composer.json", "A vendor folder exists but composer.json is missing.", "Include composer.json so others can review and rebuild the dependencies.")
        )
    if (root / "readme.md").is_file():
        findings.append(
            Finding("NOTE", "PLUGIN-README-MD", "readme.md", "readme.md is present alongside readme.txt.", "Keep it only if it adds value; readme.txt is the file the directory reads.")
        )
    license_files = ("LICENSE", "LICENSE.txt", "license.txt", "COPYING", "COPYING.txt")
    if not any((root / name).is_file() for name in license_files):
        findings.append(
            Finding("FIX", "PLUGIN-LICENSE", str(root), "No LICENSE or COPYING file found.", "Include the license text and keep the header and readme in sync.")
        )
    for path in files:
        rel = path.relative_to(root)
        lower = rel.as_posix().lower()
        parts = set(rel.parts)
        if parts & DEV_DIRS:
            findings.append(
                Finding("FIX", "PLUGIN-DEV", str(rel), "Development, test, demo, or dependency folder in the release.", "Remove it from the release zip.")
            )
        if path.name.lower() in DEV_FILES:
            findings.append(
                Finding("NOTE", "PLUGIN-DEV-FILE", str(rel), "Development configuration file in the release.", "Remove it unless reviewers need it to build the plugin.")
            )
        if path.name.lower() in SECRET_FILES:
            findings.append(
                Finding("BLOCKER", "PLUGIN-SECRET", str(rel), "Environment or secret file in the release.", "Remove it and rotate any exposed credentials.")
            )
        if path.name.lower().endswith((".log", "error_log")):
            findings.append(
                Finding("FIX", "PLUGIN-LOG", str(rel), "Log file in the release.", "Remove logs; they can contain personal data.")
            )
        if path.suffix.lower() in ARCHIVE_SUFFIXES:
            findings.append(
                Finding("BLOCKER", "PLUGIN-ARCHIVE", str(rel), "Compressed archive in the plugin.", "Remove nested archives.")
            )
        if path.suffix.lower() in EXECUTABLE_SUFFIXES:
            findings.append(
                Finding("BLOCKER", "PLUGIN-BINARY", str(rel), "Executable or application file in the plugin.", "Remove it unless it is provably required and documented.")
            )
        if path.suffix.lower() in {".sql", ".sqlite", ".db"}:
            findings.append(
                Finding("NOTE", "PLUGIN-DATA", str(rel), "Database dump or local database in the plugin.", "Remove it; it may contain personal data.")
            )
        if lower.endswith(".min.js"):
            source_name = path.name[: -len(".min.js")] + ".js"
            if not (path.parent / source_name).is_file():
                findings.append(
                    Finding("FIX", "PLUGIN-MINIFIED", str(rel), "Minified JavaScript has no readable source next to it.", "Include the unminified source or link to it in the readme.")
                )
        if lower.endswith(".min.css"):
            source_name = path.name[: -len(".min.css")] + ".css"
            if not (path.parent / source_name).is_file():
                findings.append(
                    Finding("FIX", "PLUGIN-MINIFIED", str(rel), "Minified CSS has no readable source next to it.", "Include the unminified source or link to it in the readme.")
                )
    if (root / "trunk").exists() or (root / "tags").exists():
        findings.append(
            Finding("FIX", "PLUGIN-SVN", str(root), "SVN folders are inside the plugin source.", "Scan trunk/ for the release, not the SVN checkout root.")
        )
    if (root / "assets").exists():
        findings.append(
            Finding("NOTE", "PLUGIN-ASSETS", "assets", "An assets folder is inside the plugin.", "SVN assets belong in the top-level /assets, not in the installable plugin.")
        )
    return findings


def check_uninstall(root: Path, files: list[Path]) -> list:
    from _common import Finding

    findings: list[Finding] = []
    uninstall = root / "uninstall.php"
    if uninstall.is_file():
        text = read_text(uninstall)
        if "WP_UNINSTALL_PLUGIN" not in text:
            findings.append(
                Finding("BLOCKER", "UNINSTALL-GUARD", "uninstall.php", "uninstall.php does not check WP_UNINSTALL_PLUGIN.", "Guard it with defined( 'WP_UNINSTALL_PLUGIN' ) before deleting data.")
            )
        if not re.search(r"\b(?:delete_option|delete_site_option|drop_table|delete_metadata|delete_user_meta|wp_delete_post)\b", text):
            findings.append(
                Finding("NOTE", "UNINSTALL-DATA", "uninstall.php", "uninstall.php exists but no data cleanup call was found.", "Remove options, tables, and personal data on uninstall, or document why not.")
            )
    else:
        findings.append(
            Finding("NOTE", "UNINSTALL-MISSING", str(root), "No uninstall.php found.", "Add uninstall cleanup if the plugin stores options, tables, or personal data.")
        )
    return findings


def check_guards(root: Path, files: list[Path], main: Path) -> list:
    from _common import Finding

    findings: list[Finding] = []
    executable = re.compile(
        r"^(?!\s*(?:\*|//|/\*|#))\s*(?:\$|echo\b|print\b|require(?:_once)?\b|include(?:_once)?\b|add_action\b|add_filter\b|new\s+\w|wp_\w+\s*\()",
        re.M,
    )
    for path in files:
        if path.suffix.lower() != ".php" or "vendor" in path.relative_to(root).parts:
            continue
        text = read_text(path)
        rel = str(path.relative_to(root))
        if "ABSPATH" in text or "WP_UNINSTALL_PLUGIN" in text:
            continue
        if path == main:
            findings.append(
                Finding("NOTE", "GUARD-MAIN", rel, "Main plugin file has no ABSPATH guard.", "Add an ABSPATH guard for defense in depth; WordPress loads this file directly.")
            )
        elif executable.search(text):
            findings.append(
                Finding("FIX", "GUARD-FILE", rel, "Executable PHP file has no ABSPATH guard.", "Add 'if ( ! defined( 'ABSPATH' ) ) { exit; }' before executable code.")
            )
    return findings


def check_prefix(root: Path, files: list[Path], prefix: str) -> list:
    from _common import Finding

    findings: list[Finding] = []
    if not prefix:
        findings.append(
            Finding("NOTE", "PREFIX-SKIP", str(root), "Prefix check skipped.", "Pass --prefix with the plugin's 4-5 letter prefix to check global symbols.")
        )
        return findings
    lowered = prefix.lower()
    patterns = [
        (re.compile(r"^function\s+([A-Za-z_]\w*)", re.M), "function"),
        (re.compile(r"^(?:final\s+|abstract\s+)?class\s+([A-Za-z_]\w*)", re.M), "class"),
        (re.compile(r"^(?:final\s+)?(?:interface|trait)\s+([A-Za-z_]\w*)", re.M), "type"),
        (re.compile(r"^\s*define\s*\(\s*['\"]([A-Za-z_]\w*)['\"]", re.M), "constant"),
    ]
    for path in files:
        if path.suffix.lower() != ".php" or "vendor" in path.relative_to(root).parts:
            continue
        text = read_text(path)
        if re.search(r"^\s*namespace\s+", text, re.M):
            continue
        rel = str(path.relative_to(root))
        seen = set()
        for pattern, kind in patterns:
            for match in pattern.finditer(text):
                name = match.group(1)
                if name.lower().startswith(lowered):
                    continue
                if kind == "function" and name.lower() in {"__construct", "__destruct"}:
                    continue
                key = (kind, name)
                if key in seen:
                    continue
                seen.add(key)
                line = text[: match.start()].count("\n") + 1
                findings.append(
                    Finding(
                        "FIX",
                        "PREFIX-GLOBAL",
                        f"{rel}:{line}",
                        f"Global {kind} '{name}' does not start with prefix '{prefix}'.",
                        f"Prefix the {kind} or move it into a namespace or class.",
                    )
                )
    return findings


def check_static(root: Path, files: list[Path]) -> list:
    from _common import Finding

    findings: list[Finding] = []
    external: dict[str, tuple[str, int]] = {}
    url_pattern = re.compile(r"https?://[^\s'\"<>)]+")
    for path in files:
        if path.suffix.lower() not in {".php", ".inc", ".phtml", ".js", ".mjs", ".cjs", ".css", ".html", ".htm"}:
            continue
        if "vendor" in path.relative_to(root).parts:
            continue
        if path.name.lower().endswith((".min.js", ".min.css")):
            continue
        try:
            if path.stat().st_size > 2 * 1024 * 1024:
                continue
            text = read_text(path)
        except OSError:
            continue
        rel = str(path.relative_to(root))
        for rule, pattern, severity, fix in PATTERNS:
            match = re.search(pattern, text, re.I)
            if not match:
                continue
            line = text[: match.start()].count("\n") + 1
            findings.append(
                Finding(
                    severity,
                    rule,
                    f"{rel}:{line}",
                    compact(match.group(0), 160),
                    fix,
                )
            )
        for match in url_pattern.finditer(text):
            parsed = urlparse(match.group(0))
            host = parsed.netloc.lower().split("@")[-1].split(":")[0]
            if not host or host in ALLOWED_EXTERNAL or host.endswith(".wordpress.org"):
                continue
            line = text[: match.start()].count("\n") + 1
            external.setdefault(host, (rel, line))
    for host, (rel, line) in sorted(external.items())[:40]:
        findings.append(
            Finding(
                "NOTE",
                "EXTERNAL-URL",
                f"{rel}:{line}",
                f"External host '{host}' appears in the plugin.",
                "Confirm the call is opt-in, documented in the readme with terms and privacy policy, and does not load executable code.",
            )
        )
    return findings


def check_images(root: Path, files: list[Path]) -> list:
    from _common import Finding

    findings: list[Finding] = []
    for path in files:
        name = path.name.lower()
        rel = str(path.relative_to(root))
        size = path.stat().st_size
        if name.startswith("banner-"):
            expected = None
            if "772x250" in name:
                expected = (772, 250)
            elif "1544x500" in name:
                expected = (1544, 500)
            if expected:
                actual = image_size(path)
                if actual and actual != expected:
                    findings.append(
                        Finding("BLOCKER", "ASSET-BANNER", rel, f"Banner is {actual[0]}x{actual[1]}, expected {expected[0]}x{expected[1]}.", "Export the exact dimensions; do not rename a differently sized image.")
                    )
                if size > 4 * 1024 * 1024:
                    findings.append(Finding("FIX", "ASSET-SIZE", rel, f"Banner is {format_bytes(size)}.", "Keep banners under 4 MB."))
            else:
                findings.append(Finding("NOTE", "ASSET-NAME", rel, "Banner filename does not contain a known dimension.", "Use banner-772x250 or banner-1544x500."))
        elif name.startswith("icon-"):
            expected = (128, 128) if "128x128" in name else (256, 256) if "256x256" in name else None
            if expected:
                actual = image_size(path)
                if actual and actual != expected:
                    findings.append(Finding("BLOCKER", "ASSET-ICON", rel, f"Icon is {actual[0]}x{actual[1]}, expected {expected[0]}x{expected[1]}.", "Export the exact dimensions."))
                if size > 1024 * 1024:
                    findings.append(Finding("FIX", "ASSET-SIZE", rel, f"Icon is {format_bytes(size)}.", "Keep icons under 1 MB."))
        elif name.startswith("screenshot-"):
            if path.name != path.name.lower():
                findings.append(Finding("FIX", "ASSET-CASE", rel, "Screenshot filename is not lowercase.", "Use lowercase screenshot-N.png or screenshot-N.jpg."))
            if size > 10 * 1024 * 1024:
                findings.append(Finding("FIX", "ASSET-SIZE", rel, f"Screenshot is {format_bytes(size)}.", "Keep screenshots under 10 MB."))
    return findings


def main() -> int:
    configure_stdout()
    parser = argparse.ArgumentParser(description="Scan a WordPress plugin directory or release zip.")
    parser.add_argument("source", help="Plugin directory or release zip.")
    parser.add_argument("--slug", default="", help="Plugin slug.")
    parser.add_argument("--prefix", default="", help="Expected global symbol prefix, 4-5+ letters.")
    parser.add_argument("--json", action="store_true", help="Print JSON.")
    parser.add_argument("--strict", action="store_true", help="Exit 2 when a FIX remains and no BLOCKER exists.")
    args = parser.parse_args()

    source = Path(args.source)
    slug = args.slug or (source.stem if source.suffix.lower() == ".zip" else source.name)
    report, scope = scan_source(source, slug=slug, prefix=args.prefix)
    return emit(report, scope, as_json=args.json, strict=args.strict)


if __name__ == "__main__":
    raise SystemExit(main())
