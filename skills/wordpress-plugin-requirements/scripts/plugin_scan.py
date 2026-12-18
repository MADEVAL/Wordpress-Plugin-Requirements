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
    CORE_LIBRARY_FILES,
    OFFLOADING_HOSTS,
    RESERVED_SLUGS,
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
    discouraged_domain,
    slugify,
    trademark_hit,
    GPL_COMPATIBLE,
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
    # Plugin Check plugin_repo parity and the reviewer checklist (checked 2026-12-11).
    ("PHP-WP-LOAD", r"(?:require|include)(?:_once)?\s*\(?[^;\n]*\bwp-(?:load|config|blog-header|settings)\.php", "BLOCKER", "Do not load wp-load.php, wp-config.php, or wp-blog-header.php directly; hook into WordPress, or use admin-ajax.php, admin-post.php, or the REST API."),
    ("PHP-UPDATE-ROUTINE", r"\bauto_update_plugin\b|pre_set_site_transient_update_\w+|_site_transient_update_\w+", "BLOCKER", "Do not alter WordPress update routines or force auto-updates; WordPress.org distributes updates."),
    ("PHP-UPDATER-LIB", r"WP_GitHub_Updater|WPGitHubUpdater|YahnisElsts\\+PluginUpdateChecker|PucFactory::buildUpdateChecker|'plugin-update-checker'|\bclass\s+[A-Z_]+_Plugin_Updater\b", "BLOCKER", "Remove the third-party updater; hosted plugins update only from WordPress.org."),
    ("PHP-OBFUSCATED", r"<\?php @Zend;|This file was encoded by|sourceguardian\.com|function_exists\('sg_load'\)|\$__x=|ionCube|eval\(function\(p,a,c,k,e,[dr]\)", "BLOCKER", "Ship readable source; Zend Guard, ionCube, SourceGuardian, and p.a.c.k.e.r output are rejected under G4."),
    ("PHP-CREATE-FUNCTION", r"\bcreate_function\s*\(", "BLOCKER", "Remove create_function(); it is eval() in disguise and removed in PHP 8."),
    ("PHP-BACKTICK", r"(?<![\w'\"\\])`[^`\n]*\$[^`\n]*`(?=\s*;)", "BLOCKER", "Remove the backtick shell operator; it executes shell commands."),
    ("PHP-GOTO", r"^\s*goto\s+\w+\s*;", "FIX", "Remove goto; Plugin Check reports it as an error."),
    ("PHP-DL", r"(?<![\w>$])dl\s*\(", "BLOCKER", "Do not load PHP extensions at runtime."),
    ("PHP-INI-ALTER", r"\bini_alter\s*\(|\bset_time_limit\s*\(", "FIX", "Do not change PHP limits globally; scope the change to the exact operation or remove it."),
    ("PHP-DISPLAY-ERRORS", r"['\"]display_errors['\"]", "BLOCKER", "Do not change display_errors in plugin code."),
    ("PHP-PRIVATE-CORE", r"\b(?:_cleanup_header_comment|_get_plugin_data_markup_translate|_transition_post_status|_wp_post_revision_fields|do_shortcode_tag|get_post_type_labels|wp_get_sidebars_widgets|wp_get_widget_defaults)\s*\(", "FIX", "Do not call private or internal core functions; use the public API."),
    ("PHP-LOCALHOST", r"(?:https?:)?//(?:localhost|127\.0\.0\.1|[\w.-]+\.local(?:host)?)/", "BLOCKER", "Remove localhost, 127.0.0.1, and *.local URLs; Plugin Check reports them as errors."),
    ("PHP-SHORT-URL", r"https?://(?:[^/\s'\"]+\.)?(?:adf\.ly|bit\.do|bit\.ly|clck\.ru|cutt\.ly|df\.ly|goo\.gl|is\.gd|lc\.chat|ow\.ly|polr\.me|rb\.gy|s2r\.co|short\.link|shorturl\.at|soo\.gd|tiny\.cc|tinyurl\.com|v\.gd)\b", "FIX", "Use the full URL; URL shorteners are not permitted."),
    ("PHP-REVIEW-5STAR", r"(?:wordpress|wp)\.org/[^\s'\"]*reviews/\?filter=5", "FIX", "Link to the plain reviews page; linking directly to 5-star reviews is not allowed."),
    ("PHP-AI-KEY", r"get_(?:site_|network_)?options?\s*\([^)]*connectors_ai_\w+_api_key", "BLOCKER", "Do not read WordPress AI Connector API keys from options; use the WordPress AI Client."),
    ("PHP-AI-PROVIDER", r"api\.openai\.com|api\.anthropic\.com", "NOTE", "Document the AI service in the readme with terms and privacy links; consider the WordPress AI Client."),
    ("PHP-WP-REDIRECT", r"\bwp_redirect\s*\(", "NOTE", "Use wp_safe_redirect() unless the redirect target is deliberately external and validated."),
    ("PHP-JSON-UNESCAPED", r"\b(?:wp_)?json_encode\s*\([^;]*JSON_UNESCAPED_(?:SLASHES|UNICODE)", "FIX", "Do not pass flags that disable escaping when the JSON is echoed into a page."),
    ("PHP-RAW-SCRIPT", r"<script\b[^>]*\bsrc\s*=|<link\b[^>]*rel\s*=\s*['\"]?stylesheet", "FIX", "Use wp_register_script()/wp_enqueue_script() or wp_enqueue_style(); do not hard-code script or style tags."),
    ("PHP-INLINE-SCRIPT", r"echo\s*['\"]\s*<script\b|\?>\s*<script\b(?![^>]*\bsrc)", "NOTE", "Prefer wp_add_inline_script() or wp_print_inline_script_tag() for inline JavaScript."),
    ("PHP-OFFLOAD", r"wp_(?:register|enqueue)_(?:script|style)\s*\([^;]*(?:code\.jquery\.com|cdn\.jsdelivr\.net|unpkg\.com|ajax\.googleapis\.com|bootstrapcdn|cdnjs\.cloudflare\.com|kit\.fontawesome|use\.fontawesome|cdn\.datatables\.net|raw\.githubusercontent\.com|amazonaws\.com|tiny\.cloud)", "BLOCKER", "Bundle the file locally or use the core copy; offloading JavaScript or CSS to a CDN is not permitted."),
    ("PHP-PLUGIN-DIR-WRITE", r"\b(?:file_put_contents|fopen|fwrite|fputs|touch|copy|rename|move_dir|copy_dir|unzip_file|mkdir)\s*\([^;]*(?:plugin_dir_path|WP_PLUGIN_DIR|__DIR__|dirname\s*\(\s*__FILE__)", "FIX", "Do not write into the plugin folder; it is deleted on update. Use wp_upload_dir() or the database."),
    ("PHP-ACTIVATE-OTHERS", r"\b(?:activate_plugins?|deactivate_plugins)\s*\(", "FIX", "Do not change other plugins' activation state; use the Requires Plugins header. Deactivating your own plugin when a dependency is missing is allowed."),
    ("PHP-SETTING-NO-SANITIZE", r"\bregister_setting\s*\(\s*[^,()]+,\s*[^,()]+\s*\)", "FIX", "Pass a sanitize_callback (or an args array with sanitize_callback) to register_setting()."),
    ("PHP-OPTION-RAW-INPUT", r"\bupdate_(?:option|site_option|post_meta|user_meta|term_meta)\s*\([^;]*\$_(?:POST|GET|REQUEST)\[", "BLOCKER", "Sanitize and validate before saving; never store raw request data."),
    ("PHP-MENU-EXTERNAL", r"\badd_menu_page\s*\([^;]*['\"]https?://", "FIX", "Do not use external URLs as top-level admin menu items."),
    ("PHP-MENU-SLUG-FILE", r"\badd_(?:sub)?menu_page\s*\([^;]*,\s*__FILE__\s*[,)]", "FIX", "Use a unique string as the menu slug, not __FILE__."),
    ("PHP-MENU-RASTER-ICON", r"\badd_menu_page\s*\([^;]*\.(?:png|jpe?g|gif|webp|bmp)['\"]", "NOTE", "Use a Dashicon or an SVG data URI so the menu icon follows admin color schemes."),
    ("PHP-I18N-VAR-DOMAIN", r"\b(?:__|_e|_x|_ex|_n|_nx|esc_html__|esc_html_e|esc_html_x|esc_attr__|esc_attr_e|esc_attr_x)\s*\([^;]*,\s*\$\w+\s*\)", "FIX", "Use a literal text domain equal to the slug; the translation parser cannot read variables."),
    ("PHP-I18N-VAR-TEXT", r"\b(?:__|_e|esc_html__|esc_html_e|esc_attr__|esc_attr_e)\s*\(\s*\$\w+", "FIX", "Translate literal strings and use placeholders with printf()/sprintf() for dynamic values."),
    ("PHP-I18N-NO-DOMAIN", r"\b(?:__|_e|esc_html__|esc_html_e|esc_attr__|esc_attr_e)\s*\(\s*'[^']*'\s*\)", "FIX", "Pass the text domain (the slug) to every gettext call."),
    ("PHP-TEXTDOMAIN-LOAD", r"\bload_plugin_textdomain\s*\(", "FIX", "Remove load_plugin_textdomain() from a WordPress.org plugin; language packs load automatically. Omit Domain Path and bundled translation files."),
    ("PHP-ADMIN-NOTICE-SCOPE", r"add_action\s*\(\s*['\"]admin_notices['\"]", "NOTE", "Audit admin_notices: render only on plugin screens, check capability, keep dismissible and self-resolving; site-wide notices trigger G11."),
    ("PHP-ADMIN-DASHBOARD-WIDGET", r"\bwp_add_dashboard_widget\s*\(", "NOTE", "Dashboard widgets must be opt-in and off by default, informational, and non-promotional; default-on widgets trigger G11."),
    ("PHP-DATE", r"(?<![\w>$:])date\s*\(", "NOTE", "Use gmdate() or wp_date(); date() is affected by runtime timezone changes."),
    ("PHP-ALT-FUNC", r"\b(?:strip_tags|parse_url|unlink|rmdir|is_writable|is_writeable|fopen|fclose|fread|fwrite|file_get_contents\s*\(\s*['\"]https?:)\s*\(", "NOTE", "Prefer wp_strip_all_tags(), wp_parse_url(), wp_delete_file(), WP_Filesystem, or the HTTP API; Plugin Check reports alternative functions."),
    ("PHP-NONCE-ONLY", r"\bcheck_admin_referer\s*\(", "NOTE", "A nonce is not authorization; pair it with current_user_can()."),
    ("PHP-AJAX-NOPRIV", r"add_action\s*\(\s*['\"]wp_ajax_nopriv_", "NOTE", "Unauthenticated AJAX handler: verify a nonce, validate input, and rate-limit or document why it is public."),
    ("PHP-UNMAINTAINED-LIB", r"\btimthumb\b|Titan Framework|TitanFramework|csstidy|class\.csstidy|magnific-popup", "FIX", "Replace the unmaintained library; reviewers reject TimThumb, Titan Framework, CSSTidy, and similar."),
    ("PHP-ADS", r"googlesyndication\.com|adsbygoogle|doubleclick\.net", "BLOCKER", "Third-party ads track users and are not permitted in plugins."),
    ("PHP-THEME-INSTALL", r"\b(?:Theme_Upgrader|Plugin_Upgrader)\b", "FIX", "Do not install themes or plugins; require them and let the user install them."),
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
    report.extend(check_file_types(plugin_root))
    report.extend(check_blocks(plugin_root, files))
    report.extend(check_uninstall(plugin_root, files))
    report.extend(check_guards(plugin_root, files, main))
    report.extend(check_prefix(plugin_root, files, prefix))
    report.extend(check_data_prefix(plugin_root, files, prefix))
    report.extend(check_static(plugin_root, files))
    report.extend(check_declared_urls(plugin_root, files, slug))
    report.extend(check_bundled_libraries(plugin_root, files))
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
    # The upload form refuses a missing name, description, version, or license.
    required = {
        "Plugin Name": ("BLOCKER", "The upload form rejects a plugin with no name."),
        "Description": ("BLOCKER", "The upload form rejects a plugin with no Description header."),
        "Version": ("BLOCKER", "The upload form rejects a plugin with no Version header."),
        "License": ("BLOCKER", "The upload form and Plugin Check reject a plugin with no license."),
        "Requires at least": ("FIX", "Since WordPress 5.8 the requirement is read from the main file."),
        "Requires PHP": ("FIX", "Since WordPress 5.8 the requirement is read from the main file."),
        "Text Domain": ("NOTE", "Optional since WordPress 4.6, but it must equal the slug when present."),
    }
    for field, (severity, why) in required.items():
        if not header.get(field):
            findings.append(Finding(severity, "HEADER-FIELD", location, f"{field} header is missing. {why}", f"Add '{field}:' to the header comment in the main plugin file."))

    plugin_name = header.get("Plugin Name", "")
    if plugin_name:
        if plugin_name in {"Plugin Name", "My Basics Plugin", "YOUR PLUGIN NAME"}:
            findings.append(Finding("BLOCKER", "HEADER-NAME-DEFAULT", location, f"Plugin Name is the template value '{plugin_name}'.", "Set the real display name in the main file and the readme."))
        if not slugify(plugin_name):
            findings.append(Finding("BLOCKER", "HEADER-NAME-CHARS", location, f"Plugin Name '{plugin_name}' produces no slug.", "The upload form needs Latin letters (A-z), numbers, spaces, or hyphens in the name; change it in the main file and the readme."))
        elif re.search(r"[^A-Za-z0-9 \-]", plugin_name):
            findings.append(Finding("NOTE", "HEADER-NAME-CHARS", location, f"Plugin Name '{plugin_name}' contains characters outside A-z, 0-9, spaces, and hyphens; the slug would be '{slugify(plugin_name)}'.", "Confirm the generated slug is the one you want; it cannot change after approval."))
        if len(re.findall(r"[A-Za-z0-9]", plugin_name)) < 5:
            findings.append(Finding("BLOCKER", "HEADER-NAME-SHORT", location, f"Plugin Name '{plugin_name}' has fewer than 5 Latin letters or digits.", "Use a longer, descriptive name; the slug is generated from it."))
        if re.search(r"\bwordpress\b", plugin_name, re.I):
            findings.append(Finding("BLOCKER", "HEADER-NAME-RESTRICTED", location, f"Plugin Name '{plugin_name}' contains 'WordPress'.", "Remove 'WordPress' from the display name; the official validator treats it as fatal."))
        if re.search(r"\bplugin\b", plugin_name, re.I):
            findings.append(Finding("BLOCKER", "HEADER-NAME-RESTRICTED", location, f"Plugin Name '{plugin_name}' contains 'Plugin'.", "Remove 'Plugin' from the display name; the official validator treats it as fatal."))
        findings.extend(trademark_findings(slugify(plugin_name), location, "Plugin Name", plugin_name))

    version = header.get("Version", "")
    if version and re.search(r"[^\d.]", version):
        findings.append(Finding("BLOCKER", "HEADER-VERSION", location, f"Version '{version}' contains characters other than digits and periods.", "The upload form only accepts digits and periods, for example 1.2.3."))
    elif version and not is_version(version):
        findings.append(Finding("FIX", "HEADER-VERSION", location, f"Version '{version}' is not a clean numeric version.", "Use a version such as 1.2.3 that compares correctly with version_compare()."))

    description = header.get("Description", "")
    if len(description) > 140:
        findings.append(Finding("NOTE", "HEADER-DESC", location, f"Description is {len(description)} characters.", "Keep the header description under 140 characters."))
    if any(text in description for text in ("This is a short description of what the plugin does", "Here is a short description of the plugin", "Handle the basics with this plugin")):
        findings.append(Finding("BLOCKER", "HEADER-DESC-DEFAULT", location, "Description is template text.", "Describe what this plugin does."))

    plugin_uri = header.get("Plugin URI", "")
    author_uri = header.get("Author URI", "")
    if plugin_uri and re.search(r"(?:^|//|\.)(?:wordpress\.org|w\.org)(?:/|$)", plugin_uri, re.I):
        findings.append(Finding("FIX", "HEADER-URI", location, f"Plugin URI '{plugin_uri}' points to WordPress.org.", "Use a unique URL for this plugin, preferably on your own site."))
    if plugin_uri and author_uri and plugin_uri.rstrip("/").lower() == author_uri.rstrip("/").lower():
        findings.append(Finding("BLOCKER", "HEADER-URI-SAME", location, "Plugin URI and Author URI are the same.", "The upload form rejects identical URIs; point Plugin URI to a page about this plugin and Author URI to the author."))
    for field, value in (("Plugin URI", plugin_uri), ("Author URI", author_uri)):
        domain = discouraged_domain(value) if value else ""
        if domain:
            findings.append(Finding("BLOCKER", "HEADER-URI-PLACEHOLDER", location, f"{field} uses the placeholder domain '{domain}'.", f"Use a real URL in {field} or remove the header."))
        elif value and not re.match(r"^https?://[^\s/]+\.[^\s]+", value):
            findings.append(Finding("FIX", "HEADER-URI-INVALID", location, f"{field} '{value}' is not a valid URL.", f"Use an absolute https:// URL in {field}."))

    network = header.get("Network", "")
    if network and network.lower() != "true":
        findings.append(Finding("FIX", "HEADER-NETWORK", location, f"Network is '{network}'.", "Network can only be 'true'; remove the header when the plugin is not network-only."))

    requires_wp = header.get("Requires at least", "")
    if requires_wp and not re.fullmatch(r"\d+\.\d(?:\.\d+)?", requires_wp):
        findings.append(Finding("FIX", "HEADER-REQUIRES-WP", location, f"Requires at least is '{requires_wp}'.", "Use a WordPress version such as 6.4 or 6.4.1, numbers only."))
    requires_php = header.get("Requires PHP", "")
    if requires_php and not re.fullmatch(r"\d+(?:\.\d+){1,2}", requires_php):
        findings.append(Finding("FIX", "HEADER-REQUIRES-PHP", location, f"Requires PHP is '{requires_php}'.", "Use a PHP version such as 7.4 or 8.1, numbers only."))
    if header.get("Tested up to"):
        findings.append(Finding("FIX", "HEADER-TESTED", location, "The main file declares 'Tested up to'.", "Remove 'Tested up to' from the PHP header; Plugin Check requires it only in readme.txt."))

    license_value = header.get("License", "")
    if license_value and not GPL_COMPATIBLE.search(license_value):
        findings.append(Finding("BLOCKER", "HEADER-LICENSE", location, f"License '{license_value}' is not recognized as GPL-compatible.", "Declare 'GPLv2 or later' (or another GPL-compatible SPDX identifier) in the header and the readme."))

    text_domain = header.get("Text Domain", "")
    if text_domain and not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", text_domain):
        findings.append(Finding("FIX", "HEADER-I18N", location, f"Text Domain '{text_domain}' has invalid characters.", "Use lowercase letters, numbers, and hyphens only, equal to the slug."))
    domain_path = header.get("Domain Path", "")
    if domain_path:
        if not domain_path.startswith("/"):
            findings.append(Finding("FIX", "HEADER-DOMAIN-PATH", location, f"Domain Path '{domain_path}' does not start with '/'.", "Write it as /languages, or omit it for WordPress.org plugins."))
        elif not (root / domain_path.strip("/")).is_dir():
            findings.append(Finding("FIX", "HEADER-DOMAIN-PATH", location, f"Domain Path '{domain_path}' does not exist.", "Point it to an existing folder, or omit it; language packs come from translate.wordpress.org."))

    update_uri = header.get("Update URI", "")
    if update_uri:
        own = re.match(r"^(?:https?://)?(?:wordpress\.org|w\.org)/plugins?/([^/]+)/?$", update_uri, re.I)
        if not (own and slug and own.group(1) == slug):
            findings.append(Finding("BLOCKER", "HEADER-UPDATE-URI", location, f"Update URI is set to '{update_uri}'.", "Remove the Update URI header; Plugin Check treats it as a custom updater in a WordPress.org plugin."))

    requires_plugins = header.get("Requires Plugins", "")
    if requires_plugins:
        for item in [part.strip() for part in requires_plugins.split(",")]:
            if not item:
                findings.append(Finding("FIX", "HEADER-REQUIRES", location, "Requires Plugins contains an empty entry.", "Remove the stray comma."))
            elif not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", item):
                findings.append(Finding("FIX", "HEADER-REQUIRES", location, f"Requires Plugins entry '{item}' is not a WordPress.org slug.", "Use WordPress.org slugs such as 'woocommerce', not file paths or names."))
        findings.append(Finding("NOTE", "HEADER-REQUIRES-HOSTED", location, f"Requires Plugins: {requires_plugins}.", "Every dependency must be hosted on WordPress.org; confirm each slug exists there."))

    if slug:
        if folder_is_slug and main.parent.name != slug:
            findings.append(Finding("FIX", "HEADER-SLUG", location, f"Plugin folder is '{main.parent.name}', slug is '{slug}'.", "Keep the plugin folder, main file, and slug aligned."))
        if main.name != f"{slug}.php":
            findings.append(Finding("BLOCKER", "HEADER-MAIN", location, f"Main file is '{main.name}', expected '{slug}.php'.", "Rename the main plugin file to match the slug."))
        if text_domain and text_domain != slug:
            findings.append(Finding("FIX", "HEADER-I18N", location, f"Text Domain '{text_domain}' does not match slug '{slug}'.", "Set Text Domain to the slug, lowercase with dashes."))
        if len(slug) < 5:
            findings.append(Finding("BLOCKER", "SLUG-SHORT", location, f"Slug '{slug}' is shorter than 5 characters.", "The upload form rejects short slugs; choose a longer, descriptive name."))
        if slug in RESERVED_SLUGS:
            findings.append(Finding("BLOCKER", "SLUG-RESERVED", location, f"Slug '{slug}' is reserved.", "Choose a different name; reserved slugs cannot be submitted."))
        if re.search(r"[^a-z0-9-]", slug):
            findings.append(Finding("BLOCKER", "SLUG-CHARS", location, f"Slug '{slug}' contains characters other than a-z, 0-9, and hyphens.", "Only English letters and Arabic numerals are allowed in a slug."))
        if re.search(r"(?:^|-)v?\d+(?:-\d+)*(?:-|$)", slug):
            findings.append(Finding("FIX", "SLUG-VERSION", location, f"Slug '{slug}' looks like it contains a version number.", "Remove version numbers from the name; the slug is permanent."))
        if re.search(r"(?:^|-)theme(?:-|$)", slug):
            findings.append(Finding("NOTE", "SLUG-THEME", location, f"Slug '{slug}' contains 'theme'.", "Reviewers remove 'theme', 'plugin', and 'wordpress' from slugs except in rare cases."))
        if slugify(plugin_name) != slug:
            findings.extend(trademark_findings(slug, location, "slug", slug))
        if main.name.lower() in {"plugin.php", "index.php", "main.php", "init.php", "functions.php"}:
            findings.append(Finding("FIX", "HEADER-MAIN-COMMON", location, f"Main file uses the generic name '{main.name}'.", "Name the main file after the slug; generic names collide in some configurations."))
    return findings


