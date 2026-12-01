import copy
from datetime import datetime
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from common import CANONICAL, PipelineError, request_json
from crosspost_substack import BASE, Substack, render_body
from pipeline import GitHub, approved_date, content_hash, distribute, healthy, plan, record_deploy, release_cutoff, validate_state
from privacy_lint import allowed_url, scan, main as privacy_main


def initial():
    return {"schema_version": 1, "initialized": False, "cutoff": None, "seen": [], "posts": [], "unlock_issue": None}


def post(slug="one", date="2027-01-05T09:00:00-08:00"):
    return {"slug": slug, "date": date, "title": "A useful essay", "subtitle": "A subtitle",
            "body": "Invisible work deserves an understandable surface.",
            "canonical_url": f"{CANONICAL}{slug}/",
            "crosspost": {"substack": True, "linkedin": True},
            "companion": {"linkedin": "Companion text"}}


class SchedulingTests(unittest.TestCase):
    def test_dst_boundaries_never_release_early(self):
        for utc, expected in [
            ("2027-03-09T16:59:59+00:00", "2027-03-02T09:00:00-08:00"),
            ("2027-03-09T17:00:00+00:00", "2027-03-09T09:00:00-08:00"),
            ("2027-03-16T15:59:59+00:00", "2027-03-09T09:00:00-08:00"),
            ("2027-03-16T16:00:00+00:00", "2027-03-16T09:00:00-07:00"),
            ("2027-11-09T16:59:59+00:00", "2027-11-02T09:00:00-07:00"),
            ("2027-11-09T17:00:00+00:00", "2027-11-09T09:00:00-08:00"),
        ]:
            with self.subTest(utc=utc):
                self.assertEqual(release_cutoff(datetime.fromisoformat(utc)).isoformat(), expected)

    def test_reject_wrong_weekday_time_or_offset(self):
        for value in ["2027-01-06T09:00:00-08:00", "2027-01-05T08:59:00-08:00",
                      "2027-07-06T09:00:00-08:00", "2027-01-05T09:00:00"]:
            with self.subTest(value=value), self.assertRaises(PipelineError):
                approved_date(value)

    def test_immediate_approval_requires_boolean_and_explicit_timezone(self):
        date = "2026-11-30T19:29:00-08:00"
        self.assertEqual(approved_date(date, True).isoformat(), date)
        for value, approval in [(date, "true"), ("2026-11-30T19:29:00", True)]:
            with self.subTest(value=value, approval=approval), self.assertRaises(PipelineError):
                approved_date(value, approval)

    def test_immediate_publication_does_not_wait_for_tuesday_or_release_future_text(self):
        now = datetime.fromisoformat("2026-11-30T19:29:00-08:00")
        ready = {**post(date=now.isoformat()), "publish_now": True}
        future = {**post("later", "2026-11-30T19:30:00-08:00"), "publish_now": True}
        weekly = post("weekly", "2026-12-01T09:00:00-08:00")
        state = initial()
        record_deploy(plan([], state, now), state)
        release = plan([ready, future, weekly], state, now)
        self.assertEqual(release["eligible"], [ready])
        self.assertEqual(release["new"], [ready])
        record_deploy(release, state)
        validate_state(state, {})
        self.assertEqual(plan([ready, future, weekly], state, now)["new"], [])

    def test_first_deploy_is_baseline_not_backfill(self):
        state = initial()
        release = plan([post()], state, datetime.fromisoformat("2027-01-05T17:01:00+00:00"))
        self.assertEqual(release["new"], [])
        record_deploy(release, state)
        self.assertEqual(state["seen"], ["one"])
        self.assertEqual(state["posts"], [])

    def test_first_real_post_after_empty_baseline_and_retry(self):
        state = initial()
        record_deploy(plan([], state, datetime.fromisoformat("2026-12-29T17:01:00+00:00")), state)
        now = datetime.fromisoformat("2027-01-05T17:01:00+00:00")
        release = plan([post()], state, now)
        self.assertEqual(len(release["new"]), 1)
        record_deploy(release, state)
        self.assertEqual(plan([post()], state, now)["new"], [])

    def test_late_added_historical_post_is_not_distributed(self):
        state = {**initial(), "initialized": True, "cutoff": "2027-01-12T09:00:00-08:00"}
        release = plan([post()], state, datetime.fromisoformat("2027-01-19T17:01:00+00:00"))
        self.assertEqual(release["new"], [])

    def test_changed_released_content_fails_closed(self):
        original = post()
        state = {**initial(), "initialized": True, "posts": [
            {"slug": "one", "content_hash": content_hash(original)}
        ]}
        changed = {**original, "body": "Changed."}
        with self.assertRaises(PipelineError):
            plan([changed], state, datetime.fromisoformat("2027-01-05T17:01:00+00:00"))


