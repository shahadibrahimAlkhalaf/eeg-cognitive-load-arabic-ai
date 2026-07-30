# EEG-Based Cognitive Load Classification

A fully runnable macOS research pipeline that classifies the **experimental
condition** (rest/background versus mental serial subtraction) in the public
PhysioNet EEG During Mental Arithmetic Tasks dataset.

This is a **foundational workload-classification prototype**. Rest versus mental
arithmetic is not equivalent to Arabic reading comprehension, and outputs must
not be interpreted as thought-reading, diagnosis, or a direct measurement of
comprehension.

## What the pipeline does

- Validates filenames against PhysioNet's official `RECORDS` manifest before download.
- Loads EDF with MNE, selects EEG channels, and records channels, types, sampling
  rate, duration, and units in `reports/recording_diagnostics.json`.
- Applies a 1–40 Hz band-pass. Because the low-pass removes 50/60 Hz mains
  frequencies, an additional line-noise notch is not applied.
- Makes 4-second epochs with 2-second overlap by default.
- Drops recording-level bad channels and rejects transient artifacts using a
  configurable 150 µV peak-to-peak threshold.
- Extracts relative theta (4–8 Hz), alpha (8–13 Hz), beta (13–30 Hz), their
  across-channel variation, theta/alpha, theta/beta, and RMS amplitude.
- Evaluates Logistic Regression and Random Forest with participant-grouped
  cross-validation. No participant occurs in both train and test in a fold.
- Writes only real computed results and a run-specific Markdown report.

## macOS setup

Python 3.11 or newer is supported (the verified run used Python 3.14).

```bash
cd /path/to/eeg_cognitive_load_starter
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pytest -q
```

No administrator privileges or global package installation are required.

## Download and run

Fast three-participant smoke test:

```bash
python src/download_physionet.py --subjects 3
python src/run_pipeline.py
```

Required ten-participant validation:

```bash
python src/download_physionet.py --subjects 10
python src/run_pipeline.py
```

Optional complete 36-participant download:

```bash
python src/download_physionet.py --all
python src/run_pipeline.py
```

Useful controls:

```bash
python src/run_pipeline.py \
  --epoch-seconds 4 \
  --overlap-seconds 2 \
  --max-abs-uv 150
```

Despite the compatibility-preserving option name `--max-abs-uv`, this value is
used as a channel peak-to-peak artifact threshold.

## Outputs

- `data/processed/features.csv`
- `reports/metrics.json`
- `reports/recording_diagnostics.json`
- `reports/RESEARCH_REPORT.md`
- `reports/classification_report_logistic_regression.txt`
- `reports/classification_report_random_forest.txt`
- `reports/*_feature_effects.csv`
- `reports/figures/confusion_matrix_*.png`
- `reports/figures/*_feature_effects.png`
- `models/logistic_regression.joblib`
- `models/random_forest.joblib`

Raw EDFs, generated features, figures, and trained models are ignored by Git.
Do not commit or upload raw participant data, secrets, or credentials.

## Scientific scope and next phase

The labels are exactly:

- Class 0: background/rest recording (`*_1.edf`)
- Class 1: mental arithmetic recording (`*_2.edf`)

The future direction is **Multimodal EEG-Based Neuroadaptive Arabic AI for
cognitive load and language comprehension**. See
`NEXT_PHASE_ARABIC_STUDY.md` for an ethical study design. See `RESEARCH_NOTE.md`
for the research boundary and `TASKS.md` for the executed checklist.
