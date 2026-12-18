import base64
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skills" / "wordpress-plugin-requirements" / "scripts"
PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/p9sAAAAASUVORK5CYII="
)


def run(script: str, *arguments: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), *arguments],
        capture_output=True,
        text=True,
        check=False,
    )


def write_plugin(root: Path, name: str = "Demo Widget", version: str = "1.2.3") -> Path:
    plugin = root / "demo-plugin"
    plugin.mkdir(parents=True)
    (plugin / "demo-plugin.php").write_text(
        textwrap.dedent(
            f"""\
            <?php
            /*
             * Plugin Name: {name}
             * Description: A demo widget.
             * Version: {version}
             * Requires at least: 6.4
             * Requires PHP: 7.4
             * Author: Demo
             * License: GPLv2 or later
             * License URI: https://www.gnu.org/licenses/gpl-2.0.html
             * Text Domain: demo-plugin
             */
            if ( ! defined( 'ABSPATH' ) ) {{ exit; }}
            function demo_widget_init() {{
                echo esc_html( $_REQUEST['x'] );
            }}
            add_action( 'init', 'demo_widget_init' );
            """
        ),
        encoding="utf-8",
    )
    (plugin / "readme.txt").write_text(
        textwrap.dedent(
            f"""\
            === {name} ===
            Contributors: demo
            Tags: one, two, three, four, five, six
            Requires at least: 6.4
            Tested up to: 7.2
            Stable tag: {version}
            Requires PHP: 7.4
            License: GPLv2 or later
            License URI: https://www.gnu.org/licenses/gpl-2.0.html

            A demo widget.

            == Description ==

            Demo.

            == Changelog ==

            = {version} =
            * Initial release.
            """
        ),
        encoding="utf-8",
    )
    return plugin


class ReadmeCheckTests(unittest.TestCase):
    def test_restricted_name_tags_and_stable_tag(self):
        with tempfile.TemporaryDirectory() as directory:
            plugin = write_plugin(Path(directory), name="Demo Plugin", version="1.2.3")
            result = run(
                "readme_check.py",
                str(plugin / "readme.txt"),
                "--plugin-version",
                "1.2.4",
            )
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("README-NAME-RESTRICTED", result.stdout)
            self.assertIn("README-TAGS", result.stdout)
            self.assertIn("README-STABLE", result.stdout)


class PluginScanTests(unittest.TestCase):
    def test_stored_data_prefix_and_short_prefix(self):
        with tempfile.TemporaryDirectory() as directory:
            plugin = write_plugin(Path(directory))
            (plugin / "data.php").write_text(
                "<?php\nset_transient( 'wrong_key', 1, 60 );\nupdate_post_meta( 1, '_wrong_meta', 'x' );\n",
                encoding="utf-8",
            )
            result = run("plugin_scan.py", str(plugin), "--slug", "demo-plugin", "--prefix", "demo")
            self.assertIn("PREFIX-DATA", result.stdout)
            short = run("plugin_scan.py", str(plugin), "--slug", "demo-plugin", "--prefix", "bb")
            self.assertIn("PREFIX-SHORT", short.stdout)

    def test_header_restricted_name(self):
        with tempfile.TemporaryDirectory() as directory:
            plugin = write_plugin(Path(directory), name="Demo Plugin")
            result = run("plugin_scan.py", str(plugin), "--slug", "demo-plugin")
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("HEADER-NAME-RESTRICTED", result.stdout)

    def test_common_blockers_and_prefix(self):
        with tempfile.TemporaryDirectory() as directory:
            plugin = write_plugin(Path(directory))
            (plugin / "bad.php").write_text("<?php\nALLOW_UNFILTERED_UPLOADS\n", encoding="utf-8")
            (plugin / "uninstall.php").write_text("<?php\necho 1;\n", encoding="utf-8")
            (plugin / "tests").mkdir()
            (plugin / "tests" / "test.php").write_text("<?php\n", encoding="utf-8")
            (plugin / "other.php").write_text("<?php\nfunction other_init() {}\n", encoding="utf-8")
            result = run("plugin_scan.py", str(plugin), "--slug", "demo-plugin", "--prefix", "demo")
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("PHP-UNFILTERED", result.stdout)
            self.assertIn("UNINSTALL-GUARD", result.stdout)
            self.assertIn("PLUGIN-DEV", result.stdout)
            self.assertIn("PREFIX-GLOBAL", result.stdout)

    def test_zip_layout_detection(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plugin = write_plugin(root)
            archive = root / "demo-plugin.zip"
            import zipfile

            with zipfile.ZipFile(archive, "w") as handle:
                for path in plugin.rglob("*"):
                    if path.is_file():
                        handle.write(path, Path("demo-plugin") / path.relative_to(plugin))
            result = run("plugin_scan.py", str(archive), "--slug", "demo-plugin")
            self.assertIn("Root:", result.stdout)
            self.assertNotIn("README-MISSING", result.stdout)


class SvnCheckTests(unittest.TestCase):
    def test_banner_dimensions_and_layout(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            trunk = root / "trunk"
            trunk.mkdir()
            plugin = write_plugin(root)
            for path in plugin.iterdir():
                if path.is_file():
                    (trunk / path.name).write_bytes(path.read_bytes())
            tag = root / "tags" / "1.2.3"
            tag.mkdir(parents=True)
            for path in trunk.iterdir():
                if path.is_file():
                    (tag / path.name).write_bytes(path.read_bytes())
            assets = root / "assets"
            assets.mkdir()
            (assets / "banner-772x250.png").write_bytes(PNG_1X1)
            (assets / "icon-128x128.png").write_bytes(PNG_1X1)
            result = run("svn_check.py", str(root), "--slug", "demo-plugin")
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("ASSET-BANNER", result.stdout)
            self.assertIn("ASSET-ICON", result.stdout)


class ValidatorParserTests(unittest.TestCase):
    def test_parses_complete_list_items(self):
        sys.path.insert(0, str(SCRIPTS))
        try:
            from _common import parse_validator_page
        finally:
            sys.path.pop(0)
        page = """
        <h3>Warnings:</h3>
        <div class="notice"><ul class="warnings">
        <li>One or more tags were ignored: <code>six</code>. Please limit your plugin to 5 tags.</li>
        </ul></div>
        <h3>Notes:</h3>
        <ul class="notes"><li>No donate link was found</li></ul>
        """
        result = parse_validator_page(page)
        self.assertEqual(result["warnings"], ["One or more tags were ignored: six . Please limit your plugin to 5 tags."])
        self.assertEqual(result["notes"], ["No donate link was found"])


if __name__ == "__main__":
    unittest.main()
