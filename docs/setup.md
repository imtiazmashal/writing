# Setup and approval

## Before enabling anything

Mashal is the only editorial approver. Leave repository variable
`PUBLISHING_ENABLED` unset until the foundation PR is approved, checks pass,
Pages is configured, and the empty-site baseline is understood.

In the personal repository's GitHub settings:

1. Choose Actions as the Pages build source.
2. Configure the `github-pages` environment to allow only main deployments and
   require Mashal's approval. Verify whether the account permits preventing
   self-review; do not enable that option if it would block the sole approver.
3. Configure main branch protection or a ruleset requiring PRs and the site
   checks and privacy check. Workflow/state changes need the same review.
4. If desired, add Actions secret `SUBSTACK_SID` directly in settings. This is
   only the value of the personal publication's session cookie, not an entire
   browser cookie header. It is an account credential; rotate it if exposed.
5. Leave `SUBSTACK_DRAFTS_ENABLED` unset until a credentialed, draft-only contract
   check succeeds and Mashal explicitly approves using the unofficial adapter.
6. Set `PUBLISHING_ENABLED` to `true` only when ready to approve the initial empty
   site. The initial successful release establishes a baseline without creating
   crossposts for old content. Confirm it runs before scheduling the first post.

The Actions token is GitHub's short-lived automation identity, not a personal
or employer token. Its write access is limited to the distribution job in this
one repository. No PAT or workplace identity is required by CI.

## Automatic privacy checks

Privacy checks use built-in patterns and need no custom list or secret.
The PR check runs the scanner from its trusted base commit against candidate
Markdown; it does not execute candidate Python. It catches common private
URL, identifier, contact-information and external-link patterns. It cannot
replace Mashal's editorial review of names, personal details, or public claims.

## Approving an essay

Draft and companion start in `_drafts` and `editorial`. Resolve every
`[ASK MASHAL: ...]`, independently verify public technical claims, and review
privacy and voice. No source links or named references belong in the essay.
The disclaimer is rendered by the site footer and appended to Substack drafts.

Only an approved editorial PR may move an essay to `_posts`, set its actual
future publication date, and add its slug/date to the schedule. Dates must
be Tuesday 09:00 Pacific with the correct seasonal offset. The filename's day,
front-matter date and schedule date must agree. Keep the approved schedule
entry after publication; it is part of the validation history.

The draft's distant date is a safety sentinel, not an approved schedule.
Never schedule an unresolved draft. Substack and LinkedIn companions require
their own human review; the pipeline never publishes or emails on either.
Mashal presses Publish in Substack and posts natively on LinkedIn.

## Personal-account remote operations

In temporary sessions, load the personal CLI credential into the current
process only, clear inherited token overrides, and verify the exact personal
login before authenticated remote calls. Use repository-local personal commit
identity and HTTPS with a process-scoped credential helper for pushing.
Never change global identity, use an inherited employer token, or add an
automated co-author trailer. Do not copy session secrets into source or logs.
