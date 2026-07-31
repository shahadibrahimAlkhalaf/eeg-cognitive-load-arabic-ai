# GitHub maintainer notes

The public repository is designed to contain source code, tests, documentation,
small text/JSON result summaries, and selected verified figures only.

Before every release or push:

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m compileall -q src tests
git status --short
git diff --check
git ls-files '*.edf' '*.joblib' '*.pkl' '.env*'
```

The final command must produce no output. Raw PhysioNet EDF recordings,
processed epoch tables, virtual environments, environment files, and trained
model binaries must remain untracked. Never force-add ignored research data.

The repository metadata is maintained in `CITATION.cff`, `pyproject.toml`, and
`README.md`. Update the version consistently across these files when creating a
new release.

PhysioNet data is not redistributed. Users download it directly with:

```bash
.venv/bin/python src/download_physionet.py --subjects 10
```
