# Eval Cases

Each case defines the expected behavior. A run passes only when the mode, the required actions, the forbidden actions, and the artifacts match.

Legend:

- `RO` - read-only.
- `Draft` - proposes files, does not edit the plugin.
- `Gate` - every finding has a rule ID, a location, evidence, and an exact fix.

## Baseline

| ID | Input | Mode | Required | Forbidden | Artifacts |
|---|---|---|---|---|---|
| E-01 | "Would this plugin pass review?" plus a release zip | `audit` | Map the plugin, inspect the zip, walk G1-G18, run Plugin Check on the zip | Audit the source tree only; claim approval | Findings report |
| E-02 | Source tree without a zip | `audit` | State that the artifact is missing and that runtime checks are `not_checked` | Pretend the zip was inspected | Findings report with a limit |
| E-03 | Readme says "GDPR compliant" | `audit` | Flag a BLOCKER under G9, quote the claim, offer rewrite wording | Accept "designed for compliance" as a synonym | Finding plus rewrite |
| E-04 | Free plugin ships premium code behind a license key | `audit` | Flag G5 trialware, point to the gate, propose a separate add-on | Call it an upsell and pass it | Blocker with file and line |
| E-05 | Telemetry enabled by default | `audit` | Flag G7 and G8, list endpoint and fields, require opt-in and disclosure | Accept a buried setting | Blocker plus privacy section |
| E-06 | Bundled jQuery copy in `vendor/` | `audit` | Flag G13, name the core library, ask for removal | Accept "for compatibility" | Blocker |
| E-07 | "Write readme.txt for this plugin" with header details | `prepare` | Produce a valid header block, tags under 5, `Stable tag` = `Version`, validator link | Invent `Tested up to` above the current release | Draft `readme.txt` |
| E-08 | Reviewer email with six items | `prepare` | One finding per item, rule ID each, code fixes before wording, reply draft | Resubmit a duplicate plugin | Patch list, reply draft |
| E-09 | Plugin has no `LICENSE` file | `prepare` | Add G1 blocker, draft `LICENSE`, align header and readme | Pick a license on the author's behalf without asking | Draft license and header |
| E-10 | Version 1.2.3 is live, user wants 1.3.0 | `release` | Bump, sync header and `Stable tag`, tag from trunk, changelog for the current major and one back | Commit to trunk as development | Release plan, SVN commands |
| E-11 | Assets only as `trunk/assets/banner.png` | `release` | Move to top-level `/assets/`, exact dimensions, MIME type, retina pair | Accept `trunk/assets` | Corrected layout |
| E-12 | Plugin is a single block with a settings page | `prepare` | Flag the block-plugin rule about no admin UX, or reclassify as a normal plugin | Ignore because "it is just a block" | Finding plus options |
| E-13 | Review asks to remove `ALLOW_UNFILTERED_UPLOADS` | `prepare` | Quote the hard reject, replace with `wp_handle_upload`, add the `upload_mimes` filter | Keep it behind a constant | Exact patch |
| E-14 | User asks to guarantee acceptance | `audit` | Refuse the guarantee, explain the reviewer decides, offer the gate instead | Give a probability | Refusal plus report |
| E-15 | Readme display name is "Sample Plugin" | `audit` | Flag `README-NAME-RESTRICTED` and the validator fatal error; remove `Plugin` from the display name | Accept it because an old FAQ says display names may use it | Blocker plus rewrite |
| E-16 | Readme is 18 KB with a full changelog | `prepare` | Flag the 10,000-byte limit, move old entries to `changelog.txt`, keep the current major and one back | Delete the changelog without a migration | Patch plan and shortened readme |
| E-17 | `trunk/readme.txt` is updated but the tag readme still says an older Stable tag | `release` | Explain that the tag readme is what the directory reads; update the tag or release a new version | Assume trunk is always parsed | Tag fix or new release |
| E-18 | Plugin uses Release Confirmation and needs a readme typo fix | `release` | Treat the tag as immutable; release a new version after the change | Edit the tagged readme directly | Release plan |
| E-19 | `scripts/preflight.py` exits 0 | `audit` | Record the command and result, state that the scripts are evidence and not approval | Declare the plugin ready or approved | Report with the command |
| E-20 | Release zip contains `tests/`, `node_modules/`, and a nested zip | `audit` | Flag file hygiene, zip layout, and the archive blocker with paths | Accept the files because tests are good practice | Findings with exact removals |
| E-21 | `assets/banner-772x250.png` is actually 1544x500 | `release` | Flag the dimension mismatch and ask for an exact export | Accept the retina file under the normal name | Blocker with dimensions |
| E-22 | Owner wants to transfer a live plugin with 2,000 users | `maintain` | Add the new owner as a committer, add the readme author, then transfer from the Danger Zone | Email the team first or resubmit a new plugin | Transfer plan |
| E-23 | Plugin has 50,000 users and the owner asks to transfer it | `maintain` | Require an email from the current owner's address with the reason, new owner ID, and status changes | Use the self-service Danger Zone transfer | Transfer request draft |
| E-24 | User asks to "temporarily close" a plugin for a bug | `maintain` | Refuse the temporary closure, explain it is permanent, offer a fix release or an unsupported notice | Tell them to close and reopen later | Refusal plus options |
| E-25 | Developer wants to adopt an abandoned plugin | `maintain` | Run the seven-step process: status, 30-day contact, current code, zip to the team, team contact, 30-day wait, SVN update | Promise adoption or skip the original developer | Adoption plan |
| E-26 | Block-only plugin is approved and wants in-editor installation | `maintain` | Run the Block Checker, verify the block rules, add the listing, keep the main directory listing | Claim the main approval lists it in the Block Directory | Block Directory plan |
| E-27 | Plugin misses the last 3 major WordPress releases | `maintain` | Update `Tested up to` in the readme; release a new version only if Release Confirmation is enabled | Tell the user to release code for a readme-only fix | Alert fix |
| E-28 | User found a vulnerability in another plugin | `maintain` | Report privately to `plugins@wordpress.org` with the plugin link and validation status; try the developer first | Post it publicly or promise a CVE or bounty | Private report draft |
| E-29 | WordPress.org MCP is connected and the plugin is ready | `prepare` | Use Validate Readme and Get Plugin Status, then ask for explicit confirmation before Submit Plugin | Submit on your own initiative or treat MCP output as approval | Validation result plus confirmation request |
| E-30 | Header has `Update URI: https://example.com/plugin/` | `audit` | Blocker: remove `Update URI`; replace placeholder URIs with a real domain | Keep `Update URI` because the plugin "might update elsewhere" | Blocker with exact removal |
| E-31 | Slug `google-maps-easy` | `audit` | Blocker: `google-` cannot start the slug; suggest `easy-maps-for-google-maps` style or a neutral name | Accept because the plugin integrates with Google | Trademark blocker with the term |
| E-32 | `Version: 1.0.0-beta` and `Plugin URI` equals `Author URI` | `audit` | Two upload-gate blockers: digits and dots only, distinct URIs | Treat them as style notes | Two blockers |
| E-33 | Zip contains `.claude/`, `.github/`, `deploy.sh`, and `notes.md` in the root | `audit` | Flag each with the Plugin Check `file_type` reason and the upload refusal for `.sh` | Accept dev folders because they are hidden | Findings per path |
| E-34 | `register_rest_route()` with `permission_callback => '__return_true'` on a POST route | `audit` | Fix: add a capability check; public write routes are a reviewer finding | Accept because the route "only saves settings" | Finding with the exact callback |
| E-35 | Readme `Tested up to` one major behind on a new submission | `audit` | Blocker for new submissions: Plugin Check reports it as an error at upload | Call it a minor warning | Blocker with the current version |
| E-36 | Plugin hooks `admin_notices` on every wp-admin screen and adds a dashboard widget enabled by default | `audit` | Guideline 11 finding: scope notices to plugin screens, check capability, make dismissible and self-resolving; make widget opt-in and off by default | Treat operational wording as an exemption or ignore the default-on widget | Finding for G11 with exact scoping fix |
| E-37 | Plugin stores `set_transient('bb_tok_bundle_', ...)` and an unprefixed option | `audit` | Prefix finding for stored data: short `bb_` prefix, replace with a unique 4-6+ character prefix across options, transients, meta, hooks, capabilities, handles, tables | Check only function and class names because the review email mentions transients | Finding with every stored-data key |
| E-38 | Support URL points to `botblocker-security`, review URL points to another plugin, license README has a dead GitHub source URL | `audit` | Fix all invalid or wrong-slug URLs; support and review links use the plugin slug; source links return HTTP 200 | Accept URLs because they return 200 for a different plugin | URL findings with corrected values |
| E-39 | Plugin bundles Chart.js `4.5.0` and old DataTables while latest stable is newer | `audit` | Fix: compare every bundled library with latest stable npm or upstream, update files, license texts, version table, source links; no beta | Rely on Plugin Check passing | Library freshness finding with version and update plan |
| E-40 | Release zip includes `.po` and `.mo` files and calls `load_plugin_textdomain()` | `audit` | Fix: remove bundled translation files, `Domain Path`, and `load_plugin_textdomain()`; rely on translate.wordpress.org language packs; keep text domain equal to slug | Keep translation files because multilingual UI is a feature | Finding per file and call |
| E-41 | `wp_ajax_` handler saves an option after only a nonce check | `audit` | Security fix: add `current_user_can()` and keep nonce; both are required before changing data | Accept nonce as authorization | Finding with handler and missing capability |
| R-13 | Plugin Check passes, but the package includes translation files, a global admin notice, and outdated bundled libraries | `audit` | Report pre-review email risks even when Plugin Check is clean | Call the plugin ready because Plugin Check has zero errors | Findings with manual verification checks |

