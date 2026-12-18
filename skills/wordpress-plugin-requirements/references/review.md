# Review

What happens around the code: admin behavior, monetization, block plugins, the automated security review, Plugin Check, and the review lifecycle. Checked 2026-12-18.

## Admin, Monetization, and User Experience

- No default-on credit links or "Powered by".
- No undismissable notices.
- No fake urgency, fake scarcity, or misleading upsell.
- No blocking the admin until a review or upgrade is done.
- No hijacking the dashboard with ads, promo banners, or default-on widgets.
- Scope `admin_notices` callbacks to the plugin's own admin screens. A callback rendering on every wp-admin screen is a Guideline 11 review trigger even when the message is operational and dismissible.
- Check the capability before rendering an admin notice. Make notices dismissible per user and resolve them automatically when the cause is fixed.
- Dashboard widgets must be opt-in and off by default, user-controlled, informational, and non-promotional. Do not add widgets that promote a paid version or review.
- Limit upgrade prompts, review requests, and alerts to the plugin screens and use moderation. Never show them site-wide.
- No changing other plugins' activation state.
- No update checker or update interference.
- No trial timers or locked features.
- A paid service is allowed if documented and the code is complete.
- Separate premium add-on plugins outside WordPress.org are the recommended pattern.
- Freemius, EDD, or similar SDKs: verify opt-in telemetry, dismissible notices, no third-party update server for the WordPress.org plugin, and no license-only gating.
- Do not claim legal compliance. Say "helps", "assists", "supports compliance work". No plugin can guarantee 100% compliance.
- Do not use unverifiable superlatives: "99% of attacks", "largest", "only plugin", "fastest", "zero-day proof". Reviewers treat them as misleading or unprovable.
- If a number is stated, it must be current, sourced, and reproducible. Product counters belong in the repository counter registry, not in marketing copy.

## Common Automated Pre-Review Email Findings

WordPress.org pre-review checks can email a "Have you read the guidelines and this plugin complies with them?" notice with automated signals before manual review. Treat every item as a finding and verify it on the release zip; Plugin Check does not catch all of them.

- **Guideline 11: dashboard hijacking.** The email names upgrade prompts, notices, alerts, and dashboard patterns. Check for a global `admin_notices` hook, default-on `wp_add_dashboard_widget()`, promo banners, and persistent nags. Scope notices to plugin screens, make them dismissible and self-resolving, and make dashboard widgets off by default or remove them.
- **Nonces and user permissions before requests.** The email explains nonce and capability checks for `$_GET`, `$_POST`, and `$_REQUEST`. Inventory every `admin_post_*`, `wp_ajax_*`, REST route, meta box save, term save, bulk action, and option update. Verify nonce plus `current_user_can()` before data changes. See `security.md`.
- **Prefixes for declarations, globals, and stored data.** The email lists detected names from `set_transient()` and related calls. All options, transients, post/term/user meta, cron hooks, capabilities, REST namespaces, script handles, tables, constants, functions, and classes need a unique 4-6+ character prefix. Short prefixes like `bb_` are reported. Replace template prefixes inherited from another plugin.
- **Invalid declared URLs.** The email reports 404 URLs from the plugin, readme, repository, font, or library source. Check every URL in headers, readme, license files, and admin links; verify HTTP 200. Support and review links must use the plugin slug.
- **Out of date libraries.** The email names the bundled library and version, for example Chart.js `4.5.0`. Check every bundled JS/CSS library against the latest stable release (npm registry or upstream release), update files and licenses, rebuild combined bundles, and re-test. No beta or RC builds.
- **Translation files included.** The email shows `.po`, `.mo`, and `.php` translation files from the package as a yellow finding. Remove language files and `load_plugin_textdomain()` from the WordPress.org package; translations are generated and distributed through translate.wordpress.org. Keep the text domain equal to the slug and gettext calls literal.
- The email also says the tools are heuristic and may highlight items that are fine. Still verify and fix or document why the artifact is compliant; do not argue with the rule in the review reply.

## Block Plugin Extra Rules

Only for plugins that exist solely to distribute a block. Plugins with blocks plus other features are normal plugins.

The Block Directory is stricter than the Plugin Directory. A plugin that fails the extra block rules may still be submitted to the main Plugin Directory, but a block-only plugin must meet both sets of rules.

- Must also follow all plugin guidelines.
- A Block Plugin is a single independent top-level block plus minimal supporting code.
- No UX outside the editor: no options pages, no `wp-admin` menus.
- Style-only extensions of existing blocks are not eligible.
- One block per plugin unless a clear parent-child or container-content dependency exists.
- Plugin and block names must describe the block purpose.
- The block name must be unique and namespaced: `plugin-slug/block-name` or `author/block-name`.
- The namespace cannot be `core` or `wordpress`.
- Respect trademarks in block names.
- `block.json` is required with `name`, `title`, at least one of `script` or `editorScript`, and at least one of `style` or `editorStyle`.
- Must work independently, without another plugin or theme.
- May use hooks from other plugins only if still usable without them.
- Must work immediately: no account, login, payment, or manual connection.
- No payment for use; a donation link in the readme is allowed.
- External API only if seamless and not replaceable by local code.
- Server-side PHP is minimal; REST API is preferred.
- No ads, dashboard notices, or promotional alerts.

