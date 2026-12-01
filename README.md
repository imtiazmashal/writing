# Writing

Personal essays on engineering, curiosity, and choosing your own path.

## Recent writing

- **[Why a security chip needed a UI](https://imtiazmashal.github.io/writing/why-a-security-chip-needed-a-ui/)** - November 30, 2026. On making invisible protection understandable.

[All essays](https://imtiazmashal.github.io/writing/)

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

Built-in privacy checks run automatically without custom lists or secrets.
Editorial review still matters. Never use `--drafts` for a deployment build. Site content
uses project-site paths, no trackers, no remote fonts, and no analytics.

See [setup and approval](docs/setup.md), [pipeline behavior](docs/pipeline.md),
and the [public build log](docs/build-log.md).