class PrivacyTests(unittest.TestCase):
    def test_allowed_links_are_exact_not_suffix_matches(self):
        for url in [CANONICAL + "one/", "/writing/one/", "../one/", "#section"]:
            self.assertTrue(allowed_url(url))
        for url in ["https://imtiazmashal.github.io.evil.test/writing/",
                    "https://imtiazmashal.github.io/elsewhere/", "//evil.test/",
                    "javascript:alert(1)", "https://user@imtiazmashal.github.io/writing/",
                    "https://imtiazmashal.github.io:444/writing/",
                    "https://github.com/imtiazmashal"]:
            self.assertFalse(allowed_url(url))
        self.assertTrue(allowed_url("https://github.com/imtiazmashal", profiles=True))

    def test_private_patterns_and_encoded_urls(self):
        examples = {"email": "person@example.test", "work-identifier": "task 12345678",
                    "phone": "555-010-1234", "branch-name": "feature/example-change",
                    "external-url": "https%3A%2F%2Fexample.test/path",
                    "external-link": "[bad](javascript:alert)"}
        for rule, text in examples.items():
            with self.subTest(rule=rule):
                self.assertIn(rule, {found for _, found in scan(text)})

    def test_built_in_findings_do_not_echo_matched_content(self):
        result = scan("Contact person@example.test")
        self.assertEqual(result, [(1, "email")])
        self.assertNotIn("person@example.test", str(result))

    def test_builtin_cli_does_not_require_secrets(self):
        with patch.dict("os.environ", {}, clear=True), \
                patch("sys.argv", ["privacy_lint.py"]), patch("builtins.print") as output:
            privacy_main()
        output.assert_called_once_with("Built-in privacy lint passed.")

    def test_source_sections_and_footnotes_rejected_for_writing(self):
        self.assertTrue(scan("## Sources\nA source", editorial=True))
        self.assertTrue(scan("A claim[^1]", editorial=True))


class FakeSubstack:
    def __init__(self):
        self.calls = []
        self.drafts = {}
        self.next_id = 1

    def __call__(self, method, url, headers, body):
        self.calls.append((method, url, copy.deepcopy(body)))
        self_test = url.removeprefix(BASE)
        if self_test.startswith("/drafts?"):
            return list(self.drafts.values())
        if self_test == "/drafts" and method == "POST":
            draft_id = self.next_id
            self.next_id += 1
            self.drafts[draft_id] = {"id": draft_id, **body}
            return {"id": draft_id}
        draft_id = int(self_test.rsplit("/", 1)[1])
        if method == "PUT":
            self.drafts[draft_id].update(body)
        return self.drafts[draft_id]


class SubstackTests(unittest.TestCase):
    def test_disabled_contract_has_no_network_calls(self):
        with self.assertRaises(PipelineError):
            Substack("synthetic-cookie", transport=lambda *args: self.fail("Network called"))

    def test_creates_then_updates_persisted_id(self):
        api = FakeSubstack()
        client = Substack("synthetic-cookie", verified=True, transport=api)
        mapping = {}
        checkpoint = lambda draft_id: mapping.update(one=draft_id)
        self.assertEqual(client.upsert(post(), None, checkpoint), 1)
        self.assertEqual(client.upsert(post(), mapping["one"], checkpoint), 1)
        self.assertEqual(sum(method == "POST" for method, _, _ in api.calls), 1)
        self.assertTrue(all("/publish" not in url and "/scheduled" not in url for _, url, _ in api.calls))
        self.assertTrue(all(not body or "send" not in body for _, _, body in api.calls))

    def test_recovers_post_after_state_save_failure_without_duplicate(self):
        api = FakeSubstack()
        client = Substack("synthetic-cookie", verified=True, transport=api)
        def fail_save(_):
            raise PipelineError("State write failed")
        with self.assertRaises(PipelineError):
            client.upsert(post(), None, fail_save)
        client.upsert(post(), None, lambda _: None)
        self.assertEqual(len(api.drafts), 1)

    def test_refuses_to_edit_published_draft(self):
        api = FakeSubstack()
        api.drafts[1] = {"id": 1, "post_date": "2027-01-05"}
        client = Substack("synthetic-cookie", verified=True, transport=api)
        with self.assertRaises(PipelineError):
            client.upsert(post(), 1, lambda _: None)
        self.assertFalse(any(method == "PUT" for method, _, _ in api.calls))

    def test_unsupported_html_fails_before_network(self):
        with self.assertRaises(PipelineError):
            render_body("- Unsupported list", post()["canonical_url"])

    def test_canonical_preface_preserves_body_without_appending_text(self):
        html, document = render_body("## A heading\n\nA **useful** sentence.", post()["canonical_url"])
        self.assertIn("Originally published at", html)
        self.assertEqual([node["type"] for node in document["content"]],
                         ["paragraph", "heading", "paragraph"])
        self.assertEqual("".join(node["text"] for node in document["content"][-1]["content"]),
                         "A useful sentence.")

    def test_only_draft_routes_allowed(self):
        client = Substack("synthetic-cookie", verified=True, transport=FakeSubstack())
        for method, path in [("POST", "/drafts/1/publish"), ("DELETE", "/drafts/1"),
                             ("POST", "/drafts/1/scheduled_release")]:
            with self.assertRaises(PipelineError):
                client.call(method, path)

    def test_exact_expired_cookie_error_without_response_leak(self):
        error = HTTPError(BASE + "/drafts", 401, "secret body", {}, None)
        with patch("common.build_opener") as opener:
            opener.return_value.open.side_effect = error
            with self.assertRaisesRegex(PipelineError, "^Substack cookie expired — refresh SUBSTACK_SID$"):
                request_json("GET", BASE + "/drafts", {"Cookie": "never-log"})

    def test_redirect_and_network_errors_withhold_sensitive_content(self):
        for error in [HTTPError(BASE, 302, "secret", {}, None), URLError("private")]:
            with patch("common.build_opener") as opener:
                opener.return_value.open.side_effect = error
                with self.assertRaises(PipelineError) as result:
                    request_json("GET", BASE, {"Cookie": "never-log"})
                self.assertNotIn("secret", str(result.exception))
                self.assertNotIn("private", str(result.exception))