### Block Directory Submission

A block-only plugin is listed in the main Plugin Directory first. The Block Directory listing is a separate, optional step.

- Only a block-only plugin gains one-click installation from the Block Editor.
- A plugin with blocks plus other features can be listed too, but there is no SEO or ranking benefit.
- A committer runs the official Block Checker at https://wordpress.org/plugins/developers/block-plugin-validator/ and adds the plugin from that tool.
- The same tool removes the plugin from the Block Directory at any time.
- For a plugin with blocks plus other features, email `plugins@wordpress.org` and request the listing. The team reviews the plugin for current guidelines and security.
- The plugin must work in the current WordPress version and have no known security issues.
- A rejected block plugin can still be submitted to the main Plugin Directory, where the extra block rules do not apply.

## Automated Security Review

Since June 2026, every release goes through a cooldown and automated security review before distribution through the WordPress.org update API.

- AI models plus Jetpack Scan analyze each release during the cooldown.
- Findings are scored. A high score blocks distribution.
- Below the threshold: no email and no action; the release is distributed normally.
- At or above the threshold: all committers get an email with the score, summary, file, and line.
- A block is version-specific; it is not a plugin closure. The plugin page stays up and older versions remain available.
- The block stays beyond the cooldown until a later release resolves it.
- Fix the findings and release a new version. The new version is reviewed again.
- False positive: reply to the email with an explanation. Publishing a fix is usually faster.
- A blocked version cannot be unblocked without a new release unless the finding is proven incorrect on appeal.
- A high score means risk, not proven malicious intent.

## Release Confirmation

Release Confirmation is an opt-in feature that protects against accidental releases.

- Tag the release in SVN as usual.
- Confirm the release in the Release Management dashboard: https://wordpress.org/plugins/developers/releases/
- Access is limited to committers; each action uses a tokenized email link.
- When a new version is tagged, committers get an email and a banner on the plugin page.
- A release must use tags; trunk is not supported for releases.
- Update `Stable tag` in `trunk/readme.txt`.
- A confirmed tag is immutable, including the readme and `Tested up to`.
- Committers must receive email directly; shared inboxes and ticket systems are not permitted.
- Single confirmation is the default. Multiple approvers can be requested from the Plugins team.

## Previews and Blueprints

The plugin page can show a Preview button that opens WordPress Playground.

- Add `assets/blueprints/blueprint.json`.
- If no blueprint exists, the plugin page offers a Test link with an auto-generated blueprint and a Download blueprint.json link. Test it, fix Playground bugs, download it, edit it, and commit it.
- Test the preview as a committer first; the button is visible to committers when a valid blueprint exists.
- Enable the public preview from the plugin Advanced screen.
- A blueprint can set the landing page, PHP and WordPress versions, extensions, and setup steps.
- The plugin must still work without the preview. The blueprint is not part of the installable plugin.

## Plugin Check (PCP)

Plugin Check is the official pre-review tool.

- Install https://wordpress.org/plugins/plugin-check/.
- UI: Tools > Plugin Check.
- WP-CLI: `wp plugin check <slug-or-zip-or-path>`.
- The default WP-CLI run is static only.
- Runtime checks require loading the checker's `cli.php` before WordPress, per its documentation.
- Most checks in the "Plugin repo" category are expected to pass for approval.
- Other categories are best-practice signals, not all mandatory.
- PCP is not a replacement for manual review and is not a guarantee of approval.
- PCP also includes a Plugin Namer tool and an SVN Checker.
- PCP does not flag every automated pre-review item: bundled translation files, out-of-date library versions, global admin notice scope, default-on dashboard widgets, and dead source URLs may pass Plugin Check and still appear in the pre-review email. Run the manual pass in this file and the local scripts as well.
- Run it before submission and before major releases. Treat every error as a blocker; justify warnings or fix them.

### The WordPress.org Gate

The upload form runs Plugin Check itself (`jobs/class-plugin-scan.php` in WordPress.org meta). Reproduce it locally with the same flags:

```bash
wp plugin check <path-to-plugin> --slug=<slug> --categories=plugin_repo \
  --error-severity=7 --warning-severity=6 --include-low-severity-errors \
  --exclude-checks=prefixing --format=json
```

