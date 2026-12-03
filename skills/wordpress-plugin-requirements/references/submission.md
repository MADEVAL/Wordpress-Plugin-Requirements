# Submission

Everything the directory reads before it reads the code: the submission queue, the slug, the plugin header, `readme.txt`, the SVN layout, and the assets. Checked 2026-12-04.

## Submission Mechanics

- Submit at https://wordpress.org/plugins/developers/add/.
- The zip must be under 10 MB and installable through Upload Plugin.
- Production-ready: complete, no errors, no logs, no development tools, no placeholders.
- All build output must be compiled or generated.
- Over 10 MB: remove tests, docs, demos, full `node_modules` or `vendor` folders, unused assets.
- One plugin per review at a time.
- Exception: authors with more than one million active installs may submit more.
- Do not use multiple accounts to bypass the limit.
- Official organization plugins: submit from the official account, not a personal Gmail.
- You can update the slug once after submission. The slug is fixed after approval.
- If the name exists outside WordPress.org with a significant user base, the submission fails; email the team instead of forcing a new slug.
- Wrong owner: ask the team to transfer. Do not resubmit.
- Rebrand or major upgrade: release a major version of the existing plugin. A new plugin loses users, reviews, and history.
- Plugins with no meaningful purpose, pure frameworks, library shells, clones, or tools that only install other plugins are not accepted.
- Whitelist `plugins@wordpress.org`.
- Initial review target: about 14 business days.
- Replies to a review: about 10 business days.
- Reviews open longer than 3 months are rejected to keep the queue moving.
- Resubmit only after a 3-month rejection; otherwise reply to the existing email.
- No queue jumping unless security or legal urgency.
- Fixing a review: reply to the thread, do not submit a duplicate plugin.

## Plugin Name and Slug

- The slug comes from `Plugin Name:` in the main file.
- The slug is fixed after approval. The display name can change.
- The display name may be changed later; the slug cannot.
- A display name containing `WordPress` or `Plugin` is a fatal error in the official readme validator. Remove both terms.
- Slug: English letters and Arabic numbers only.
- No version numbers in the slug.
- No `WordPress` or `Plugin` in the slug except extreme cases.
- No vulgarities.
- No trademark, brand, or project name at the start or in a confusing position.
- No "clever" misspellings to dodge trademark rules.
- Permission from a company is not accepted for a permalink.
- For WooCommerce extensions, start the slug with `wc`, not `woo`.
- If the name already exists on WordPress.org, or outside with a significant user base, pick another or email the team.
- Official plugin names need proof of authorization from an official organization account with a company email.
- Do not reserve names for future use.
- Do not imply that the plugin is the official product of another company.

## Plugin Headers

Minimum header: `Plugin Name`.

Recommended complete header:

```php
/*
 * Plugin Name:       My Plugin
 * Plugin URI:        https://example.com/plugin/
 * Description:       Short description, under 140 characters.
 * Version:           1.2.3
 * Requires at least: 5.9
 * Requires PHP:      7.4
 * Author:            Name
 * Author URI:        https://example.com/
 * License:           GPL v2 or later
 * License URI:       https://www.gnu.org/licenses/gpl-2.0.html
 * Text Domain:       my-plugin
 * Domain Path:       /languages
 * Update URI:        https://example.com/plugin/
 * Requires Plugins:  other-plugin
 */
```

Rules:

- Headers belong in the main plugin file only.
- WordPress reads the header from the first 8 KB of the main file. Keep it at the top.
- The main file name must match the slug: `my-plugin/my-plugin.php`.
- `Plugin URI` must be unique to the plugin, not a WordPress.org URL, and not shared with a pro version.
- `Description` under 140 characters.
- `Author` may list multiple authors separated by commas.
- `Version` must be greater than the previous release under `version_compare()`.
- `Requires at least` and `Requires PHP` must be honest. Since WordPress 5.8 they are read from the PHP header, not the readme.
- `License` and `License URI` must match the readme.
- `Text Domain` must equal the slug, lowercase, dashes not underscores.
- `Domain Path` points to the translation folder, usually `/languages`; omit it when there are no translations.
- `Network: true` only for network-only plugins.
- `Update URI` is for plugins that update from elsewhere. Do not use it to bypass the WordPress.org updater.
- `Requires Plugins` uses WordPress.org slugs, not file paths. Commas inside a slug are not supported.
- Do not put plugin metadata headers in add-on entrypoints.

