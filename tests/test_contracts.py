from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from common import PipelineError, ROOT, read_post
from pipeline import GitHub, load_posts
from privacy_lint import check_paths


class EditorialTests(unittest.TestCase):
    def test_initial_essay_is_unpublished_and_not_scheduled(self):
        self.assertEqual(load_posts(), [])
        self.assertFalse(list((ROOT / "_posts").glob("*.md")))
        metadata, body = read_post(ROOT / "_drafts/why-a-security-chip-needed-a-ui.md")
        self.assertIn("[ASK MASHAL:", body)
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
            (root / "_data/schedule.yml").write_text(
                'timezone: America/Los_Angeles\nposts: []\n')
            draft = (ROOT / "_drafts/why-a-security-chip-needed-a-ui.md").read_text()
            (root / "_posts/2027-01-05-example.md").write_text(draft)
            with self.assertRaises(PipelineError):
                load_posts(root)

    def test_full_changed_file_scan_checks_existing_text(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            candidate = root / "essay.md"
            candidate.write_text("Old text https://example.test\n\nNew safe text\n")
            with patch("builtins.print") as output, self.assertRaises(PipelineError):
                check_paths([candidate], [], root)
            self.assertNotIn("example.test", str(output.call_args_list))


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

    def test_secret_scanner_runs_only_trusted_code_with_read_only_token(self):
        workflow = self.workflow("privacy-lint.yml")
        self.assertNotIn("pull_request_target", workflow["on"])
        self.assertEqual(workflow["permissions"], {"contents": "read"})
        steps = workflow["jobs"]["privacy"]["steps"]
        self.assertEqual(steps[0]["with"]["ref"], "${{ github.event.pull_request.base.sha }}")
        scan = steps[-1]
        self.assertIn("python trusted/scripts/privacy_lint.py", scan["run"])
        self.assertIn("--workspace candidate --require-secret", scan["run"])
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


if __name__ == "__main__":
    unittest.main()
