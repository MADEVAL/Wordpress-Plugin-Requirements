"""Detection coverage: every rule must fire on a planted violation, and a clean plugin must pass.

The bad fixture plants one violation per rule. A rule that stops firing fails the test, so a
regression in a scanner cannot hide. The clean fixture guards against false positives.
"""

import base64
import json
import subprocess
import sys
import tempfile
import textwrap
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skills" / "wordpress-plugin-requirements" / "scripts"
PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/p9sAAAAASUVORK5CYII="
)


def run_json(script: str, *arguments: str) -> dict:
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / script), *arguments, "--json"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    try:
        return json.loads(result.stdout)
    except ValueError as error:  # pragma: no cover - diagnostic path
        raise AssertionError(f"{script} did not return JSON: {result.stdout}\n{result.stderr}") from error


def rules(report: dict) -> set:
    return {item["rule"] for item in report["findings"]}


# One planted violation per rule, in PHP files of the bad plugin.
PHP_VIOLATIONS = {
    "PHP-EVAL": "eval( $code );",
    "PHP-EXEC": "shell_exec( 'ls' );",
    "PHP-UNFILTERED": "define( 'ALLOW_UNFILTERED_UPLOADS', true );",
    "PHP-HEREDOC": "$html = <<<HTML\n<p>x</p>\nHTML;",
    "PHP-INI": "ini_set( 'memory_limit', '-1' );",
    "PHP-ERROR-REPORTING": "error_reporting( 0 );",
    "PHP-TIMEZONE": "date_default_timezone_set( 'UTC' );",
    "PHP-CURL": "curl_init( 'https://api.example.org' );",
    "PHP-QUERY-POSTS": "query_posts( 'cat=1' );",
    "PHP-PARSE-STR": "parse_str( $query );",
    "PHP-UPLOAD": "move_uploaded_file( $a, $b );",
    "PHP-HEADER-LOCATION": "header( 'Location: /x' );",
    "PHP-WPDB-INPUT": "$wpdb->query( \"DELETE FROM t WHERE id = {$_GET['id']}\" );",
    "PHP-CUSTOM-UPDATE": "add_filter( 'pre_set_site_transient_update_plugins', 'x' );",
    "PHP-WP-LOAD": "require_once '../../../wp-load.php';",
    "PHP-UPDATE-ROUTINE": "add_filter( 'auto_update_plugin', '__return_true' );",
    "PHP-UPDATER-LIB": "$checker = PucFactory::buildUpdateChecker( 'https://x', __FILE__ );",
    "PHP-OBFUSCATED": "// This file was encoded by ionCube",
    "PHP-CREATE-FUNCTION": "$f = create_function( '$a', 'return $a;' );",
    "PHP-BACKTICK": "$out = `ls $dir`;",
    "PHP-GOTO": "goto end;",
    "PHP-DL": "dl( 'x.so' );",
    "PHP-INI-ALTER": "set_time_limit( 0 );",
    "PHP-DISPLAY-ERRORS": "ini_get( 'display_errors' );",
    "PHP-PRIVATE-CORE": "_transition_post_status( 'a', 'b', $post );",
    "PHP-LOCALHOST": "$url = 'http://localhost/api/';",
    "PHP-SHORT-URL": "$docs = 'https://bit.ly/abc';",
    "PHP-REVIEW-5STAR": "$review = 'https://wordpress.org/support/plugin/demo/reviews/?filter=5';",
    "PHP-AI-KEY": "$key = get_option( 'connectors_ai_openai_api_key' );",
    "PHP-WP-REDIRECT": "wp_redirect( $url );",
    "PHP-JSON-UNESCAPED": "echo wp_json_encode( $data, JSON_UNESCAPED_SLASHES );",
    "PHP-RAW-SCRIPT": "echo '<script src=\"app.js\"></script>';",
    "PHP-OFFLOAD": "wp_enqueue_script( 'x', 'https://cdn.jsdelivr.net/npm/x.js' );",
    "PHP-PLUGIN-DIR-WRITE": "file_put_contents( plugin_dir_path( __FILE__ ) . 'cache.txt', $data );",
    "PHP-ACTIVATE-OTHERS": "deactivate_plugins( 'other/other.php' );",
    "PHP-SETTING-NO-SANITIZE": "register_setting( 'demo_group', 'demo_option' );",
    "PHP-OPTION-RAW-INPUT": "update_option( 'demo_option', $_POST['value'] );",
    "PHP-MENU-EXTERNAL": "add_menu_page( 'A', 'A', 'manage_options', 'https://example.org/' );",
    "PHP-MENU-SLUG-FILE": "add_menu_page( 'A', 'A', 'manage_options', __FILE__ );",
    "PHP-I18N-VAR-DOMAIN": "echo esc_html__( 'Hello', $domain );",
    "PHP-I18N-VAR-TEXT": "echo esc_html__( $greeting, 'demo-widget' );",
    "PHP-I18N-NO-DOMAIN": "echo esc_html__( 'Hello' );",
    "PHP-TEXTDOMAIN-LOAD": "load_plugin_textdomain( 'demo-widget' );",
    "PHP-REST-NO-PERM": "register_rest_route( 'demo/v1', '/items', array(\n    'methods'  => 'GET',\n    'callback' => 'demo_items',\n) );",
    "PHP-REST-PUBLIC-WRITE": "register_rest_route( 'demo/v1', '/save', array(\n    'methods'  => 'POST',\n    'callback' => 'demo_save',\n    'permission_callback' => '__return_true',\n) );",
    "PHP-UNMAINTAINED-LIB": "require 'lib/timthumb.php';",
    "PHP-ADS": "echo '<ins class=\"adsbygoogle\"></ins>';",
    "PHP-IFRAME": "echo '<iframe src=\"x\"></iframe>';",
    "PHP-SHORT-TAG": "?><? echo 1; ?><?php",
    "PHP-ADMIN-NOTICE-SCOPE": "add_action( 'admin_notices', 'demo_notice' );",
    "PHP-ADMIN-DASHBOARD-WIDGET": "wp_add_dashboard_widget( 'demo_widget', 'Demo', 'demo_render' );",
    "URL-SLUG-MISMATCH": "$support = 'https://wordpress.org/support/plugin/other-plugin/';",
}