## readme.txt Contract

Ship `readme.txt` in the plugin root, in `trunk/`, and in the release tag. A `readme.md` may render, but `readme.txt` has priority and the review can require it.

Required header block:

```text
=== Plugin Name ===
Contributors: wordpress-org-user, second-user
Donate link: https://example.com/
Tags: tag1, tag2, tag3, tag4, tag5
Requires at least: 5.9
Tested up to: [VERIFY: current WordPress version]
Stable tag: 1.2.3
Requires PHP: 7.4
License: GPLv2 or later
License URI: https://www.gnu.org/licenses/gpl-2.0.html
```

Rules:

- `=== Plugin Name ===`: the display name. It must match the main plugin header.
- `Contributors`: comma-separated, case-sensitive WordPress.org usernames. Add developers, not inspirations. Honor a contributor's request to be removed.
- `Donate link`: optional. Without it, no donate link appears.
- `Tags`: 1 to 5. Only the first five are used. No competitor tags. Tags unique to your plugin are not shown.
- `Requires at least`: lowest supported WordPress version, numbers only.
- `Tested up to`: highest version actually tested, numbers only and major version only. Never above the current stable version or the current RC.
- `Stable tag`: must match `Version` in the main file. Numbers and periods only. Do not use `trunk`.
- `Requires PHP`: minimum PHP version, numbers only.
- `License` and `License URI`: same as the header. `License URI` is optional but strongly recommended for a rare license.
- Short description: max 150 characters, no markup.
- The readme uses a customized Markdown subset. Most Markdown works; keep formatting simple.
- Sections: `== Description ==`, `== Installation ==`, `== Frequently Asked Questions ==`, `== Screenshots ==`, `== Changelog ==`, `== Upgrade Notice ==`.
- Screenshot captions: one line per `screenshot-N` file.
- Changelog: keep the current major release and one major version back. Move older entries to `changelog.txt`, which is not shown on the directory page.
- Upgrade Notice: max 300 characters per version.
- Videos: paste a YouTube or Vimeo URL on its own line. VideoPress uses the `wpvideo` shortcode.
- Custom sections are allowed in moderation.
- Keep the file under 10,000 bytes. A larger readme may fail to parse.
- Validate at https://wordpress.org/plugins/developers/readme-validator/.
- No spam, keyword stuffing, competitor tags, or undisclosed affiliate links.
- Readme-only cosmetic changes do not require a version bump. Code changes do.
- `Tested up to` can be updated without a release, unless Release Confirmation is enabled, in which case the tagged release is immutable.
- If Release Confirmation is enabled, update `trunk` and create a new release for any readme change.

### How The Directory Reads The Readme

1. It reads `Stable tag` from `trunk/readme.txt`.
2. It looks for `/tags/<stable-tag>/`.
3. If the tag exists, it reads the readme from that tag. Later changes to `trunk/readme.txt` do not update the public page.
4. The version shown on the page comes from the main PHP file, not the readme or the tag folder name.

Consequences:

- The tag readme must be complete and must declare the same `Stable tag`.
- A readme-only fix may need to be committed to both `trunk` and the current tag.
- Since WordPress 5.8, `Requires at least` and `Requires PHP` are read from the main PHP file. Keep the readme fields for the validator and for users.

### Skeleton

```text
=== Plugin Name ===
Contributors: [N]
Tags: [N1], [N2], [N3], [N4], [N5]
Requires at least: [VERIFY: lowest supported WordPress version]
Tested up to: [VERIFY: current WordPress version]
Stable tag: [VERIFY: plugin version]
Requires PHP: [VERIFY: minimum PHP version]
License: GPLv2 or later
License URI: https://www.gnu.org/licenses/gpl-2.0.html

Short description, 150 characters maximum.

== Description ==

What the plugin does, in plain language. No superlatives, no legal-compliance claims.

== Installation ==

1. Upload the plugin folder to `/wp-content/plugins/`.
2. Activate the plugin through the Plugins screen.
3. Open the settings screen and configure [N].

== Frequently Asked Questions ==

= Does this plugin send data anywhere? =

[DATA NEEDED: endpoint, fields, trigger, opt-in or default, retention, or a statement that no data leaves the site.]

== Screenshots ==

1. Settings screen.
2. Front-end output.

== Changelog ==

= [VERIFY: plugin version] =
* Fixed: [N1].
* Added: [N2].

== Upgrade Notice ==

= [VERIFY: plugin version] =
[VERIFY: 300 characters maximum.]
```

