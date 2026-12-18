# Security, Compatibility, i18n, Privacy

The code-level requirements: what the reviewer and the automated scan look for, what must be escaped, prefixed, translated, and disclosed. Checked 2026-12-18.

## Input

- Sanitize early. Validate always. Escape late.
- Use the most specific sanitizer: `sanitize_text_field`, `sanitize_email`, `absint`, `sanitize_key`, `sanitize_url`, and peers.
- Do not trust `$_POST`, `$_GET`, `$_REQUEST`, `$_FILES`, `$_COOKIE`, `$_SERVER`.
- Do not process whole superglobals; read only the keys you need.
- A nonce check must sanitize first:

```php
if (
    ! isset( $_POST['prefix_nonce'] ) ||
    ! wp_verify_nonce(
        sanitize_text_field( wp_unslash( $_POST['prefix_nonce'] ) ),
        'prefix_nonce'
    )
) {
    wp_die( esc_html__( 'Invalid request.', 'my-plugin' ) );
}
```

- `filter_var` and `filter_input` must use a sanitizing filter; an empty filter means no sanitization.
- Do not use an escaping function as a sanitizer. Escaping functions are filterable and are meant for output.
- Capability checks are separate from nonces. `is_admin()` is not authentication.
- Use `current_user_can()` for every privileged action.
- AJAX handlers: check nonce and capability, or deliberately support unauthenticated flows with a documented contract.
- Inventory every request boundary before submission: `admin_post_*`, `admin_post_nopriv_*`, `wp_ajax_*`, `wp_ajax_nopriv_*`, REST routes, `save_post`, `save_term`, option updates, and bulk actions. For each one that reads `$_GET`, `$_POST`, or `$_REQUEST` and changes data, verify the nonce and the capability; check the capability first or after the nonce consistently.
- WordPress REST cookie authentication requires the `X-WP-Nonce` header; `permission_callback` must still use `current_user_can()`. Application passwords bypass cookie nonces, so never rely on a nonce as the only permission check.
- A meta box or term save handler is also a request boundary: check its nonce, then `current_user_can( 'edit_post', $post_id )` or the term capability.
- A bulk action inherits core's list-table nonce, but the handler must still check the capability per item before writing data.
- Read-only `$_GET` routing, tab selection, and list filters do not modify data; keep them sanitized and add a narrow `NonceVerification` ignore with the reason. Any `$_GET` action that writes data needs a nonce or a REST nonce.
- Never save raw request data. Sanitize each field with the most specific sanitizer before storage.

## Output

- Escape every variable, option, and generated value at output time.
- Use `esc_html`, `esc_attr`, `esc_url`, `esc_js`, `wp_kses`, `wp_kses_post` as appropriate.
- `esc_html` is for text inside tags. It is not an HTML sanitizer.
- `wp_kses_post` for trusted post HTML; `wp_kses` with an explicit allowlist for custom HTML.
- `esc_url_raw` is a sanitizer for storage and redirects, not an output escaper. Use `esc_url` on output.
- Sanitizing functions are not output escapers. Sanitize first, then escape at output.
- `__()` and `_e()` do not escape. Use `esc_html__`, `esc_attr__`, `esc_html_e`, `esc_attr_e`, or wrap with an escaper.
- `_ex()` does not escape. Use `_x()` plus an escaper.
- `wp_json_encode` instead of raw `json_encode` when outputting JSON.
- Do not echo JSON when an API should return it.
- Escape translated strings too; translators are untrusted input.

## Database

- Use `$wpdb->prepare()` for every dynamic query.
- Never interpolate user input into SQL.
- For `IN (...)` lists, build one placeholder per value:

```php
$placeholders = implode( ', ', array_fill( 0, count( $ids ), '%d' ) );
$sql = $wpdb->prepare(
    "SELECT * FROM {$wpdb->prefix}my_table WHERE id IN ( $placeholders )",
    $ids
);
```

- Use `$wpdb->insert`, `$wpdb->update`, `$wpdb->delete` where possible.
- Validate table and column names against an allowlist; placeholders cannot bind identifiers.
- Do not suppress database errors with `@`.

## Files

- Use `wp_handle_upload()` for uploads.
- Do not use `move_uploaded_file()` directly.
- Never use `ALLOW_UNFILTERED_UPLOADS`.
- Add missing safe types through the `upload_mimes` filter.
- Validate file type, size, extension, and permissions.
- Use `WP_Filesystem` for user-facing file writes where applicable.
- Generated runtime files are an exception only when documented, path-confined, and integrity-checked.
- Do not offload images, JavaScript, or CSS to your own server or a third-party CDN. Include them locally.
- Fonts from a GPL-compatible font CDN are the narrow exception.
- Other remote calls reviewers accept when disclosed: a service the plugin exists to connect to (Akismet-style spam checks, Disqus comments), oEmbed, and requests the user explicitly starts. Each must be in the readme's external-services section.
- Do not use an iframe to embed help docs; link to the docs or ship them with the plugin.
- Guard executable PHP files:

```php
if ( ! defined( 'ABSPATH' ) ) {
    exit;
}
```

- The guard matters for files with code outside class or function definitions. A file that only declares a class or functions may not need it, but the main file and any file that runs code should have it.
- `uninstall.php` must guard with `WP_UNINSTALL_PLUGIN`.
- Deactivation cleans temp and cache and flushes permalinks; uninstall removes options, tables, and personal data.
- Never delete user data on deactivation. Users deactivate to debug; they expect their settings back.
- `register_uninstall_hook()` needs a static callback: a function name or `[ 'Class', 'method' ]`. A closure or `$this` cannot be serialized and fails.
- Do not include `wp-load.php`, `wp-config.php`, or `wp-blog-header.php` to bootstrap WordPress from a standalone file. Use `admin-ajax.php`, `admin-post.php`, or a REST route instead.

## Other Security Rules

- No HEREDOC or NOWDOC. Code sniffers miss escaping inside them.
- No PHP short tags or alternative tags.
- No global `ini_set()`, `error_reporting()`, or timezone changes. Scope them to the exact operation if truly required.
- No `curl` in plugin code; use the WordPress HTTP API. Vendor libraries may use curl.
- No `query_posts()`; use `WP_Query`.
- No `parse_str()` without the second argument.
- No `eval`, `base64_decode` of executable payloads, or dynamic include from user input.
- No `unserialize()` on untrusted data; prefer JSON and explicit validation.
- No `extract()`; it creates hard-to-review variable scope.
- No `md5()` or `sha1()` for passwords or security tokens.
- No shell execution: `system`, `exec`, `shell_exec`, `passthru`, `popen`, `proc_open`.
- No `header( 'Location: ...' )`; use `wp_safe_redirect()`.
- Prefer WordPress cookie and session APIs over `setcookie()` and `session_start()`.
- No remote code loading, no `iframe` for admin screens.
- Use `wp_safe_redirect()` for redirects.
- Use `wp_rand()` for random values, not `rand()` or `mt_rand()`.
- Use `$wpdb->prefix` and WordPress table APIs; no hardcoded table names.
- Do not write to the plugin directory at runtime; use uploads or the database.
- Do not log personal data. If logging, anonymize and document retention.
- Remove `var_dump()`, `print_r()`, and debug output from production code.
- REST routes must set `permission_callback`. Use `__return_true` only for genuinely public read-only routes. A write route (POST, PUT, PATCH, DELETE) needs a capability check.
- `register_setting()` needs a `sanitize_callback` (or a `type` with schema). Plugin Check reports a setting without one.
- Never save raw `$_POST` or `$_GET` into options. Sanitize each field first.
- A nonce proves intent, not permission. `check_admin_referer()` and `wp_verify_nonce()` must be paired with `current_user_can()`.
- `wp_ajax_nopriv_*` handlers run for anonymous visitors. They need their own validation, rate limiting where relevant, and no privileged actions.
- Do not use `wp_redirect()` with user input; use `wp_safe_redirect()` and an allow-list.
- Use `wp_json_encode()` instead of `json_encode()`. Do not pass `JSON_UNESCAPED_SLASHES` or `JSON_UNESCAPED_UNICODE` for output that lands in HTML or a script tag.
- Enqueue scripts with `wp_enqueue_script()` and pass data with `wp_add_inline_script()` or `wp_localize_script()`. Do not echo `<script>` tags.
- Do not read AI provider API keys from your own options when WordPress core provides the AI connector API. Plugin Check reports it.
- No obfuscators or encoders: Zend Guard, ionCube, SourceGuardian, packed or `eval`-based JavaScript.
- No `goto`, backtick shell operator, `create_function()`, `dl()`, `ini_alter()`, or private core functions (names starting with `_` that core marks private).

## Compatibility and Code Quality

