# Writing

Personal essays on engineering, curiosity, and choosing your own path.
Canonical home: https://imtiazmashal.github.io/writing/.

**Review first:** the first essay is an unpublished draft. Deployment is off
until Mashal explicitly configures and enables it. Merging this foundation does
not publish any essay.

## Local checks

Requires Ruby 3.3, Bundler, and Python 3.12.

```text
bundle install
pip install -r requirements.txt
python -m unittest discover -s tests -v
python scripts/pipeline.py validate
python scripts/privacy_lint.py
bundle exec jekyll build --strict_front_matter
python scripts/check_site.py
```

The local scanner without a secret checks public patterns only; it is not a
private-denylist pass. Never use `--drafts` for a deployment build. Site content
uses project-site paths, no trackers, no remote fonts, and no analytics.

See [setup and approval](docs/setup.md), [pipeline behavior](docs/pipeline.md),
and the [public build log](docs/build-log.md).
