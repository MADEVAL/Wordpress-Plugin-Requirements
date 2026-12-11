#!/usr/bin/env python3
"""Check a WordPress.org SVN checkout layout, tags, and top-level assets.

Usage:
    python svn_check.py path/to/svn-checkout --slug my-plugin
    python svn_check.py path/to/svn-checkout --json --strict

Exit codes: 0 no blockers, 1 blocker, 2 fix with --strict.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from _common import (
    Report,
    configure_stdout,
    emit,
    find_main_file,
    format_bytes,
    image_size,
    iter_plugin_files,
    parse_readme,
    read_text,
)

NORMAL_BANNER = re.compile(r"^banner-772x250(?:-[a-z]{2,3}(?:_[A-Z]{2})?)?\.(?:png|jpe?g)$", re.I)
RETINA_BANNER = re.compile(r"^banner-1544x500(?:-[a-z]{2,3}(?:_[A-Z]{2})?)?\.(?:png|jpe?g)$", re.I)
ICON_128 = re.compile(r"^icon-128x128(?:-[a-z]{2,3}(?:_[A-Z]{2})?)?\.(?:png|jpe?g|gif)$", re.I)
ICON_256 = re.compile(r"^icon-256x256(?:-[a-z]{2,3}(?:_[A-Z]{2})?)?\.(?:png|jpe?g|gif)$", re.I)
SCREENSHOT = re.compile(r"^screenshot-(\d+)(?:-[a-z]{2,3}(?:_[A-Z]{2})?)?\.(?:png|jpe?g|gif)$", re.I)
TAG_NAME = re.compile(r"^\d+(?:\.\d+)*$")


def check_svn(root: Path, slug: str) -> tuple[Report, str]:
    report = Report("svn")
    trunk = root / "trunk"
    if not trunk.is_dir():
        report.add("BLOCKER", "SVN-TRUNK", str(root), "No trunk/ directory found.", "Check out the plugin SVN root; code belongs directly in trunk/.")
        return report, f"SVN checkout: {root}; slug: {slug or 'not supplied'}."

    main, header = find_main_file(trunk)
    resolved_slug = slug or (main.stem if main else "")
    if not main:
        report.add("BLOCKER", "SVN-MAIN", "trunk", "No PHP file with a Plugin Name header in trunk/.", "Put the main plugin file directly in trunk/.")
    else:
        report.extend(check_trunk(trunk, main, header, resolved_slug))
    report.extend(check_tags(root, resolved_slug))
    report.extend(check_assets(root, trunk, resolved_slug))
    report.extend(check_trunk_hygiene(trunk))

    scope = (
        f"SVN checkout: {root}; slug: {resolved_slug or 'not supplied'}; "
        f"trunk main file: {main.name if main else 'missing'}; "
        f"tags: {count_tags(root)}; assets: {'present' if (root / 'assets').is_dir() else 'missing'}."
    )
    return report, scope


def check_trunk(trunk: Path, main: Path, header: dict, slug: str) -> list:
    from _common import Finding

    findings: list[Finding] = []
    rel = str(main.relative_to(trunk))
    if main.parent != trunk:
        findings.append(
            Finding("BLOCKER", "SVN-MAIN-NESTED", rel, "Main plugin file is inside a subfolder of trunk/.", "Move it directly into trunk/; nested plugin folders break the zip generator.")
        )
    if slug and main.name != f"{slug}.php":
        findings.append(
            Finding("BLOCKER", "SVN-MAIN-NAME", rel, f"Main file is '{main.name}', expected '{slug}.php'.", "Rename the main file to match the slug.")
        )
    if slug and (trunk / slug / f"{slug}.php").is_file():
        findings.append(
            Finding("BLOCKER", "SVN-MAIN-NESTED", f"trunk/{slug}/{slug}.php", "Plugin is wrapped in its own folder inside trunk/.", "Move the files up one level.")
        )
    readme = trunk / "readme.txt"
    if not readme.is_file():
        findings.append(
            Finding("BLOCKER", "SVN-README", "trunk/readme.txt", "trunk/readme.txt is missing.", "Add readme.txt directly in trunk/.")
        )
    else:
        text = read_text(readme)
        parsed = parse_readme(text)
        stable = parsed["fields"].get("Stable tag", "")
        version = header.get("Version", "")
        if not stable:
            findings.append(Finding("BLOCKER", "SVN-STABLE", "trunk/readme.txt", "Stable tag is missing.", "Set Stable tag to the release version."))
        elif stable.lower() == "trunk":
            findings.append(Finding("BLOCKER", "SVN-STABLE", "trunk/readme.txt", "Stable tag is trunk.", "Use a numeric version; trunk is not supported for new plugins."))
        elif not re.fullmatch(r"\d+(?:\.\d+)*", stable):
            findings.append(Finding("BLOCKER", "SVN-STABLE", "trunk/readme.txt", f"Stable tag '{stable}' is not numeric.", "Use numbers and periods only."))
        if stable and version and stable != version:
            findings.append(
                Finding("BLOCKER", "SVN-STABLE", "trunk/readme.txt", f"Stable tag '{stable}' does not match Version '{version}'.", "Synchronize the readme and main file before tagging.")
            )
        if len(text.encode("utf-8")) > 10000:
            findings.append(Finding("FIX", "SVN-README-SIZE", "trunk/readme.txt", f"Readme is {len(text.encode('utf-8'))} bytes.", "Move old changelog entries to changelog.txt."))
        if stable and re.fullmatch(r"\d+(?:\.\d+)*", stable) and (trunk.parent / "tags").is_dir() and not (trunk.parent / "tags" / stable).is_dir():
            findings.append(
                Finding("BLOCKER", "SVN-STABLE-TAG-MISSING", "trunk/readme.txt", f"Stable tag '{stable}' has no tags/{stable}/ folder.", f"Create it with 'svn cp trunk tags/{stable}'; otherwise the directory falls back to trunk and users may get the wrong code.")
            )
    return findings


def check_tags(root: Path, slug: str) -> list:
    from _common import Finding

    findings: list[Finding] = []
    tags = root / "tags"
    if not tags.is_dir():
        findings.append(Finding("NOTE", "SVN-TAGS", "tags", "No tags/ directory found.", "Tag each release; Stable tag should point to a tag, not trunk."))
        return findings
    directories = sorted(path for path in tags.iterdir() if path.is_dir())
    if not directories:
        findings.append(Finding("NOTE", "SVN-TAGS", "tags", "No release tags found.", "Create a tag from trunk for each release."))
        return findings
    if len(directories) > 3:
        findings.append(
            Finding("NOTE", "SVN-TAGS", "tags", f"{len(directories)} release tags are present.", "Keep only the last one or two older releases; SVN is not a version archive.")
        )
    for tag in directories:
        name = tag.name
        if not TAG_NAME.fullmatch(name):
            findings.append(
                Finding("FIX", "SVN-TAG-NAME", f"tags/{name}", f"Tag '{name}' is not numeric.", "Use numbers and periods only, for example 1.2.3.")
            )
        readme = tag / "readme.txt"
        if not readme.is_file():
            findings.append(
                Finding("FIX", "SVN-TAG-README", f"tags/{name}/readme.txt", "Tag has no readme.txt.", "Copy trunk to the tag after updating Stable tag.")
            )
        else:
            parsed = parse_readme(read_text(readme))
            stable = parsed["fields"].get("Stable tag", "")
            if stable and stable != name:
                findings.append(
                    Finding("FIX", "SVN-TAG-STABLE", f"tags/{name}/readme.txt", f"Tag readme Stable tag is '{stable}'.", "The readme inside the tag should declare the same Stable tag.")
                )
        main, tag_header = find_main_file(tag)
        tag_version = tag_header.get("Version", "") if main else ""
        if main and tag_version and TAG_NAME.fullmatch(name) and tag_version != name:
            findings.append(
                Finding("BLOCKER", "SVN-TAG-VERSION", f"tags/{name}/{main.name}", f"Version header is '{tag_version}' but the tag is '{name}'.", "WordPress.org does not import a release whose Version differs from its tag; fix the header and tag again.")
            )
        if not main:
            findings.append(
                Finding("FIX", "SVN-TAG-MAIN", f"tags/{name}", "Tag has no main plugin file.", "Create the tag from a complete trunk, not from a partial copy.")
            )
        elif slug and main.name != f"{slug}.php":
            findings.append(
                Finding("FIX", "SVN-TAG-MAIN", f"tags/{name}/{main.name}", f"Tag main file is '{main.name}', expected '{slug}.php'.", "Keep the same file structure in every tag.")
            )
    return findings


def check_assets(root: Path, trunk: Path, slug: str) -> list:
    from _common import Finding

    findings: list[Finding] = []
    if (trunk / "assets").exists():
        findings.append(
            Finding("BLOCKER", "SVN-ASSETS", "trunk/assets", "Assets are inside trunk/.", "Move banners, icons, and screenshots to the top-level /assets directory.")
        )
    assets = root / "assets"
    if not assets.is_dir():
        findings.append(
            Finding("NOTE", "SVN-ASSETS", "assets", "No top-level assets/ directory found.", "Add a banner, icon, and screenshots when available.")
        )
        return findings

    files = [path for path in assets.rglob("*") if path.is_file()]
    names = {path.name.lower(): path for path in files}
    normal_banners = [path for path in files if NORMAL_BANNER.fullmatch(path.name)]
    retina_banners = [path for path in files if RETINA_BANNER.fullmatch(path.name)]
    if retina_banners and not normal_banners:
        findings.append(
            Finding("BLOCKER", "ASSET-BANNER", "assets", "A retina banner exists without a 772x250 banner.", "Add banner-772x250; the retina image is only an add-on.")
        )
    for path in normal_banners + retina_banners:
        expected = (772, 250) if path in normal_banners else (1544, 500)
        actual = image_size(path)
        if actual and actual != expected:
            findings.append(
                Finding("BLOCKER", "ASSET-BANNER", f"assets/{path.name}", f"Banner is {actual[0]}x{actual[1]}, expected {expected[0]}x{expected[1]}.", "Export the exact dimensions; do not rename a differently sized image.")
            )
        if path.stat().st_size > 4 * 1024 * 1024:
            findings.append(Finding("FIX", "ASSET-SIZE", f"assets/{path.name}", f"Banner is {format_bytes(path.stat().st_size)}.", "Keep banners under 4 MB."))

    icons = [path for path in files if path.name.lower().startswith("icon-")]
    for path in icons:
        if ICON_128.fullmatch(path.name):
            expected = (128, 128)
        elif ICON_256.fullmatch(path.name):
            expected = (256, 256)
        elif path.name.lower() == "icon.svg":
            expected = None
        else:
            findings.append(Finding("NOTE", "ASSET-ICON", f"assets/{path.name}", "Icon filename does not match a known size.", "Use icon-128x128, icon-256x256, or icon.svg."))
            continue
        if expected:
            actual = image_size(path)
            if actual and actual != expected:
                findings.append(Finding("BLOCKER", "ASSET-ICON", f"assets/{path.name}", f"Icon is {actual[0]}x{actual[1]}, expected {expected[0]}x{expected[1]}.", "Export the exact dimensions."))
        if path.stat().st_size > 1024 * 1024:
            findings.append(Finding("FIX", "ASSET-SIZE", f"assets/{path.name}", f"Icon is {format_bytes(path.stat().st_size)}.", "Keep icons under 1 MB."))
    if "icon.svg" in names and not any(name.startswith("icon-") and (name.endswith(".png") or name.endswith(".jpg") or name.endswith(".gif")) for name in names):
        findings.append(Finding("NOTE", "ASSET-ICON", "assets/icon.svg", "SVG icon has no raster fallback.", "Ship a PNG icon as a fallback."))

    for path in files:
        lower = path.name.lower()
        rel = path.relative_to(assets).as_posix()
        if rel.startswith("blueprints/"):
            continue
        if lower.startswith("banner-") and not re.fullmatch(r"banner-(?:772x250|1544x500)(?:-[a-z]{2,3}(?:_[a-z]{2})?|-rtl)?\.(?:png|jpg)", path.name, re.I):
            findings.append(Finding("FIX", "ASSET-NAME", f"assets/{rel}", "Banner name or extension is not recognized.", "Use banner-772x250.(png|jpg) or banner-1544x500.(png|jpg), optionally with -rtl or a locale such as -es or -es_ES."))
        elif lower.startswith("icon") and not re.fullmatch(r"icon-(?:128x128|256x256)\.(?:png|jpg|gif)|icon\.svg", lower):
            findings.append(Finding("FIX", "ASSET-NAME", f"assets/{rel}", "Icon name or extension is not recognized.", "Use icon-128x128.(png|jpg|gif), icon-256x256.(png|jpg|gif), or icon.svg."))
        elif lower.startswith("screenshot-") and not re.fullmatch(r"screenshot-\d+(?:-[a-z]{2,3}(?:_[A-Z]{2})?)?\.(?:png|jpg)", path.name):
            findings.append(Finding("FIX", "ASSET-NAME", f"assets/{rel}", "Screenshot name or extension is not recognized.", "Use lowercase screenshot-N.png or screenshot-N.jpg, optionally screenshot-N-de.png for a locale."))
        elif not lower.startswith(("banner-", "icon", "screenshot-")):
            findings.append(Finding("NOTE", "ASSET-UNKNOWN", f"assets/{rel}", "File in assets/ is not a banner, icon, screenshot, or blueprint.", "The directory ignores it; remove it to keep the assets folder clean."))

    screenshots = [path for path in files if SCREENSHOT.fullmatch(path.name)]
    for path in screenshots:
        if path.name != path.name.lower():
            findings.append(Finding("FIX", "ASSET-CASE", f"assets/{path.name}", "Screenshot filename is not lowercase.", "Use lowercase screenshot-N.png or screenshot-N.jpg."))
        if path.stat().st_size > 10 * 1024 * 1024:
            findings.append(Finding("FIX", "ASSET-SIZE", f"assets/{path.name}", f"Screenshot is {format_bytes(path.stat().st_size)}.", "Keep screenshots under 10 MB."))
    readme = trunk / "readme.txt"
    if readme.is_file():
        parsed = parse_readme(read_text(readme))
        captions = sum(1 for line in parsed["sections"].get("Screenshots", []) if re.match(r"^\s*\d+\.\s+\S", line))
        if captions and captions != len(screenshots):
            findings.append(
                Finding("FIX", "ASSET-SCREENSHOTS", "assets", f"{captions} caption(s) in readme, {len(screenshots)} screenshot image(s) in assets.", "Keep one caption per screenshot-N file.")
            )
    blueprint = assets / "blueprints" / "blueprint.json"
    if blueprint.is_file():
        try:
            data = json.loads(read_text(blueprint))
            if not isinstance(data, dict) or not data.get("steps"):
                findings.append(Finding("NOTE", "ASSET-BLUEPRINT", "assets/blueprints/blueprint.json", "Blueprint is valid JSON but has no steps.", "Add the setup steps needed for the preview."))
            else:
                findings.append(Finding("NOTE", "ASSET-BLUEPRINT", "assets/blueprints/blueprint.json", "Preview blueprint present.", "Enable the public preview from the plugin Advanced screen after testing it."))
        except json.JSONDecodeError as error:
            findings.append(Finding("FIX", "ASSET-BLUEPRINT", "assets/blueprints/blueprint.json", f"Invalid JSON: {error}", "Fix the JSON before enabling the preview."))
    findings.append(Finding("NOTE", "ASSET-MIME", "assets", "SVN MIME types were not checked.", "Run svn propset svn:mime-type for PNG and JPEG files to avoid download prompts."))
    return findings


def check_trunk_hygiene(trunk: Path) -> list:
    from _common import Finding

    findings: list[Finding] = []
    files = iter_plugin_files(trunk)
    for path in files:
        rel = path.relative_to(trunk)
        lower = rel.as_posix().lower()
        if path.name.lower() in {".gitignore", ".gitattributes"}:
            findings.append(Finding("FIX", "SVN-DEV", f"trunk/{rel.as_posix()}", "Version control file in trunk.", "Do not ship .gitignore or .gitattributes to users."))
        if path.suffix.lower() in {".zip", ".tar", ".gz", ".rar", ".7z"}:
            findings.append(Finding("BLOCKER", "SVN-ARCHIVE", f"trunk/{rel.as_posix()}", "Compressed archive in trunk.", "Remove nested archives."))
        if "node_modules" in rel.parts or "tests" in rel.parts or "test" in rel.parts:
            findings.append(Finding("FIX", "SVN-DEV", f"trunk/{rel.as_posix()}", "Development or test content in trunk.", "Remove it from the release."))
        if "vendor" in rel.parts:
            findings.append(Finding("NOTE", "SVN-VENDOR", f"trunk/{rel.as_posix()}", "Vendored dependency in trunk.", "Keep only runtime dependencies; include composer.json."))
    if (trunk / "vendor").is_dir() and not (trunk / "composer.json").is_file():
        findings.append(Finding("FIX", "SVN-COMPOSER", "trunk/composer.json", "vendor/ exists but composer.json is missing.", "Include composer.json."))
    return findings


def count_tags(root: Path) -> int:
    tags = root / "tags"
    if not tags.is_dir():
        return 0
    return sum(1 for path in tags.iterdir() if path.is_dir())


def main() -> int:
    configure_stdout()
    parser = argparse.ArgumentParser(description="Check a WordPress.org SVN checkout layout.")
    parser.add_argument("root", help="Path to the SVN checkout root with trunk/, tags/, and assets/.")
    parser.add_argument("--slug", default="", help="Plugin slug.")
    parser.add_argument("--json", action="store_true", help="Print JSON.")
    parser.add_argument("--strict", action="store_true", help="Exit 2 when a FIX remains and no BLOCKER exists.")
    args = parser.parse_args()

    root = Path(args.root)
    if not root.is_dir():
        print(f"error: directory not found: {root}", file=sys.stderr)
        return 2
    report, scope = check_svn(root, args.slug)
    return emit(report, scope, as_json=args.json, strict=args.strict)


if __name__ == "__main__":
    raise SystemExit(main())
