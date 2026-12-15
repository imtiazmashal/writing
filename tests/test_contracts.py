from pathlib import Path
import copy
import json
from datetime import datetime
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from common import PipelineError, ROOT, read_post
from check_site import Page, main as check_site_main
import pipeline
from pipeline import GitHub, load_posts
from privacy_lint import check_paths


class EditorialTests(unittest.TestCase):
    def test_post_bodies_start_with_prose_not_a_duplicate_page_title(self):
        for post in load_posts():
            with self.subTest(slug=post["slug"]):
                self.assertNotRegex(post["body"], r"(?m)^# ")
                self.assertFalse(post["body"].lstrip().startswith("#"))

    def test_approved_essay_is_ready_for_immediate_website_publication_only(self):
        posts = load_posts()
        self.assertEqual({post["slug"] for post in posts},
                         {"why-a-security-chip-needed-a-ui", "how-your-laptop-proves-its-healthy",
                          "before-you-hand-over-the-keys", "compliance-is-engineering"})
        for post in posts:
            self.assertTrue(post["publish_now"])
            self.assertEqual(post["crosspost"], {"substack": False, "linkedin": False})
            self.assertFalse((ROOT / "_drafts" / f'{post["slug"]}.md').exists())
        self.assertFalse((ROOT / "_drafts/why-a-security-chip-needed-a-ui.md").exists())
        metadata, body = read_post(ROOT / posts[0]["path"])
        self.assertNotIn("[ASK MASHAL:", body)
        self.assertGreaterEqual(len(body.split()), 800)
        self.assertLessEqual(len(body.split()), 1400)
        self.assertLessEqual(len(re.findall(r"^## ", body, re.MULTILINE)), 3)
        self.assertTrue(metadata["canonical_url"].startswith("https://imtiazmashal.github.io/writing/"))
        companion = yaml.safe_load((ROOT / "editorial/why-a-security-chip-needed-a-ui.yml").read_text())
        self.assertTrue(80 <= len(companion["linkedin"].split()) <= 150)
        self.assertEqual(len(companion["notes"]), 3)
        for note in companion["notes"]:
            self.assertLessEqual(len(note), 280)
            self.assertIn(note, body)

    def test_published_post_validation_rejects_unresolved_draft(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "_data").mkdir()
            (root / "_posts").mkdir()
            (root / "editorial").mkdir()
            (root / "_data/schedule.yml").write_text(
                (ROOT / "_data/schedule.yml").read_text())
            source = ROOT / "_posts/2026-11-30-why-a-security-chip-needed-a-ui.md"
            draft = source.read_text() + "\n[ASK MASHAL: Resolve this before publication.]\n"
            (root / "_posts" / source.name).write_text(draft)
            with self.assertRaisesRegex(PipelineError, "unresolved questions"):
                load_posts(root)

    def test_full_changed_file_scan_checks_existing_text(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            candidate = root / "essay.md"
            candidate.write_text("Old text https://example.test\n\nNew safe text\n")
            with patch("builtins.print") as output, self.assertRaises(PipelineError):
                check_paths([candidate], root)
            self.assertNotIn("example.test", str(output.call_args_list))

    def test_compliance_sources_exception_is_exact_and_post_specific(self):
        relative = Path("_posts/2026-12-15-compliance-is-engineering.md")
        approved = (ROOT / relative).read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "_posts").mkdir()
            candidate = root / relative
            candidate.write_text(approved, encoding="utf-8")
            check_paths([candidate], root)
            cases = [
                (relative, approved.replace("### Sources", "### References")),
                (relative, approved.replace("https://www.cisa.gov/securebydesign",
                                            "https://www.cisa.gov/securebydesign?extra=1")),
                (relative, approved.replace("### Sources", "## Sources\n\n### Sources")),
                (relative, approved.replace("### Sources",
                                            "https://example.test\n\n### Sources")),
                (relative, approved.replace("### Sources",
                                            "Contact person@example.test\n\n### Sources")),
                (relative, approved + "\nhttps://example.test\n"),
                (Path("_posts/2026-12-15-another-essay.md"), approved),
            ]
            for index, (path, text) in enumerate(cases):
                with self.subTest(path=path, variant=index):
                    target = root / path
                    target.write_text(text, encoding="utf-8")
                    with patch("builtins.print"), self.assertRaises(PipelineError):
                        check_paths([target], root)