class FakeGitHub:
    def __init__(self):
        self.saves = []
        self.issues = {}

    def save(self, state, mapping):
        self.saves.append(copy.deepcopy((state, mapping)))

    def issue_once(self, marker, title, body):
        return self.issues.setdefault(marker, len(self.issues) + 1)


class PersistenceTests(unittest.TestCase):
    def release(self, count=1):
        posts = [post(str(number), f"2027-01-{5 + 7 * number:02}T09:00:00-08:00") for number in range(count)]
        return {"eligible": posts, "new": posts, "cutoff": "2027-01-19T09:00:00-08:00"}

    def test_downstream_retry_does_not_duplicate_issue_or_draft(self):
        release, state, mapping, github = self.release(), initial(), {}, FakeGitHub()
        record_deploy(release, state)
        def failure():
            raise PipelineError("Missing credential")
        with self.assertRaises(PipelineError):
            distribute(release, state, mapping, github, failure)
        self.assertTrue(state["posts"][0]["deployed"])
        self.assertTrue(state["posts"][0]["linkedin_issue"])
        self.assertFalse(state["posts"][0]["substack_draft"])
        api = FakeSubstack()
        factory = lambda: Substack("synthetic-cookie", verified=True, transport=api)
        distribute(release, state, mapping, github, factory)
        distribute(release, state, mapping, github, factory)
        self.assertEqual(len(github.issues), 1)
        self.assertEqual(len(api.drafts), 1)
        self.assertTrue(healthy(state["posts"][0]))

    def test_three_successes_unlock_once_and_manual_fix_blocks(self):
        for manual_fixes in (0, 1):
            release, state, mapping, github = self.release(3), initial(), {}, FakeGitHub()
            record_deploy(release, state)
            state["posts"][1]["manual_fixes"] = manual_fixes
            api = FakeSubstack()
            factory = lambda: Substack("synthetic-cookie", verified=True, transport=api)
            distribute(release, state, mapping, github, factory)
            distribute(release, state, mapping, github, factory)
            self.assertEqual(bool(state["unlock_issue"]), manual_fixes == 0)
            self.assertEqual(len(github.issues), 4 if manual_fixes == 0 else 3)

    def test_missing_steps_and_opt_out_never_count_as_success(self):
        row = dict(deployed=True, substack_draft=True, linkedin_issue=True, privacy_lint=True, manual_fixes=0)
        self.assertTrue(healthy(row))
        for key in ("deployed", "substack_draft", "linkedin_issue", "privacy_lint"):
            self.assertFalse(healthy({**row, key: False}))

    def test_corrupt_state_cannot_turn_into_success(self):
        validate_state(initial(), {})
        release, state = self.release(), initial()
        record_deploy(release, state)
        validate_state(state, {})
        for count in (-1, False, "0"):
            broken = copy.deepcopy(state)
            broken["posts"][0]["manual_fixes"] = count
            with self.assertRaises(PipelineError):
                validate_state(broken, {})
        broken = copy.deepcopy(state)
        broken["posts"][0]["substack_draft"] = True
        with self.assertRaises(PipelineError):
            validate_state(broken, {})

    def test_only_personal_repository_allowed(self):
        with self.assertRaises(PipelineError):
            GitHub("synthetic-token", "someone/else")

    def test_atomic_state_tree_and_non_force_update(self):
        calls = []
        responses = iter([
            {"tree": {"sha": "tree-old"}}, {"sha": "tree-new"},
            {"sha": "commit-new"}, {},
        ])
        def transport(method, url, headers, body):
            calls.append((method, url, body))
            return next(responses)
        github = GitHub("synthetic-token", "imtiazmashal/writing", transport)
        github.head = "commit-old"
        github.save(initial(), {"one": 1})
        tree = calls[1][2]
        self.assertEqual({entry["path"] for entry in tree["tree"]},
                         {"_data/pipeline-runs.yml", "_data/crosspost.json"})
        self.assertEqual(calls[-1][2], {"sha": "commit-new", "force": False})
        self.assertEqual(calls[2][2]["parents"], ["commit-old"])
        self.assertEqual(github.head, "commit-new")


if __name__ == "__main__":
    unittest.main()
