"""Shared helpers for the WordPress plugin preflight scripts.

Python 3.9+, standard library only. The scripts are evidence collectors, not a
replacement for Plugin Check, the official readme validator, or a human review.
"""

from __future__ import annotations

import base64
import html
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path

VALIDATOR_URL = "https://wordpress.org/plugins/developers/readme-validator/"
SEVERITY_ORDER = {"BLOCKER": 0, "FIX": 1, "NOTE": 2}
TEXT_SUFFIXES = {
    ".php",
    ".inc",
    ".phtml",
    ".js",
    ".mjs",
    ".cjs",
    ".css",
    ".scss",
    ".html",
    ".htm",
    ".json",
    ".txt",
    ".md",
    ".xml",
    ".yml",
    ".yaml",
    ".sh",
    ".ps1",
}
SKIP_DIRS = {
    ".git",
    ".svn",
    ".hg",
    "__pycache__",
    ".pytest_cache",
    ".idea",
    ".vscode",
    "node_modules",
    "bower_components",
    "__MACOSX",
}
BINARY_SUFFIXES = {
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".ico",
    ".svg",
    ".woff",
    ".woff2",
    ".ttf",
    ".otf",
    ".eot",
    ".zip",
    ".gz",
    ".tar",
    ".rar",
    ".7z",
    ".pdf",
    ".mp3",
    ".mp4",
    ".mov",
    ".avi",
    ".exe",
    ".dll",
    ".so",
    ".dylib",
    ".phar",
    ".bin",
    ".mo",
    ".pot",
}


@dataclass
class Finding:
    """One actionable finding."""

    severity: str
    rule: str
    location: str
    evidence: str
    fix: str


class Report:
    """A small collection of findings with a verdict and Markdown renderer."""

    def __init__(self, title: str) -> None:
        self.title = title
        self.findings: list[Finding] = []

    def add(
        self,
        severity: str,
        rule: str,
        location: str,
        evidence: str,
        fix: str,
    ) -> None:
        if severity not in SEVERITY_ORDER:
            raise ValueError(f"unknown severity: {severity}")
        self.findings.append(
            Finding(
                severity=severity,
                rule=rule,
                location=location,
                evidence=compact(evidence),
                fix=compact(fix),
            )
        )

    def extend(self, findings: list[Finding]) -> None:
        self.findings.extend(findings)

    def dedupe(self) -> None:
        seen: set[tuple[str, str, str, str]] = set()
        unique: list[Finding] = []
        for item in self.findings:
            key = (item.severity, item.rule, item.location, item.evidence)
            if key in seen:
                continue
            seen.add(key)
            unique.append(item)
        self.findings = unique

    def count(self, severity: str) -> int:
        return sum(1 for item in self.findings if item.severity == severity)

    def sorted(self) -> list[Finding]:
        return sorted(
            self.findings,
            key=lambda item: (SEVERITY_ORDER[item.severity], item.rule, item.location),
        )

    def verdict(self) -> str:
        blockers = self.count("BLOCKER")
        fixes = self.count("FIX")
        if blockers:
            return (
                f"NOT READY - {blockers} blocker(s) and {fixes} fix(es) "
                "found by the local scripts."
            )
        if fixes:
            return (
                f"READY WITH FIXES - 0 blockers and {fixes} fix(es) "
                "found by the local scripts."
            )
        return "READY - no blockers or fixes found by the local scripts."

    def exit_code(self, strict: bool = False) -> int:
        if self.count("BLOCKER"):
            return 1
        if strict and self.count("FIX"):
            return 2
        return 0

    def as_dict(self, scope: str = "") -> dict:
        return {
            "title": self.title,
            "scope": compact(scope),
            "verdict": self.verdict(),
            "counts": {
                "BLOCKER": self.count("BLOCKER"),
                "FIX": self.count("FIX"),
                "NOTE": self.count("NOTE"),
            },
            "findings": [asdict(item) for item in self.sorted()],
        }

    def render(self, scope: str = "") -> str:
        lines = [
            f"## Verdict",
            "",
            self.verdict(),
            "",
            "## Scope",
            "",
            compact(scope) or "Not stated.",
            "",
            "## Findings",
            "",
            "| ID | Severity | Rule | Location | Evidence | Fix |",
            "|---|---|---|---|---|---|",
        ]
        for index, item in enumerate(self.sorted(), start=1):
            lines.append(
                "| F{index} | {severity} | {rule} | {location} | {evidence} | {fix} |".format(
                    index=index,
                    severity=item.severity,
                    rule=escape_cell(item.rule),
                    location=escape_cell(item.location),
                    evidence=escape_cell(item.evidence),
                    fix=escape_cell(item.fix),
                )
            )
        if not self.findings:
            lines.append("| - | - | - | - | No findings. | - |")
        lines.extend(
            [
                "",
                "## Script Notes",
                "",
                "- Local checks are deterministic but incomplete.",
                "- Run Plugin Check on the release zip and the official readme validator.",
                "- Open the plugin in a clean WordPress install before submission.",
                "",
            ]
        )
        return "\n".join(lines)


