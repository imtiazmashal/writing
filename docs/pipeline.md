# Release and draft distribution

## Scheduling and review

The workflow wakes daily at both possible UTC hours for Pacific morning.
Actions cron is best-effort, so publication may be delayed; it is not a
minute-accurate scheduling service. The planner uses America/Los_Angeles and
the latest Tuesday 09:00 boundary, so neither the early winter wake-up nor a
main push publishes a future essay early. The second wake-up and daily retries
are harmless. Builds remove all not-yet-due posts before Jekyll runs, and
`future: false` is a second guard.

An explicit "publish now" approval is recorded with `publish_now: true` on
that essay's schedule entry. It uses its actual timestamp instead of waiting
for Tuesday; it still cannot deploy before that timestamp. Other essays retain
the weekly gate. Per-post crosspost flags can keep a release website-only.

After every approved publication, verify the live article, then add it first
under Recent writing in the personal `imtiazmashal/imtiazmashal` profile README.
Use its exact published title, canonical URL and publication date. Check for an
existing entry, preserve older entries and other profile content, and verify
the link on the public profile. This is agent follow-through with verified
personal credentials, not an Actions job; no new secrets or permissions are
required.

A main push may update the empty site or already eligible content only after
publishing is enabled. Pages deploys use the protected environment. The
distribution workflow is reusable, invoked only after the actual Pages job
succeeds; it has no independent schedule, dispatch, or untrusted workflow-run
trigger. One concurrency group covers the complete release, deployment and
distribution chain. State commits are not on main and cannot trigger loops.

## Durable state and new-post detection

The compliance essay has an explicitly approved exception for its five-link
Sources block. The privacy gate matches only that exact trailing block in that
post's exact path; it still scans the rest of the file. Changed links, additional
sections, other posts and all other privacy rules remain protected.

The initial source copies of `_data/pipeline-runs.yml` and
`_data/crosspost.json` are empty seeds. Runtime versions live on the separate
state branch, named `pipeline-state`, under those same paths. That branch is
not deployed. JSON syntax in the YAML file is intentional and valid YAML.

Each checkpoint writes both files in one Git tree/commit and uses a non-force
reference update. A persistence failure aborts distribution. A conflicting
writer is rejected rather than overwritten. Do not manually edit this branch
while a release is running.

First deployment baselines all already-due essays without backfilling sharing
actions. Once initialized, only unseen essays dated after the previous
successful cutoff become new distribution records. Late-added historical
essays are baselined, not unexpectedly sent anywhere. A frozen release artifact
ties the eligible content, source commit, and state head to the actual build.

Each new post records deployed, Substack draft, LinkedIn issue, privacy lint,
and manual-fix status. Deployment is persisted before downstream calls. A
missing cookie does not erase deployment; retries resume the pending record.
LinkedIn issues carry a stable marker, searched across open and closed issues.
Draft creation checkpoints its ID immediately; retries update that ID.
If the create response or checkpoint is lost, the adapter searches draft bodies
for the canonical marker before attempting creation. Unexpected listing shapes
or duplicate matches fail closed rather than risking duplicate drafts.

Changing already tracked content stops automatic processing. Reconcile such a
change explicitly after reviewing the deployed revision. Record any manual
intervention by incrementing `manual_fixes` on the affected state record in an
approved state-branch change; never reset it to recover eligibility. If an
approved correction changes the essay, also reconcile its content hash with
the reviewed revision before rerunning. State is an operational audit trail,
not tamper-proof attestation. Restrict its writers and review its history.

Only the latest three consecutive new records with every step true and
`manual_fixes: 0` open the one-time Post 8 issue. Opting out of either crosspost,
missing credentials, failed checks, or a manual repair cannot count as success.
Mock tests and this foundation do not prove the real pipeline. Post 8 remains
undrafted until three actual qualifying posts complete it.

## Substack limitation

Substack has no official publishing API. Public third-party implementation
inspection confirms the existence of draft-list, create, read and update web
operations and a structured draft-body format. This adapter implements only
those operations. It converts Markdown to HTML, prepends the canonical notice,
then converts a deliberately limited set of paragraphs, headings and inline
formatting into structured draft content. Unsupported constructs fail before
network writes. No publish, schedule, subscribe or email operation exists in
the adapter's allowed routes.

Public code is evidence of feasibility, not a guarantee of today's server
contract or account permissions. No real session cookie was provided or used
during development. A credentialed end-to-end draft creation/update is still
required, including checking whether draft listings include bodies for safe
recovery and whether an explicit byline is required. The adapter stays off
until that check is approved. Web endpoints may change without notice; a gate
variable is not a claim that the integration has already been verified.

HTTP 401 reports exactly:

```text
Substack cookie expired — refresh SUBSTACK_SID
```

Other failures withhold server bodies and request details. Redirects are
rejected so credentials cannot be forwarded. On ambiguous network failures,
inspect draft state privately before retrying. Do not add broad write retries.

## Privacy and failures

PR lint scans entire changed Markdown files, not just added lines, including
new files and renames. Deleted files are skipped. Built-in patterns run without
any custom list, secret, or setup. The check reports rule names and line numbers,
not matching content or possibly sensitive filenames.

The deployment gate repeats privacy scanning on all post and companion text.
Pattern lint cannot recognize every name,
confidential idea, named source, paraphrase or personal disclosure; editorial
review is mandatory. A clean machine result is never a confidentiality promise.

For any real pipeline failure, append a public-safe build-log entry in a PR.
Do not include raw service bodies, private terms, cookies, or employer context.
Disable publishing while correcting release or state logic. Daily retries are
not permission to skip recording manual intervention.
