# Publication verification record

Verification date: 2026-07-31

This record documents the local checks completed before publication. The
repository presents a research prototype for rest-versus-mental-arithmetic
classification; it is not an Arabic comprehension classifier or a published
paper.

## Repository protection

- Confirmed commits `fc7ca3d` and `537a2c8` exist.
- Created local branch `backup-before-publication` at `537a2c8`.
- Scanned tracked content and history for secrets, credentials, email addresses,
  usernames, private keys, and absolute local paths; no sensitive matches found.
- Confirmed no `.edf`, `.joblib`, `.pkl`, virtual-environment, or `.env` files
  are tracked.
- Confirmed raw EDF files and generated model binaries remain local and ignored.

## Reproducibility commands and real outputs

```text
$ .venv/bin/python --version
Python 3.14.6

$ .venv/bin/python -m pip check
No broken requirements found.

$ .venv/bin/python -m pytest -q
.... [100%]
4 passed in 2.64s

$ .venv/bin/python -m compileall -q src tests
(completed successfully with no output)

$ .venv/bin/python src/run_pipeline.py
Pipeline complete. Results are in data/processed, reports, and models.
```

The pipeline processed 20 recordings from 10 participants, accepted 1,143
epochs, rejected 51 epochs, and reproduced the metrics stored in
`reports/metrics.json`.

## Artifact checks

The following checked-in result artifacts were verified as present and nonempty:

- `reports/RESEARCH_REPORT.md`
- `reports/metrics.json`
- `reports/recording_diagnostics.json`
- both classification reports
- both feature-effect tables
- both confusion matrices
- Logistic Regression coefficient figure
- Random Forest feature-importance figure

All figures are readable PNG images generated from the real verified run.

## Public GitHub verification

- Public URL: `https://github.com/shahadibrahimAlkhalaf/eeg-cognitive-load-arabic-ai`
- Visibility: public
- Default branch: `main`
- Backup branch: `backup-before-publication`
- Issues: enabled
- Homepage: `https://shahadalkhalaf.com`
- License recognized by GitHub: MIT
- Repository topics: all ten requested research topics configured
- GitHub Actions: tests and compilation workflow passed
- Fresh-clone verification: 4 tests passed; compilation passed; figures and
  reports present; no raw EDFs, model binaries, secrets, or private paths found