## SVN Release Layout

```text
/assets/     banners, icons, screenshots
/tags/       release snapshots, numeric names only
/trunk/      current code and readme.txt
```

Rules:

- The main plugin file goes directly in `trunk/`, not `trunk/my-plugin/`.
- Subfolders are allowed for included files.
- Release tags: numbers and periods only, for example `2.8.4`. No `v1.2.3`.
- Create tags from trunk: `svn cp trunk tags/2.8.4`.
- Update `trunk/readme.txt` `Stable tag` before tagging.
- The tag folder must contain a complete `readme.txt` with the same `Stable tag`.
- The tag folder name does not set the version. The main PHP header does.
- Do not use `trunk` as the stable tag; rollbacks and updates break.
- Do not commit zips, `.gitignore`, or anything not meant for users.
- No SVN externals; they are not included in the zip.
- `/branches/` is optional, no longer created by default, and unused by the directory.
- A commit message is required for every check-in.
- Every commit regenerates all plugin zips; batch changes.
- Do not use SVN as daily version control.
- Keep only the last one or two older releases in SVN.
- Pushing code makes the plugin live immediately; there is no off switch except closing it.
- Release Confirmation, when enabled, requires a committer to confirm the tag in the Release Management dashboard before distribution. A confirmed tag is immutable, including its readme.
- Committers must receive email directly; shared inboxes and ticket systems break release confirmation.

### Commands

```bash
svn co https://plugins.svn.wordpress.org/my-plugin/ my-plugin-svn
cd my-plugin-svn

# Update trunk.
cp -r ../build/my-plugin/. trunk/
svn add --force trunk
svn status

# Tag the release after checking out Stable tag.
svn cp trunk tags/1.2.3
svn ci -m "Release 1.2.3: [summary of the change]"
```

## Plugin Assets

All assets live in the top-level SVN `/assets/`, not `trunk/assets` or `tags/1.0/assets`.

Banners:

- `banner-772x250.jpg` or `.png`
- `banner-1544x500.jpg` or `.png` (retina; the 772x250 banner must also exist)
- Localized: `banner-772x250-es_ES.png`, `banner-772x250-rtl.png`
- Retina localized: `banner-1544x500-es_ES.png`, `banner-1544x500-rtl.png`
- Max 4 MB.
- Exact dimensions. Do not rename to fake sizes.
- Design for RTL languages. A localized or RTL image overrides the English one; do not duplicate English artwork without changes.
- If a retina image exists, the 772x250 image must exist too.

Icons:

- `icon-128x128.png`, `.jpg`, or `.gif`
- `icon-256x256.png`, `.jpg`, or `.gif`
- `icon.svg` allowed, but ship a PNG fallback.
- Max 1 MB.
- Exact dimensions.
- No official third-party logo unless authorized.
- Without an icon, the directory generates one.

Screenshots:

- `screenshot-1.png`, `screenshot-2.png`, lowercase.
- One screenshot per readme caption line.
- Local files only; no remote screenshots.
- Max 10 MB each.
- Localized: `screenshot-1-de.png` or `screenshot-1-de_DE.png`.
- Uppercase filenames do not work.

Other:

- Images are CDN-cached; updates can take minutes to 6 hours.
- Set SVN MIME types for images to avoid download prompts:

```bash
svn propset svn:mime-type image/png *.png
svn propset svn:mime-type image/jpeg *.jpg
```

- Do not use official logos in banners or icons without permission.
- Optional preview: add `assets/blueprints/blueprint.json` and enable the public preview from the plugin Advanced screen. Test the blueprint before enabling it.
