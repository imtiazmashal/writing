# Build log

## 2026-11-30

- Started a tracker-free Jekyll/minima project site and an unpublished essay.
- Kept deployment opt-in and distribution draft-only. Pacific release gates
  must handle daylight saving time; no fixed UTC hour is a year-round solution.
- Initial permission denial blocked writes and verification; resumed after
  interactive approval and verified the personal GitHub identity.
- Kept private working instructions out of the public repository.
- Added serialized, DST-aware releases, atomic state checkpoints, draft-only
  Substack operations, one-time LinkedIn reminders, and the three-post gate.
- Public-pattern checks and focused mock tests pass. No repository secrets or
  publishing variables are configured; private lint and credentialed Substack
  behavior cannot yet be certified.
- Isolated Python dependencies required a checksum-verified mirror because
  direct package downloads failed TLS negotiation. The portable Windows Ruby
  build lacks native compilation tools; Linux CI will verify the Jekyll build.
- The initial private PR check intentionally cannot trust a scanner absent from
  its base commit; documented the one-time reviewed bootstrap rather than
  executing candidate code with secrets.
- Added a mocked prepare-to-complete lifecycle check confirming future essays
  are removed from the build snapshot and the first actual deploy is baselined.
- The personal-account push initially lacked workflow authorization; resumed
  only after the refreshed personal identity and workflow scope were verified.
- Linux CI built Jekyll successfully. Its output check initially treated inert
  SEO JSON-LD as executable JavaScript; corrected that distinction and added
  regression checks while keeping scripts, embeds and remote assets blocked.
- Simplified privacy checks at Mashal's request: removed the custom private
  list and its secret requirement. Built-in checks and editorial review remain.
  Preserved her saved essay edits unchanged in the unpublished draft.
- Received explicit approval to publish the edited first essay immediately.
  Moved it to `_posts`, removed the draft-only question, and retained its prose.
  Added a reviewed immediate-release exception without changing weekly gates
  for other posts. Disabled both crosspost flags; no social setup is needed.
- Removed the automatically added employer statement from the site and draft
  generation at Mashal's request, including the rule that required it.
  Other privacy, canonical-link, asset and editorial checks remain in place.
- Replaced CSS-only RSS prompt suppression with a theme-compatible home layout
  that omits the subscription markup. Kept feed generation and discovery.
  Added a built-output guard against reintroducing hidden subscription markup.
- Matched the About heading to its serif body font with bold weight, preserving
  the approved biography.
- Added a reusable photo preview at the end of About and individual essays.
  Only locally hosted photo crops are included; the card links to Instagram.
  It is a static preview, not an automatically updating feed. An anonymous
  check of Instagram's official profile embed loaded its frame but no profile
  or photos, so a live embed is not enabled. No Meta assets load on the site.
- Received explicit approval to publish the final device-health essay
  immediately. Preserved its approved title and body, added the matching
  immediate-release entry, and aligned the required companion Notes with the
  final prose. Both social crosspost flags remain disabled.
- Removed the repeated Markdown title from the device-health essay body.
  The shared post layout already renders its title; the duplicate also became
  the homepage excerpt. Preserved all prose and shared styling, added a source
  regression check, and recorded the correction as a manual pipeline fix.
- The correction's first release attempt stopped at the content-hash gate:
  the manual reconciliation used Windows path separators rather than the
  Linux release path. Reconciled that state hash to the Linux representation,
  kept the manual-fix count, and reran the release without weakening the gate.
- Published the explicitly approved, newly edited agent-decision essay through
  the immediate-release path. Kept its title and subtitle in layout metadata,
  preserved its prose, and left both social crosspost flags disabled.
- Added profile Recent writing updates as a required publication follow-through:
  verify the live essay, add its exact title and canonical link newest first,
  preserve existing entries, and verify the public profile. No new credentials
  or workflow permissions are needed.

## 2026-12-15

- Received explicit approval to publish the final compliance essay immediately
  and to keep only its five approved source links. Scoped the gate exception to
  the exact post path and exact trailing Sources block; all other content stays
  subject to the existing checks. Added negative regression cases for changes
  to links, sections, other posts and private content.
- Kept the approved title in layout metadata, preserved the prose and sources,
  aligned companion Notes with the final essay, and disabled both crossposts.
