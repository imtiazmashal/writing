"""Verify the built site does not accidentally expose draft/private surfaces."""

from html.parser import HTMLParser
import sys

from common import CANONICAL, DISCLAIMER, PipelineError, ROOT


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.errors = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "img" and not attrs.get("alt", "").strip():
            self.errors.append("Image requires descriptive alt text.")
        if tag == "iframe" or (tag == "script" and (
            attrs.get("type") != "application/ld+json" or "src" in attrs
        )):
            self.errors.append("Executable embeds are not allowed.")
        if tag == "link" and attrs.get("rel") == "canonical":
            if not attrs.get("href", "").startswith(CANONICAL):
                self.errors.append("Canonical URL is outside the project site.")
        if tag in {"link", "img", "script", "iframe"}:
            source = attrs.get("src", attrs.get("href", ""))
            if source.startswith(("https://", "http://", "//")) and not source.startswith(CANONICAL):
                self.errors.append("Remote assets are not allowed.")


def main():
    site = ROOT / "_site"
    if not (site / "index.html").exists():
        raise PipelineError("Jekyll output missing.")
    for path in site.rglob("*"):
        if path.is_file() and any(part in {"_drafts", "editorial", "scripts", "tests", "docs", ".tools", ".venv"} for part in path.relative_to(site).parts):
            raise PipelineError("Nonpublic working material entered the site.")
        if path.suffix not in {".html", ".xml"}:
            continue
        text = path.read_text(encoding="utf-8")
        if "[ASK MASHAL:" in text:
            raise PipelineError("Unresolved draft placeholder entered the site.")
        if path.suffix == ".html":
            page = Page()
            page.feed(text)
            if page.errors:
                raise PipelineError(" ".join(sorted(set(page.errors))))
            if DISCLAIMER not in text and DISCLAIMER.replace("'", "&#39;") not in text:
                raise PipelineError("Page disclaimer is missing.")
    print("Built-site privacy, canonical and asset checks passed.")


if __name__ == "__main__":
    try:
        main()
    except PipelineError as exc:
        sys.exit(str(exc))
