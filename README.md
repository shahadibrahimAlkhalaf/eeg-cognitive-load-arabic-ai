# EEG-Based Cognitive Load Classification

A reproducible starter project for classifying **lower vs higher cognitive workload**
from public EEG recordings.

## Scientific scope

The first version uses the PhysioNet **EEG During Mental Arithmetic Tasks**
dataset:

- `*_1.edf`: background/rest EEG before the arithmetic task
- `*_2.edf`: EEG during mental serial subtraction

This is a **foundational workload prototype**, not yet an Arabic-reading experiment.
After validating the pipeline, the same methodology can be adapted to an Arabic
reading study with easy and difficult texts.

## Pipeline

1. Download public EDF files from PhysioNet.
2. Load EEG with MNE-Python.
3. Keep EEG channels and standardize channel names.
4. Apply 1–40 Hz band-pass filtering and optional 50 Hz notch filtering.
5. Split recordings into fixed-length epochs.
6. Reject extreme-amplitude epochs.
7. Extract relative spectral power:
   - Theta: 4–8 Hz
   - Alpha: 8–13 Hz
   - Beta: 13–30 Hz
8. Add interpretable ratios:
   - Theta / Alpha
   - Theta / Beta
9. Train a baseline classifier.
10. Evaluate with **grouped cross-validation by participant** to reduce subject leakage.
11. Save metrics, confusion matrix, feature importance and trained model.

## Important research caution

Rest vs arithmetic is not identical to low vs high Arabic-reading load.
The labels in this starter project represent experimental condition, and the
results must not be presented as clinical diagnosis, thought-reading, or direct
measurement of comprehension.

## Installation

Python 3.11 is recommended.

```bash
cd eeg_cognitive_load_starter
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

## Download data

Download the first 10 participants for a quick trial:

```bash
python src/download_physionet.py --subjects 10
```

Download all available participants:

```bash
python src/download_physionet.py --all
```

## Run the full pipeline

```bash
python src/run_pipeline.py
```

Outputs:

- `data/processed/features.csv`
- `reports/metrics.json`
- `reports/classification_report.txt`
- `reports/figures/confusion_matrix.png`
- `reports/figures/feature_importance.png`
- `models/baseline_model.joblib`

## Optional command settings

```bash
python src/run_pipeline.py \
  --epoch-seconds 4 \
  --overlap-seconds 2 \
  --max-abs-uv 150
```

## Next research phase: Arabic reading

After this prototype works, collect a new ethically approved dataset:

- easy Arabic passages
- difficult Arabic passages
- comprehension questions
- reading time and response time
- optional eye tracking and facial/voice signals
- EEG recorded with synchronized event markers

Recommended initial design:

- within-subject comparison
- matched passage length and topic
- objective comprehension score
- subjective workload score such as NASA-TLX
- participant-grouped evaluation
- preregistered hypotheses and analysis plan

## Suggested GitHub repository title

`eeg-cognitive-load-arabic-ai`

## Suggested portfolio description

> Built a reproducible EEG machine-learning pipeline using public recordings to
> classify cognitive-task conditions from frequency-band features. The project
> serves as a technical foundation for future neuroadaptive Arabic-language
> interaction research.
