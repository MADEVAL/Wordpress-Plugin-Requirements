# Audit

The procedure for an existing plugin, the legal-claim rewrite rules, and the final pre-submit checklist. Checked 2026-12-18.

## Nine-Step Audit

Run in this order. Audit the release artifact, not the source tree. A clean repository is not evidence.

1. **Map the plugin.**
   - plugin root and main file;
   - slug, text domain, version, stable tag;
   - build command and release zip;
   - free versus paid code paths;
   - optional services and features.
2. **Inspect the release zip.**
   - confirm the main file is at the plugin root;
   - confirm no dev tools, tests, demos, node modules, unused vendor, zip archives, VCS files, local env files, secrets, or editor state;
   - confirm runtime files and `composer.json` are present;
   - confirm the zip installs and activates on a clean WordPress.
3. **Check the static surface.**
   - headers, readme, license, assets, SVN layout;
   - all 18 guidelines and the Common Issues list;
   - i18n, prefixes, direct access, PHP and WordPress minimums;
   - admin notices scoped to plugin screens, capability checked, dismissible, self-resolving; dashboard widgets opt-in and off by default; no upgrade or promo prompts (G11);
   - every request boundary listed with nonce and capability checks; prefixes on options, transients, meta, hooks, capabilities, namespaces, handles, tables, and defines;
   - every declared URL in headers, readme, licenses, and library source docs checked for HTTP 200; WordPress.org support and review links use the plugin slug;
   - bundled library versions compared with current stable releases; licenses, local license files, and source URLs recorded; no beta or RC;
   - no bundled `.po`, `.mo`, `.pot`, or `.l10n.php` files and no `load_plugin_textdomain()` in the WordPress.org package; text domain equals slug;
   - display name for `WordPress` and `Plugin`; the readme validator treats both as fatal;
   - `readme.txt` size, `Stable tag`, tag readme, and `Requires at least`/`Requires PHP` in the PHP header;
   - Release Confirmation state and whether tagged readmes are immutable;
   - if the plugin is already live: owner, committers, support reps, active alerts, Block Directory listing, and any transfer or adoption state.
4. **Trace external calls.**
   - search for `wp_remote_`, `curl_`, `fsockopen`, `file_get_contents` with URLs, update checkers, licensing SDKs, analytics, telemetry, iframes, and CDNs;
   - for each call list endpoint, data fields, trigger, opt-in or default, retention, terms, privacy policy, processor role, and subprocessors.
5. **Trace personal data.**
   - what is stored, where, why, and for how long;
   - logs, IPs, headers, emails, license keys, site URLs;
   - export, erase, uninstall, and retention behavior;
   - confirm the readme and privacy policy match the actual behavior.
6. **Trace money and locks.**
   - trial timers, license gates, quota limits, premium code in the free package, upsell notices, third-party update servers;
   - the free plugin must work without payment for all shipped code.
7. **Trace privileged actions.**
   - inventory `admin_post_*`, `wp_ajax_*`, REST routes, meta box and term saves, bulk actions, and option updates; each write needs a nonce and capability; read-only `$_GET` routing is documented;
   - nonces, capabilities, SQL preparation, uploads, file writes, option updates, AJAX and REST permissions;
   - stored data and transients use the plugin prefix; dynamic transient keys include a prefixed literal;
   - core-file writes (`wp-config.php`, `.htaccess`) need explicit user action, warning, failure handling, backup, and restore.
