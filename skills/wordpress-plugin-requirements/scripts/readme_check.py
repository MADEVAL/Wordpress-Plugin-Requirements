#!/usr/bin/env python3
"""Validate a WordPress.org readme.txt locally and, optionally, online.

Usage:
    python readme_check.py readme.txt --plugin-version 1.2.3
    python readme_check.py readme.txt --plugin-header my-plugin.php --online
    python readme_check.py readme.txt --json --strict

Exit codes: 0 no blockers, 1 blocker, 2 fix with --strict.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from _common import (
    GPL_COMPATIBLE,
    PLACEHOLDER_CONTRIBUTORS,
    Report,
    discouraged_domain,
    slugify,
    trademark_hit,
    configure_stdout,
    emit,
    is_version,
    official_validate,
    version_tuple,
    parse_plugin_header,
    parse_readme,
    read_text,
    split_tags,
)

LEGAL_CLAIM = re.compile(
    r"\b(?:gdpr|ccpa|hipaa|pci|ada|vat|cookie law|xhtml)\b"
    r".{0,40}\b(?:compliant|certified)\b"
    r"|\b(?:100%|fully|complete|guaranteed)\s+(?:legal\s+)?(?:compliance|compliant)\b",
    re.I,
)
ABSOLUTE_CLAIM = re.compile(
    r"\b(?:100%|fully|guaranteed|zero risk|completely)\s+(?:compliant|secure|safe|protected)\b",
    re.I,
)
NO_DATA_CLAIM = re.compile(
    r"\bno (?:visitor |user |personal )?data (?:ever )?leaves\b",
    re.I,
)
NO_PII_CLAIM = re.compile(r"\bno pii\b|\bno personal data\b", re.I)
AFFILIATE = re.compile(r"\baffiliate\b|(?:\?|&)aff(?:iliate)?=", re.I)
MARKUP = re.compile(r"<[^>]+>|\[[^\]]+\]\([^)]+\)")


def check_readme(
    text: str,
    location: str,
    plugin_version: str = "",
    slug: str = "",
    plugin_dir: Path | None = None,
    max_bytes: int = 10000,
    header: dict | None = None,
    current_wp: str = "",
) -> Report:
    report = Report("readme.txt")
    parsed = parse_readme(text)
    fields = parsed["fields"]
    sections = parsed["sections"]
    name = parsed["name"]

    size = len(text.encode("utf-8"))
    if text.startswith("\ufeff"):
        report.add("NOTE", "README-FORMAT", location, "UTF-8 BOM found.", "Save as UTF-8 without BOM.")
    if "\r\n" in text:
        report.add("NOTE", "README-FORMAT", location, "CRLF line endings found.", "Use LF line endings.")
    if size > max_bytes:
        report.add(
            "FIX",
            "README-SIZE",
            location,
            f"Readme is {size} bytes; the handbook says files larger than 10k may cause errors.",
            f"Shorten the readme below {max_bytes} bytes; move old changelog entries to changelog.txt.",
        )

    if not name:
        report.add(
            "BLOCKER",
            "README-NAME",
            location,
            "No '=== Plugin Name ===' line was found.",
            "Start the readme with '=== Plugin Name ===' using the display name.",
        )
    else:
        if re.search(r"\bwordpress\b", name, re.I):
            report.add(
                "BLOCKER",
                "README-NAME-RESTRICTED",
                location,
                f"Plugin name '{name}' contains the restricted term 'WordPress'.",
                "Remove 'WordPress' from the display name. The official validator treats it as a fatal error.",
            )
        if re.search(r"\bplugin\b", name, re.I):
            report.add(
                "BLOCKER",
                "README-NAME-RESTRICTED",
                location,
                f"Plugin name '{name}' contains the restricted term 'Plugin'.",
                "Remove 'Plugin' from the display name. The official validator treats it as a fatal error.",
            )
        if slug and name:
            expected = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
            if slug != expected and not slug.startswith(expected) and not expected.startswith(slug):
                report.add(
                    "NOTE",
                    "README-NAME-SLUG",
                    location,
                    f"Display name '{name}' would normally produce slug '{expected}', not '{slug}'.",
                    "Confirm the slug was assigned and accepted; the slug is fixed after approval.",
                )

    if not fields.get("Contributors"):
        report.add(
            "FIX",
            "README-HEADER",
            location,
            "Contributors header is missing.",
            "Add 'Contributors:' with comma-separated WordPress.org usernames.",
        )
    if not fields.get("Tags"):
        report.add(
            "FIX",
            "README-TAGS",
            location,
            "Tags header is missing.",
            "Add 1 to 5 relevant tags; only the first five are used.",
        )
    else:
        tags = split_tags(fields["Tags"])
        if len(tags) > 5:
            report.add(
                "FIX",
                "README-TAGS",
                location,
                f"{len(tags)} tags declared: {', '.join(tags)}.",
                "Keep at most 5 tags; extra tags are ignored and look like keyword stuffing.",
            )
        if len(set(tag.lower() for tag in tags)) != len(tags):
            report.add(
                "FIX",
                "README-TAGS",
                location,
                "Duplicate tags declared.",
                "Remove duplicate tags.",
            )
        if len(tags) < 1:
            report.add("FIX", "README-TAGS", location, "No tags declared.", "Add 1 to 5 relevant tags.")

    requires_wp = fields.get("Requires at least", "")
    if not requires_wp:
        report.add(
            "FIX",
            "README-COMPAT",
            location,
            "Requires at least header is missing.",
            "Add the lowest supported WordPress version, numbers only.",
        )
    elif not is_version(requires_wp):
        report.add(
            "FIX",
            "README-COMPAT",
            location,
            f"Requires at least is '{requires_wp}', not a numeric version.",
            "Use a value such as '6.4', without 'WP' or other text.",
        )

    tested = fields.get("Tested up to", "")
    if not tested:
        report.add(
            "FIX",
            "README-COMPAT",
            location,
            "Tested up to header is missing.",
            "Add the highest WordPress version actually tested, numbers only; never above the current release candidate.",
        )
    elif not is_version(tested):
        report.add(
            "FIX",
            "README-COMPAT",
            location,
            f"Tested up to is '{tested}', not a numeric version.",
            "Use a value such as '7.2', without 'WP' or other text.",
        )
    elif len(tested.split(".")) > 2:
        report.add(
            "NOTE",
            "README-COMPAT",
            location,
            f"Tested up to is '{tested}'. The directory ignores minor versions.",
            "Declare the major version only, for example '7.2'.",
        )

    requires_php = fields.get("Requires PHP", "")
    if not requires_php:
        report.add(
            "FIX",
            "README-COMPAT",
            location,
            "Requires PHP header is missing.",
            "Add the minimum supported PHP version, numbers only.",
        )
    elif not is_version(requires_php):
        report.add(
            "FIX",
            "README-COMPAT",
            location,
            f"Requires PHP is '{requires_php}', not a numeric version.",
            "Use a value such as '7.4', without 'PHP' or other text.",
        )

    stable = fields.get("Stable tag", "")
    if not stable:
        report.add(
            "BLOCKER",
            "README-STABLE",
            location,
            "Stable tag header is missing.",
            "Set Stable tag to the released plugin version and create the matching SVN tag.",
        )
    elif stable.lower() == "trunk":
        report.add(
            "BLOCKER",
            "README-STABLE",
            location,
            "Stable tag is 'trunk'.",
            "Use a numeric version; the directory prohibits Stable tag: trunk for new plugins.",
        )
    elif not is_version(stable):
        report.add(
            "BLOCKER",
            "README-STABLE",
            location,
            f"Stable tag is '{stable}', not a numeric version.",
            "Use numbers and periods only, for example '1.2.3'.",
        )
    if stable and plugin_version:
        if stable.strip() != plugin_version.strip():
            report.add(
                "BLOCKER",
                "README-STABLE",
                location,
                f"Stable tag '{stable}' does not match plugin Version '{plugin_version}'.",
                "Set Stable tag and the main plugin file Version to the same value.",
            )

    license_value = fields.get("License", "")
    if not license_value:
        report.add(
            "BLOCKER",
            "README-LICENSE",
            location,
            "License header is missing.",
            "Declare a GPL-compatible license, preferably 'GPLv2 or later', in the readme and the plugin header.",
        )
    if not fields.get("License URI"):
        report.add(
            "NOTE",
            "README-LICENSE",
            location,
            "License URI header is missing.",
            "Add a link to the full license text, for example https://www.gnu.org/licenses/gpl-2.0.html.",
        )

    description = parsed["short_description"]
    if not description:
        report.add(
            "FIX",
            "README-DESC",
            location,
            "Short description is missing.",
            "Add one plain-text line under the header, 150 characters maximum.",
        )
    else:
        if len(description) > 150:
            report.add(
                "FIX",
                "README-DESC",
                location,
                f"Short description is {len(description)} characters.",
                "Shorten it to 150 characters or fewer; longer text is truncated.",
            )
        if MARKUP.search(description):
            report.add(
                "NOTE",
                "README-DESC",
                location,
                "Short description appears to contain markup.",
                "Use plain text only; the directory does not render markup in this line.",
            )
        if LEGAL_CLAIM.search(description) or ABSOLUTE_CLAIM.search(description):
            report.add(
                "BLOCKER",
                "README-CLAIM",
                location,
                "Legal or absolute compliance claim in the short description.",
                "Say the plugin assists with compliance work; no plugin can guarantee legal compliance.",
            )

    if name and (LEGAL_CLAIM.search(name) or ABSOLUTE_CLAIM.search(name)):
        report.add(
            "BLOCKER",
            "README-CLAIM",
            location,
            "Legal or absolute compliance claim in the plugin name.",
            "Rename the plugin so it does not claim legal status.",
        )

    required_sections = {
        "Description": "FIX",
        "Changelog": "FIX",
    }
    for section, severity in required_sections.items():
        if section not in sections:
            report.add(
                severity,
                "README-SECTIONS",
                location,
                f"Missing '== {section} ==' section.",
                f"Add the {section} section. Reviewers expect it.",
            )
    for section in ("Installation", "Frequently Asked Questions", "Upgrade Notice", "Screenshots"):
        if section not in sections:
            report.add(
                "NOTE",
                "README-SECTIONS",
                location,
                f"Missing '== {section} ==' section.",
                f"Add {section} if it applies; the official validator reports it as a note.",
            )

    if "Changelog" in sections and stable:
        changelog = "\n".join(sections["Changelog"])
        if not re.search(rf"^=\s*{re.escape(stable)}\s*=\s*$", changelog, re.M):
            report.add(
                "FIX",
                "README-CHANGELOG",
                location,
                f"Changelog has no '= {stable} =' entry.",
                "Add a changelog entry for the current release; keep the current major and one major back.",
            )

    for section_name, body in sections.items():
        joined = "\n".join(body)
        if LEGAL_CLAIM.search(joined) or ABSOLUTE_CLAIM.search(joined):
            report.add(
                "BLOCKER",
                "README-CLAIM",
                f"{location} (== {section_name} ==)",
                "Legal or absolute compliance claim detected.",
                "Say the plugin assists with compliance work; no plugin can guarantee legal compliance.",
            )
        if NO_DATA_CLAIM.search(joined):
            report.add(
                "FIX",
                "README-DATA",
                f"{location} (== {section_name} ==)",
                "'No data leaves the server' claim detected.",
                "List every external request and the fields it carries, or remove the claim.",
            )
        if NO_PII_CLAIM.search(joined):
            report.add(
                "FIX",
                "README-DATA",
                f"{location} (== {section_name} ==)",
                "'No PII' or 'no personal data' claim detected.",
                "IP addresses, headers, and online identifiers can be personal data; qualify or remove the claim.",
            )
        if AFFILIATE.search(joined):
            report.add(
                "NOTE",
                "README-AFFILIATE",
                f"{location} (== {section_name} ==)",
                "Affiliate wording or parameter detected.",
                "Disclose affiliate links and link directly to the service, not a redirect or cloaked URL.",
            )

    check_extended(report, parsed, text, location, header or {}, current_wp)

    if plugin_dir:
        report.extend(check_screenshots(parsed, plugin_dir, location))

    return report


# Limits from the WordPress.org readme parser (plugin-directory/readme/class-parser.php).
SECTION_WORD_LIMITS = {"Frequently Asked Questions": 5000, "FAQ": 5000, "Changelog": 5000, "Change Log": 5000}
DEFAULT_SECTION_WORDS = 2500
IGNORED_TAGS = {"plugin", "wordpress"}
IMPROBABLE_CLAIM = re.compile(
    r"\b(?:earn|make)\s+(?:thousands|millions|\$\d)|\bguaranteed\s+(?:traffic|rankings?|income|results)\b|"
    r"\b(?:#1|number one|the best|fastest|only plugin|99(?:\.\d+)?%\s+of)\b",
    re.I,
)


def check_extended(report: Report, parsed: dict, text: str, location: str, header: dict, current_wp: str) -> None:
    fields = parsed["fields"]
    sections = parsed["sections"]
    name = parsed["name"]

    if name:
        hit = trademark_hit(slugify(name))
        if hit and hit[1] != "warn":
            term, kind = hit
            where = "begins with" if kind == "begin" else "contains"
            report.add("BLOCKER", "README-TRADEMARK", location, f"Plugin name '{name}' {where} the restricted term '{term}'.", f"Change the name in the readme and the main file; use '... for {term}' where Plugin Check allows it.")
        header_name = header.get("Plugin Name", "")
        if header_name and header_name != name:
            report.add("FIX", "README-NAME-SYNC", location, f"Readme name '{name}' differs from Plugin Name '{header_name}'.", "Use the same display name in the readme and the main plugin file.")

    tags = split_tags(fields.get("Tags", ""))
    ignored = [tag for tag in tags if tag.lower() in IGNORED_TAGS]
    if ignored:
        report.add("FIX", "README-TAGS", location, f"Tags {', '.join(ignored)} are not permitted and will be ignored.", "Remove 'plugin' and 'wordpress' from Tags; use terms that describe the function.")
    if "tag1" in [tag.lower() for tag in tags] or "Here is a short description of the plugin" in parsed["short_description"]:
        report.add("BLOCKER", "README-DEFAULT", location, "The readme still contains template text.", "Replace the template tags and short description with real content; Plugin Check reports this as an error.")

    contributors = [item.strip() for item in fields.get("Contributors", "").split(",") if item.strip()]
    for contributor in contributors:
        if contributor.lower() in PLACEHOLDER_CONTRIBUTORS:
            report.add("BLOCKER", "README-CONTRIBUTORS", location, f"Contributors contains the placeholder '{contributor}'.", "List real, case-sensitive WordPress.org usernames.")
        elif contributor.lower() == "wordpressdotorg":
            report.add("FIX", "README-CONTRIBUTORS", location, "Contributors lists 'wordpressdotorg'.", "List only the people who developed the plugin.")
        elif not re.fullmatch(r"[A-Za-z0-9._@-]+", contributor):
            report.add("FIX", "README-CONTRIBUTORS", location, f"Contributor '{contributor}' is not a WordPress.org username.", "Use usernames separated by commas, not display names; non-usernames are ignored.")

    donate = fields.get("Donate link", "")
    if donate:
        if not re.match(r"^https?://[^\s/]+\.[^\s]+$", donate):
            report.add("FIX", "README-DONATE", location, f"Donate link '{donate}' is not a valid URL.", "Use an absolute https:// URL or remove the field.")
        elif discouraged_domain(donate):
            report.add("BLOCKER", "README-DONATE", location, f"Donate link uses the placeholder domain '{discouraged_domain(donate)}'.", "Use a real donation URL or remove the field.")

    license_value = fields.get("License", "")
    if license_value and not GPL_COMPATIBLE.search(license_value):
        report.add("FIX", "README-LICENSE-ID", location, f"License '{license_value}' is not recognized as GPL-compatible.", "Use an SPDX-style GPL-compatible identifier such as 'GPLv2 or later' or 'GPL-2.0-or-later'.")
    header_license = header.get("License", "")
    if license_value and header_license and license_value.strip().lower() != header_license.strip().lower():
        report.add("BLOCKER", "README-LICENSE-SYNC", location, f"Readme license '{license_value}' differs from header license '{header_license}'.", "Declare one license for your own code, identical in the readme and the header.")
    for field in ("Requires at least", "Requires PHP"):
        if fields.get(field) and header.get(field) and fields[field] != header[field]:
            report.add("FIX", "README-REQUIRES-SYNC", location, f"Readme {field} '{fields[field]}' differs from header '{header[field]}'.", f"Use the same {field} in both files; Plugin Check reports a mismatch.")
    if header.get("Tested up to"):
        report.add("FIX", "HEADER-TESTED", location, "The main plugin file declares 'Tested up to'.", "Keep 'Tested up to' only in readme.txt.")

    for section, body in sections.items():
        words = len(re.findall(r"\S+", "\n".join(body)))
        limit = SECTION_WORD_LIMITS.get(section, DEFAULT_SECTION_WORDS)
        if words > limit:
            report.add("FIX", "README-SECTION-LENGTH", f"{location} (== {section} ==)", f"Section has {words} words; the parser truncates it at {limit}.", "Shorten the section; move long documentation to your site and old changelog entries to changelog.txt.")
        if IMPROBABLE_CLAIM.search("\n".join(body)):
            report.add("NOTE", "README-SUPERLATIVE", f"{location} (== {section} ==)", f"Unverifiable claim: '{IMPROBABLE_CLAIM.search(chr(10).join(body)).group(0)}'.", "Remove superlatives and improbable promises, or cite current, reproducible evidence.")

    if "Upgrade Notice" in sections:
        current_version = ""
        notices: dict[str, list[str]] = {}
        for line in sections["Upgrade Notice"]:
            heading = re.match(r"^\s*=\s*(.*?)\s*=\s*$", line)
            if heading:
                current_version = heading.group(1)
                continue
            notices.setdefault(current_version, []).append(line)
        for version, body in notices.items():
            notice = " ".join(item.strip() for item in body if item.strip())
            if len(notice) > 300:
                report.add("FIX", "README-UPGRADE", location, f"Upgrade notice for '{version or 'unversioned'}' is {len(notice)} characters.", "Keep each upgrade notice at 300 characters or fewer.")

    english_sample = parsed["short_description"] + " " + " ".join(sections.get("Description", [])[:20])
    letters = re.findall(r"[^\W\d_]", english_sample)
    if letters:
        non_latin = sum(1 for char in letters if ord(char) > 0x24F)
        if non_latin / len(letters) > 0.3:
            report.add("FIX", "README-LANGUAGE", location, "The short description or description is mostly not in English.", "Write readme.txt in English; translations come from translate.wordpress.org. Plugin Check reports non-English readmes.")

    for section in ("Description", "Frequently Asked Questions", "Installation"):
        body = "\n".join(sections.get(section, []))
        if re.search(r"https?://(?:[^/\s]+\.)?(?:bit\.ly|tinyurl\.com|goo\.gl|ow\.ly|is\.gd|cutt\.ly|rb\.gy|shorturl\.at|tiny\.cc|v\.gd)\b", body):
            report.add("FIX", "README-SHORT-URL", f"{location} (== {section} ==)", "URL shortener in the readme.", "Use full URLs; affiliate links must point directly to the service.")

    tested = fields.get("Tested up to", "")
    if tested and current_wp and version_tuple(tested) and version_tuple(current_wp):
        tested_major = version_tuple(tested)[:2]
        current_major = version_tuple(current_wp)[:2]
        major, minor = (list(current_major) + [0, 0])[:2]
        next_major = (major, minor + 1) if minor < 9 else (major + 1, 0)
        if tested_major > next_major:
            report.add("FIX", "README-TESTED-FUTURE", location, f"Tested up to {tested} is above the next WordPress release after {current_wp}.", "Use the current release, or the next one only while it is in release candidate. Plugin Check reports a higher value as an error.")
        elif tested_major < current_major:
            report.add("FIX", "README-TESTED-OLD", location, f"Tested up to {tested} is below the current WordPress {current_wp}.", "Test with the current release and update Tested up to. Plugin Check reports this as an error for new submissions (upload fails) and a warning for approved plugins, which also drop out of search.")


def check_screenshots(parsed: dict, plugin_dir: Path, location: str) -> list:
    from _common import Finding

    findings: list[Finding] = []
    captions = 0
    body = parsed["sections"].get("Screenshots", [])
    for line in body:
        if re.match(r"^\s*\d+\.\s+\S", line):
            captions += 1
    candidates = []
    roots = [plugin_dir, plugin_dir / "assets"]
    for parent in (plugin_dir.parent, plugin_dir.parent.parent):
        roots.append(parent / "assets")
    for folder in roots:
        if folder.is_dir():
            candidates.extend(folder.glob("screenshot-*"))
    images = sorted(
        {
            path.resolve()
            for path in candidates
            if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif"}
        }
    )
    if captions and not images:
        findings.append(
            Finding(
                "FIX",
                "README-SCREENSHOTS",
                location,
                f"{captions} screenshot caption(s) but no screenshot images found.",
                "Add screenshot-N files under assets/ or remove the captions.",
            )
        )
    elif images and captions != len(images):
        findings.append(
            Finding(
                "FIX",
                "README-SCREENSHOTS",
                location,
                f"{captions} caption(s) and {len(images)} screenshot image(s).",
                "Keep one caption per screenshot-N file, in order.",
            )
        )
    return findings


def main() -> int:
    configure_stdout()
    parser = argparse.ArgumentParser(description="Validate a WordPress.org readme.txt.")
    parser.add_argument("readme", nargs="?", default="readme.txt", help="Path to readme.txt, or - for stdin.")
    parser.add_argument("--plugin-version", default="", help="Version from the main plugin file.")
    parser.add_argument("--plugin-header", default="", help="Path to the main plugin file to read Version.")
    parser.add_argument("--slug", default="", help="Plugin slug, used for name and slug hints.")
    parser.add_argument("--plugin-dir", default="", help="Plugin directory, used to compare screenshots.")
    parser.add_argument("--online", action="store_true", help="Also submit to the official WordPress.org validator and read the current WordPress version.")
    parser.add_argument("--wp-version", default="", help="Current WordPress version, for example 7.2, to check Tested up to offline.")
    parser.add_argument("--max-bytes", type=int, default=10000, help="Readme size warning threshold.")
    parser.add_argument("--json", action="store_true", help="Print JSON.")
    parser.add_argument("--strict", action="store_true", help="Exit 2 when a FIX remains and no BLOCKER exists.")
    args = parser.parse_args()

    if args.readme == "-":
        text = sys.stdin.read()
        location = "<stdin>"
        path = None
    else:
        path = Path(args.readme)
        if not path.is_file():
            print(f"error: readme not found: {path}", file=sys.stderr)
            return 2
        text = read_text(path)
        location = str(path)

    plugin_version = args.plugin_version
    header: dict = {}
    if args.plugin_header:
        header = parse_plugin_header(read_text(Path(args.plugin_header)))
        plugin_version = plugin_version or header.get("Version", "")
    current_wp = args.wp_version
    if not current_wp and args.online:
        current_wp = latest_wordpress_version()

    plugin_dir = Path(args.plugin_dir) if args.plugin_dir else (path.parent if path else None)
    report = check_readme(
        text,
        location=location,
        plugin_version=plugin_version,
        slug=args.slug,
        plugin_dir=plugin_dir,
        max_bytes=args.max_bytes,
        header=header,
        current_wp=current_wp,
    )

    if args.online:
        result = official_validate(text)
        if "error" in result:
            report.add(
                "NOTE",
                "VALIDATOR-ONLINE",
                location,
                f"Official validator was not reached: {result['error']}",
                "Run the validator manually at https://wordpress.org/plugins/developers/readme-validator/.",
            )
        else:
            for item in result.get("fatal", []):
                report.add(
                    "BLOCKER",
                    "VALIDATOR-FATAL",
                    location,
                    item,
                    "Fix the fatal error before submission.",
                )
            for item in result.get("warnings", []):
                severity = "BLOCKER" if "license field is missing" in item.lower() else "FIX"
                report.add(
                    severity,
                    "VALIDATOR-WARNING",
                    location,
                    item,
                    "Resolve the warning; the validator may ignore the field or the directory may reject it.",
                )
            for item in result.get("notes", []):
                report.add(
                    "NOTE",
                    "VALIDATOR-NOTE",
                    location,
                    item,
                    "Optional improvement reported by the official validator.",
                )
            report.add(
                "NOTE",
                "VALIDATOR-SCOPE",
                location,
                "The official validator does not check plugin headers, code, SVN, assets, license compatibility, or claims.",
                "Keep the other audit steps in scope.",
            )

    scope = (
        f"Readme: {location}; size: {len(text.encode('utf-8'))} bytes; "
        f"name: {parsed_name(text)}; stable tag: {parse_readme(text)['fields'].get('Stable tag', 'missing')}; "
        f"plugin version: {plugin_version or 'not supplied'}; current WordPress: {current_wp or 'not supplied'}; online validator: "
        f"{'run' if args.online else 'not run'}."
    )
    return emit(report, scope, as_json=args.json, strict=args.strict)


def latest_wordpress_version(timeout: int = 20) -> str:
    """Read the current WordPress release from the public version-check API."""
    import json
    import urllib.request

    try:
        with urllib.request.urlopen("https://api.wordpress.org/core/version-check/1.7/", timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
        return str(data["offers"][0]["current"])
    except Exception:  # noqa: BLE001 - network evidence is optional
        return ""


def parsed_name(text: str) -> str:
    return parse_readme(text)["name"] or "missing"


if __name__ == "__main__":
    raise SystemExit(main())