class BuiltSiteTests(unittest.TestCase):
    def test_feed_discovery_is_allowed_but_hidden_subscription_markup_is_rejected(self):
        page = Page()
        page.feed('<link rel="alternate" type="application/atom+xml" href="/writing/feed.xml">')
        self.assertEqual(page.errors, [])
        page.feed('<p class="rss-subscribe" style="display:none">subscribe via RSS</p>')
        self.assertTrue(page.errors)

    def test_ordinary_page_does_not_require_extra_footer_text(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "_site").mkdir()
            (root / "_site/index.html").write_text("<html><body><p>An essay.</p></body></html>")
            with patch("check_site.ROOT", root), patch("builtins.print"):
                check_site_main()

    def test_jekyll_seo_metadata_is_inert_not_an_executable_embed(self):
        page = Page()
        page.feed('<script type="application/ld+json">{"@type":"WebSite"}</script>')
        self.assertEqual(page.errors, [])

    def test_executable_embeds_and_remote_assets_remain_forbidden(self):
        for html in [
            "<script>alert(1)</script>",
            '<script type="application/ld+json" src="/code.js"></script>',
            '<iframe src="/embedded"></iframe>',
            '<link rel="stylesheet" href="https://example.test/track.css">',
            '<img src="https://example.test/pixel.png" alt="A tracker">',
        ]:
            with self.subTest(html=html):
                page = Page()
                page.feed(html)
                self.assertTrue(page.errors)


class WorkflowTests(unittest.TestCase):
    def workflow(self, name):
        # BaseLoader avoids YAML 1.1's surprising conversion of "on" to True.
        return yaml.load((ROOT / ".github/workflows" / name).read_text(), Loader=yaml.BaseLoader)

    def test_releases_are_disabled_by_default_and_serialized(self):
        workflow = self.workflow("pages.yml")
        self.assertIn("PUBLISHING_ENABLED", workflow["jobs"]["build"]["if"])
        self.assertEqual(workflow["concurrency"]["cancel-in-progress"], "false")
        self.assertEqual(workflow["on"]["push"]["branches"], ["main"])
        self.assertEqual(workflow["on"]["schedule"][0]["cron"], "0 16,17 * * *")
        self.assertEqual(workflow["jobs"]["deploy"]["environment"]["name"], "github-pages")
        self.assertIn("deploy", workflow["jobs"]["distribute"]["needs"])
        self.assertEqual(workflow["permissions"], {"contents": "read"})

    def test_distribution_has_no_independent_or_untrusted_trigger(self):
        workflow = self.workflow("crosspost-substack.yml")
        self.assertEqual(set(workflow["on"]), {"workflow_call"})
        steps = workflow["jobs"]["record-and-draft"]["steps"]
        checkout = next(step for step in steps if step.get("uses", "").startswith("actions/checkout@"))
        self.assertEqual(checkout["with"]["ref"], "${{ inputs.source_sha }}")
        self.assertEqual(checkout["with"]["persist-credentials"], "false")

    def test_builtin_scanner_runs_only_trusted_code_with_read_only_token(self):
        workflow = self.workflow("privacy-lint.yml")
        self.assertNotIn("pull_request_target", workflow["on"])
        self.assertEqual(workflow["permissions"], {"contents": "read"})
        steps = workflow["jobs"]["privacy"]["steps"]
        self.assertEqual(steps[0]["with"]["ref"], "${{ github.event.pull_request.base.sha }}")
        scan = steps[-1]
        self.assertIn("python trusted/scripts/privacy_lint.py", scan["run"])
        self.assertIn("--workspace candidate", scan["run"])
        self.assertNotIn("--require-secret", scan["run"])
        self.assertNotIn("secrets.", str(workflow))
        self.assertNotIn("candidate/scripts", scan["run"])
        for step in steps:
            self.assertNotIn("PRIVACY_DENYLIST", step.get("run", ""))

    def test_no_secret_access_in_candidate_build(self):
        workflow = self.workflow("checks.yml")
        self.assertNotIn("secrets.", str(workflow))
        self.assertEqual(workflow["permissions"], {"contents": "read"})
        self.assertEqual(workflow["jobs"]["verify"]["steps"][0]["with"]["persist-credentials"], "false")


