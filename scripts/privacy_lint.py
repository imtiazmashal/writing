"""Fail closed, reporting only rule names and line numbers, never matched text."""

import argparse
import html
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import unquote, urlsplit

from common import PipelineError, ROOT

RULES = {
    "private-domain": r"(?i)\b(?:dev\.azure\.com|visualstudio\.com|microsoft\.sharepoint\.com|aka\.ms|[a-z0-9.-]+\.corp(?:\.microsoft\.com)?)\b",
    "work-identifier": r"(?i)\b(?:bug|pr|task|work[- ]?item|commit|build)\s*[:#-]?\s*\d{7,9}\b",
    "branch-name": r"(?i)\b(?:users?|feature|release|hotfix|private)/[a-z0-9_.-]+(?:/[a-z0-9_.-]+)*",
    "email": r"(?i)\b[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}\b",
    "phone": r"(?<!\d)(?:\+?1[-. ]?)?\(?\d{3}\)?[-. ]\d{3}[-. ]\d{4}(?!\d)",
    "local-path": r"(?i)(?:[a-z]:\\(?:users|src|windows)\\|\\\\[a-z0-9_.-]+\\)",
}
URL = re.compile(r"(?i)(?:[a-z][a-z0-9+.-]*://|www\.|//)[^\s<>\"')\]}]+")
DESTINATION = re.compile(r"""(?ix)
    \]\(\s*<?([^\s)>]+) | (?:href|src)\s*=\s*["']([^"']+)
    | ^\s*\[[^\]]+\]:\s*<?([^\s>]+)
""", re.MULTILINE)


def allowed_url(value, profiles=False):
    value = html.unescape(unquote(value)).strip()
    if "\\" in value or any(ord(char) < 32 for char in value):
        return False
    parsed = urlsplit(value)
    if not parsed.scheme and not parsed.netloc:
        return not value.startswith("//")
    if parsed.scheme != "https" or parsed.username or parsed.password or parsed.port:
        return False
    if parsed.hostname == "imtiazmashal.github.io":
        return parsed.path == "/writing" or parsed.path.startswith("/writing/")
    return profiles and (parsed.hostname, parsed.path.rstrip("/")) in {
        ("github.com", "/imtiazmashal"), ("mishimti.substack.com", ""),
    }


def scan(text, denylist=(), profiles=False, editorial=False):
    findings = []
    decoded = html.unescape(unquote(text))
    for number, line in enumerate(decoded.splitlines(), 1):
        for rule, pattern in RULES.items():
            if re.search(pattern, line):
                findings.append((number, rule))
        if any(term.casefold() in line.casefold() for term in denylist):
            findings.append((number, "private-denylist"))
        for match in URL.finditer(line):
            try:
                allowed = allowed_url(match.group().rstrip(".,;"), profiles)
            except ValueError:
                allowed = False
            if not allowed:
                findings.append((number, "external-url"))
    for match in DESTINATION.finditer(decoded):
        target = next(value for value in match.groups() if value is not None)
        try:
            allowed = allowed_url(target, profiles)
        except ValueError:
            allowed = False
        if not allowed:
            findings.append((decoded[:match.start()].count("\n") + 1, "external-link"))
    if editorial and re.search(r"(?im)^\s*(?:#{1,6}\s*)?(?:sources|further reading|references|footnotes)\s*:?\s*$|\[\^[^\]]+\]", decoded):
        findings.append((1, "source-reference"))
    return sorted(set(findings))


def check_paths(paths, denylist, root=ROOT):
    failed = False
    for path in paths:
        path = Path(path)
        if not path.is_file():
            continue
        relative = path.resolve().relative_to(root.resolve())
        findings = scan(path.read_text(encoding="utf-8"), denylist,
                        editorial=relative.parts[0] in {"_posts", "_drafts", "editorial"})
        for line, rule in findings:
            # Even a filename could contain private input; withhold it.
            print(f"Privacy violation in checked file, line {line}: {rule}")
            failed = True
    if failed:
        raise PipelineError("Privacy lint failed; offending content withheld.")


def secret_terms(required):
    secret = os.environ.get("PRIVACY_DENYLIST", "")
    if required and not secret.strip():
        raise PipelineError("PRIVACY_DENYLIST is unavailable; private lint cannot pass.")
    # Private entries exist only in the environment and this deleted temp file.
    with tempfile.TemporaryDirectory(prefix="writing-privacy-") as directory:
        path = Path(directory) / "denylist"
        path.write_text(secret, encoding="utf-8")
        return [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--require-secret", action="store_true")
    parser.add_argument("--workspace", type=Path, default=ROOT)
    args = parser.parse_args()
    terms = secret_terms(args.require_secret)
    if args.base:
        for revision in (args.base, args.head):
            if not re.fullmatch(r"[a-f0-9]{40}", revision):
                raise PipelineError("Expected an exact commit SHA.")
        changed = subprocess.check_output(
            ["git", "diff", "--name-only", "-z", "--diff-filter=ACMR", args.base, args.head],
            cwd=args.workspace,
        ).decode().split("\0")
        paths = [args.workspace / name for name in changed if Path(name).suffix.lower() in {".md", ".markdown"}]
    else:
        paths = [*ROOT.glob("_posts/*.md"), *ROOT.glob("_drafts/*.md"), *ROOT.glob("editorial/*.yml")]
    check_paths(paths, terms, args.workspace)
    print("Privacy lint passed." if terms else "Public-pattern lint passed; private denylist NOT evaluated.")


if __name__ == "__main__":
    try:
        main()
    except PipelineError as exc:
        sys.exit(str(exc))