8. **Run runtime checks.**
   - activate, deactivate, uninstall;
   - multisite and single site;
   - minimum and maximum PHP and WordPress versions;
   - `WP_DEBUG` with no notices;
   - Plugin Check with the exact WordPress.org gate flags (see [Review](review.md#the-wordpressorg-gate)); any `ERROR` blocks the upload;
   - the official readme validator on the final readme;
   - the public preview blueprint in WordPress Playground, if previews are enabled;
   - the Block Checker result, if the plugin is block-only and intended for the Block Directory;
   - `scripts/preflight.py <zip> --slug <slug> --wp-version <current>` (or `--online`) as the first pass: it runs the scanner, the readme checks, and the file-type checks on the extracted zip;
   - `scripts/readme_check.py`, `scripts/plugin_scan.py`, and `scripts/svn_check.py` as evidence, not a verdict;
   - for every scanner finding, read the cited line and confirm it. The scripts are regex-based: they over-report in strings and comments, and they cannot prove escaping, nonce coverage, or data flow. Those need Plugin Check plus a manual pass.
9. **Report.**
   - `BLOCKER` = rejection or closure risk;
   - `FIX` = the reviewer will ask;
   - `NOTE` = polish or claim risk;
   - each finding: file and line, observed behavior, rule, exact fix;
   - do not call source text a runtime proof; run the code or Plugin Check.

## The Four Fast Rejections

The Add page names the most common reasons a plugin is not approved:

1. Unescaped output.
2. Unsanitized input.
3. Form data processed without a nonce.
4. Non-compliance with the guidelines.

If the code falls into any of these, the plugin will not be approved. Fix these first. Everything else is secondary.

The same page points to the Security chapter of the Plugin Handbook and says the review cannot be expedited by asking. Queue jumping is only for security or legal urgency.

## Legal Claim Rewrite

Exact rule: Guideline 9 prohibits "implying that a plugin can create, provide, automate, or guarantee legal compliance". Compliance Disclaimers adds: "No plugin can offer 100% legal compliance. They can (and do) assist sites with being more compliant." WordPress.org asks for the readme, docs, banners, screenshots, and descriptions to say the plugin is meant to assist. If the claim is not fixed, the plugin may be closed after a reasonable period.

Why "GDPR/CCPA compliant" fails:

- It is an absolute legal-status claim. Compliance depends on the site's role, notices, legal basis, contracts, retention, transfers, data-subject process, and local law.
- It asserts a legal conclusion for the site owner. The controller decides the Art. 6 basis and remains accountable. A plugin vendor cannot make that decision.
- "Legitimate Interest basis (Art. 6(1)(f))" is not a plugin feature. It requires the controller's balancing test and safeguards.
- "No PII" is factually wrong when IP addresses, headers, User-Agent, or online identifiers are processed. GDPR Art. 4(1) and Recital 30 cover online identifiers; CJEU Breyer C-582/14 treats IP addresses as personal data for a site operator. CCPA includes IP addresses and unique identifiers in personal information.
- "No visitor data leaves your server" is false if any cloud API, threat feed, telemetry, or external service receives a request. Technical parameters are still data.
- "CCPA compliant - no data sale" is a site-wide guarantee. The plugin can only speak for its own code.
- A compliance claim in the display name, banner, screenshot, or plugin description is still a claim. Change all of them, not only the readme.
- A service can describe its own compliance, but the claim must be scoped to the service and linked to dated proof. "The gateway service handles PCI compliance for purchases made through it" is not "the plugin is PCI compliant".
- "100% XHTML" or "fully accessible" is not a legal claim, but it is still an absolute claim that is hard to prove. Say "updated for better XHTML compliance" or describe the specific measures.
- A third-party library's compliance claim does not transfer to the plugin unless you repeat it in your own materials.

Safe pattern:

- Claim capability, not legal status: "designed to support your GDPR/CCPA compliance work".
- Scope to the plugin: "the plugin does not sell visitor data" only if true and only for plugin behavior.
- Describe data, not labels: "processes limited technical request data needed for security".
- List recipients and fields; link terms, privacy policy, DPA, retention.
- Say who is responsible: "site owners remain responsible for legal basis, notices, retention, and data-subject requests".
- Add the WordPress.org-recommended note: "No plugin can guarantee legal compliance."
- Say "assist", "help", "support", "designed with data protection in mind". Never "compliant", "100%", "fully", "out of the box", "certified", "guaranteed".
- Only claim "no advertising" or "no sale" if verified for the plugin and scoped to the plugin. Do not extend it to the whole site.

Generic privacy wording:

- "Designed to minimize data collection. Supports your GDPR/CCPA compliance work; no plugin can guarantee legal compliance."
- "Processes limited technical request data needed for security, such as [DATA NEEDED: fields]. This data can be personal data."
- "Site owners determine their legal basis and remain responsible for notices, retention, and data-subject requests."

Do not say "no data leaves the server" when any external call can carry data. Do not say "automatic" when the trigger is not a deliberate user action; state the trigger or add consent.

Enforcement: WordPress.org warns first, then may close the plugin after about 60 days if the claim is not fixed. If a plugin is closed for another issue, the readme must be brought into line before it is reopened.

Run Plugin Check on the release zip before submission. A clean source tree is not evidence; only a current run counts.

## Final Pre-Submit Checklist

- [ ] All 18 guidelines reviewed.
- [ ] The submitting account has two-factor authentication and a working email (no bounces, no auto-replies).
- [ ] Header has `Plugin Name`, `Description`, `Version` (digits and dots only), and `License`; `Plugin URI` differs from `Author URI`; no `example.com` URIs.
- [ ] No `Update URI` header; no `Tested up to` in the PHP header.
- [ ] Slug is at least 5 characters, not reserved, has no restricted trademark term, and does not contain `theme`.
- [ ] No `.git`, `.svn`, AI-tool folders (`.claude`, `.cursor`, and similar), `.github`, hidden files, `.sh`, `.phar`, archives, or application binaries in the zip.
- [ ] No unexpected Markdown files in the plugin root, no file names with spaces or special characters, no case-duplicate names.
- [ ] No `wp-load.php`, `wp-config.php`, or `wp-blog-header.php` includes.
- [ ] REST routes have a real `permission_callback`; `register_setting()` has a sanitize callback.
- [ ] No obfuscators, `goto`, backticks, `create_function`, private core functions, `localhost` URLs, URL shorteners, or five-star review links.
- [ ] `block.json` uses `apiVersion` 3 when the plugin supports WordPress 7.0+.
- [ ] Readme is in English, has no template text or placeholder contributors, and `Tested up to` is the current major release.
- [ ] GPL-compatible license in the header, readme, and `LICENSE`.
- [ ] All third-party code, images, fonts, and libraries are GPL-compatible and documented.
- [ ] No trialware, locked local code, license-only service, or quota-disabled feature.
- [ ] The paid service is documented with URL, terms, and privacy policy.
- [ ] No tracking, telemetry, or external request without explicit opt-in and disclosure.
- [ ] No unverifiable claims and no legal-compliance claims.
- [ ] No third-party update checker, CDN assets, admin iframes, or remote code.
- [ ] No default-on credits, undismissable notices, or dashboard hijacking.
- [ ] `admin_notices` renders only on plugin screens, checks capability, is dismissible, and self-resolves; no site-wide upgrade, review, or promo prompts.
- [ ] Dashboard widgets are opt-in and off by default, informational, and non-promotional.
- [ ] Every request handler (admin_post, wp_ajax, REST, meta/term save, bulk) checks nonce and capability; read-only `$_GET` exceptions are documented.
- [ ] Options, transients, meta, cron hooks, capabilities, REST namespaces, script handles, tables, and defines use a unique 4-6+ character prefix; no short `bb_` or `wp_` prefix.
- [ ] Every declared URL (header, readme, license, source docs, admin links) returns HTTP 200; support and review URLs use the plugin slug.
- [ ] Bundled libraries are current stable releases, not beta or RC; versions, licenses, and source URLs are documented; combined bundles are rebuilt and tested.
- [ ] No bundled `.po`, `.mo`, `.pot`, or `.l10n.php` files; no `load_plugin_textdomain()`; no `Domain Path` without a shipped language folder.
- [ ] The display name does not contain `WordPress` or `Plugin`, and the slug does not start with a trademark.
- [ ] The plugin has a meaningful purpose and does not clone core or an existing plugin without differentiation.
- [ ] No arbitrary code insertion or execution feature; HTML output is escaped and handled safely.
- [ ] The readme has max 5 tags, a numeric stable tag, an honest `Tested up to`, and no spam.
- [ ] The readme is under 10,000 bytes and passes the official validator.
- [ ] `readme.txt` exists in the root, `trunk/`, and the tag, with matching `Stable tag`.
- [ ] The headers are complete; the main file matches the slug; the text domain matches the slug.
- [ ] `Requires at least` and `Requires PHP` are in the PHP header.
- [ ] `Version`, `Stable tag`, and the SVN tag match.
- [ ] Release Confirmation state is known; tagged readmes are treated as immutable when enabled.
- [ ] The four fast rejections are closed: output escaped, input sanitized, nonces on form data, and guidelines met.
- [ ] All input is sanitized and validated; all output is escaped.
- [ ] Nonces and capability checks are present on every privileged action.
- [ ] SQL is prepared; table names are allowlisted.
- [ ] Uploads use the WordPress APIs; no `ALLOW_UNFILTERED_UPLOADS`.
- [ ] `ABSPATH` guard on executable PHP files; `uninstall.php` is guarded.
- [ ] No HEREDOC or NOWDOC, short tags, or global `ini_set`, timezone, or `error_reporting`.
- [ ] The HTTP API is used; scripts and styles are enqueued.
- [ ] Prefixes are unique and 4-5+ letters; no core or Woo prefixes.
- [ ] No bundled core libraries; third-party libraries are stable and maintained.
- [ ] Minified source is available in the plugin or through a readme link.
- [ ] i18n strings are literal, the text domain is correct, placeholders and translator comments are used.
- [ ] No dev tools, tests, demos, node modules, unused vendor, or zip files in the release.
- [ ] `composer.json` is included.
- [ ] The release zip is under 10 MB and installs cleanly.
- [ ] SVN: the main file is in `trunk/`, tags are numeric, assets are top-level, the tag is created from trunk.
- [ ] Banner and icon dimensions are exact; screenshots are lowercase and match the captions.
- [ ] The preview blueprint is valid and tested if a public preview is enabled.
- [ ] Plugin Check "Plugin repo" category passes; warnings are justified.
- [ ] The bundled scripts were run and their findings were resolved or justified.
- [ ] Block plugin: `block.json`, a valid namespace, independence, no admin UX, no payment, no promo notices.
- [ ] A style-only extension of another block is not submitted as a Block Plugin.
- [ ] Block-only plugin intended for the Block Directory: Block Checker passed, and the listing is added or planned.
- [ ] The WordPress.org contact email works; no auto-replies or ticket routing.
- [ ] Official organization plugins use an official account and company email.
- [ ] Owner, committers, and support reps each use an individual account; inactive access is removed.
- [ ] Public preview: `assets/blueprints/blueprint.json` is valid and tested, and the plugin works without the preview.
- [ ] The developer accepts that closure is permanent and plugin data may not be restored.
- [ ] Final manual read of the readme as a hostile reviewer: every claim provable, every service disclosed, every price clear.