- Prefix everything global with a unique 4-5+ letter prefix. Five is better.
- Choose a prefix unique to the plugin, not a common English word.
- Prefix functions, classes, interfaces, traits, namespaces, global variables, options, transients, post/term/user meta, cron hooks, capabilities, REST namespaces, script and style handles, menu slugs, table names, and defines.
- The prefix must be at least 4 characters, unique to the plugin, and separated by `_` or `-`. Avoid short generic prefixes such as `bb_`, `wp_`, `my_`, or a two-letter prefix in stored data; automated review reports the detected prefix from `set_transient()` and `update_option()` calls and flags collisions.
- Dynamic stored keys must be composed from a prefixed literal, for example `'llmsbb_rl_' . md5( $key )`. A bare variable in `set_transient( $key, ... )` hides the prefix from the automated checker.
- Do not use `__`, `wp_`, `WordPress`, or `_` as prefixes.
- For a WooCommerce extension, do not use `Woo` or `WooCommerce` as your prefix; choose your own.
- Do not wrap every own function in `function_exists()` as a collision strategy. Reserve it for shared libraries.
- Use a namespace or class to reduce collisions.
- The main file is named after the slug.
- The root contains the main file and optionally `uninstall.php`; organize the rest into folders.
- Separate admin and public code; load admin code only when needed.
- `is_admin()` is not a capability check.
- Do not bundle libraries already in core.
- Third-party libraries must be stable, maintained, and current.
- Automated pre-review checks the versions of bundled libraries and warns when one is out of date, for example Chart.js `4.5.0` when `4.6.x` is current. Check every bundled JS or CSS library against the latest stable npm registry or upstream release before submission; do not use beta or RC builds.
- Record the version, license, local license file, and live source URL for every bundled library in the shipped license docs. Update the library files, license text, version table, and any combined bundle in the same change, then re-test the admin UI.
- Check that every declared URL works: plugin header URIs, readme links, library source URLs, font and icon license source URLs, support and review links, and docs links. A 404 source URL such as a GitHub repository link is reported by review. Support and review URLs must use the plugin's own slug.
- Beta or alpha libraries only with a documented technical reason.
- Do not use unmaintained libraries. Reviewers name TimThumb, MVC2, CSS Tidy, Titan Framework, and abandoned Magnific Popup forks.
- Do not bundle a theme or another plugin, and do not install them from your plugin.
- Library rule: a library or framework is fine inside a plugin; a plugin that is only a library is not.
- Include `composer.json` even if it is only used for development.
- Keep the configuration files that let others build and review the plugin.
- Remove unused vendor folders, node modules, Grunt or Gulp configs, demos, and tests from the distributed plugin.
- Do not ship zips or compressed archives.
- No premium or non-GPL code in the free plugin.
- Minified assets require readable source in the plugin or a public link in the readme.
- No arbitrary code execution features.
- No duplicate of core functionality without meaningful differentiation.
- No plugin with no practical purpose.
- No pure framework or library plugin; bundle frameworks per plugin.
- No plugin that requires another plugin or theme to be edited to work.

## Internationalization

- The text domain must equal the plugin slug: lowercase, dashes, no underscores, no spaces.
- The `Text Domain` header is optional since WordPress 4.6 when it equals the slug. `Domain Path` can be omitted when translations come from translate.wordpress.org.
- WordPress.org manages translations through translate.wordpress.org and sends a yellow review note when translation files are included in the plugin package. Remove `.po`, `.mo`, `.pot`, and `.l10n.php` files from the shipped zip; keep the text domain equal to the slug and every gettext call literal.
- Do not call `load_plugin_textdomain()` in a WordPress.org plugin and omit `Domain Path` when no bundled language folder ships. Plugin Check reports the call as discouraged. Update readme and changelog wording so it does not promise bundled languages that are no longer shipped.
- Pass the text domain to every translation call. A call without a domain falls into `default` and is never translated.
- Use literal strings for text, context, and domain. Never variables or constants.
- Use `__()`, `_e()`, `_x()`, `_n()`, `_nx()`, and the no-op variants correctly.
- Use placeholders plus `printf` or `sprintf` for variables.
- Use argument swapping for multiple placeholders: `%1$s`, `%2$s`.
- Add `/* translators: ... */` comments for placeholders and ambiguous strings.
- Do not translate empty strings.
- Do not build sentences by concatenating translated fragments. Translate the whole sentence with placeholders.
- Do not put leading or trailing whitespace in translatable strings.
- Do not use `\r` in translatable strings; use `\n`.
- Escape all translated output with the matching escaper.
- Use `esc_html__`, `esc_attr__`, `esc_html_e`, `esc_attr_e` in HTML contexts.
- Use `number_format_i18n()` and `date_i18n()` for numbers and dates.
- JavaScript translations must use the WordPress i18n package and enqueued script data.

## Privacy and External Services

- Privacy by design: collect the minimum data, keep it only as long as needed, delete it.
- Disclose personal data handling with `wp_add_privacy_policy_content()`.
- Provide a personal data exporter if you store personal data.
- Provide a personal data eraser callback.
- Document refusals to erase and the reason.
- Document cookies, local storage, telemetry, pixels, iframes, and third-party SDKs.
- Document what is logged, who can access it, and the retention period.
- Use `wp_privacy_anonymize_data()` when a log needs to keep a record without personal data.
- Check REST API exposure and required capabilities.
- Remove personal data on uninstall and when related users or posts are deleted.
- An external service readme section must state:
  - that the plugin relies on a third-party service;
  - under what circumstances it is called;
  - the service URL;
  - the service terms of use;
  - the service privacy policy.
- The readme must be truthful. "No data leaves the server" is false if any cloud API receives IPs, headers, or telemetry.
- IP addresses and request headers can be personal data. Do not claim "no PII" without a defensible analysis.

## External Services Template

```text
== External services ==

= [DATA NEEDED: service name] =
Purpose:
Endpoint:
Data sent:
When called:
Opt-in or default:
Retention:
Terms of use:
Privacy policy:
DPA and processor role:
Subprocessors:
```
