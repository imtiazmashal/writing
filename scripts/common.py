"""Shared, deliberately small publishing primitives."""

import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

import yaml

ROOT = Path(__file__).resolve().parents[1]
CANONICAL = "https://imtiazmashal.github.io/writing/"
DISCLAIMER = "Views are my own and don't represent my employer."


class PipelineError(RuntimeError):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def request_json(method, url, headers, body=None):
    data = None if body is None else json.dumps(body).encode()
    request = Request(url, data=data, method=method, headers={
        "Content-Type": "application/json", "User-Agent": "writing-draft-pipeline",
        **headers,
    })
    try:
        with build_opener(NoRedirect).open(request, timeout=30) as response:
            return json.load(response)
    except HTTPError as exc:
        # Never echo server bodies, URLs, request headers, cookies, or content.
        if exc.code == 401 and url.startswith("https://mishimti.substack.com/"):
            raise PipelineError("Substack cookie expired — refresh SUBSTACK_SID") from None
        raise PipelineError(f"Remote request failed (HTTP {exc.code}); response withheld.") from None
    except (URLError, TimeoutError, json.JSONDecodeError):
        raise PipelineError("Remote response unavailable or invalid; inspect state before retrying.") from None


def read_post(path):
    text = Path(path).read_text(encoding="utf-8")
    parts = text.split("---", 2)
    if len(parts) != 3 or parts[0].strip():
        raise PipelineError("Post requires YAML front matter.")
    metadata = yaml.safe_load(parts[1])
    if not isinstance(metadata, dict):
        raise PipelineError("Post front matter must be a mapping.")
    return metadata, parts[2].strip()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def required_env(name):
    value = os.environ.get(name)
    if not value:
        raise PipelineError(f"Configure {name} in repository settings before continuing.")
    return value
