# Personal writing project

Use only personal repository imtiazmashal/writing and personal GitHub identity.
After each approved blog publication, also update Recent writing in the personal
profile repository imtiazmashal/imtiazmashal: newest first, exact published title,
canonical URL and publication date, without duplicates or changes to older entries.
Verify the article is live before adding it, then verify the public profile.
Use verified personal credentials; this follow-through needs no new secrets
or workflow permissions.
Never access employer accounts, repositories, tools, conversations, or materials.
Never copy private working briefs or credentials into this repo.

## Voice

Warm, graceful, quietly fervent first-person essays, normally 800-1,400 words.
Mix sentence lengths; use at most two one-line paragraphs and three section
headings. Favor agency, honest introspection, repetition as craft, plain
technical language, and a useful invitation. No corporate filler, hype,
clickbait, borrowed quotations, or recognizable imitation of other writers.
Scene openers may use place, light, and weather only when Mashal supplies them.
Never invent experiences, feelings, quotations, ownership, or scenery.
Use `[ASK MASHAL: ...]` for unknown facts.

Verify technical claims publicly before publication. State applicable devices,
operating systems, editions, and limits. Do not name, quote, cite, or link source
materials, thinkers, research, or reading recommendations in writing. No
footnotes. Only own-post links in essays, own-profile links in the footer, and
the essay's own canonical URL in companions. This stricter rule overrides
suggestions to name thinkers or add sources.
Mashal approved one post-specific exception: the five exact links in the
compliance essay's final Sources block. No other sources or links are exempt.

## Privacy

Never include internal names, identifiers, branch names, paths, build numbers,
unannounced work, roadmaps, partner plans, incidents, customer information,
internal code, colleague names without written consent, or private contact
details. Never use workplace conversations as source material. Ask for explicit
post-specific consent for personal-sensitive details, creator metrics, brands,
or event details. Generalize lessons and leave uncertain details out.
Mashal alone approves the writing.

## Review first

Start essays in `_drafts/`. Never merge or publish. Moving approved writing to
`_posts/YYYY-MM-DD-slug.md` needs Mashal's approved PR with a future Tuesday
09:00 America/Los_Angeles date and matching `_data/schedule.yml` entry.
Canonical home: https://imtiazmashal.github.io/writing/.
Required front matter: layout, title, subtitle, date (explicit offset), pillar,
audience, tags, devices, crosspost.substack, crosspost.linkedin, canonical_url,
description (at most 160 characters). Pillars: security, pivot, ai, explainer,
mind. Store companions in `editorial/<slug>.yml`.

Editorial PRs need actual privacy checklist results, a two-sentence summary,
pillar/audience, questions, an 80-150-word LinkedIn companion, and three
standalone Notes sentences (at most 280 characters) drawn from the essay.
Unresolved work needs Mashal's review, never a publication-ready claim.

Queue: security-chip UI; device-trust explainer; compliance as engineering;
crypto-agility for nontechnical readers; a carefully consented mind-and-meaning
essay; creator work and transferable skills; the career-pivot essay; building
this blog. Do not draft the last essay until three consecutive eligible posts
complete every pipeline step with clean privacy checks and zero manual fixes.

## Engineering

Jekyll/minima, mobile-first, accessible, no trackers or remote fonts. Descriptive
links, ordered headings, alt text, sufficient contrast. Never publish or send
on Substack or LinkedIn. Substack's unofficial draft contract can change;
document limitations and never claim credentialed success from mock tests.
Built-in privacy checks require no custom private list or secret. Distribution
credentials belong in GitHub settings, never chat. Serialize release and state updates
and fail closed on privacy, authentication, and persistence failures. Record
pipeline changes and failures in `docs/build-log.md` without sensitive details.
