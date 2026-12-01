"""Unofficial draft-only adapter. No publish, schedule, or email endpoints."""

import json
import re
from html import escape
from html.parser import HTMLParser

import markdown

from common import CANONICAL, DISCLAIMER, PipelineError, request_json

BASE = "https://mishimti.substack.com/api/v1"


class DraftHTML(HTMLParser):
    """Translate the deliberately limited essay HTML into draft document nodes."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.content = []
        self.current = None
        self.marks = []

    def handle_starttag(self, tag, attrs):
        if tag in {"p", "h2", "h3"}:
            if self.current is not None:
                raise PipelineError("Nested draft blocks are unsupported.")
            self.current = {"type": "paragraph" if tag == "p" else "heading", "content": []}
            if tag != "p":
                self.current["attrs"] = {"level": int(tag[1])}
        elif tag in {"em", "strong", "a", "code"}:
            mark = {"type": {"a": "link", "code": "code"}.get(tag, tag)}
            if tag == "a":
                href = dict(attrs).get("href", "")
                if not href.startswith(CANONICAL):
                    raise PipelineError("Draft links must use own-post canonical URLs.")
                mark["attrs"] = {"href": href}
            self.marks.append(mark)
        else:
            raise PipelineError("Unsupported draft HTML; simplify the essay before distribution.")

    def handle_endtag(self, tag):
        if tag in {"p", "h2", "h3"}:
            self.content.append(self.current)
            self.current = None
        elif tag in {"em", "strong", "a", "code"}:
            self.marks.pop()

    def handle_data(self, data):
        if self.current is not None and data:
            node = {"type": "text", "text": data}
            if self.marks:
                node["marks"] = list(self.marks)
            self.current["content"].append(node)
        elif data.strip():
            raise PipelineError("Text outside a draft paragraph is unsupported.")


def render_body(body, canonical):
    if not canonical.startswith(CANONICAL):
        raise PipelineError("Invalid canonical URL.")
    html = (
        f'<p>Originally published at <a href="{escape(canonical, quote=True)}">'
        f"{escape(canonical)}</a></p>\n"
        + markdown.markdown(body) + f"\n<p>{DISCLAIMER}</p>"
    )
    parser = DraftHTML()
    parser.feed(html)
    parser.close()
    return html, {"type": "doc", "content": parser.content}


class Substack:
    def __init__(self, cookie, verified=False, transport=request_json):
        if not verified:
            raise PipelineError("Substack draft contract is not approved; set SUBSTACK_DRAFTS_ENABLED only after verification.")
        if not cookie or re.search(r"[\s;\r\n]", cookie):
            raise PipelineError("Configure SUBSTACK_SID as the session cookie value only.")
        self.headers = {"Cookie": f"substack.sid={cookie}", "Origin": "https://mishimti.substack.com"}
        self.transport = transport

    def call(self, method, path, body=None):
        if method not in {"GET", "POST", "PUT"} or not re.fullmatch(r"/drafts(?:/\d+)?(?:\?limit=100&offset=\d+)?", path):
            raise PipelineError("Only draft endpoints are permitted.")
        return self.transport(method, BASE + path, self.headers, body)

    def upsert(self, post, existing_id, checkpoint):
        _, document = render_body(post["body"], post["canonical_url"])
        payload = {
            "draft_title": post["title"], "draft_subtitle": post["subtitle"],
            "draft_body": json.dumps(document), "audience": "everyone",
            "write_comment_permissions": "none",
        }
        if existing_id is None:
            # A prior POST may have succeeded before its response/state save was
            # lost. Recover by canonical marker before attempting another POST.
            matches = []
            offset = 0
            while True:
                result = self.call("GET", f"/drafts?limit=100&offset={offset}")
                rows = result.get("posts") if isinstance(result, dict) else result
                if not isinstance(rows, list):
                    raise PipelineError("Unexpected draft listing; contract requires re-verification.")
                for row in rows:
                    if "draft_body" not in row:
                        raise PipelineError("Draft listing omits bodies; safe recovery cannot be verified.")
                    if post["canonical_url"] in str(row["draft_body"]):
                        matches.append(row["id"])
                if len(rows) < 100:
                    break
                offset += len(rows)
            if len(matches) > 1:
                raise PipelineError("Multiple matching drafts; reconcile manually without publishing.")
            if matches:
                existing_id = matches[0]
            else:
                result = self.call("POST", "/drafts", payload)
                existing_id = result.get("id")
            if not isinstance(existing_id, int) or isinstance(existing_id, bool) or existing_id < 1:
                raise PipelineError("Substack did not return a valid draft ID.")
            checkpoint(existing_id)
        if not isinstance(existing_id, int) or isinstance(existing_id, bool) or existing_id < 1:
            raise PipelineError("Stored draft ID is invalid.")
        draft = self.call("GET", f"/drafts/{existing_id}")
        if draft.get("post_date") or draft.get("published_at"):
            raise PipelineError("Refusing to edit a published Substack post.")
        self.call("PUT", f"/drafts/{existing_id}", payload)
        return existing_id
