# Review

What happens around the code: admin behavior, monetization, block plugins, the automated security review, Plugin Check, and the review lifecycle. Checked 2026-12-04.

## Admin, Monetization, and User Experience

- No default-on credit links or "Powered by".
- No undismissable notices.
- No fake urgency, fake scarcity, or misleading upsell.
- No blocking the admin until a review or upgrade is done.
- No hijacking the dashboard with ads.
- No changing other plugins' activation state.
- No update checker or update interference.
- No trial timers or locked features.
- A paid service is allowed if documented and the code is complete.
- Separate premium add-on plugins outside WordPress.org are the recommended pattern.
- Freemius, EDD, or similar SDKs: verify opt-in telemetry, dismissible notices, no third-party update server for the WordPress.org plugin, and no license-only gating.
- Do not claim legal compliance. Say "helps", "assists", "supports compliance work". No plugin can guarantee 100% compliance.
- Do not use unverifiable superlatives: "99% of attacks", "largest", "only plugin", "fastest", "zero-day proof". Reviewers treat them as misleading or unprovable.
- If a number is stated, it must be current, sourced, and reproducible. Product counters belong in the repository counter registry, not in marketing copy.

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
- Confirm the release in the Release Management dashboard.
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
- Run it before submission and before major releases. Treat every error as a blocker; justify warnings or fix them.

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