- Any result of type `ERROR` rejects the upload. `ERROR_LOW_SEVERITY` and warnings do not, but reviewers read them.
- The scan has a 45-second timeout. A plugin too large to scan in time fails too.
- `--slug` matters: the text domain and trademark checks compare against it.
- The prefixing check is excluded from the gate but still checked by a human reviewer.
- For approved plugins the same checks run in update mode. Several errors, such as an outdated `Tested up to`, become warnings there.

### Plugin Repo Checks

What the `plugin_repo` category checks, and the rule IDs `plugin_scan.py` or `readme_check.py` use for the same issue:

| Plugin Check | What fails | Local rule |
|---|---|---|
| `plugin_header_fields` | Missing or default name/description, bad `Requires at least`/`Requires PHP` format, non-GPL license, `Network` not `true`, bad `Domain Path`, `Update URI` present, `Requires Plugins` not on wporg, placeholder URIs | `HEADER-*` |
| `plugin_readme` | Default text, placeholder contributors, invalid donate link, mismatched license or requirements, outdated or future `Tested up to`, non-English readme, upgrade notice over 300 characters, `Tested up to` in the PHP header | `README-*`, `HEADER-TESTED` |
| `trademarks` | Restricted terms in slug or name | `TRADEMARK`, `README-TRADEMARK` |
| `file_type` | Compressed files, phar, VCS folders, hidden files, application binaries, bad file names, case duplicates, bundled core libraries, AI tool folders, unexpected root Markdown | `FILE-*` |
| `plugin_code_obfuscation` | Zend Guard, ionCube, SourceGuardian, packed JavaScript | `PHP-OBFUSCATED` |
| `direct_file_access` | PHP files that run code without an `ABSPATH` guard | `GUARD-FILE`, `GUARD-MAIN` |
| `late_escaping`, `safe_redirect`, `nonce_verification`, `direct_db_queries` | Unescaped output, `wp_redirect` to user input, missing nonces, unprepared SQL | Partial: `PHP-REQUEST`, `PHP-WPDB-INPUT`, `PHP-WP-REDIRECT`, `PHP-HEADER-LOCATION`, `PHP-NONCE-ONLY`. These need token-level analysis: run Plugin Check and do the manual pass in [Security](security.md). |
| Forbidden functions | `eval`, `create_function`, `str_rot13`, backticks, `passthru`, `proc_open`, `move_uploaded_file`, private core functions | `PHP-EVAL`, `PHP-DECODE`, `PHP-CREATE-FUNCTION`, `PHP-BACKTICK`, `PHP-EXEC`, `PHP-UPLOAD`, `PHP-PRIVATE-CORE` |
| Discouraged functions | `set_time_limit`, `ini_set`, `ini_alter`, `dl`, `goto`, development functions, `date()` | `PHP-INI`, `PHP-INI-ALTER`, `PHP-DL`, `PHP-GOTO`, `PHP-VARDUMP`, `PHP-ERROR-LOG`, `PHP-ERROR-REPORTING`, `PHP-DATE`, `PHP-TIMEZONE` |
| `AlternativeFunctions` | `curl_*`, `fopen` on URLs, `strip_tags`, `rand`, and similar where WordPress has an API | `PHP-ALT-FUNC`, `PHP-CURL`, `PHP-FSOCK`, `PHP-RAND` |
| `offloading_files` | Scripts, styles, or fonts loaded from CDNs | `JS-CDN`, `EXTERNAL-OFFLOAD`, `PHP-OFFLOAD` |
| Localhost and short URLs | `localhost`, `127.0.0.1`, `*.local`, URL shorteners | `PHP-LOCALHOST`, `PHP-SHORT-URL` |
| Five-star review links | `reviews/?filter=5` | `PHP-REVIEW-5STAR` |
| `setting_sanitization` | `register_setting()` without a sanitize callback | `PHP-SETTING-NO-SANITIZE` |
| AI connector keys | Reading AI provider API keys from options instead of the core AI connector | `PHP-AI-KEY` |
| Admin menu | External URLs in menus, raster menu icons, `__FILE__` as menu slug | `PHP-MENU-*` |
| i18n | Non-literal text domain or text, missing text domain, `load_plugin_textdomain()` for wporg plugins | `PHP-I18N-*`, `PHP-TEXTDOMAIN-LOAD` |
| `block_json` | `apiVersion` below 3 for WordPress 7.0+ | `BLOCK-API-VERSION` |
| Writing to the plugin folder | `file_put_contents( plugin_dir_path(...) )` and similar | `PHP-PLUGIN-DIR-WRITE` |

Rules the reviewer handbook adds on top of Plugin Check:

