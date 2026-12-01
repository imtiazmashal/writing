"""Release planning and serialized, durable post-publication bookkeeping."""

import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

import yaml

from common import CANONICAL, PipelineError, ROOT, read_post, request_json, required_env, write_json
from crosspost_substack import Substack
from privacy_lint import check_paths

PACIFIC = ZoneInfo("America/Los_Angeles")
BRANCH = "pipeline-state"
STATE_PATH = "_data/pipeline-runs.yml"
CROSSPOST_PATH = "_data/crosspost.json"


def timestamp(value):
    if isinstance(value, datetime):
        result = value
    else:
        result = datetime.fromisoformat(str(value))
    if result.tzinfo is None:
        raise PipelineError("Dates must have explicit UTC offsets.")
    return result


def release_cutoff(now):
    local = now.astimezone(PACIFIC)
    day = local.date() - timedelta(days=(local.weekday() - 1) % 7)
    candidate = datetime.combine(day, time(9), PACIFIC)
    if local < candidate:
        candidate -= timedelta(days=7)
    return candidate


def approved_date(value, publish_now=False):
    if type(publish_now) is not bool:
        raise PipelineError("Immediate publication approval must be an explicit boolean.")
    date = timestamp(value)
    if publish_now:
        return date
    local = date.astimezone(PACIFIC)
    if local.weekday() != 1 or local.time() != time(9) or date.utcoffset() != local.utcoffset():
        raise PipelineError("Schedule requires Tuesday 09:00 with the correct Pacific offset.")
    return date


def content_hash(post):
    return hashlib.sha256(json.dumps(post, sort_keys=True).encode()).hexdigest()


def validate_state(state, mapping):
    if not isinstance(state, dict) or state.get("schema_version") != 1:
        raise PipelineError("Unknown pipeline state schema.")
    if type(state.get("initialized")) is not bool or not isinstance(state.get("seen"), list):
        raise PipelineError("Invalid pipeline initialization state.")
    if not isinstance(state.get("posts"), list) or not isinstance(mapping, dict):
        raise PipelineError("Invalid persisted publishing state.")
    if state["initialized"] and not state.get("cutoff"):
        raise PipelineError("Initialized state is missing its deployment cutoff.")
    if state.get("cutoff"):
        approved_date(state["cutoff"])
    slugs = []
    for row in state["posts"]:
        slug = row.get("slug", "")
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            raise PipelineError("Invalid persisted post slug.")
        slugs.append(slug)
        if type(row.get("manual_fixes")) is not int or row["manual_fixes"] < 0:
            raise PipelineError("Manual-fix count must be a nonnegative integer.")
        if any(type(row.get(key)) is not bool for key in
               ("deployed", "substack_draft", "linkedin_issue", "privacy_lint")):
            raise PipelineError("Invalid persisted completion flags.")
        if not re.fullmatch(r"[a-f0-9]{64}", row.get("content_hash", "")):
            raise PipelineError("Invalid persisted content hash.")
        approved_date(row["date"], row.get("publish_now", False))
        if row["substack_draft"] and slug not in mapping:
            raise PipelineError("Completed draft is missing its persisted ID.")
    if len(slugs) != len(set(slugs)) or not set(slugs).issubset(set(state["seen"])):
        raise PipelineError("Duplicate or unseen persisted post record.")
    if any(type(value) is not int or value < 1 for value in mapping.values()):
        raise PipelineError("Persisted draft IDs must be positive integers.")


