# Guidelines

The rules a WordPress.org plugin is reviewed against, plus the source list. Guideline IDs `G1`-`G18` are stable: cite them in findings and never renumber them.

The list grows at the end. A new rule becomes `G19`, gets a reference entry and a test, and bumps `metadata.guidelines`; existing IDs never move.

Checked 2026-12-18. Re-check before every submission.

## Sources

- [The WordPress.org Plugin Directory](https://developer.wordpress.org/plugins/wordpress-org/)
- [Add your plugin](https://wordpress.org/plugins/developers/add/)
- [Using the WordPress.org MCP Server](https://developer.wordpress.org/plugins/wordpress-org/using-the-mcp-server/)
- [Detailed Plugin Guidelines](https://developer.wordpress.org/plugins/wordpress-org/detailed-plugin-guidelines/)
- [Common Issues](https://developer.wordpress.org/plugins/wordpress-org/common-issues/)
- [Plugin Developer FAQ](https://developer.wordpress.org/plugins/wordpress-org/plugin-developer-faq/)
- [Planning, Submitting, and Maintaining Plugins](https://developer.wordpress.org/plugins/wordpress-org/planning-submitting-and-maintaining-plugins/)
- [How your readme.txt works](https://developer.wordpress.org/plugins/wordpress-org/how-your-readme-txt-works/)
- [Readme validator](https://wordpress.org/plugins/developers/readme-validator/)
- [How to use Subversion](https://developer.wordpress.org/plugins/wordpress-org/how-to-use-subversion/)
- [Plugin assets](https://developer.wordpress.org/plugins/wordpress-org/plugin-assets/)
- [Block specific plugin guidelines](https://developer.wordpress.org/plugins/wordpress-org/block-specific-plugin-guidelines/)
- [Add Your Plugin to the Block Directory](https://developer.wordpress.org/plugins/wordpress-org/add-your-plugin-to-the-block-directory/)
- [Automated security review](https://developer.wordpress.org/plugins/wordpress-org/automated-security-review/)
- [Compliance disclaimers](https://developer.wordpress.org/plugins/wordpress-org/compliance-disclaimers/)
- [Previews and Blueprints](https://developer.wordpress.org/plugins/wordpress-org/previews-and-blueprints/)
- [Release Confirmation Emails](https://developer.wordpress.org/plugins/wordpress-org/release-confirmation-emails/)
- [Special User Roles and Capabilities](https://developer.wordpress.org/plugins/wordpress-org/special-user-roles-capabilities/)
- [Take Over an Existing Plugin](https://developer.wordpress.org/plugins/wordpress-org/take-over-an-existing-plugin/)
- [Transferring Your Plugin to a New Owner](https://developer.wordpress.org/plugins/wordpress-org/transferring-your-plugin-to-a-new-owner/)
- [Alerts and Warnings](https://developer.wordpress.org/plugins/wordpress-org/alerts-and-warnings/)
- [Using the Forums](https://developer.wordpress.org/plugins/wordpress-org/using-the-forums/)
- [Reporting Plugin Security Issues](https://developer.wordpress.org/plugins/wordpress-org/reporting-plugin-security-issues/)
- [Plugin header requirements](https://developer.wordpress.org/plugins/plugin-basics/header-requirements/)
- [Plugin best practices](https://developer.wordpress.org/plugins/plugin-basics/best-practices/)
- [Uninstall methods](https://developer.wordpress.org/plugins/plugin-basics/uninstall-methods/)
- [Internationalization](https://developer.wordpress.org/plugins/internationalization/how-to-internationalize-your-plugin/)
- [Privacy](https://developer.wordpress.org/plugins/privacy/)
- [Security](https://developer.wordpress.org/apis/security/)
- [Plugin Review Team handbook](https://make.wordpress.org/plugins/handbook/) (reviewer checklist and predefined replies)
- [Plugin Check source](https://github.com/WordPress/plugin-check) (`plugin_repo` checks, trademark list, file-type rules)
- [WordPress.org plugin directory source](https://meta.trac.wordpress.org/browser/sites/trunk/wordpress.org/public_html/wp-content/plugins/plugin-directory) (upload handler, readme parser and validator, Plugin Check gate)
- [Release Management dashboard](https://wordpress.org/plugins/developers/releases/)
- Slack: `#pluginreview` on make.wordpress.org/chat for general questions; review-specific questions go to the review email.

## The Outcome Gate

A plugin is accepted only when all four pass:

1. Security: input sanitized and validated, output escaped, nonces and capabilities enforced, SQL prepared, files handled by WordPress APIs.
2. Compatibility: declared PHP and WordPress minimums are honest, no fatal on supported versions, no naming collisions.
3. Compliance: every guideline below, plus readme, headers, license, assets, and SVN structure.
4. Presentation: complete, documented, no development junk, no spam, no misleading claims.

Fail any one: the reviewer sends a fix list, blocks the release, or closes the plugin.

## Developer Conduct

The directory binds people, not only code. Every committer, support representative, and official supporter represents the plugin.

- Follow the Plugin Directory Guidelines, Community Code of Conduct, Forum Guidelines, and WordCamp Code of Conduct.
- Keep the WordPress.org contact email current. Auto-replies and ticket-routing addresses are not permitted.
- Security is the developer's responsibility. A known security issue closes the plugin until it is resolved.
- WordPress.org may patch a plugin without consent for public safety.
- Violations can remove the plugin and its data. Reviews and code may not be restored after removal.
- Repeat violations can remove all of the author's plugins and ban the developer.
- Do not falsify identity to avoid sanctions, harass others, or exploit guideline loopholes.
- If a rule is unclear, email `plugins@wordpress.org` before shipping.

## Hard Rejects

Fix these before submission. Each one is a `BLOCKER`.

- Non-GPL or GPL-incompatible code, data, images, libraries, or fonts.
- Obfuscated code, or minified code with no public readable source.
- Locked functionality: payment, license, trial timer, quota, or upgrade unlocks code already shipped.
- License-only service: the local plugin does all the work, the server only validates a key.
- Storefront disguised as a plugin.
- Tracking, phoning home, or third-party requests without explicit opt-in.
- Loading executable code, updates, plugins, themes, or premium versions from non-WordPress.org servers.
- Third-party CDN for JS, CSS, or images, except GPL-compatible font CDNs.
- Admin iframes for plugin screens; use the APIs.
- Fake reviews, sockpuppets, review buying, traffic selling, keyword stuffing, black-hat SEO.
- Claims of guaranteed legal compliance (GDPR, CCPA, ADA, HIPAA, PCI, VAT, cookie law).
- Crypto mining, botnet use, or using user resources without permission.
- Plugins with no real purpose, pure framework or library shells, or copies of existing or core functionality.
- New plugins that execute arbitrary user-supplied code: PHP or JS editors, file managers, AI code generators that run generated code.
- Plugins whose only purpose is to install or bundle other plugins, themes, or add-ons.
- Plugins that merely duplicate core or existing work with no meaningful differentiation, or that are already represented by hundreds of comparable alternatives without substantial innovation.
- Bundling WordPress core libraries: jQuery, Atom Lib, SimplePie, PHPMailer, PHPass, and the rest.
- Custom update checker against a non-WordPress.org server.
- Changing another plugin's active state without user action.
- Bundled zip or compressed archives inside the plugin.
- Unknown executable or application files (`.exe`, `.bin`, `.phar`, `.so`, and similar) unless provably required.
- Direct file access from executable PHP files without an `ABSPATH` guard.
- `ALLOW_UNFILTERED_UPLOADS` used anywhere, even conditionally.
- HEREDOC or NOWDOC in plugin code.
- PHP short tags or alternative PHP tags.
- Global `ini_set()`, `error_reporting()`, or `date_default_timezone_set()`.
- Unprefixed global functions, classes, namespaces, options, transients, post/term/user meta, cron hooks, capabilities, REST namespaces, script handles, tables, or defines with generic names.
- Short or generic prefixes such as `bb_`, `wp_`, or a two-letter prefix in stored data; automated review reports the detected prefix from `set_transient()`/`update_option()` and flags collisions.
- `__`, `wp_`, `WordPress`, or `_` as a stand-alone plugin prefix.
- `function_exists()` or `class_exists()` wrappers around every own function or class as a collision strategy.
- Main plugin file not named after the slug, or placed in a subfolder of `trunk/`.
- Missing or mismatched license in header and readme.
- `Stable tag` not matching the plugin `Version`.
- `Stable tag: trunk`, or a tag folder whose readme declares a different stable tag.
- A plugin display name containing `WordPress` or `Plugin`; the readme validator treats both as fatal restricted terms.
- Readme that fails the WordPress.org validator, or a readme larger than 10,000 bytes that may fail to parse.
- More than 5 readme tags, competitor tags, or affiliate links without disclosure.
- Default-on "Powered by" or credit links in the front end.
- Undismissable site-wide admin notices, site-wide notices outside the plugin screens, default-on dashboard widgets, dashboard hijacking, or nagware.
- Trialware, sandbox-only API access presented as a plugin, or features disabled after a quota.
- Premium code shipped in the free plugin but locked by a license gate. Move it to a separate add-on plugin outside WordPress.org.
- Modifying `wp-config.php`, `.htaccess`, or core files without explicit user action, backup, and rollback.
- Any direct claim that the plugin makes a site "compliant" with a law or standard.
- Black-hat SEO tools, content spinners, fake content generators, and content scrapers that republish other sites.
- Plugins that promote hate, harassment, or violence.
- Bundled themes or other plugins, or code that installs them.
- Third-party advertising networks in the admin or front end.
- Links that ask only for five-star reviews (`/reviews/?filter=5`).
- `Update URI` header pointing anywhere other than WordPress.org.
- Direct includes of `wp-load.php`, `wp-config.php`, or `wp-blog-header.php`.
- Restricted or trademarked terms in the slug (see [Submission](submission.md#reserved-and-restricted-slugs)), or the word `theme`.
- Names that claim to be the official product of another company. Use the "Connector for X" or "Integration with X" pattern.
- Videos in the readme that the owner has blocked from embedding.

## Readme Gate

The readme is the first artifact the reviewer reads and the one automated gate that gives a public result.

- Validate at https://wordpress.org/plugins/developers/readme-validator/ before submission.
- The validator separates `Fatal Errors`, `Warnings`, and `Notes`. A fatal error is a `BLOCKER`; a missing license is a `BLOCKER` even when the validator calls it a warning.
- `Stable tag` points to `/tags/<version>/`. If that tag exists, the directory reads the readme in the tag, not the one in `trunk/`.
- The version shown on the plugin page comes from the main PHP file, not the readme or the tag folder name.
- Since WordPress 5.8, `Requires at least` and `Requires PHP` are read from the main PHP file. Keep the readme fields for the validator and for users.
- Keep the readme under 10,000 bytes. Move old changelog entries to `changelog.txt`.
- 1 to 5 tags; only the first five are used; tags unique to the plugin are not shown.
- Contributors are case-sensitive WordPress.org usernames. Add developers, not inspirations.
- The short description is one plain-text line, 150 characters maximum.
- Keep the current major release and one major version back in the changelog.
- Release Confirmation, when enabled, makes a tagged release immutable, including the readme. Release a new version for any change.

## G1. GPL-Compatible License

- Any GPL-compatible license is allowed; GPLv2 or later is strongly recommended.
- All code, data, images, libraries, and bundled assets must comply.
- Declare the same license in the plugin header and the readme.
- Include the license text or a `LICENSE` file.
- No license means rejection.
- The directory landing page says unspecified code is treated as GPLv2 or later, but the review team asks for an explicit license in the header and readme. Declare it.
- Declare one license for your own code. Third-party components may carry other GPL-compatible licenses if they are attributed and documented.
- Check every license against the GNU GPL-compatible list before the SVN upload.

## G2. Developer Owns Plugin Contents and Actions

- The developer is responsible for every file, library, image, and API term.
- Confirm licensing of everything before the SVN upload.
- Comply with every third-party service's terms.
- If a library license or API terms cannot be validated, do not ship it.
- Deliberately circumventing guidelines or restoring removed code is prohibited.
- Every committer and support representative is bound by the directory and community guidelines.
- Security is the developer's responsibility. A known security issue closes the plugin until it is resolved.
- WordPress.org may patch a plugin without consent for public safety.

## G3. Stable Version Must Be on the WordPress.org Page

- The directory is the distribution source.
- Keep the hosted version current.
- Distributing elsewhere while the hosted version rots can remove the plugin.

## G4. Code Must Be Mostly Human Readable

- No obfuscation, packers, manglers, or meaningless names.
- Ship readable source, or link to maintained public source in the readme.
- Minified JS is allowed if the unminified source is included or publicly linked in the readme.
- Build tools must be documented.
- Compressed JS or CSS with no public source is rejected.

## G5. No Trialware

- No feature locked behind payment, upgrade, trial period, or quota.
- No functionality disabled after a trial or quota.
- No sandbox-only API access sold as a plugin.
- Paid functionality in a service is allowed if all plugin code is fully available.
- Preferred pattern: premium code in a separate add-on plugin hosted outside WordPress.org.
- Developer-tool-only plugins are reviewed case by case.
- Upsells are allowed only within the G11 limits.

## G6. Software as a Service Is Allowed

- The plugin may interface with a paid external service.
- The service must provide real functionality of substance.
- Document the service in the readme, with a link to its terms.
- Not allowed: a service that only validates licenses while all work is local.
- Not allowed: moving arbitrary local code into a service to fake added value.
- Not allowed: a pure storefront for external products.

## G7. No Tracking Without Consent

- No external contact without explicit, authorized consent.
- Consent is opt-in: a checkbox, a registration, or an equivalent.
- A pre-checked box or a setting buried in terms is not consent.
- Document what data is collected, where it goes, how long it is kept, and how it is used.
- Document the endpoint, fields, trigger, recipients, and processor role for every external call.
- Provide a privacy policy link, preferably in the readme.
- Prohibited: automated collection without confirmation, misleading consent, unrelated offloaded assets, undocumented blocklists, ad tracking.
- Installing, activating, registering, and configuring a SaaS plugin counts as consent for that service only.
- Consent for one service does not cover analytics, marketing, or unrelated calls.
- IP addresses, request headers, user agents, and online identifiers can be personal data. Do not claim "no PII" without a defensible analysis.

## G8. No Executable Code via Third-Party Systems

- Externally loaded code from a documented service may be allowed if secure.
- No updates, plugin, theme, or add-on installs, or premium versions from non-WordPress.org servers.
- No plugin whose only purpose is to install or bundle other plugins, themes, or add-ons.
- No new plugin that allows arbitrary code insertion or execution. HTML output is allowed when escaped and handled securely.
- No third-party CDN for JS or CSS except GPL-compatible fonts.
- No third-party data lists unless the service terms explicitly permit it.
- No admin iframes; use the APIs.
- Management services may push software only on their own domain, not inside `wp-admin`.

## G9. No Illegal, Dishonest, or Morally Offensive Behavior

- No search manipulation, keyword stuffing, or black-hat SEO.
- No selling traffic or fake traffic.
- No buying, coercing, misleading, or extorting reviews or support.
- No implying users must pay to unlock included features.
- No fake reviews, fake support tickets, or sockpuppets.
- No copying another developer's plugin and presenting it as original.
- No implying the plugin guarantees legal compliance.
- No falsifying personal information to disguise identity or avoid sanctions.
- No using user servers or resources without permission: botnets, crypto mining.
- No harassment, threats, doxxing, or Code of Conduct violations.
- No exploiting guideline loopholes.

## G10. No External Links or Credits on Public Pages Without Permission

- "Powered by" and credit links are optional and default to hidden.
- Users must opt in through a clear choice, not buried terms.
- The plugin must work without credit links.
- A service may brand its own output, handled server-side, not by the plugin.

## G11. Do Not Hijack wp-admin

- Notices, alerts, and upgrade prompts must be limited and contextual.
- Automated pre-review can send a Guideline 11 warning when it detects a pattern of dashboard hijacking, upgrade prompts, or broad notices, even when the plugin is otherwise compliant.
- Hook `admin_notices` only to render on the plugin's own admin screens. A callback that renders on every wp-admin screen for administrators is a common trigger, even for operational warnings.
- Check the capability, make every notice dismissible, and resolve it automatically when the cause is fixed. The notice must say how to resolve it.
- Default-on dashboard widgets, promo banners, upgrade nags, persistent review requests, and notices that cannot be dismissed are high-risk patterns.
- A dashboard widget must be opt-in and off by default, user-controlled, informational, and non-promotional.
- Site-wide notices and dashboard widgets must be dismissible or self-dismiss when resolved.
- Errors must explain how to resolve them and disappear when fixed.
- Ads in `wp-admin` are discouraged.
- Referral tracking in ads is prohibited.
- Links to the developer's own site or social profile are allowed.
- Local images may be used to improve the experience.

## G12. Readme and Public Pages Must Not Spam

- Max 5 tags. Only the first five count.
- No competitor tags; related-product tags only when genuinely related.
- No repetitive tags or keyword stuffing.
- Tags unique to your plugin are not shown; they add no discovery value.
- No unnecessary affiliate links.
- Affiliate links must be disclosed and point directly to the affiliate service, not a redirect or cloaked URL.
- Readmes and translation files are for people, not bots. Do not use either to spam.
- Links to required themes or plugins are allowed in moderation.

## G13. Use WordPress Default Libraries

- Do not bundle libraries already in WordPress.
- Use the core versions of jQuery, Atom Lib, SimplePie, PHPMailer, PHPass, and peers.
- Third-party libraries must be stable, maintained, and current. Automated pre-review flags out-of-date bundled libraries (for example Chart.js) with a red warning. Compare every bundled version with the latest stable release on npm or the upstream repository before submission; no beta or RC builds.
- Update the bundled minified and readable files, license text, version, and source URL in the same change. Rebuild combined bundles through the upstream builder or documented build and re-test the admin UI.
- Bundle only add-ons not present in core.
- Do not ship all of jQuery UI for one widget.
- If built-in jQuery fails, it is usually a `noConflict` issue, not a reason to bundle.

## G14. Avoid Frequent Commits

- SVN is a release repository, not development.
- Every commit regenerates all plugin zips.
- Commit only finished code: stable, beta, or RC.
- Use descriptive commit messages; "update" and "cleanup" are not enough.
- Do not rapid-fire readme-only commits to game Recently Updated.
- Exception: a readme update only to bump `Tested up to`.

## G15. Increment Version for Every Release

- Users only see an update when the version increases.
- `trunk/readme.txt` must show the current version and stable tag.
- Tag the release in SVN with a numeric name.
- The version shown on the plugin page comes from the main PHP file, not the readme or the tag folder name.
- The version must compare greater under PHP `version_compare()`.
- `1.02` is greater than `1.1`; avoid confusing version schemes.

## G16. Complete Plugin at Submission

- Submit a complete, installable plugin.
- No placeholders, no reserved names, no "coming soon".
- The zip is required for review.
- Unused approved slugs can be reassigned.
- The plugin must have a meaningful purpose. Pure frameworks, library shells, and tools that only install other plugins are rejected.
- Do not duplicate core functionality or an existing plugin without clear, meaningful differentiation.
- A plugin already represented by hundreds of comparable alternatives needs substantial innovation, not a clone.

## G17. Respect Trademarks, Copyrights, and Project Names

- Do not start a slug with another product's trademark or project name.
- Use "Plugin Name for OtherProduct", not "OtherProduct Plugin Name".
- The display name must not imply affiliation without proof.
- Permission from a company is not accepted for a permalink. If the trademark owner changes their mind, the plugin would have to be closed.
- Do not use clever misspellings to dodge a trademark rule.
- For WooCommerce extensions, use `wc` at the start, not `woo`.
- Official plugins must be submitted by an official organization account with a company email.
- Do not use official logos in banners or icons without permission; usually permission is not available to WordPress.org.
- Original branding is recommended.

## G18. The Directory Reserves Rights

- Guidelines can change at any time.
- Any plugin can be disabled or removed, even for reasons not listed.
- Exceptions and fix windows may be granted.
- Developer access can be removed in favor of an active maintainer.
- WordPress.org may patch a plugin without consent for public safety.
- Plugin data, including reviews and code, may not be restored after removal.
- Repeat violations can remove all of the author's plugins and ban the developer.

## Bundled Libraries, URLs, and Translations

Common items from the automated pre-review email:

- **Bundled library versions.** WordPress review checks third-party libraries against current stable releases. An old header such as `Chart.js v4.5.0` is reported even when the rest of the plugin passes Plugin Check. Record each library version, license, and source in the shipped license docs and update it before submission. Do not use beta releases.
- **Declared URLs.** Every URL declared in the plugin header, `readme.txt`, license or source documentation, bundled-library license files, admin links, and docs/support/review URLs must resolve with HTTP 200. A 404 GitHub repository URL or dead icon source URL is reported as an invalid URL. Source URLs for fonts and icons count.
- **WordPress.org support and review links.** They must use the plugin's own slug: `https://wordpress.org/support/plugin/<slug>/` and `https://wordpress.org/plugins/<slug>/`. Template-copied URLs for another plugin are a common bug. Re-check them when cloning a plugin template.
- **Translation files included.** WordPress.org asks plugins not to ship `.po`, `.mo`, `.pot`, or `.l10n.php` files and manages translations through translate.wordpress.org. Keep the `Text Domain` equal to the slug and all gettext calls literal, remove bundled language files, omit `Domain Path` when no language folder ships, and remove `load_plugin_textdomain()` from the WordPress.org package. Bundled translations show as a yellow review finding.
- **Nonces and permissions.** Every `admin_post_*`, `wp_ajax_*`, REST route, meta box save, and option update that reads `$_GET`, `$_POST`, or `$_REQUEST` must verify a nonce and check the capability before changing data. Read-only screen routing from `$_GET` is an explicit exception with a reason. See `references/security.md`.
- **Stored-data prefixes.** Prefix options, transients, post/term/user meta, cron hooks, capabilities, REST namespaces, script handles, tables, and constants with a unique 4-6+ character prefix. Automated review reports the prefix found in `set_transient()` and `update_option()` calls; a short prefix such as `bb_` can collide and is a finding.

## Other Directory Rules

G1-G18 are the review guidelines. The directory also enforces operational rules that are not numbered guidelines:

- Roles, ownership, transfers, adoption, closure, alerts, support forums, search, security reports, and the Block Directory listing are in `maintenance.md`.
- Readme, header, slug, SVN, asset, and submission mechanics are in `submission.md`.
- The official readme validator behavior is in `validator.md`.
- Plugin Check, the block-specific rules, Release Confirmation, previews, and the automated security review are in `review.md`.

These rules can change without notice. Re-check the sources before acting.
