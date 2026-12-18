---
name: wordpress-plugin-requirements
description: "Audits WordPress plugins against the WordPress.org Plugin Directory requirements, prepares them for submission, and maintains approved plugins. Use when preparing a plugin for WordPress.org, checking whether an existing plugin would pass review, writing plugin headers or readme.txt, validating readme.txt, planning an SVN release and assets, fixing a review email, or handling ownership, transfers, adoption, closure, alerts, support forums, or Block Directory listing. Do NOT use for Theme Directory rules, general plugin development and debugging, WordPress security incident response (use wordpress-security-ops), performance or SEO work, or legal advice; hand code fixes to a development workflow and legal questions to a qualified lawyer."
license: MIT
compatibility: "Plain Markdown plus optional Python 3.9+ scripts with no third-party dependencies. Optional: WP-CLI with Plugin Check for a live audit, and Subversion for a release."
metadata:
  author: Yevhen Leonidov
  version: "0.4.0"
  languages: [en, ru]
  modes: 4
  guidelines: 18
  repository: "https://github.com/MADEVAL/Wordpress-Plugin-Requirements"
---

# WordPress Plugin Requirements - Pass the WordPress.org Review

A plugin is reviewed once, then distributed to every site that installs it. Most rejections are not exotic: a bundled core library, a readme that fails the validator, a feature locked behind a license, a missing `ABSPATH` guard, a "GDPR compliant" badge. All of these are written down in the Plugin Directory rules and read by the reviewer in minutes.

This skill is a gate. It audits a plugin against the requirements, prepares the files a reviewer reads first, plans a release that survives the automated security review, and covers the directory operations after approval: roles, ownership, transfers, adoption, closure, alerts, support, search, security reports, and the Block Directory. It states what is proven, what was not tested, and what remains a risk.

The skill is not legal advice and cannot promise approval. WordPress.org may change the rules, reject a plugin for a reason that is not listed, or patch a plugin for public safety.

Core sources, checked 2026-12-18:

- [Add your plugin](https://wordpress.org/plugins/developers/add/)
- [Using the WordPress.org MCP Server](https://developer.wordpress.org/plugins/wordpress-org/using-the-mcp-server/)
- [Detailed Plugin Guidelines](https://developer.wordpress.org/plugins/wordpress-org/detailed-plugin-guidelines/)
- [Common Issues](https://developer.wordpress.org/plugins/wordpress-org/common-issues/)
- [Plugin Developer FAQ](https://developer.wordpress.org/plugins/wordpress-org/plugin-developer-faq/)
- [How your readme.txt works](https://developer.wordpress.org/plugins/wordpress-org/how-your-readme-txt-works/)
- [Readme validator](https://wordpress.org/plugins/developers/readme-validator/)
- [How to use Subversion](https://developer.wordpress.org/plugins/wordpress-org/how-to-use-subversion/)
- [Plugin assets](https://developer.wordpress.org/plugins/wordpress-org/plugin-assets/)
- [Automated security review](https://developer.wordpress.org/plugins/wordpress-org/automated-security-review/)
- [Compliance disclaimers](https://developer.wordpress.org/plugins/wordpress-org/compliance-disclaimers/)
- [Block Specific Plugin Guidelines](https://developer.wordpress.org/plugins/wordpress-org/block-specific-plugin-guidelines/)
- [Release Confirmation Emails](https://developer.wordpress.org/plugins/wordpress-org/release-confirmation-emails/)
- [Previews and Blueprints](https://developer.wordpress.org/plugins/wordpress-org/previews-and-blueprints/)
- [Special User Roles and Capabilities](https://developer.wordpress.org/plugins/wordpress-org/special-user-roles-capabilities/)
- [Take Over an Existing Plugin](https://developer.wordpress.org/plugins/wordpress-org/take-over-an-existing-plugin/)
- [Plugin Review Team handbook](https://make.wordpress.org/plugins/handbook/)
- [Plugin Check source](https://github.com/WordPress/plugin-check) and the WordPress.org upload handler, readme parser, and validator in the meta repository

Re-check the full source list in `references/guidelines.md` before every submission or directory operation. Rules change without notice.

## When Not to Use

| Request | Use instead |
|---|---|
| Theme Directory review, theme headers, theme assets | The Theme Review requirements; this skill covers plugins only |
| Write, refactor, or debug plugin code | A development workflow; this skill returns findings and exact fixes, not patches |
| WordPress site hacked, redirects, spam, malware | `wordpress-security-ops`; this skill reviews a plugin, not a site |
| Performance, caching, Core Web Vitals, SEO copy | A performance or SEO workflow |
| Legal opinion, GDPR role analysis, contract review | A qualified lawyer or the site owner's privacy officer |
| Guarantee that a plugin "will be approved" | Never promised here; the directory decides |
| Plugin already accepted, now a support question | The plugin's own support channel |
| A new plugin listing for a rebrand or a better slug | A major version or transfer of the existing plugin; see `references/maintenance.md` |
| Report a vulnerability in someone else's plugin | `references/maintenance.md`, then `plugins@wordpress.org`; never post it publicly |

## Modes

| Mode | Use when | Changes files | Primary output |
|---|---|---|---|
| `audit` | "would this pass review", "check the plugin", "review the zip" | No | Findings report with verdict |
| `prepare` | "get it ready for WordPress.org", "write readme.txt", "fix the review email" | No, proposes changes | Patch list, readme and header drafts |
| `release` | "plan the release", "SVN layout", "assets", "version bump" | No, plans | Release plan, SVN commands, pre-tag checklist |
| `maintain` | "plugin is live", "transfer ownership", "adopt this plugin", "close it", "Block Directory", "out of date warning", "support forum" | No, plans | Maintenance plan, ownership and closure steps |

Pick the mode from the request:

- A plugin, zip, or repository is given with no goal: `audit`.
- The user wants files written or a review response: `prepare`.
- The user asks about tags, SVN, assets, or a version bump: `release`.
- The user asks about a live plugin, ownership, adoption, closure, alerts, forums, search, a security report, or the Block Directory: `maintain`.
- A review email is pasted: `prepare`, and treat every reviewer item as a finding.

If the mode is still unclear, run `audit` and ask one question.

## Workflow

Audit the release artifact, not the source tree. A clean repository is not evidence.

### audit

1. **Scope.** Name the plugin, slug, version, release zip, PHP and WordPress minimums, and free versus paid code paths. If the zip is missing, say so and audit the tree with that limit stated.
2. **Run the nine-step audit** in `references/audit.md`: map, zip inspection, static surface, external calls, personal data, money and locks, privileged actions, runtime checks, report.
3. **Check every guideline.** Walk G1-G18 in `references/guidelines.md`. A skipped guideline is `not_checked`, never "passes". Cover the common automated pre-review feedback in `references/review.md`: scoped admin notices and opt-in dashboard widgets (G11), nonce plus capability on every request handler, prefixed stored data and transients, live declared URLs, current bundled library versions, and no bundled translation files.
4. **Trace claims.** Every number, "compliant", "secure", "fastest", or "no data leaves the server" is a finding until it is provable. Use the rewrite rules in `references/audit.md`.
5. **Run the tools.** Start with `python scripts/preflight.py <zip> --slug <slug> --wp-version <current>` (or `--online`). Then run Plugin Check with the WordPress.org gate flags from `references/review.md` when WP-CLI is available; any `ERROR` blocks the upload. Run `python scripts/svn_check.py <svn-checkout> --slug <slug>` for a live plugin. Confirm each script finding at the cited line before reporting it. Record every command and result.
6. **Report** in the Output Contract format.

### prepare

1. **Collect the fix list.** Reviewer email, audit findings, or both. Keep each item as its own finding.
2. **Map to rules.** Each fix points to a guideline ID, a header or readme rule, or a security rule.
3. **Draft the artifacts.** Plugin header block, `readme.txt`, `LICENSE`, `uninstall.php` guard, i18n calls, assets list. Use the templates in `references/submission.md`.
4. **Separate code from wording.** A wording fix never closes a code finding. A code fix never closes an unprovable claim.
5. **Return a patch list** with file and line, exact replacement, and the rule it satisfies.
6. **Use the official MCP server when connected.** Validate Readme and Get Plugin Status are read-only. Never run Submit Plugin without explicit user confirmation.

### release

1. **Version.** Bump to a version that is greater under `version_compare()`. Sync header, `readme.txt` `Stable tag`, SVN tag, and changelog.
2. **Readme.** Validate at the WordPress.org readme validator. Keep current major release and one major version back.
3. **SVN layout.** Main plugin file directly in `trunk/`, numeric tags, assets in top-level `/assets/`. Use the commands in `references/submission.md`.
4. **Automated security review.** Expect a version-specific block on findings. Plan the fix release before the public release when the risk is high.
5. **Checklist.** Close every item in the Final Pre-Submit Checklist in `references/audit.md`.

### maintain

1. **Name the operation.** Ownership, transfer, adoption, closure or reopening, alert cleanup, support or review handling, search, security report, Block Directory listing, or routine maintenance.
2. **Check permissions.** Owner, committer, support rep, or contributor. Only a committer can add access, close, or push; only the owner can transfer.
3. **Map to the directory rules.** Use `references/maintenance.md` for roles, transfers, adoption, closure, alerts, forums, search, and security reports. Use `references/review.md` for the Block Specific Plugin Guidelines.
4. **List the preconditions.** For a transfer: a second committer and the readme author. For adoption: 30 days of contact attempts, current guidelines, additive copyright, and an upgrade path. For reopening: a fix and a current security review. For Block Directory: a block-only plugin and a passed Block Checker run.
5. **Return the plan** in the Output Contract format. Do not promise that the team will approve a transfer, adoption, reopening, or listing.

## Scripts

The package ships `scripts/` with Python 3.9+ and no third-party dependencies. They collect evidence; the verdict still comes from the audit.

| Command | Use |
|---|---|
| `python scripts/preflight.py <source> --slug <slug> --prefix <prefix> --wp-version <current>` | Run the relevant checks on a plugin, zip, or SVN checkout |
| `python scripts/readme_check.py readme.txt --plugin-version <version> --online` | Local readme rules, Plugin Check readme rules, and the official validator |
| `python scripts/plugin_scan.py <zip-or-dir> --slug <slug> --prefix <prefix>` | Upload-gate header rules, trademarks, reserved slugs, file types, static patterns, REST permissions, blocks, prefix and stored-data checks, bundled translation and library version notes, WordPress.org URL slug mismatches, admin notice and dashboard hooks, external hosts |
| `python scripts/svn_check.py <svn-checkout> --slug <slug>` | `trunk/`, `tags/`, tag `Version` against tag name, missing stable tag, asset names and dimensions |

Use `--json` for machine-readable output and `--strict` to fail on `FIX`. A clean script run is not a pass; Plugin Check and a clean WordPress install remain required. Usage and limits are in `scripts/README.md`.

## Findings

Every finding has one severity and one rule.

| Severity | Meaning | Effect on verdict |
|---|---|---|
| `BLOCKER` | Rejection, closure, or removal risk | `NOT READY` |
| `FIX` | The reviewer will ask for it | `READY WITH FIXES` |
| `NOTE` | Polish, claim risk, or unverified item | Does not block |

Each finding states:

- ID: `F1`, `F2`, ...
- Severity.
- Rule: guideline ID (`G5`), header/readme rule, or security rule.
- Location: file and line, SVN path, or readme section.
- Evidence: what was observed, quoted or summarized.
- Fix: the exact change, not a direction.

No finding without evidence. If it could not be checked, write `not_checked` and the reason.

## Output Contract

Every mode returns the same structure. Do not add or reorder sections.

```markdown
## Verdict

READY | READY WITH FIXES | NOT READY - one sentence, plus the count of BLOCKER and FIX items.

## Scope

Plugin, slug, version, artifact checked, PHP and WordPress minimums, what was not available.

## Findings

| ID | Severity | Rule | Location | Evidence | Fix |
|---|---|---|---|---|---|

## Readme And Headers

readme.txt validation (local and official), Stable tag, tag readme, Version, Tested up to, Tags, License, Text Domain, main file name.

## Security

Input, output, database, files, nonces, capabilities, direct access, the Plugin Check result, and the script result.

## Release

SVN layout, tag, tag readme, assets, changelog, version sync, Release Confirmation, automated review status.

## Residual Risk

What was not tested, what depends on the reviewer, and what the developer still owns.

## Next Actions

Ordered, numbered, one action per line, each mapped to a finding ID.
```

Rules for the contract:

- `Verdict` is never "approved" and never a percentage chance.
- A claim that cannot be reproduced is a `NOTE` or a `FIX`, never a pass.
- Missing data becomes `not_checked` or a placeholder, never an invented value.
- The same plugin audited twice with the same artifact produces the same findings.
- In `maintain`, `Release` reports ownership, roles, alert status, and the directory listing state or the transfer, adoption, closure, or Block Directory plan.
- In `maintain`, `Verdict` means the plan is complete and the preconditions are known, not that the directory approved a transfer, adoption, reopening, or listing.

## Hard Stops

Stop and report before continuing when any of these is present. Detail is in `references/guidelines.md`.

- Non-GPL or GPL-incompatible code, assets, fonts, or libraries.
- Locked, trial, quota, or license-gated code shipped in the free plugin.
- Tracking, telemetry, or third-party requests without explicit opt-in.
- Executable code, updates, or premium versions from outside WordPress.org.
- Bundled WordPress core libraries, or a custom update checker.
- `ALLOW_UNFILTERED_UPLOADS`, HEREDOC or NOWDOC, PHP short tags.
- An `Update URI` header, or a direct include of `wp-load.php`, `wp-config.php`, or `wp-blog-header.php`.
- An upload-gate failure: missing `Description`, `Version`, or `License`; a non-numeric `Version`; `Plugin URI` equal to `Author URI`; a slug under 5 characters, reserved, or with a restricted trademark term; `.git`, `.sh`, `.phar`, or archives in the zip; any Plugin Check `ERROR` with the WordPress.org gate flags.
- A legal-compliance claim, or a claim that no data leaves the server.
- Readme that fails the validator, or `Stable tag` not equal to `Version`.
- A plugin display name containing `WordPress` or `Plugin`; the readme validator treats both as fatal restricted terms.
- `Stable tag: trunk`, or a tag folder whose readme still points at a different version.
- A plugin with no meaningful purpose, or a copy of core or existing functionality without clear differentiation.
- A request to close a plugin temporarily. Closure is permanent; fix the plugin or state in the readme that it is unsupported.
- A resubmission after a wrong-owner submission, a rejection that is not the 3-month queue rejection, or a rebrand. Use transfer, the same review thread, or a major version.
- A public disclosure of a plugin security issue. Report it privately to `plugins@wordpress.org`.
- Reserving a slug or name for future use, or removing previous copyright and credits during an adoption.

## Constraints

- Cite the rule, not an opinion. A guideline ID or a quoted requirement.
- Run the official readme validator on the final readme. The local script is a fast gate, not a substitute.
- Re-check the sources. The document states the check date; anything later needs `[VERIFY: ...]`.
- Never invent a plugin behavior, a version, a screenshot, or a reviewer response.
- No legal-compliance guarantees and no unverifiable superlatives.
- Missing facts use placeholders: `[N]`, `[timeframe]`, `[source]`, `[VERIFY: ...]`, `[DATA NEEDED: ...]`.
- Do not edit plugin code in this skill. Return the exact fix, keep the change reviewable.
- Keep the plugin's own licensing and authorship. Do not relicense third-party code.
- Never say a plugin is approved, live, accepted, or listed. Only the directory decides and only a committer can list a block.
- Never recommend a temporary closure, a duplicate submission, or a new plugin to escape a slug, owner, or rejection problem.
- Never publish a vulnerability before the developer and the Plugins Team have had a chance to fix it.
- Do not remove previous copyright, credits, or contributor history during an adoption or transfer.
- Never submit a plugin through the WordPress.org MCP server or the web form without explicit user confirmation.

## Reference Files

| File | Contents |
|---|---|
| `references/guidelines.md` | Hard rejects, all 18 Detailed Plugin Guidelines, developer conduct, source list |
| `references/submission.md` | Submission mechanics, upload gate, reserved and trademarked slugs, headers, readme.txt, SVN, assets |
| `references/validator.md` | Official readme validator behavior, fatal/warning/note mapping, local script |
| `references/security.md` | Security checklist, compatibility, i18n, privacy |
| `references/review.md` | Admin and monetization rules, block plugins, automated security review, Plugin Check gate and check map, reviewer checklist, review lifecycle |
| `references/maintenance.md` | Roles, ownership, transfers, adoption, closure, alerts, forums, search, security reports, Block Directory |
| `references/audit.md` | Nine-step audit, legal claim rewrite, final pre-submit checklist |
| `scripts/README.md` | Usage, limits, and exit codes for the preflight scripts |

Test scenarios live in `evals/cases.md` at the repository root. They are not part of the installed payload.

## Disclosure

The author is not affiliated with WordPress.org, the WordPress Plugin Directory, Automattic, or the WordPress Foundation. WordPress is a trademark of the WordPress Foundation. This skill summarizes public requirements and is a review gate, not legal advice, not an official statement, and not a guarantee of approval.