def compact(value: str, limit: int = 500) -> str:
    text = re.sub(r"\s+", " ", str(value)).strip()
    if len(text) <= limit:
        return text
    return text[: limit - 3].rstrip() + "..."


def escape_cell(value: str) -> str:
    return compact(value).replace("|", "\\|")


def read_text(path: Path) -> str:
    data = path.read_bytes()
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    return data.decode("utf-8", errors="replace").replace("\r\n", "\n").replace("\r", "\n")


def parse_plugin_header(text: str) -> dict[str, str]:
    """Parse WordPress plugin headers from the first comment block that has one."""
    canonical = {
        "plugin name": "Plugin Name",
        "plugin uri": "Plugin URI",
        "description": "Description",
        "version": "Version",
        "requires at least": "Requires at least",
        "requires php": "Requires PHP",
        "author": "Author",
        "author uri": "Author URI",
        "license": "License",
        "license uri": "License URI",
        "text domain": "Text Domain",
        "domain path": "Domain Path",
        "network": "Network",
        "update uri": "Update URI",
        "requires plugins": "Requires Plugins",
    }
    for match in re.finditer(r"(?s)/\*.*?\*/", text):
        block = match.group(0)
        if re.search(r"(?i)plugin\s+name\s*:", block) is None:
            continue
        fields: dict[str, str] = {}
        for line in block.splitlines():
            line = re.sub(r"^\s*\*?\s*", "", line)
            key, sep, value = line.partition(":")
            if not sep:
                continue
            key = key.strip()
            value = value.strip()
            if key and value:
                fields[canonical.get(key.lower(), key)] = value
        return fields
    return {}


def plugin_header_from_file(path: Path) -> dict[str, str]:
    try:
        return parse_plugin_header(read_text(path))
    except OSError:
        return {}