def load_posts(root=ROOT):
    schedule = yaml.safe_load((root / "_data/schedule.yml").read_text())
    entries = schedule["posts"]
    if schedule.get("timezone") != "America/Los_Angeles" or not isinstance(entries, list):
        raise PipelineError("Invalid release schedule.")
    dates = {}
    publish_now = {}
    for entry in entries:
        slug = entry["slug"]
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug) or slug in dates:
            raise PipelineError("Invalid or duplicate scheduled slug.")
        publish_now[slug] = entry.get("publish_now", False)
        dates[slug] = approved_date(entry["date"], publish_now[slug])
    if len({date.isoformat() for date in dates.values()}) != len(dates):
        raise PipelineError("Only one post may use each publication time.")
    posts = []
    for path in sorted((root / "_posts").glob("*.md")):
        match = re.fullmatch(r"\d{4}-\d{2}-\d{2}-(.+)\.md", path.name)
        if not match:
            raise PipelineError("Published filename requires a date and slug.")
        slug = match[1]
        meta, body = read_post(path)
        required = {"layout", "title", "subtitle", "date", "pillar", "audience", "tags",
                    "devices", "crosspost", "canonical_url", "description"}
        if required - meta.keys() or "[ASK MASHAL:" in body or "[ASK MASHAL:" in str(meta):
            raise PipelineError("Published post is incomplete or contains unresolved questions.")
        date = approved_date(meta["date"], publish_now.get(slug, False))
        if dates.get(slug) != date or path.name[:10] != date.astimezone(PACIFIC).date().isoformat():
            raise PipelineError("Post filename, date and approved schedule must agree.")
        if meta["canonical_url"] != f"{CANONICAL}{slug}/":
            raise PipelineError("Incorrect project-site canonical URL.")
        if meta["layout"] != "post" or len(meta["description"]) > 160:
            raise PipelineError("Invalid post layout or description.")
        if meta["pillar"] not in {"security", "pivot", "ai", "explainer", "mind"}:
            raise PipelineError("Invalid editorial pillar.")
        if not all(isinstance(meta[key], list) for key in ("audience", "tags", "devices")):
            raise PipelineError("Audience, tags and devices must be lists.")
        if not isinstance(meta["crosspost"], dict) or any(
            type(meta["crosspost"].get(key)) is not bool for key in ("substack", "linkedin")
        ):
            raise PipelineError("Crosspost settings must be explicit booleans.")
        companion_path = root / "editorial" / f"{slug}.yml"
        companion = yaml.safe_load(companion_path.read_text(encoding="utf-8"))
        linkedin = companion["linkedin"]
        notes = companion["notes"]
        if not 80 <= len(linkedin.split()) <= 150 or meta["canonical_url"] not in linkedin:
            raise PipelineError("LinkedIn companion requires 80-150 words and its canonical URL.")
        if len(notes) != 3 or any(len(note) > 280 or note not in body for note in notes):
            raise PipelineError("Three Notes must be short sentences drawn from the essay.")
        if "[ASK MASHAL:" in str(companion):
            raise PipelineError("Companion contains unresolved questions.")
        posts.append({**meta, "date": date.isoformat(), "body": body, "slug": slug,
                      "publish_now": publish_now[slug],
                      "path": str(path.relative_to(root)), "companion": companion})
    if set(dates) != {post["slug"] for post in posts}:
        raise PipelineError("Every schedule entry must have a reviewed post.")
    return sorted(posts, key=lambda post: post["date"])


def plan(posts, state, now):
    cutoff = release_cutoff(now)
    eligible = [post for post in posts
                if timestamp(post["date"]) <= (now if post.get("publish_now") else cutoff)]
    seen = set(state["seen"])
    tracked = {row["slug"]: row for row in state["posts"]}
    for post in eligible:
        previous = tracked.get(post["slug"])
        if previous and previous["content_hash"] != content_hash(post):
            raise PipelineError("A released essay changed; record a manual fix and reconcile explicitly.")
    baseline = not state["initialized"]
    previous_cutoff = timestamp(state["cutoff"]) if state["cutoff"] else None
    new = [
        post for post in eligible
        if post["slug"] not in seen and not baseline
        and (previous_cutoff is None or timestamp(post["date"]) > previous_cutoff)
    ]
    return {"cutoff": cutoff.isoformat(), "baseline": baseline,
            "eligible": eligible, "new": new}


class GitHub:
    def __init__(self, token, repository, transport=request_json):
        if repository != "imtiazmashal/writing":
            raise PipelineError("This pipeline only operates on the personal writing repository.")
        self.base = f"https://api.github.com/repos/{repository}"
        self.headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                        "X-GitHub-Api-Version": "2022-11-28"}
        self.transport = transport
        self.head = None

    def call(self, method, path, body=None):
        return self.transport(method, self.base + path, self.headers, body)

    def load(self):
        # Distinguish a missing state branch from auth/server failure.
        branches = self.call("GET", "/git/matching-refs/heads/pipeline-state")
        exact = [ref for ref in branches if ref["ref"] == f"refs/heads/{BRANCH}"]
        if not exact:
            return json.loads((ROOT / STATE_PATH).read_text()), {}
        self.head = exact[0]["object"]["sha"]
        def file(path):
            result = self.call("GET", f"/contents/{path}?ref={self.head}")
            return json.loads(base64.b64decode(result["content"]))
        return file(STATE_PATH), file(CROSSPOST_PATH)

    def save(self, state, crosspost):
        parent = self.head or required_env("GITHUB_SHA")
        commit = self.call("GET", f"/git/commits/{parent}")
        tree = self.call("POST", "/git/trees", {
            "base_tree": commit["tree"]["sha"],
            "tree": [{"path": path, "mode": "100644", "type": "blob",
                      "content": json.dumps(value, indent=2) + "\n"}
                     for path, value in ((STATE_PATH, state), (CROSSPOST_PATH, crosspost))],
        })
        created = self.call("POST", "/git/commits", {
            "message": "Record publishing progress", "tree": tree["sha"], "parents": [parent],
        })
        if self.head:
            # Non-force update rejects a concurrent unrelated writer.
            self.call("PATCH", f"/git/refs/heads/{BRANCH}", {"sha": created["sha"], "force": False})
        else:
            self.call("POST", "/git/refs", {"ref": f"refs/heads/{BRANCH}", "sha": created["sha"]})
        self.head = created["sha"]

    def issue_once(self, marker, title, body):
        page = 1
        matches = []
        while True:
            rows = self.call("GET", f"/issues?state=all&per_page=100&page={page}")
            matches.extend(row for row in rows if not row.get("pull_request") and marker in (row.get("body") or ""))
            if len(rows) < 100:
                break
            page += 1
        if len(matches) > 1:
            raise PipelineError("Duplicate reminder issues require reconciliation.")
        return matches[0]["number"] if matches else self.call(
            "POST", "/issues", {"title": title, "body": f"{marker}\n\n{body}"}
        )["number"]


