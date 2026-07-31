# EEG-Based Cognitive Load Classification

### A technical foundation for future neuroadaptive Arabic-language AI research

This repository contains a reproducible research prototype for classifying the
experimental condition in public EEG recordings. The verified experiment uses
the PhysioNet **EEG During Mental Arithmetic Tasks** dataset, evaluates 10
participants, and retains 1,143 fixed-length epochs after artifact handling.
The two classes are background/rest and mental arithmetic.

This is a foundational workload-classification prototype—not a published paper,
medical system, or Arabic reading-comprehension classifier.

## Research motivation

The long-term research direction is neuroadaptive Arabic reading: interfaces
that study how controlled Arabic text difficulty relates to EEG, eye tracking,
comprehension, response time, and subjective workload. Establishing a transparent,
leakage-aware EEG pipeline on public data is a technical first step before any
new participant study. The future protocol is described in
[NEXT_PHASE_ARABIC_STUDY.md](NEXT_PHASE_ARABIC_STUDY.md).

## Dataset

The pipeline downloads data directly from the
[official PhysioNet source](https://physionet.org/content/eegmat/1.0.0/); the
repository does not redistribute EDF recordings.

- Dataset: PhysioNet EEG During Mental Arithmetic Tasks v1.0.0
- Available participants: 36
- Official manifest: 72 EDF files
- Verified analysis: first 10 participants (20 recordings)
- Signals used: 20 EEG channels; ECG is explicitly identified and excluded
- Sampling rate: 500 Hz
- Approximate duration per participant: 182 seconds rest, 62 seconds arithmetic
- Labels: class 0 = rest/background; class 1 = mental arithmetic

## Processing and evaluation pipeline

1. Validate requested filenames against PhysioNet's official `RECORDS` manifest.
2. Load EDF recordings with MNE-Python and normalize channel metadata.
3. Assign the ECG lead correctly and select EEG channels only.
4. Apply a 1–40 Hz band-pass filter. The 40 Hz low-pass removes 50/60 Hz mains
   frequencies, so a separate line-noise notch is unnecessary for these features.
5. Detect persistently high-amplitude channels within each recording.
6. Form 4-second epochs with 2-second overlap.
7. Reject remaining epochs above 150 µV peak-to-peak.
8. Extract interpretable spectral and amplitude features.
9. Evaluate Logistic Regression and Random Forest with five-fold `GroupKFold`
   by participant, preventing a participant from appearing in both sides of a fold.
10. Fit final model artifacts locally and generate reports and figures.

## Features

- Relative theta power (4–8 Hz)
- Relative alpha power (8–13 Hz)
- Relative beta power (13–30 Hz)
- Theta/alpha ratio
- Theta/beta ratio
- RMS signal amplitude
- Across-channel variation in relative band power

## Verified results

These values were produced by the checked-in pipeline on the verified
10-participant run; they are not fabricated or hand-estimated.

| Model | Accuracy | Balanced Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|---:|---:|
| Logistic Regression | 0.5871 | 0.6220 | 0.3442 | 0.6931 | 0.4600 | 0.6080 |
| Random Forest | 0.6780 | 0.5840 | 0.3725 | 0.3931 | 0.3826 | 0.6602 |

Accuracy alone is insufficient because accepted epochs are imbalanced: **853
rest epochs** versus **290 mental-arithmetic epochs**. Balanced accuracy, recall,
F1, ROC-AUC, and the confusion matrices provide necessary context.

### Confusion matrices

| Logistic Regression | Random Forest |
|---|---|
| ![Logistic Regression confusion matrix](reports/figures/confusion_matrix_logistic_regression.png) | ![Random Forest confusion matrix](reports/figures/confusion_matrix_random_forest.png) |

### Feature effects

| Logistic Regression coefficients | Random Forest importance |
|---|---|
| ![Logistic Regression coefficients](reports/figures/logistic_regression_feature_effects.png) | ![Random Forest feature importance](reports/figures/random_forest_feature_effects.png) |

Coefficients and impurity-based feature importance are model-specific descriptive
effects; neither establishes a causal neural mechanism.

## Scientific limitations

- Rest recordings are longer than arithmetic recordings, producing class imbalance.
- Overlapping epochs from one participant are correlated; grouped validation
  prevents participant leakage but does not make epochs statistically independent.
- Artifact handling is intentionally simple and is not a substitute for expert
  EEG quality review, ICA, or a preregistered acquisition-specific protocol.
- Rest and arithmetic differ in task context, timing, behavior, and cognition;
  their differences are broader than cognitive load alone.
- The model does not directly measure a cognitive state or private mental content.
- Results do not classify Arabic comprehension and must not be described that way.

## Repository structure

```text
.
├── README.md                       # Project overview and reproducibility guide
├── LICENSE                         # MIT license for original project work
├── CITATION.cff                    # Citation metadata
├── requirements.txt                # Runtime and test dependencies
├── pyproject.toml                  # Project and pytest configuration
├── src/                            # Downloader and analysis pipeline
├── tests/                          # Unit tests for core safeguards
├── reports/                        # Real metrics, diagnostics, reports, figures
├── data/raw/                       # Local EDFs (ignored; placeholder tracked)
├── data/processed/                 # Generated features (ignored)
├── models/                         # Generated model binaries (ignored)
├── NEXT_PHASE_ARABIC_STUDY.md      # Proposed ethical future study
├── RESEARCH_NOTE.md                # Scientific scope and boundaries
└── TASKS.md                        # Implementation record
```

## macOS setup

Python 3.11 or newer is supported. The verified run used Python 3.14.

```bash
git clone https://github.com/shahadibrahimAlkhalaf/eeg-cognitive-load-arabic-ai.git
cd eeg-cognitive-load-arabic-ai
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
```

No `sudo` or global Python installation is required.

## Download and execute

Download the first 10 participants from the official dataset:

```bash
.venv/bin/python src/download_physionet.py --subjects 10
```

Run the complete analysis:

```bash
.venv/bin/python src/run_pipeline.py
```

The downloader also supports a three-participant smoke test (`--subjects 3`)
and the complete 36-participant dataset (`--all`).

## Tests and reproducibility checks

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m compileall -q src tests
```

Tests cover official filename parsing, overlapping epoch generation, spectral
feature extraction, and participant-group separation.

## Outputs

- [Research report](reports/RESEARCH_REPORT.md)
- [Machine-readable metrics](reports/metrics.json)
- [Recording diagnostics](reports/recording_diagnostics.json)
- [Verified figures](reports/figures/)
- `data/processed/features.csv` (generated locally and ignored)
- `models/*.joblib` (generated locally and ignored)

## Future Arabic study

A future ethics-approved study would compare Arabic passages at controlled
difficulty while collecting comprehension-question accuracy, EEG, optional eye
tracking, response time, and subjective workload ratings. A fixed interface
should be compared against a transparent, user-controllable adaptive interface.
Passage identity and participant identity must both be isolated during evaluation.

## Ethics

This project does not read thoughts, diagnose medical conditions, or control
decisions. It estimates patterns associated with two experimental conditions.
Any future participant study requires prior ethics approval, informed consent,
data minimization, secure storage, withdrawal procedures, and careful limits on
how adaptation may affect users.

## Data and license

Original software and documentation are released under the [MIT License](LICENSE).
PhysioNet data is not redistributed and is not covered by this repository's
software license; users must download it from the official source and follow its
terms.

## Citation

Citation metadata is available in [CITATION.cff](CITATION.cff). GitHub can use
this file to generate a formatted software citation for version 0.1.0 (2026).

## Author

**Shahad Ibrahim Alkhalaf**

Research interests: Human-Centered AI, EEG, Brain–Computer Interfaces,
Cognitive AI, and Arabic Language Technologies.