def parse_readme(text: str) -> dict:
    """Parse the readme header, short description, sections, and subsections."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    result = {
        "name": "",
        "fields": {},
        "short_description": "",
        "sections": {},
        "subsections": {},
    }
    canonical = {
        "contributors": "Contributors",
        "donate link": "Donate link",
        "tags": "Tags",
        "requires at least": "Requires at least",
        "tested up to": "Tested up to",
        "stable tag": "Stable tag",
        "requires php": "Requires PHP",
        "license": "License",
        "license uri": "License URI",
        "requires plugins": "Requires Plugins",
    }
    if not lines:
        return result
    name_match = re.match(r"^===\s*(.*?)\s*===\s*$", lines[0].strip())
    if name_match:
        result["name"] = name_match.group(1).strip()

    fields: dict[str, str] = {}
    index = 1
    while index < len(lines):
        line = lines[index]
        if not line.strip():
            index += 1
            break
        key, sep, value = line.partition(":")
        if sep and key.strip() and not key.strip().startswith("="):
            key = canonical.get(key.strip().lower(), key.strip())
            fields[key] = value.strip()
            index += 1
            continue
        break
    result["fields"] = fields

    while index < len(lines) and not lines[index].strip():
        index += 1
    if index < len(lines) and not lines[index].startswith("=="):
        result["short_description"] = lines[index].strip()

    current = ""
    for line in lines[index:]:
        section = re.match(r"^==\s*(.*?)\s*==\s*$", line.strip())
        if section:
            current = section.group(1).strip()
            result["sections"].setdefault(current, [])
            continue
        sub = re.match(r"^=\s*(.*?)\s*=\s*$", line.strip())
        if sub and current:
            result["subsections"].setdefault(current, []).append(sub.group(1).strip())
            result["sections"][current].append(line)
            continue
        if current:
            result["sections"][current].append(line)
    return result


# Directory rules mirrored from Plugin Check (WordPress/plugin-check, Trademarks_Check,
# File_Type_Check, OffloadingServicesTrait, ShortURLSniff, URL_Utils, License_Utils) and the
# WordPress.org upload handler (class-upload-handler.php). Checked 2026-12-11.
# A term ending in "-" may not begin the slug; other terms may not appear anywhere.
TRADEMARK_TERMS = (
    "adobe-", "adsense-", "advanced-custom-fields-", "adwords-", "akismet-",
    "all-in-one-wp-migration", "amazon-", "android-", "apple-", "applenews-", "applepay-",
    "aws-", "azon-", "bbpress-", "bing-", "booking-com", "bootstrap-", "buddypress-",
    "chatgpt-", "chat-gpt-", "cloudflare-", "contact-form-7-", "cpanel-", "disqus-", "divi-",
    "dropbox-", "easy-digital-downloads-", "elementor-", "envato-", "fbook", "facebook",
    "fb-", "fb-messenger", "fedex-", "feedburner", "firefox-", "fontawesome-",
    "font-awesome-", "ganalytics-", "gberg", "github-", "givewp-", "google-", "googlebot-",
    "googles-", "gravity-form-", "gravity-forms-", "gravityforms-", "gtmetrix-", "gutenberg",
    "guten-", "hubspot-", "ig-", "insta-", "instagram", "internet-explorer-", "ios-",
    "jetpack-", "macintosh-", "macos-", "mailchimp-", "microsoft-", "ninja-forms-", "oculus",
    "onlyfans-", "only-fans-", "opera-", "paddle-", "paypal-", "pinterest-", "plugin",
    "skype-", "stripe-", "tiktok-", "tik-tok-", "trustpilot", "twitch-", "twitter-", "tweet",
    "ups-", "usps-", "vvhatsapp", "vvcommerce", "vva-", "vvoo", "wa-", "webpush-vn",
    "wh4tsapps", "whatsapp", "whats-app", "watson", "windows-", "wocommerce", "woocom-",
    "woocommerce", "woocomerce", "woo-commerce", "woo-", "wo-", "wordpress", "wordpess",
    "wpress", "wp", "wc", "wp-mail-smtp-", "yandex-", "yahoo-", "yoast", "youtube-",
    "you-tube-",
)
TRADEMARK_WARN_ONLY = {"wp", "wc"}
TRADEMARK_TOKEN_TERMS = {"wp", "wc"}
TRADEMARK_FOR_USE = {"woocommerce"}
TRADEMARK_PORTMANTEAUS = ("woo",)
RESERVED_SLUGS = {
    "about", "admin", "browse", "category", "developers", "developer", "featured", "filter",
    "new", "page", "plugins", "popular", "post", "search", "tag", "updated", "upload",
    "wp-admin", "jquery", "wordpress", "akismet-anti-spam", "site-kit-by-google",
    "yoast-seo", "woo", "wp-media-folder", "wp-file-download",
}
DISCOURAGED_DOMAINS = ("example.com", "example.net", "example.org", "yourdomain.com", "yourwebsite.com")
OFFLOADING_HOSTS = re.compile(
    r"(code\.jquery\.com|(?<!api\.)cloudflare\.com|cdn\.jsdelivr\.net|cdn\.rawgit\.com|"
    r"code\.getmdl\.io|bootstrapcdn|cl\.ly|cdn\.datatables\.net|aspnetcdn\.com|"
    r"ajax\.googleapis\.com|webfonts\.zoho\.com|raw\.githubusercontent\.com|github\.com/.*/raw|"
    r"unpkg\.com|imgur\.com|rawgit\.com|amazonaws\.com|cdn\.tiny\.cloud|tiny\.cloud|"
    r"tailwindcss\.com|herokuapp\.com|(?<!fonts\.)gstatic\.com|kit\.fontawesome|"
    r"use\.fontawesome|googleusercontent\.com|placeholder\.com|s\.w\.org)",
    re.I,
)
SHORT_URL_DOMAINS = (
    "adf.ly", "bit.do", "bit.ly", "clck.ru", "cutt.ly", "df.ly", "goo.gl", "is.gd", "lc.chat",
    "ow.ly", "polr.me", "rb.gy", "s2r.co", "short.link", "shorturl.at", "soo.gd", "tiny.cc",
    "tinyurl.com", "v.gd",
)
CORE_LIBRARY_FILES = re.compile(
    "(" + ")|(".join(
        (
            r"(?<![.|-])jquery(-[0-9|.]*)?(\.slim)?(\.min)?\.js$",
            r"jquery-ui(-[0-9|.]*)?(\.slim)?(\.min)?\.js$",
            r"jquery\.color(\.slim)?(\.min)?\.js$",
            r"jquery\.ui\.touch-punch", r"jquery\.hoverintent", r"jquery\.imgareaselect",
            r"jquery\.hotkeys", r"jquery\.ba-serializeobject", r"jquery\.query-object",
            r"jquery\.suggest", r"polyfill(\.min)?\.js$", r"iris(\.min)?\.js$",
            r"backbone(\.min)?\.js$", r"clipboard(\.min)?\.js$", r"closest(\.min)?\.js$",
            r"codemirror(\.min)?\.js$", r"formdata(\.min)?\.js$", r"json2(\.min)?\.js$",
            r"lodash(\.min)?\.js$", r"masonry(\.pkgd)(\.min)?\.js$",
            r"mediaelement-and-player(\.min)?\.js$", r"moment(\.min)?\.js$",
            r"plupload(\.full)(\.min)?\.js$", r"thickbox(\.min)?\.js$", r"twemoji(\.min)?\.js$",
            r"underscore([.|-]min)?\.js$", r"moxie(\.min)?\.js$", r"zxcvbn(\.min)?\.js$",
            r"getid3\.php$", r"pclzip\.lib\.php$", r"PasswordHash\.php$", r"PHPMailer\.php$",
            r"SimplePie\.php$",
        )
    ) + ")",
    re.I,
)
GPL_COMPATIBLE = re.compile(
    r"GPL|EUPL|GNU|MIT|FreeBSD|New BSD|0BSD|BSD[\s\-]*[23][\s\-]*Clause|OpenLDAP|Expat|"
    r"Apache\s*-?\s*(?:License\s*)?(?:v(?:ersion)?\s*)?2|MPL\s*-?\s*2|ISC|CC0|Unlicense|WTFPL|"
    r"BlueOak|Do\s+What\s+The\s+F\S*\s+You\s+Want",
    re.I,
)
PLACEHOLDER_CONTRIBUTORS = {
    "username", "your-name", "your-username", "your-wordpress-username",
    "your_wordpress_username", "yourusername", "yourwordpressusername",
}


def slugify(value: str) -> str:
    """Approximate sanitize_title_with_dashes() for ASCII names."""
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def trademark_hit(slug: str) -> tuple[str, str] | None:
    """Return (term, kind) when a slug breaks the Plugin Check trademark rules.

    kind is "begin" (term may not start the slug), "anywhere" (term may not appear),
    "for-use" (only "for/with/using/and <term>" is allowed), or "warn" (wp/wc tokens).
    """
    slug = slug.lower()
    for term in TRADEMARK_TERMS:
        if term.endswith("-"):
            if slug.startswith(term):
                return term.rstrip("-"), "begin"
            continue
        if term in TRADEMARK_TOKEN_TERMS:
            found = re.search(rf"(?:^|-){re.escape(term)}(?:-|$)", slug) is not None
        else:
            found = term in slug
        if not found:
            continue
        if term in TRADEMARK_FOR_USE:
            for pattern in (f"-for-{term}", f"-with-{term}", f"-using-{term}", f"-and-{term}"):
                if pattern in slug and term not in slug.replace(pattern, ""):
                    found = False
                    break
            if not found:
                continue
            return term, "for-use"
        return term, "warn" if term in TRADEMARK_WARN_ONLY else "anywhere"
    for portmanteau in TRADEMARK_PORTMANTEAUS:
        if slug.startswith(portmanteau):
            return portmanteau, "begin"
    return None


def discouraged_domain(url: str) -> str:
    host = urllib.parse.urlparse(url if "//" in url else f"//{url}").netloc.lower().split(":")[0]
    for domain in DISCOURAGED_DOMAINS:
        if host == domain or host.endswith("." + domain):
            return domain
    return ""


def split_tags(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def is_version(value: str) -> bool:
    return bool(re.fullmatch(r"\d+(?:\.\d+)*", value.strip()))


def is_semver(value: str) -> bool:
    return bool(re.fullmatch(r"\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?", value.strip()))


def version_tuple(value: str) -> tuple[int, ...]:
    parts = []
    for item in value.strip().split("."):
        if not item.isdigit():
            return ()
        parts.append(int(item))
    return tuple(parts)


def strip_html(fragment: str) -> str:
    text = re.sub(r"(?s)<script.*?</script>", " ", fragment)
    text = re.sub(r"(?s)<style.*?</style>", " ", text)
    text = re.sub(r"<[^>]+>", "\n", text)
    text = html.unescape(text)
    lines = [compact(line) for line in text.splitlines()]
    return "\n".join(line for line in lines if line)


def official_validate(readme_text: str, timeout: int = 30) -> dict:
    """Submit a readme to the official WordPress.org validator and parse the result."""
    encoded = base64.b64encode(readme_text.encode("utf-8")).decode("ascii")
    body = urllib.parse.urlencode(
        {"readme_visible": readme_text, "readme_contents": encoded}
    ).encode("utf-8")
    request = urllib.request.Request(
        VALIDATOR_URL,
        data=body,
        headers={
            "User-Agent": "wordpress-plugin-requirements/0.2 (+https://github.com/MADEVAL/Wordpress-Plugin-Requirements)",
            "Content-Type": "application/x-www-form-urlencoded",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            page = response.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        return {"error": str(error)}
    return parse_validator_page(page)


def parse_validator_page(page: str) -> dict:
    result: dict[str, list[str]] = {"fatal": [], "warnings": [], "notes": []}
    labels = {
        "fatal": r"Fatal Errors?",
        "warnings": r"Warnings?",
        "notes": r"Notes?",
    }
    for key, label in labels.items():
        pattern = re.compile(
            rf"(?is)<h3[^>]*>\s*{label}\s*:?\s*</h3>.*?<ul[^>]*>(.*?)</ul>"
        )
        match = pattern.search(page)
        if not match:
            continue
        for item in re.findall(r"(?is)<li[^>]*>(.*?)</li>", match.group(1)):
            text = re.sub(r"<[^>]+>", " ", item)
            text = html.unescape(text)
            text = compact(text, 600)
            if text:
                result[key].append(text)
    if any(result.values()):
        return result

    start = page.find("<main")
    fragment = page[start:] if start >= 0 else page
    marker = fragment.find("paste your")
    if marker > 0:
        fragment = fragment[:marker]
    text = strip_html(fragment)
    current = ""
    for line in text.splitlines():
        lowered = line.lower().rstrip(":")
        if lowered == "fatal errors":
            current = "fatal"
            continue
        if lowered == "warnings":
            current = "warnings"
            continue
        if lowered == "notes":
            current = "notes"
            continue
        if current and line.strip():
            result[current].append(line.strip())
    return result


def iter_plugin_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts):
            continue
        files.append(path)
    return files


def find_main_file(root: Path) -> tuple[Path | None, dict[str, str]]:
    candidates: list[tuple[Path, dict[str, str]]] = []
    for path in sorted(root.glob("*.php")):
        header = plugin_header_from_file(path)
        if header.get("Plugin Name"):
            candidates.append((path, header))
    if candidates:
        return candidates[0]
    for path in iter_plugin_files(root):
        if path.suffix.lower() != ".php":
            continue
        header = plugin_header_from_file(path)
        if header.get("Plugin Name"):
            candidates.append((path, header))
    if candidates:
        return candidates[0]
    return None, {}


def image_size(path: Path) -> tuple[int, int] | None:
    """Return image dimensions for PNG, JPEG, GIF, and simple SVG files."""
    suffix = path.suffix.lower()
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if suffix == ".png" and len(data) >= 24 and data[:8] == b"\x89PNG\r\n\x1a\n":
        return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
    if suffix == ".gif" and len(data) >= 10 and data[:3] == b"GIF":
        return int.from_bytes(data[6:8], "little"), int.from_bytes(data[8:10], "little")
    if suffix in {".jpg", ".jpeg"} and data[:2] == b"\xff\xd8":
        index = 2
        while index + 9 < len(data):
            if data[index] != 0xFF:
                index += 1
                continue
            marker = data[index + 1]
            if marker in {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}:
                height = int.from_bytes(data[index + 5 : index + 7], "big")
                width = int.from_bytes(data[index + 7 : index + 9], "big")
                return width, height
            if marker in {0xD8, 0xD9}:
                index += 2
                continue
            length = int.from_bytes(data[index + 2 : index + 4], "big")
            if length < 2:
                break
            index += 2 + length
    if suffix == ".svg":
        text = data.decode("utf-8", errors="replace")
        width = re.search(r'\bwidth=["\']([0-9.]+)(?:px)?["\']', text)
        height = re.search(r'\bheight=["\']([0-9.]+)(?:px)?["\']', text)
        if width and height:
            return int(float(width.group(1))), int(float(height.group(1)))
        viewbox = re.search(
            r'\bviewBox=["\']\s*[0-9.-]+\s+[0-9.-]+\s+([0-9.]+)\s+([0-9.]+)\s*["\']',
            text,
            re.I,
        )
        if viewbox:
            return int(float(viewbox.group(1))), int(float(viewbox.group(2)))
    return None


def format_bytes(size: int) -> str:
    if size >= 1024 * 1024:
        return f"{size / (1024 * 1024):.1f} MB"
    if size >= 1024:
        return f"{size / 1024:.1f} KB"
    return f"{size} bytes"


def emit(report: Report, scope: str, as_json: bool, strict: bool) -> int:
    report.dedupe()
    if as_json:
        print(json.dumps(report.as_dict(scope), indent=2, ensure_ascii=False))
    else:
        print(report.render(scope))
    return report.exit_code(strict=strict)


def configure_stdout() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except AttributeError:
            pass