def healthy(row):
    return all(row.get(key) is True for key in (
        "deployed", "substack_draft", "linkedin_issue", "privacy_lint"
    )) and row.get("manual_fixes") == 0


def record_deploy(release, state):
    for post in release["new"]:
        state["posts"].append({
            "slug": post["slug"], "date": post["date"], "content_hash": content_hash(post),
            "deployed": True, "substack_draft": False, "linkedin_issue": False,
            "privacy_lint": True, "manual_fixes": 0,
            "crosspost": post["crosspost"],
            "publish_now": post.get("publish_now", False),
        })
    state["seen"] = sorted(set(state["seen"]) | {post["slug"] for post in release["eligible"]})
    state["cutoff"] = release["cutoff"]
    state["initialized"] = True


def distribute(release, state, mapping, github, substack_factory):
    posts = {post["slug"]: post for post in release["eligible"]}
    for row in state["posts"]:
        if healthy(row):
            continue
        post = posts.get(row["slug"])
        if post is None:
            raise PipelineError("Pending distribution lost its deployed essay.")
        if row["crosspost"]["linkedin"] and not row["linkedin_issue"]:
            number = github.issue_once(
                f"<!-- writing:linkedin:{post['slug']} -->",
                f"Share on LinkedIn: {post['title']}", post["companion"]["linkedin"],
            )
            row["linkedin_issue"] = True
            row["linkedin_issue_number"] = number
            github.save(state, mapping)
        if row["crosspost"]["substack"] and not row["substack_draft"]:
            def checkpoint(draft_id):
                mapping[post["slug"]] = draft_id
                github.save(state, mapping)
            substack = substack_factory()
            substack.upsert(post, mapping.get(post["slug"]), checkpoint)
            row["substack_draft"] = True
            github.save(state, mapping)
    consecutive = sorted(state["posts"], key=lambda row: row["date"])[-3:]
    if len(consecutive) == 3 and all(healthy(row) for row in consecutive) and not state["unlock_issue"]:
        state["unlock_issue"] = github.issue_once(
            "<!-- writing:pipeline-proven -->", "Pipeline proven — ready to draft Post 8",
            "Three consecutive eligible essays completed deployment, a Substack draft, "
            "a LinkedIn reminder and privacy lint with zero recorded manual fixes. "
            "This is permission to propose a draft, not to publish it.",
        )
        github.save(state, mapping)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["prepare", "complete", "validate"])
    args = parser.parse_args()
    posts = load_posts(ROOT)
    if args.command == "validate":
        print(f"Validated {len(posts)} approved posts; drafts remain unpublished.")
        return
    github = GitHub(required_env("GH_TOKEN"), required_env("GITHUB_REPOSITORY"))
    state, mapping = github.load()
    validate_state(state, mapping)
    if args.command == "prepare":
        check_paths([ROOT / post["path"] for post in posts] + list((ROOT / "editorial").glob("*.yml")), ROOT)
        now = datetime.now(timezone.utc)
        release = plan(posts, state, now)
        release["source_sha"] = required_env("GITHUB_SHA")
        release["state_head"] = github.head
        write_json(ROOT / "release.json", release)
        eligible = {post["path"] for post in release["eligible"]}
        for post in posts:
            if post["path"] not in eligible:
                (ROOT / post["path"]).unlink()
        return
    release = json.loads((ROOT / "release.json").read_text())
    if release["source_sha"] != required_env("GITHUB_SHA") or release["state_head"] != github.head:
        raise PipelineError("Deployment snapshot or state changed; do not distribute.")
    record_deploy(release, state)
    # Persist the actual deployment even when a downstream service fails.
    github.save(state, mapping)
    def substack():
        return Substack(required_env("SUBSTACK_SID"),
                        verified=os.environ.get("SUBSTACK_DRAFTS_ENABLED") == "true")
    distribute(release, state, mapping, github, substack)
    print("Deployment and eligible draft distribution recorded.")


if __name__ == "__main__":
    try:
        main()
    except (PipelineError, KeyError, ValueError, OSError) as exc:
        # Avoid values from YAML, cookies and remote content.
        if isinstance(exc, PipelineError):
            sys.exit(str(exc))
        sys.exit("Invalid or unavailable pipeline input; review configuration without printing secrets.")