def write_bad_plugin(root: Path) -> Path:
    plugin = root / "wordpress-seo-booster"
    (plugin / "includes").mkdir(parents=True)
    header = textwrap.dedent(
        """\
        <?php
        /*
         * Plugin Name: WordPress SEO Booster Plugin
         * Plugin URI: https://example.com/
         * Author URI: https://example.com/
         * Description: Here is a short description of the plugin
         * Version: 1.0.0-beta
         * Requires at least: WP 6.4
         * Requires PHP: 7
         * Tested up to: 7.2
         * License: Proprietary
         * Text Domain: Wrong_Domain
         * Domain Path: languages
         * Network: yes
         * Update URI: https://updates.example.org/demo
         * Requires Plugins: woocommerce/woocommerce.php
         */
        """
    )
    (plugin / "wordpress-seo-booster.php").write_text(header + "add_action( 'init', 'x' );\n", encoding="utf-8")
    body = "<?php\n" + "\n".join(PHP_VIOLATIONS.values()) + "\n"
    (plugin / "includes" / "bad.php").write_text(body, encoding="utf-8")
    (plugin / "uninstall.php").write_text("<?php\ndelete_option( 'x' );\n", encoding="utf-8")
    (plugin / "readme.txt").write_text(
        textwrap.dedent(
            """\
            === WordPress SEO Booster Plugin ===
            Contributors: your-username, Some Display Name
            Donate link: https://example.com/donate
            Tags: tag1, plugin, seo, wordpress, speed, extra
            Requires at least: 6.5
            Tested up to: 9.9
            Stable tag: trunk
            Requires PHP: 8.0
            License: All rights reserved

            Here is a short description of the plugin.

            == Description ==

            100% GDPR compliant. No data leaves your server. Earn thousands with the best plugin.
            Docs: https://bit.ly/abc

            == Upgrade Notice ==

            = 1.0.0 =
            """
        )
        + ("Long notice. " * 40)
        + "\n",
        encoding="utf-8",
    )
    (plugin / "notes.md").write_text("dev notes\n", encoding="utf-8")
    (plugin / "build.sh").write_text("echo build\n", encoding="utf-8")
    (plugin / "my file.php").write_text("<?php\n", encoding="utf-8")
    (plugin / ".env").write_text("SECRET=x\n", encoding="utf-8")
    (plugin / "js").mkdir()
    (plugin / "js" / "jquery.min.js").write_text("/*! jQuery */\n", encoding="utf-8")
    (plugin / "js" / "chart.umd.js").write_text("/*! Chart.js v4.0.0 */\nwindow.Chart = {};\n", encoding="utf-8")
    (plugin / "languages").mkdir()
    (plugin / "languages" / "demo-ru_RU.po").write_text("msgid \"Demo\"\nmsgstr \"Демо\"\n", encoding="utf-8")
    (plugin / "languages" / "demo-ru_RU.mo").write_bytes(b"\\xde\\x12\\x04\\x95")
    (plugin / ".git").mkdir()
    (plugin / ".git" / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
    (plugin / ".claude").mkdir()
    (plugin / ".claude" / "settings.json").write_text("{}\n", encoding="utf-8")
    (plugin / "node_modules" / "x").mkdir(parents=True)
    (plugin / "node_modules" / "x" / "index.js").write_text("module.exports = 1;\n", encoding="utf-8")
    (plugin / "tests").mkdir()
    for index in range(3):
        (plugin / "tests" / f"test-{index}.php").write_text("<?php\n", encoding="utf-8")
    (plugin / "blocks").mkdir()
    (plugin / "blocks" / "block.json").write_text(json.dumps({"apiVersion": 2, "name": "core/demo"}), encoding="utf-8")
    (plugin / "data.xyz").write_bytes(b"\x00\x01")
    return plugin


EXPECTED_PLUGIN_RULES = set(PHP_VIOLATIONS) | {
    "HEADER-NAME-RESTRICTED",
    "HEADER-DESC-DEFAULT",
    "HEADER-VERSION",
    "HEADER-URI-SAME",
    "HEADER-URI-PLACEHOLDER",
    "HEADER-NETWORK",
    "HEADER-REQUIRES-WP",
    "HEADER-REQUIRES-PHP",
    "HEADER-TESTED",
    "HEADER-LICENSE",
    "HEADER-I18N",
    "HEADER-DOMAIN-PATH",
    "HEADER-UPDATE-URI",
    "HEADER-REQUIRES",
    "TRADEMARK",
    "README-STABLE",
    "README-LICENSE",
    "README-REQUIRES-SYNC",
    "FILE-VCS",
    "FILE-AI-DIR",
    "FILE-DEV-DIR",
    "FILE-HIDDEN",
    "FILE-REFUSED",
    "FILE-NAME",
    "FILE-CORE-LIBRARY",
    "FILE-ROOT-MD",
    "FILE-UNUSUAL",
    "PLUGIN-SECRET",
    "PLUGIN-DEV",
    "UNINSTALL-GUARD",
    "BLOCK-API-VERSION",
    "BLOCK-NAMESPACE",
    "BLOCK-DIRECTORY",
    "I18N-BUNDLED-FILES",
    "LIB-VERSION",
}

EXPECTED_README_RULES = {
    "README-NAME-RESTRICTED",
    "README-TRADEMARK",
    "README-TAGS",
    "README-DEFAULT",
    "README-CONTRIBUTORS",
    "README-DONATE",
    "README-STABLE",
    "README-LICENSE-ID",
    "README-CLAIM",
    "README-DATA",
    "README-SUPERLATIVE",
    "README-UPGRADE",
    "README-SHORT-URL",
    "README-TESTED-FUTURE",
    "README-SECTIONS",
}


def write_clean_plugin(root: Path) -> Path:
    plugin = root / "tidy-notice-board"
    (plugin / "includes").mkdir(parents=True)
    (plugin / "tidy-notice-board.php").write_text(
        textwrap.dedent(
            """\
            <?php
            /*
             * Plugin Name: Tidy Notice Board
             * Plugin URI: https://tidy.test-site.org/notice-board/
             * Description: Shows a dismissible notice board on the dashboard.
             * Version: 1.2.3
             * Requires at least: 6.4
             * Requires PHP: 7.4
             * Author: Tidy Team
             * Author URI: https://tidy.test-site.org/
             * License: GPLv2 or later
             * License URI: https://www.gnu.org/licenses/gpl-2.0.html
             * Text Domain: tidy-notice-board
             */

            if ( ! defined( 'ABSPATH' ) ) {
                exit;
            }

            require_once __DIR__ . '/includes/class-tidynb-board.php';

            add_action( 'init', array( 'Tidynb_Board', 'init' ) );
            """
        ),
        encoding="utf-8",
    )
    (plugin / "includes" / "class-tidynb-board.php").write_text(
        textwrap.dedent(
            """\
            <?php
            if ( ! defined( 'ABSPATH' ) ) {
                exit;
            }

            class Tidynb_Board {
                public static function init() {
                    register_setting( 'tidynb_group', 'tidynb_message', array( 'sanitize_callback' => 'sanitize_text_field' ) );
                    add_action( 'rest_api_init', array( __CLASS__, 'routes' ) );
                }

                public static function routes() {
                    register_rest_route(
                        'tidynb/v1',
                        '/message',
                        array(
                            'methods'             => 'GET',
                            'callback'            => array( __CLASS__, 'message' ),
                            'permission_callback' => function () {
                                return current_user_can( 'read' );
                            },
                        )
                    );
                }

                public static function message() {
                    return rest_ensure_response( esc_html( get_option( 'tidynb_message', '' ) ) );
                }

                public static function render() {
                    if ( ! isset( $_POST['tidynb_nonce'] ) || ! wp_verify_nonce( sanitize_text_field( wp_unslash( $_POST['tidynb_nonce'] ) ), 'tidynb_save' ) ) {
                        return;
                    }
                    if ( ! current_user_can( 'manage_options' ) ) {
                        return;
                    }
                    echo esc_html__( 'Saved.', 'tidy-notice-board' );
                }
            }
            """
        ),
        encoding="utf-8",
    )
    (plugin / "uninstall.php").write_text(
        "<?php\nif ( ! defined( 'WP_UNINSTALL_PLUGIN' ) ) {\n    exit;\n}\ndelete_option( 'tidynb_message' );\n",
        encoding="utf-8",
    )
    (plugin / "LICENSE").write_text("GNU GENERAL PUBLIC LICENSE Version 2\n", encoding="utf-8")
    (plugin / "readme.txt").write_text(
        textwrap.dedent(
            """\
            === Tidy Notice Board ===
            Contributors: tidyteam
            Tags: notices, dashboard, admin
            Requires at least: 6.4
            Tested up to: 7.2
            Stable tag: 1.2.3
            Requires PHP: 7.4
            License: GPLv2 or later
            License URI: https://www.gnu.org/licenses/gpl-2.0.html

            Shows a dismissible notice board on the dashboard.

            == Description ==

            Tidy Notice Board shows one dismissible message to administrators.

            == Installation ==

            1. Upload the plugin folder to `/wp-content/plugins/`.
            2. Activate the plugin.

            == Frequently Asked Questions ==

            = Does it send data anywhere? =

            No. The plugin makes no external requests.

            == Screenshots ==

            1. The notice board.

            == Changelog ==

            = 1.2.3 =
            * Initial release.

            == Upgrade Notice ==

            = 1.2.3 =
            Initial release.
            """
        ),
        encoding="utf-8",
    )
    (plugin / "assets").mkdir()
    (plugin / "assets" / "screenshot-1.png").write_bytes(PNG_1X1)
    return plugin


class CoverageTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def assert_rules(self, found: set, expected: set) -> None:
        missing = sorted(expected - found)
        self.assertFalse(missing, f"Rules that did not fire: {missing}")

    def test_plugin_scan_detects_every_planted_violation(self) -> None:
        plugin = write_bad_plugin(self.root)
        report = run_json("plugin_scan.py", str(plugin), "--slug", "wordpress-seo-booster")
        self.assert_rules(rules(report), EXPECTED_PLUGIN_RULES)

    def test_readme_check_detects_every_planted_violation(self) -> None:
        plugin = write_bad_plugin(self.root)
        report = run_json("readme_check.py", str(plugin / "readme.txt"), "--wp-version", "7.2")
        self.assert_rules(rules(report), EXPECTED_README_RULES)

    def test_all_matches_are_reported_not_only_the_first(self) -> None:
        plugin = write_bad_plugin(self.root)
        (plugin / "includes" / "many.php").write_text("<?php\n" + "eval( $a );\n" * 5, encoding="utf-8")
        report = run_json("plugin_scan.py", str(plugin), "--slug", "wordpress-seo-booster")
        hits = [item for item in report["findings"] if item["rule"] == "PHP-EVAL" and "many.php" in item["location"]]
        self.assertEqual(len(hits), 5)

    def test_dev_folder_is_reported_once(self) -> None:
        plugin = write_bad_plugin(self.root)
        report = run_json("plugin_scan.py", str(plugin), "--slug", "wordpress-seo-booster")
        hits = [item for item in report["findings"] if item["rule"] == "PLUGIN-DEV" and item["location"] == "tests"]
        self.assertEqual(len(hits), 1)

    def test_zip_preflight_runs_readme_checks(self) -> None:
        plugin = write_bad_plugin(self.root)
        archive = self.root / "wordpress-seo-booster.zip"
        with zipfile.ZipFile(archive, "w") as handle:
            for path in plugin.rglob("*"):
                if path.is_file():
                    handle.write(path, path.relative_to(self.root).as_posix())
        report = run_json("preflight.py", str(archive), "--slug", "wordpress-seo-booster", "--wp-version", "7.2")
        self.assertIn("README-DEFAULT", rules(report))
        self.assertIn("README-TESTED-FUTURE", rules(report))

    def test_svn_tag_version_and_missing_stable_tag(self) -> None:
        svn = self.root / "svn"
        trunk = write_clean_plugin(svn)
        trunk.rename(svn / "trunk")
        trunk = svn / "trunk"
        (trunk / "assets").rename(svn / "assets")
        tag = svn / "tags" / "1.2.2"
        tag.mkdir(parents=True)
        (tag / "tidy-notice-board.php").write_text("<?php\n/*\n * Plugin Name: Tidy Notice Board\n * Version: 1.2.1\n */\n", encoding="utf-8")
        (tag / "readme.txt").write_text("=== Tidy Notice Board ===\nStable tag: 1.2.2\n\nx\n", encoding="utf-8")
        (svn / "assets" / "banner-772x250.gif").write_bytes(PNG_1X1)
        report = run_json("svn_check.py", str(svn), "--slug", "tidy-notice-board")
        found = rules(report)
        self.assert_rules(found, {"SVN-TAG-VERSION", "SVN-STABLE-TAG-MISSING", "ASSET-NAME"})

    def test_clean_plugin_has_no_blockers_or_fixes(self) -> None:
        plugin = write_clean_plugin(self.root)
        report = run_json("preflight.py", str(plugin), "--slug", "tidy-notice-board", "--prefix", "tidynb", "--wp-version", "7.2")
        problems = [item for item in report["findings"] if item["severity"] in {"BLOCKER", "FIX"}]
        self.assertEqual(problems, [], json.dumps(problems, indent=2))

    def test_trademark_rules_match_plugin_check(self) -> None:
        sys.path.insert(0, str(SCRIPTS))
        try:
            from _common import trademark_hit
        finally:
            sys.path.pop(0)
        self.assertEqual(trademark_hit("google-maps-embed"), ("google", "begin"))
        self.assertIsNone(trademark_hit("maps-embed-for-google"))
        self.assertEqual(trademark_hit("woocommerce-extra-fees"), ("woocommerce", "for-use"))
        self.assertIsNone(trademark_hit("extra-fees-for-woocommerce"))
        self.assertEqual(trademark_hit("woopress-tools"), ("woo", "begin"))
        self.assertEqual(trademark_hit("my-wp-helper"), ("wp", "warn"))
        self.assertIsNone(trademark_hit("flowchart-maker"))
        self.assertEqual(trademark_hit("instagram-feed-pro"), ("instagram", "anywhere"))


if __name__ == "__main__":
    unittest.main()