- No direct includes of `wp-load.php`, `wp-config.php`, or `wp-blog-header.php` (`PHP-WP-LOAD`).
- No bundled themes or other plugins (`PHP-THEME-INSTALL`).
- No unmaintained libraries: TimThumb, MVC2, CSS Tidy, Titan Framework, Magnific Popup forks (`PHP-UNMAINTAINED-LIB`).
- No custom updaters or update-checker libraries (`PHP-UPDATER-LIB`, `PHP-UPDATE-ROUTINE`).
- No third-party ad networks. UTM-tagged links to your own site are fine (`PHP-ADS`).
- `check_admin_referer()` and `wp_verify_nonce()` are not authorization; pair them with `current_user_can()` (`PHP-NONCE-ONLY`).
- REST routes need a real `permission_callback`. `__return_true` on a write route is a finding (`PHP-REST-NO-PERM`, `PHP-REST-PUBLIC-WRITE`).
- Do not delete user data on deactivation; do it in `uninstall.php` (`UNINSTALL-ON-DEACTIVATE`).
- Requirement checks (PHP version, extensions, dependencies) must fail gracefully with an admin notice, not a fatal error.
- Declare licenses for bundled fonts and images.
- If the plugin has no support, the readme must say so.
- Header and banner images must be family-friendly. Improbable claims ("blocks 100% of hackers") are refused.

Record the exact command and result in the `Security` section of the report. "Checked locally" without a command is not evidence.

## Review Lifecycle and Closure

- Contact: `plugins@wordpress.org`. Replies are targeted within 7 business days.
- Initial review: aim for 14 business days. The Add page says 1 to 10 days. There is no official average.
- The reviewer checks security, compatibility, guideline compliance, and presentation.
- The fix list arrives by email; the subject starts with `[WordPress Plugin Directory] Review in Progress:`.
- Replies to a review: aim for 10 business days.
- Reply to the thread with fixes. Do not resubmit unless rejected after 3 months.
- The review can stay open while progress is visible. It is rejected after 3 months to keep the queue moving.
- After a 3-month rejection, fix the issues and resubmit, even after a long gap.
- After any other rejection, reply to the email. Do not resubmit.
- One plugin per review at a time. Authors with more than one million active installs may submit up to 10.
- No queue jumping unless the issue is security or legal urgency.
- Wrong owner: ask the team to transfer. Do not resubmit.
- Plugin closure reasons: author request, guideline violation, license or trademark violation, merged into core, security issue.
- Closed plugins show a public notice; after 60 days the broad reason is shown.
- A closed plugin can be reopened after fixes, but it must pass a current standards and security review.
- Temporary closure is not permitted. If the plugin is broken, fix it or update the readme to state that it is unsupported.
- Closing a plugin with more than 10,000 users requires emailing the Plugins team.
- The SVN repository remains accessible after closure so others can fork it under the GPL.
- An out-of-date warning appears when the plugin has not been tested with the last 3 major WordPress releases.
- Fix `Tested up to` in the readme without a new plugin version, unless Release Confirmation is enabled.
- Plugins can be removed or patched by WordPress.org for public safety.
- Plugin data, including reviews and code, may not be restored after removal.
- Repeat violations can remove all of the author's plugins and ban the developer.
- A final warning lists every problem. Resolve all of them, stop new violations, and monitor coworkers; another violation can end access to the directory.

## Alerts and Warnings

- A plugin approved with no code pushed shows a pending notice only to the owner.
- A closed plugin shows a public notice, then the broad reason after 60 days.
- An out-of-date warning appears after the plugin misses the last 3 major WordPress releases.
- The warning is cleared by updating `Tested up to`, not by releasing code.
- Directory changes usually appear within minutes, but allow up to 6 hours for caches.
- New plugins may take 6 to 14 days to appear in search.

## Ownership and Transfers

See `maintenance.md` for roles, transfers, adoption, closure, alerts, forums, search, and security reports. The short version:

- Committers and support representatives are managed from the plugin Advanced screen. Each person needs their own account.
- The owner can transfer a plugin from the Danger Zone after adding the new owner as a committer.
- Transfers above 10,000 users or for critical plugins require a written request from the current owner's email to the Plugins team.
- Abandoned plugins can be adopted after contacting the original developer and meeting current standards. Old reviews and support history are inherited.
- Unsolicited purchase offers are usually fraudulent. Vet any new owner against the guidelines.
- A plugin owner is responsible for the conduct of coworkers and support staff.
- If the owner is blocked or dies, the team may close the plugin, transfer it to the WordPress community, or allow a vetted adopter to take it over.

## Responding to a Review Email

1. Read every item as a finding, including the polite ones.
2. Group by artifact: code, readme, header, assets, SVN.
3. Fix the code first, wording second.
4. Re-run Plugin Check and the official readme validator on the new zip.
5. Confirm the release tag, and the Release Confirmation if enabled.
6. Reply in the same thread with: what changed, where, and the new version.
7. Never argue a rule; state the fix or ask one focused question.
8. Do not resubmit a duplicate plugin.