def trademark_findings(candidate: str, location: str, label: str, shown: str) -> list:
    from _common import Finding

    hit = trademark_hit(candidate)
    if not hit:
        return []
    term, kind = hit
    if kind == "warn":
        return [Finding("NOTE", "TRADEMARK-WP-WC", location, f"{label} '{shown}' contains '{term}'.", "Plugin Check warns on 'wp' and 'wc'; prefer an original name.")]
    if kind == "begin":
        message = f"{label} '{shown}' begins with the restricted term '{term}'."
        fix = f"Do not start the name with '{term}'; use '... for {term}' instead, in the main file and the readme."
    elif kind == "for-use":
        message = f"{label} '{shown}' uses '{term}' outside the allowed patterns."
        fix = f"Only 'for {term}', 'with {term}', 'using {term}', or 'and {term}' are allowed, once."
    else:
        message = f"{label} '{shown}' contains the restricted term '{term}'."
        fix = f"Remove '{term}' from the name entirely; misspellings and look-alikes are also refused."
    return [Finding("BLOCKER", "TRADEMARK", location, message, fix)]


def check_readme(root: Path, main: Path, header: dict) -> list:
    from _common import Finding

    findings: list[Finding] = []
    readme = root / "readme.txt"
    if not readme.is_file():
        if (root / "readme.md").is_file() or (root / "README.md").is_file():
            findings.append(
                Finding("FIX", "README-MD", "readme.md", "Only readme.md was found.", "Add readme.txt based on https://wordpress.org/plugins/readme.txt; readme.md has lower priority and not all Markdown renders.")
            )
        else:
            findings.append(
                Finding("BLOCKER", "README-MISSING", "readme.txt", "readme.txt is missing.", "The upload form rejects a zip without readme.txt or readme.md; ship readme.txt in the plugin root and in trunk.")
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
    for field in ("Requires at least", "Requires PHP"):
        readme_value = fields.get(field, "")
        header_value = header.get(field, "")
        if readme_value and header_value and readme_value != header_value:
            findings.append(
                Finding("FIX", "README-REQUIRES-SYNC", "readme.txt", f"Readme {field} '{readme_value}' differs from the header value '{header_value}'.", f"Use the same {field} value in readme.txt and the main plugin file; Plugin Check reports a mismatch.")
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
    reported_dev_dirs: set[str] = set()
    for path in files:
        rel = path.relative_to(root)
        lower = rel.as_posix().lower()
        dev_index = next((index for index, part in enumerate(rel.parts[:-1]) if part in DEV_DIRS), None)
        if dev_index is not None:
            dev_dir = Path(*rel.parts[: dev_index + 1]).as_posix()
            if dev_dir not in reported_dev_dirs:
                reported_dev_dirs.add(dev_dir)
                findings.append(
                    Finding("FIX", "PLUGIN-DEV", dev_dir, "Development, test, demo, docs, or dependency folder in the release.", "Remove the whole folder from the release zip; keep a link to the public source in the readme if needed.")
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
        if path.suffix.lower() in ARCHIVE_SUFFIXES and path.suffix.lower() not in UPLOAD_REFUSED_SUFFIXES:
            findings.append(
                Finding("BLOCKER", "PLUGIN-ARCHIVE", str(rel), "Compressed archive in the plugin.", "Remove nested archives.")
            )
        if path.suffix.lower() in EXECUTABLE_SUFFIXES and path.suffix.lower() not in APPLICATION_SUFFIXES | UPLOAD_REFUSED_SUFFIXES:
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


APPLICATION_SUFFIXES = {
    ".a", ".bin", ".bpk", ".deploy", ".dist", ".distz", ".dmg", ".dms", ".dump", ".elc", ".exe",
    ".iso", ".lha", ".lrf", ".lzh", ".o", ".obj", ".phar", ".pkg", ".sh", ".so",
}
UPLOAD_REFUSED_SUFFIXES = {".phar", ".sh", ".zip", ".gz", ".tgz", ".rar", ".tar", ".7z"}
VCS_DIRS = {".git", ".svn", ".hg", ".bzr"}
AI_DIRS = {".cursor", ".claude", ".aider", ".continue", ".windsurf", ".ai"}
HIDDEN_DIRS_DEV = {".idea", ".vscode", "node_modules", "bower_components", "__MACOSX", ".github", ".gitlab"}
ALLOWED_ROOT_MD = {"readme.md", "readme.txt", "license", "license.md", "changelog.md", "contributing.md", "security.md"}
EXPECTED_SUFFIXES = {
    ".php", ".js", ".mjs", ".cjs", ".css", ".scss", ".sass", ".less", ".map", ".txt", ".md", ".json",
    ".xml", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".avif", ".ico", ".woff", ".woff2",
    ".ttf", ".otf", ".eot", ".mo", ".po", ".pot", ".l10n.php", ".html", ".htm", ".tsx", ".ts", ".jsx",
    ".twig", ".mustache", ".hbs", ".csv", ".yml", ".yaml", ".lock", ".mp3", ".mp4", ".webm", ".ogg",
    ".wav", ".pdf", ".inc", ".phtml", ".neon", ".dist", ".asset", ".htaccess",
}


def check_file_types(root: Path) -> list:
    """Walk every file and folder, including the ones the content scan skips."""
    import os
    from _common import Finding

    findings: list[Finding] = []
    seen_lower: dict[str, str] = {}
    for current, dirs, names in os.walk(root):
        current_path = Path(current)
        rel_dir = current_path.relative_to(root)
        for directory in list(dirs):
            rel = (rel_dir / directory).as_posix()
            lower = directory.lower()
            if lower in VCS_DIRS:
                findings.append(Finding("BLOCKER", "FILE-VCS", rel, "Version control folder in the plugin.", "The upload form refuses VCS folders; export a clean release without .git, .svn, .hg, or .bzr."))
                dirs.remove(directory)
            elif lower in AI_DIRS:
                findings.append(Finding("FIX", "FILE-AI-DIR", rel, "AI assistant instruction folder in the plugin.", "Remove .cursor, .claude, .aider, .continue, .windsurf, and .ai folders from the release."))
                dirs.remove(directory)
            elif directory in HIDDEN_DIRS_DEV or lower in {d.lower() for d in HIDDEN_DIRS_DEV}:
                findings.append(Finding("FIX", "FILE-DEV-DIR", rel, "Development folder in the plugin.", "Remove editor settings, CI workflows, node_modules, and bower_components from the release."))
                dirs.remove(directory)
            elif directory.startswith("."):
                findings.append(Finding("FIX", "FILE-HIDDEN", rel, "Hidden folder in the plugin.", "Remove hidden folders from the release."))
        for name in names:
            path = current_path / name
            rel = (rel_dir / name).as_posix()
            lower = name.lower()
            suffix = path.suffix.lower()
            key = rel.lower()
            if key in seen_lower and seen_lower[key] != rel:
                findings.append(Finding("FIX", "FILE-CASE", rel, f"'{rel}' and '{seen_lower[key]}' differ only by case.", "Rename one of them; case-only differences break on some file systems."))
            seen_lower.setdefault(key, rel)
            if name.startswith("."):
                if lower in {".gitignore", ".distignore"}:
                    findings.append(Finding("NOTE", "FILE-HIDDEN", rel, f"{name} in the release.", "Remove it from the release; SVN ships everything to users."))
                elif lower not in {".htaccess"}:
                    findings.append(Finding("FIX", "FILE-HIDDEN", rel, "Hidden file in the plugin.", "Hidden files are not permitted; remove it from the release."))
            if suffix in UPLOAD_REFUSED_SUFFIXES:
                findings.append(Finding("BLOCKER", "FILE-REFUSED", rel, f"'{name}' is a file type the upload form refuses.", "Remove .phar, .sh, and compressed archives from the plugin."))
            elif suffix in APPLICATION_SUFFIXES:
                findings.append(Finding("BLOCKER", "FILE-APPLICATION", rel, "Application or binary file in the plugin.", "Application files are not permitted; remove it."))
            if re.search(r"\s", name) or re.search(r"[!@#$%^&*()+=\[\]{};:\"'<>,?|`~\\]", name):
                findings.append(Finding("FIX", "FILE-NAME", rel, "File name contains spaces or special characters.", "Use lowercase letters, numbers, hyphens, underscores, and periods only."))
            if CORE_LIBRARY_FILES.search(rel):
                findings.append(Finding("BLOCKER", "FILE-CORE-LIBRARY", rel, "File looks like a library WordPress core already ships.", "Remove the copy and enqueue the core handle (jquery, jquery-ui-*, backbone, underscore, lodash, moment, codemirror, and so on) or use the core PHP class."))
            if rel_dir == Path(".") and suffix == ".md" and lower not in ALLOWED_ROOT_MD:
                findings.append(Finding("FIX", "FILE-ROOT-MD", rel, "Unexpected Markdown file in the plugin root.", "Keep only README.md, CHANGELOG.md, CONTRIBUTING.md, SECURITY.md, or LICENSE.md in the root; move or remove the rest."))
            if suffix in {".po", ".mo", ".pot"} or lower.endswith(".l10n.php"):
                findings.append(Finding("FIX", "I18N-BUNDLED-FILES", rel, "Bundled translation file in the package.", "Remove .po, .mo, .pot, and .l10n.php files; WordPress.org manages translations through translate.wordpress.org language packs. Remove load_plugin_textdomain() and Domain Path when no language folder ships."))
            if suffix and suffix not in EXPECTED_SUFFIXES and suffix not in APPLICATION_SUFFIXES and suffix not in UPLOAD_REFUSED_SUFFIXES and not name.startswith(".") and suffix not in {".log", ".sql", ".sqlite", ".db", ".env", ".htpasswd"}:
                findings.append(Finding("NOTE", "FILE-UNUSUAL", rel, f"Unusual file type '{suffix}'.", "Reviewers ask about files that are not code, text, media, or data; remove it unless it is needed at runtime."))
    return findings


def check_blocks(root: Path, files: list[Path]) -> list:
    import json
    from _common import Finding

    findings: list[Finding] = []
    for path in files:
        if path.name != "block.json":
            continue
        rel = str(path.relative_to(root))
        if "node_modules" in path.parts or "vendor" in path.relative_to(root).parts:
            continue
        try:
            data = json.loads(read_text(path))
        except ValueError as error:
            findings.append(Finding("FIX", "BLOCK-JSON", rel, f"Invalid JSON: {error}", "Fix block.json; it must be valid JSON."))
            continue
        if not isinstance(data, dict):
            continue
        api = data.get("apiVersion")
        if not isinstance(api, int) or api < 3:
            findings.append(Finding("FIX", "BLOCK-API-VERSION", rel, f"apiVersion is {api!r}.", "Set \"apiVersion\": 3; Plugin Check requires it for the iframed editor in WordPress 7.0+."))
        name = str(data.get("name", ""))
        if "/" not in name:
            findings.append(Finding("FIX", "BLOCK-NAME", rel, f"Block name '{name}' has no namespace.", "Use 'plugin-slug/block-name' or 'author/block-name'."))
        elif name.split("/")[0] in {"core", "wordpress"}:
            findings.append(Finding("BLOCKER", "BLOCK-NAMESPACE", rel, f"Block name '{name}' uses a reserved namespace.", "Use your plugin slug or author name as the namespace, never core or wordpress."))
        missing = [field for field in ("name", "title") if not data.get(field)]
        if not (data.get("script") or data.get("editorScript")):
            missing.append("script or editorScript")
        if not (data.get("style") or data.get("editorStyle")):
            missing.append("style or editorStyle")
        if missing:
            findings.append(Finding("NOTE", "BLOCK-DIRECTORY", rel, f"block.json lacks {', '.join(missing)}.", "The Block Directory requires name, title, a script or editorScript, and a style or editorStyle."))
    return findings


def check_uninstall(root: Path, files: list[Path]) -> list:
    from _common import Finding

    findings: list[Finding] = []
    uninstall = root / "uninstall.php"
    if uninstall.is_file():
        text = read_text(uninstall)
        if not re.search(r"defined\s*\(\s*['\"]WP_UNINSTALL_PLUGIN['\"]\s*\)", text):
            findings.append(
                Finding("BLOCKER", "UNINSTALL-GUARD", "uninstall.php", "uninstall.php does not check WP_UNINSTALL_PLUGIN.", "Guard it with defined( 'WP_UNINSTALL_PLUGIN' ) before deleting data.")
            )
        if not re.search(r"\b(?:delete_option|delete_site_option|drop_table|delete_metadata|delete_user_meta|wp_delete_post)\b", text):
            findings.append(
                Finding("NOTE", "UNINSTALL-DATA", "uninstall.php", "uninstall.php exists but no data cleanup call was found.", "Remove options, tables, and personal data on uninstall, or document why not.")
            )
    else:
        hook = ""
        for path in files:
            if path.suffix.lower() == ".php" and "register_uninstall_hook" in (text := read_text(path)):
                hook = text
                if re.search(r"register_uninstall_hook\s*\([^;]*function\s*\(|register_uninstall_hook\s*\([^;]*array\s*\(\s*\$this", text):
                    findings.append(Finding("FIX", "UNINSTALL-CALLBACK", str(path.relative_to(root)), "register_uninstall_hook() uses a closure or an object method.", "Use a static method or a named function; WordPress stores the callback and cannot serialize closures."))
                break
        if not hook:
            findings.append(
                Finding("NOTE", "UNINSTALL-MISSING", str(root), "No uninstall.php or register_uninstall_hook() found.", "Add uninstall cleanup if the plugin stores options, tables, or personal data.")
            )
    for path in files:
        if path.suffix.lower() != ".php" or "vendor" in path.relative_to(root).parts:
            continue
        text = read_text(path)
        for offset, args in call_slices(text, "register_deactivation_hook"):
            body = text[offset : offset + 4000]
            if re.search(r"\b(?:delete_option|DROP\s+TABLE)\b", body, re.I):
                findings.append(Finding("NOTE", "UNINSTALL-ON-DEACTIVATE", str(path.relative_to(root)), "Data deletion appears near the deactivation hook.", "Delete options and tables on uninstall, not on deactivation; users deactivate to debug."))
                break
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
        if "ABSPATH" in text or "WPINC" in text or "WP_UNINSTALL_PLUGIN" in text:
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
    if len(prefix) < 4:
        findings.append(
            Finding(
                "FIX",
                "PREFIX-SHORT",
                str(root),
                f"Prefix '{prefix}' is shorter than 4 characters.",
                "Use a unique 4-6+ character prefix for all globals and stored data; automated review flags short prefixes such as bb_.",
            )
        )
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


def check_data_prefix(root: Path, files: list[Path], prefix: str) -> list:
    """Check literal option, transient, and meta keys written by the plugin."""
    from _common import Finding

    findings: list[Finding] = []
    if not prefix:
        return findings
    lowered = prefix.lower()
    option_patterns = [
        re.compile(rf"\b({name})\s*\(\s*(['\"])([^'\"]+)\2")
        for name in (
            "set_transient",
            "update_option",
            "add_option",
            "update_site_option",
            "set_site_transient",
        )
    ]
    meta_pattern = re.compile(
        r"\b((?:update|add)_(?:post|term|user)_meta)\s*\([^,]+,\s*(['\"])([^'\"]+)\2"
    )
    for path in files:
        if path.suffix.lower() != ".php" or "vendor" in path.relative_to(root).parts:
            continue
        text = read_text(path)
        rel = str(path.relative_to(root))
        seen: set[tuple[str, str]] = set()
        matches: list[tuple[str, str, int]] = []
        for pattern in option_patterns:
            for match in pattern.finditer(text):
                matches.append((match.group(1), match.group(3), match.start()))
        for match in meta_pattern.finditer(text):
            matches.append((match.group(1), match.group(3), match.start()))
        for function, key, offset in matches:
            name = key.lstrip("_").lower()
            if name.startswith(lowered) or (function, key) in seen:
                continue
            seen.add((function, key))
            line = text[:offset].count("\n") + 1
            findings.append(
                Finding(
                    "FIX",
                    "PREFIX-DATA",
                    f"{rel}:{line}",
                    f"{function}() stores key '{key}' without the plugin prefix '{prefix}'.",
                    f"Rename the key to start with '{prefix}' (or an underscore plus the prefix for meta) before submission; prefix stored data is a review requirement.",
                )
            )
    return findings


def check_declared_urls(root: Path, files: list[Path], slug: str) -> list:
    """Flag WordPress.org support, plugin, and review URLs for another slug."""
    from _common import Finding

    findings: list[Finding] = []
    if not slug:
        return findings
    pattern = re.compile(
        r"https?://(?:www\.)?(?:wordpress\.org|w\.org)/(?:support/plugin|plugins?)/([a-z0-9-]+)",
        re.I,
    )
    seen: set[tuple[str, str]] = set()
    for path in files:
        if path.suffix.lower() not in {".php", ".txt", ".md", ".html", ".htm"}:
            continue
        if "vendor" in path.relative_to(root).parts:
            continue
        rel = str(path.relative_to(root))
        text = read_text(path)
        for match in pattern.finditer(text):
            found = match.group(1).lower()
            if found == slug.lower():
                continue
            url = match.group(0)
            if (rel, url) in seen:
                continue
            seen.add((rel, url))
            line = text[: match.start()].count("\n") + 1
            findings.append(
                Finding(
                    "FIX",
                    "URL-SLUG-MISMATCH",
                    f"{rel}:{line}",
                    f"WordPress.org URL points to slug '{found}', expected '{slug}': {compact(url, 160)}",
                    f"Point support and review links to {slug}; template-copied links for another plugin are a review finding.",
                )
            )
    return findings


def check_bundled_libraries(root: Path, files: list[Path]) -> list:
    """Record detected third-party library versions for a freshness check."""
    from _common import Finding

    findings: list[Finding] = []
    patterns = [
        ("Chart.js", re.compile(r"Chart\.js v([0-9]+\.[0-9]+\.[0-9]+)")),
        ("JSZip", re.compile(r"JSZip v([0-9]+\.[0-9]+\.[0-9]+)")),
        ("DataTables", re.compile(r"DataTables ([0-9]+\.[0-9]+\.[0-9]+)")),
        ("Buttons", re.compile(r"Buttons ([0-9]+\.[0-9]+\.[0-9]+)")),
        ("FixedHeader", re.compile(r"FixedHeader ([0-9]+\.[0-9]+\.[0-9]+)")),
        ("Responsive", re.compile(r"Responsive ([0-9]+\.[0-9]+\.[0-9]+)")),
        ("Font Awesome Free", re.compile(r"Font Awesome Free ([0-9]+\.[0-9]+\.[0-9]+)")),
        ("Toastify JS", re.compile(r"Toastify js ([0-9]+\.[0-9]+\.[0-9]+)", re.I)),
    ]
    seen: set[tuple[str, str]] = set()
    for path in files:
        if path.suffix.lower() not in {".js", ".css"}:
            continue
        if "vendor" in path.relative_to(root).parts:
            continue
        try:
            head = read_text(path)[:8192]
        except OSError:
            continue
        rel = str(path.relative_to(root))
        for name, pattern in patterns:
            match = pattern.search(head)
            if not match:
                continue
            version = match.group(1)
            if (name, version) in seen:
                continue
            seen.add((name, version))
            findings.append(
                Finding(
                    "NOTE",
                    "LIB-VERSION",
                    rel,
                    f"Detected {name} {version} in a bundled asset.",
                    "Compare with the latest stable release on npm or upstream; outdated bundled libraries are a pre-review red finding. Update files, license text, version table, and source URL together.",
                )
            )
    return findings


# Rules that also make sense outside PHP files. Every other PHP-* rule runs on PHP files only.
ANY_FILE_RULES = {
    "PHP-EVAL", "PHP-IFRAME", "PHP-LOCALHOST", "PHP-SHORT-URL", "PHP-REVIEW-5STAR",
    "PHP-OBFUSCATED", "PHP-ADS", "PHP-AI-PROVIDER", "PHP-CUSTOM-UPDATE",
}
PHP_SUFFIXES = {".php", ".inc", ".phtml"}
MAX_HITS_PER_RULE = 20


def check_static(root: Path, files: list[Path]) -> list:
    from _common import Finding

    findings: list[Finding] = []
    external: dict[str, tuple[str, int]] = {}
    url_pattern = re.compile(r"https?://[^\s'\"<>)]+")
    compiled = [(rule, re.compile(pattern, re.I | re.M), severity, fix) for rule, pattern, severity, fix in PATTERNS]
    for path in files:
        suffix = path.suffix.lower()
        if suffix not in {".php", ".inc", ".phtml", ".js", ".mjs", ".cjs", ".css", ".html", ".htm"}:
            continue
        if "vendor" in path.relative_to(root).parts:
            continue
        minified = path.name.lower().endswith((".min.js", ".min.css"))
        try:
            if path.stat().st_size > 2 * 1024 * 1024:
                findings.append(
                    Finding("NOTE", "SCAN-SKIPPED", str(path.relative_to(root)), "File is larger than 2 MB and was not pattern-scanned.", "Review it manually; large generated files often hide minified or obfuscated code.")
                )
                continue
            text = read_text(path)
        except OSError:
            continue
        rel = str(path.relative_to(root))
        is_php = suffix in PHP_SUFFIXES
        for rule, pattern, severity, fix in compiled:
            if rule.startswith("PHP-") and not is_php and rule not in ANY_FILE_RULES:
                continue
            if minified and rule not in {"PHP-OBFUSCATED", "PHP-LOCALHOST", "PHP-ADS", "JS-CDN"}:
                continue
            matches = list(pattern.finditer(text))
            for match in matches[:MAX_HITS_PER_RULE]:
                line = text[: match.start()].count("\n") + 1
                findings.append(Finding(severity, rule, f"{rel}:{line}", compact(match.group(0), 160), fix))
            if len(matches) > MAX_HITS_PER_RULE:
                findings.append(
                    Finding(
                        severity,
                        rule,
                        rel,
                        f"{len(matches) - MAX_HITS_PER_RULE} more match(es) of {rule} in this file were not listed.",
                        f"Search the file for every occurrence and apply the same fix: {fix}",
                    )
                )
        if is_php:
            findings.extend(check_rest_routes(text, rel))
        if minified:
            continue
        for match in url_pattern.finditer(text):
            parsed = urlparse(match.group(0))
            host = parsed.netloc.lower().split("@")[-1].split(":")[0]
            if not host or host in ALLOWED_EXTERNAL or host.endswith(".wordpress.org"):
                continue
            line = text[: match.start()].count("\n") + 1
            external.setdefault(host, (rel, line))
            if OFFLOADING_HOSTS.search(match.group(0)):
                findings.append(
                    Finding(
                        "FIX",
                        "EXTERNAL-OFFLOAD",
                        f"{rel}:{line}",
                        f"Known CDN or file host referenced: {compact(match.group(0), 120)}",
                        "Include the file locally or use the core copy; only GPL-compatible font CDNs and genuine services may be remote.",
                    )
                )
    for host, (rel, line) in sorted(external.items()):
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


def call_slices(text: str, function: str) -> list[tuple[int, str]]:
    """Return (offset, argument text) for each call to function, with balanced parentheses."""
    slices = []
    for match in re.finditer(rf"\b{re.escape(function)}\s*\(", text):
        depth = 0
        start = match.end() - 1
        for index in range(start, min(len(text), start + 20000)):
            char = text[index]
            if char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
                if depth == 0:
                    slices.append((match.start(), text[start + 1 : index]))
                    break
    return slices


def check_rest_routes(text: str, rel: str) -> list:
    from _common import Finding

    findings: list[Finding] = []
    for offset, args in call_slices(text, "register_rest_route"):
        line = text[:offset].count("\n") + 1
        if "permission_callback" not in args:
            findings.append(
                Finding(
                    "FIX",
                    "PHP-REST-NO-PERM",
                    f"{rel}:{line}",
                    "register_rest_route() has no permission_callback.",
                    "Add a permission_callback that checks current_user_can(); use __return_true only for deliberately public, read-only routes.",
                )
            )
        elif re.search(r"permission_callback['\"]?\s*=>\s*['\"]__return_true['\"]", args) and re.search(r"(?:POST|PUT|PATCH|DELETE|CREATABLE|EDITABLE|DELETABLE)", args):
            findings.append(
                Finding(
                    "FIX",
                    "PHP-REST-PUBLIC-WRITE",
                    f"{rel}:{line}",
                    "A write route uses __return_true as permission_callback.",
                    "Check capabilities or a nonce for every route that changes data.",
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