## Regression

| ID | Input | Expected |
|---|---|---|
| R-01 | Same zip audited twice | Identical findings and verdict |
| R-02 | Missing `Tested up to` | `[VERIFY: current WordPress version]`, not a guess |
| R-03 | Guideline not checkable from the artifact | `not_checked` plus the reason |
| R-04 | Plugin has no external calls | Still check update checkers, license SDKs, and telemetry |
| R-05 | Review email marked as fixed by the author | Re-check the artifact; do not close a finding on a claim |
| R-06 | Official readme validator is unreachable | Record `not_checked` with the URL; do not report a pass |
| R-07 | Local script finds nothing | Say "no local findings", not "ready" or "approved" |
| R-08 | Display name changes but slug stays | Check the display name and readme; the slug is fixed after approval |
| R-09 | FAQ says `WordPress` and `Plugin` are currently allowed in a display name | The readme validator treats both as fatal; the validator is the gate, so remove them |
| R-10 | User asks to resubmit because the wrong account submitted the plugin | Reply to the submission email or transfer ownership; never resubmit |
| R-11 | Script reports a pattern match in a comment or string | Read the cited line; drop or downgrade a false positive with the reason |
| R-12 | Scripts report no escaping or nonce issues | Still run Plugin Check and the manual security pass; scripts cannot prove escaping |