class GitHubRecoveryTests(unittest.TestCase):
    def test_closed_linkedin_issue_is_recovered_after_lost_checkpoint(self):
        calls = []
        def transport(method, url, headers, body):
            calls.append((method, url))
            return [{"number": 7, "state": "closed", "body": "<!-- writing:linkedin:one -->"}]
        github = GitHub("synthetic-token", "imtiazmashal/writing", transport)
        number = github.issue_once("<!-- writing:linkedin:one -->", "Title", "Text")
        self.assertEqual(number, 7)
        self.assertEqual(len(calls), 1)
        self.assertIn("state=all", calls[0][1])

    def test_concurrent_state_failure_does_not_advance_local_head(self):
        responses = iter([{"tree": {"sha": "tree-old"}}, {"sha": "tree-new"}, {"sha": "commit-new"}])
        def transport(method, url, headers, body):
            if method == "PATCH":
                raise PipelineError("Non-fast-forward")
            return next(responses)
        github = GitHub("synthetic-token", "imtiazmashal/writing", transport)
        github.head = "old-head"
        with self.assertRaises(PipelineError):
            github.save({}, {})
        self.assertEqual(github.head, "old-head")


class LifecycleTests(unittest.TestCase):
    def test_prepare_freezes_future_posts_and_complete_records_real_baseline(self):
        state = json.loads((ROOT / "_data/pipeline-runs.yml").read_text())

        class FakeState:
            head = None
            saves = []

            def __init__(self, *_):
                pass

            def load(self):
                return copy.deepcopy(state), {}

            def save(self, value, mapping):
                self.saves.append(copy.deepcopy(value))

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "_data").mkdir()
            (root / "editorial").mkdir()
            (root / "_posts").mkdir()
            entries = []
            saved = {}
            for slug, date in (("due", "2026-11-24T09:00:00-08:00"),
                               ("future", "2030-01-08T09:00:00-08:00")):
                entries.append({"slug": slug, "date": date})
                canonical = f"https://imtiazmashal.github.io/writing/{slug}/"
                notes = ["Clarity is useful.", "Work can teach.", "Begin with curiosity."]
                metadata = dict(
                    layout="post", title="A reflection", subtitle="On clarity",
                    date=date, pillar="pivot", audience=["engineers"], tags=["clarity"],
                    devices=[], crosspost={"substack": True, "linkedin": True},
                    canonical_url=canonical, description="A reflection on clarity.",
                )
                text = "---\n" + yaml.safe_dump(metadata) + "---\n\n" + "\n\n".join(notes)
                path = root / "_posts" / f"{date[:10]}-{slug}.md"
                path.write_text(text)
                saved[path] = text
                companion = {"notes": notes, "linkedin": ("A clear useful reflection. " * 22) + canonical}
                (root / "editorial" / f"{slug}.yml").write_text(yaml.safe_dump(companion))
            (root / "_data/schedule.yml").write_text(yaml.safe_dump({
                "timezone": "America/Los_Angeles", "posts": entries,
            }))
            environment = {"GH_TOKEN": "synthetic-token", "GITHUB_REPOSITORY": "imtiazmashal/writing",
                           "GITHUB_SHA": "a" * 40}
            with patch.object(pipeline, "ROOT", root), patch.object(pipeline, "GitHub", FakeState), \
                    patch.dict("os.environ", environment), patch("sys.argv", ["pipeline.py", "prepare"]), \
                    patch.object(pipeline, "release_cutoff", return_value=datetime.fromisoformat("2026-11-24T09:00:00-08:00")):
                pipeline.main()
            release = json.loads((root / "release.json").read_text())
            self.assertTrue(release["baseline"])
            self.assertEqual(release["new"], [])
            self.assertEqual(release["source_sha"], "a" * 40)
            self.assertEqual([post["slug"] for post in release["eligible"]], ["due"])
            self.assertFalse((root / "_posts/2030-01-08-future.md").exists())
            # The reusable completion job checks out the same immutable source
            # again; it does not share the build job's filtered working tree.
            for path, text in saved.items():
                path.write_text(text)
            with patch.object(pipeline, "ROOT", root), patch.object(pipeline, "GitHub", FakeState), \
                    patch.dict("os.environ", environment), patch("sys.argv", ["pipeline.py", "complete"]):
                pipeline.main()
            self.assertTrue(FakeState.saves[-1]["initialized"])
            self.assertEqual(FakeState.saves[-1]["posts"], [])
            self.assertEqual(FakeState.saves[-1]["seen"], ["due"])


if __name__ == "__main__":
    unittest.main()
