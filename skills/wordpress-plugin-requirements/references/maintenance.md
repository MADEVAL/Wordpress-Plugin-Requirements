# Maintenance, Ownership, and Directory Operations

Everything that happens after approval: roles, ownership, transfers, adoption, closure, alerts, support, search, security reports, and the Block Directory listing. Checked 2026-12-11.

Sources:

- [Special User Roles and Capabilities](https://developer.wordpress.org/plugins/wordpress-org/special-user-roles-capabilities/)
- [Transferring Your Plugin to a New Owner](https://developer.wordpress.org/plugins/wordpress-org/transferring-your-plugin-to-a-new-owner/)
- [Take Over an Existing Plugin](https://developer.wordpress.org/plugins/wordpress-org/take-over-an-existing-plugin/)
- [Alerts and Warnings](https://developer.wordpress.org/plugins/wordpress-org/alerts-and-warnings/)
- [Plugin Developer FAQ](https://developer.wordpress.org/plugins/wordpress-org/plugin-developer-faq/)
- [Using the Forums](https://developer.wordpress.org/plugins/wordpress-org/using-the-forums/)
- [Reporting Plugin Security Issues](https://developer.wordpress.org/plugins/wordpress-org/reporting-plugin-security-issues/)
- [Add Your Plugin to the Block Directory](https://developer.wordpress.org/plugins/wordpress-org/add-your-plugin-to-the-block-directory/)
- [Release Confirmation Emails](https://developer.wordpress.org/plugins/wordpress-org/release-confirmation-emails/)
- [Previews and Blueprints](https://developer.wordpress.org/plugins/wordpress-org/previews-and-blueprints/)

## Directory Roles

Every person who pushes code or officially supports a plugin needs their own individual account. Accounts can be pseudonymous, but one account must belong to one human.

| Role | Can do | Cannot do | Where it shows |
|---|---|---|---|
| Owner | Everything a committer can do, plus transfer ownership | Share the owner role; there is one official owner | Plugin owner record |
| Committer | Push to SVN, make official requests, request closure, add or remove committers and support reps | Transfer ownership unless also the owner | "Plugin Author" in forums |
| Support rep | Mark topics resolved or sticky | Push code, request directory changes, manage access | "Plugin Support" in forums; plugin page and profile |
| Contributor | Mark topics resolved | Push code, request directory changes | "Contributors & Developers"; WordPress.org profile |

Rules:

- Manage committers and support reps from the plugin Advanced view.
- Only an existing committer can add or remove committers and support reps.
- A plugin owner should always have commit access.
- Do not remove yourself as the last committer.
- Readme `Contributors` controls the public contributor list. Add developers, not inspirations, and honor removal requests.
- The readme author list does not grant commit access. Commit access does not add a public author.
- Every person who represents the plugin binds the owner to the guidelines.

## Ownership and Transfers

There is one official owner at a time, like a post author.

Under 10,000 active installs:

1. Add the new owner as a committer from the Advanced view.
2. Add their WordPress.org user ID to readme `Contributors`.
3. Open the Advanced view, scroll to the Danger Zone, choose the new owner, and transfer.

- If there is no other committer, the transfer option is unavailable. Add one first.
- The new owner inherits the plugin's reviews, support history, users, and guideline responsibility.

Over 10,000 active installs, or a beta or featured plugin:

- Email `plugins@wordpress.org` from the current owner's email.
- Include a brief reason, the new owner's user ID, and any featured or beta status change.
- The team may deny or delay a transfer for a critical plugin or an unverifiable request.

Other ownership rules:

- Wrong owner at submission: reply to the submission email or transfer. Do not resubmit.
- Rebrand or major rewrite: release a major version of the existing plugin. A new plugin loses users, reviews, ratings, favorites, and history.
- Do not submit a new plugin just to get a better slug. Most slug requests are denied unless there is an egregious typo, language issue, or legal issue.
- Unsolicited purchase offers are usually fraudulent. Vet the new owner against the guidelines; the owner is responsible for what the new owner ships.
- If the owner is blocked or dies, the team may close the plugin, transfer it to the WordPress community, or allow a vetted adopter.
- Community transfers go to the `wordpressdotorg` account. Seeing `wordpressdotorg` as owner or contributor means the plugin is held by the community, not that it is an official WordPress product.
- Legal threats against the Plugins team or other developers can close every plugin the developer owns.
- Keep the WordPress.org contact email current. Bounced mail, auto-replies, and ticket-routing addresses can close every plugin the developer owns.

## Adopting an Abandoned Plugin

Adoption is not guaranteed, even after a successful review. The plugin must retain its original purpose and functionality.

1. **Check the status.** If the plugin is open and active, review it fully first. If it was closed as unused, email the team immediately with the proposed zip. If it was closed for security, resolve every issue. License closures may not be adoptable by anyone except the license holder. Plugins with 100,000+ users are less likely to be adopted.
2. **Contact the original developer.** Try email, the support page, and a public repository issue. Wait 30 days for a reply if there is no other way to reach them.
3. **Update the code.** Review it top-down to current guidelines. Document the new ownership and date in the readme. Keep the previous copyright and add yours; copyright is additive. Remove links and calls to servers controlled by the previous owner. Keep the plugin's purpose and features. Provide an upgrade path for a major upgrade. Increase the version.
4. **Submit the code.** Email `plugins@wordpress.org` with your contact attempts and the zip or a public link. The team reviews it like a new plugin, including issues inherited from the original.
5. **The team contacts the original developer.** The team explains the adoption request and shares your information.
6. **Wait 30 days.** If the developer denies the request, fork the plugin under a new slug. If there is no reply, the team decides based on the case, your directory history, and your community history.
7. **Update through SVN.** The team closes the plugin, adds you, and you push the update. The team verifies it and reopens the plugin.

Adoption rules:

- Old reviews and support posts are inherited. They are not removed.
- The original developer does not have to stay a committer, but their credit must stay in the code.
- Do not remove previous copyright notices or contributor credits.
- A takeover request can be denied for inexperience, high risk, a company or trademark owner, legal issues, prior infractions, or the original developer's refusal.
- A major upgrade without an upgrade path is not an acceptable adoption.
- Expect to show you can maintain a plugin of that size: a history of maintaining plugins with similar install counts helps.
- Do not publish details of security flaws you found while preparing an adoption. Report them privately (see Reporting a Security Issue) and fix them in the adopted release.

## Closure and Reopening

Closure reasons:

- Author request.
- Guideline violation.
- License or trademark violation.
- Merged into core (feature projects).
- Security issue.

What closure does:

- The plugin page shows a closed notice and the zip is no longer generated.
- Users cannot download or install it from WordPress.org.
- The SVN repository stays accessible so others can fork it under the GPL.
- After 60 days, the broad reason becomes public. Details stay private.
- Plugin data, reviews, and code may not be restored after removal.
- Repeat violations can remove all of the author's plugins and ban the developer.

Rules:

- Closing your own plugin is permanent. Use the Advanced view and the "Close this plugin" section.
- Plugins with more than 10,000 users can only be closed by emailing the team.
- Temporary closure is not allowed. If a plugin is broken, fix it or state in the readme that it is unsupported. A new plugin can be labeled a public beta.
- The team may close without notice when a plugin has never been used within 6 months, SVN has been broken for 12 months or more, or the readme says it is deprecated.
- A security issue closes the plugin until it is resolved. The developer is responsible for the fix.
- Reopening is possible after fixes, but every plugin must pass a current standards and security review. Repeat offenders are less likely to be reopened.
- An author-request closure needs an explanation before reopening.
- Do not argue a closure in public. Reply to the email and fix the issue.

## Alerts and Warnings

| Alert | Meaning | Action |
|---|---|---|
| Approved, pending data | The plugin is approved but no code has been pushed | Push the first SVN commit; the notice is owner-only |
| Closed | The plugin is not downloadable | Fix the reason and request reopening, or accept closure |
| Out of date | The plugin has not been tested with the last 3 major WordPress releases | Update `Tested up to` in the readme |
| Automated security block | One release version is withheld from the update API | Fix the findings and release a new version |

Rules:

- The out-of-date warning is cleared by updating `Tested up to`, not by releasing code. If Release Confirmation is enabled, release a new version instead.
- A blocked release is not a closure. The plugin page stays up, older versions remain available, and only the flagged version is withheld.
- Directory changes usually appear within minutes; allow up to 6 hours for caches.
- New plugins may take 6 to 14 days to appear in search.
- The plugin goes live as soon as code is pushed to SVN. There is no off switch except closure.

## Support Forums and Reviews

- Every plugin gets a support forum at `https://wordpress.org/support/plugin/<slug>/`.
- Subscribe to a plugin forum from its sidebar. Manage subscriptions at `https://wordpress.org/support/users/<id>/subscriptions`.
- Committer feed: `https://wordpress.org/support/view/plugin-committer/<id>`.
- Contributor feed: `https://wordpress.org/support/view/plugin-contributor/<id>`.
- Committers, support reps, and contributors can mark topics resolved or sticky.
- Add support reps from the Advanced view. They get a badge but no commit access.
- Reviews are generally not deleted. They reflect a user's experience.
- For an invalid review, use the `modlook` button and let the forums team investigate. Abuse of `modlook` can suspend plugins.
- Sockpuppeting means multiple accounts used for fake reviews or support tickets. It violates G9 and can remove the account and all plugins.
- Answer promptly. A good readme, fast support, and real reviews improve ranking more than keyword tricks.
- Never buy, coerce, or fake reviews, and never offer traffic in exchange for a review.

Forum conduct rules:

- The directory and forums are not a marketplace. Do not sell or support products that are not hosted on WordPress.org.
- Users are not customers. Do not ask for private contact information, do not offer to log in to their site, and do not charge for help in the free forums.
- You may ask a paying customer or a service user to open a ticket on your own system. Otherwise, help users in the forums.
- You are not required to offer free support. Disclose that in the readme. Negative reviews about the lack of free support are not removed.
- Premium reviews are allowed when the plugin promotes the premium version, the review discusses functionality, it is not only an upsell complaint, it contains no abuse, and the premium plugin is at least partly hosted on WordPress.org.
- A company account may own plugins but must not post in the forums. Use a personal account for replies.
- Do not share accounts. One human per account.
- The owner is responsible for support reps and coworkers. If they violate the guidelines, the plugin can be censured or closed.

## Search and Discovery

- A new plugin usually appears in search 6 to 14 days after the first SVN commit.
- Neither the slug nor the display name is weighted more than the other.
- Keep the display name memorable, descriptive, and under 5 words.
- Rank improves with a clear readme, prompt support, and good reviews.
- Tags help discovery only when other plugins use them. Tags unique to the plugin are not shown.
- Keyword stuffing, competitor tags, fake traffic, and black-hat SEO are guideline violations.

## Reporting a Security Issue

When reporting a vulnerability in someone else's plugin:

- Do not post it publicly. Public disclosure increases attacks and rarely speeds up a fix.
- Email `plugins@wordpress.org` with a clear description, a link to the plugin, whether you validated it, and optional public disclosure links.
- Try to contact the developer privately first. Check the source for a contact address.
- Most affected plugins are closed until the issue is fixed.
- The team does not help file CVEs and does not pay bounties. The only bug bounty relationship is Automattic properties through HackerOne.
- If a report is already public, do not delete it. The team will pass it to the developer.

## Block Directory Listing

There are two block listings:

- Plugins that contain only blocks.
- Plugins that contain blocks plus other features.

Only a block-only plugin gains one-click installation from the Block Editor. Being in both directories gives no extra SEO or ranking benefit.

After approval, a block-only plugin can be listed by a committer:

1. Confirm the plugin meets the Block Specific Plugin Guidelines in `review.md`.
2. Run the official Block Checker at https://wordpress.org/plugins/developers/block-plugin-validator/.
3. Use the tool to add the plugin to the Block Directory.
4. Use the same tool to remove it at any time.

For a plugin with blocks plus other features:

- Email `plugins@wordpress.org` and request the Block Directory listing.
- The team reviews the plugin for current guidelines and security before listing it.
- The plugin must be compatible with the current WordPress version and free of known security issues.

## Maintenance Cadence

- Update `Tested up to` after every major WordPress release. Use the major version only and never go above the current release candidate.
- Release code changes with a new version. Cosmetic readme, icon, or banner changes do not need a version bump unless Release Confirmation is enabled.
- Watch for the automated security review email. A high score blocks only that version; ship a fix release and it is reviewed again.
- Keep the current major release and one major version back in the readme changelog. Move older entries to `changelog.txt`.
- Keep only the last one or two releases in SVN. SVN is a release repository, not daily version control.
- Review committers and support reps periodically. Remove access from anyone who is not actively maintaining the plugin.
- Keep the contact email human-monitored. A shared inbox, ticket system, or auto-reply can break release confirmation and closure notices.
- Test the plugin on the minimum and current PHP and WordPress versions before each release.
- Run Plugin Check on every release zip and the official readme validator on every readme change.

## Contact and Response Targets

- Contact: `plugins@wordpress.org`. Replies are targeted within 7 business days.
- For an existing case, reply to the original email thread. Do not open a new thread.
- Do not contact the Plugins Team about account issues.
- Initial review target: about 14 business days in the FAQ; the Add page says 1 to 10 days and an attempt within 5 business days. Treat all of these as targets, not guarantees.
- Replies to a review: aim for 10 business days.
- A review open longer than 3 months is rejected to keep the queue moving.
- One plugin per review at a time. Authors with more than one million active installs may submit up to 10.
- Queue jumping is only for security or legal urgency.
- Whitelist `plugins@wordpress.org` and check spam.

## Maintenance Checklist

- [ ] The operation is named and the actor's role is known: owner, committer, support rep, or contributor.
- [ ] Every person with access uses their own account; inactive access is removed.
- [ ] The WordPress.org contact email works and is human-monitored.
- [ ] Transfer: the new owner is a committer, the readme lists them, and the Danger Zone transfer is done. Over 10,000 users, the current owner emails the team.
- [ ] Adoption: 30 days of contact attempts, readme ownership and date, additive copyright, previous owner's links and servers removed, version increased, and an upgrade path provided.
- [ ] Closure and reopening: no temporary closure, the fix is complete, and the plugin passes a current standards and security review.
- [ ] Security issue: reported privately to `plugins@wordpress.org`, not posted publicly.
- [ ] Forum conduct: no private contact requests, no site logins, no paid support in the free forum, and no shared accounts.
- [ ] Alert cleanup: `Tested up to` is current, or a new release fixes the blocked version.
- [ ] Block Directory: the Block Checker passed and the listing is added, kept, or removed intentionally.
- [ ] The readme changelog keeps the current major release and one major version back.
- [ ] SVN holds only the last one or two releases and no development files.
- [ ] The plugin is tested on the minimum and current PHP and WordPress versions.
- [ ] Plugin Check and the official readme validator were run for the latest release.
