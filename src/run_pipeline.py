from __future__ import annotations

import argparse
import json
from pathlib import Path
import warnings

import joblib
import matplotlib.pyplot as plt
import mne
import numpy as np
import pandas as pd
from scipy.signal import welch
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    classification_report,
    confusion_matrix,
)
from sklearn.model_selection import GroupKFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore", category=RuntimeWarning)

BANDS = {
    "theta": (4.0, 8.0),
    "alpha": (8.0, 13.0),
    "beta": (13.0, 30.0),
}


def parse_subject_and_label(path: Path) -> tuple[str, int]:
    stem = path.stem
    subject, condition = stem.rsplit("_", 1)
    # 1 = rest/background, 2 = mental arithmetic
    return subject, 0 if condition == "1" else 1


def robust_channel_names(raw: mne.io.BaseRaw) -> None:
    mapping = {ch: ch.strip().replace("EEG ", "").replace("-REF", "") for ch in raw.ch_names}
    raw.rename_channels(mapping)


def make_epochs(
    raw: mne.io.BaseRaw,
    epoch_seconds: float,
    overlap_seconds: float,
) -> np.ndarray:
    data = raw.get_data(units="uV")
    sfreq = float(raw.info["sfreq"])
    window = int(epoch_seconds * sfreq)
    step = int((epoch_seconds - overlap_seconds) * sfreq)

    if step <= 0:
        raise ValueError("overlap_seconds must be smaller than epoch_seconds")
    if data.shape[1] < window:
        return np.empty((0, data.shape[0], window))

    starts = range(0, data.shape[1] - window + 1, step)
    return np.stack([data[:, start : start + window] for start in starts])


def relative_band_features(epoch_uv: np.ndarray, sfreq: float) -> dict[str, float]:
    freqs, psd = welch(
        epoch_uv,
        fs=sfreq,
        nperseg=min(epoch_uv.shape[-1], int(2 * sfreq)),
        axis=-1,
    )
    total_mask = (freqs >= 1.0) & (freqs <= 40.0)
    total_power = np.trapezoid(psd[:, total_mask], freqs[total_mask], axis=-1) + 1e-12

    features: dict[str, float] = {}
    mean_bands: dict[str, float] = {}

    for name, (low, high) in BANDS.items():
        mask = (freqs >= low) & (freqs < high)
        band_power = np.trapezoid(psd[:, mask], freqs[mask], axis=-1)
        relative = band_power / total_power
        mean_bands[name] = float(np.mean(relative))
        features[f"{name}_relative_mean"] = mean_bands[name]
        features[f"{name}_relative_std_channels"] = float(np.std(relative))

    features["theta_alpha_ratio"] = mean_bands["theta"] / (mean_bands["alpha"] + 1e-12)
    features["theta_beta_ratio"] = mean_bands["theta"] / (mean_bands["beta"] + 1e-12)
    features["signal_rms_uv"] = float(np.sqrt(np.mean(epoch_uv**2)))
    return features


def process_recording(
    path: Path,
    epoch_seconds: float,
    overlap_seconds: float,
    max_abs_uv: float,
) -> list[dict]:
    subject, label = parse_subject_and_label(path)
    raw = mne.io.read_raw_edf(path, preload=True, verbose="ERROR")
    robust_channel_names(raw)
    raw.pick("eeg")

    # 1–40 Hz filtering. A 50 Hz notch is unnecessary after a strict 40 Hz low-pass,
    # but can be added when a broader upper band is used.
    raw.filter(1.0, 40.0, picks="eeg", verbose="ERROR")

    sfreq = float(raw.info["sfreq"])
    epochs = make_epochs(raw, epoch_seconds, overlap_seconds)
    rows: list[dict] = []

    for epoch_index, epoch in enumerate(epochs):
        if not np.isfinite(epoch).all():
            continue
        if np.max(np.abs(epoch)) > max_abs_uv:
            continue

        features = relative_band_features(epoch, sfreq)
        rows.append(
            {
                "subject": subject,
                "label": label,
                "condition": "rest" if label == 0 else "mental_arithmetic",
                "recording": path.name,
                "epoch_index": epoch_index,
                **features,
            }
        )
    return rows


def save_feature_importance(model: Pipeline, feature_names: list[str], output: Path) -> None:
    classifier = model.named_steps["classifier"]
    importance = classifier.feature_importances_
    order = np.argsort(importance)

    plt.figure(figsize=(9, 5))
    plt.barh(np.array(feature_names)[order], importance[order])
    plt.xlabel("Random-forest feature importance")
    plt.tight_layout()
    output.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output, dpi=180)
    plt.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--features-out", type=Path, default=Path("data/processed/features.csv"))
    parser.add_argument("--epoch-seconds", type=float, default=4.0)
    parser.add_argument("--overlap-seconds", type=float, default=2.0)
    parser.add_argument("--max-abs-uv", type=float, default=150.0)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    edf_files = sorted(args.data_dir.glob("Subject*_*.edf"))
    if not edf_files:
        raise SystemExit(
            "No EDF files found. Run: python src/download_physionet.py --subjects 10"
        )

    rows: list[dict] = []
    for index, path in enumerate(edf_files, start=1):
        print(f"[{index}/{len(edf_files)}] {path.name}")
        rows.extend(
            process_recording(
                path,
                args.epoch_seconds,
                args.overlap_seconds,
                args.max_abs_uv,
            )
        )

    frame = pd.DataFrame(rows)
    if frame.empty:
        raise SystemExit("No usable epochs were generated.")

    args.features_out.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(args.features_out, index=False)

    meta = {"subject", "label", "condition", "recording", "epoch_index"}
    feature_names = [column for column in frame.columns if column not in meta]
    X = frame[feature_names]
    y = frame["label"].astype(int)
    groups = frame["subject"]

    unique_groups = groups.nunique()
    if unique_groups < 3:
        raise SystemExit("At least 3 subjects are required for grouped validation.")
    n_splits = min(5, unique_groups)

    model = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            (
                "classifier",
                RandomForestClassifier(
                    n_estimators=400,
                    class_weight="balanced",
                    random_state=args.seed,
                    n_jobs=-1,
                ),
            ),
        ]
    )

    cv = GroupKFold(n_splits=n_splits)
    predicted = cross_val_predict(model, X, y, groups=groups, cv=cv, method="predict")
    report_text = classification_report(
        y,
        predicted,
        target_names=["rest", "mental_arithmetic"],
        digits=4,
    )
    report_dict = classification_report(
        y,
        predicted,
        target_names=["rest", "mental_arithmetic"],
        output_dict=True,
    )

    reports = Path("reports")
    figures = reports / "figures"
    reports.mkdir(exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)

    (reports / "classification_report.txt").write_text(report_text, encoding="utf-8")
    metrics = {
        "dataset": "PhysioNet EEG During Mental Arithmetic Tasks v1.0.0",
        "n_subjects": int(unique_groups),
        "n_epochs": int(len(frame)),
        "epoch_seconds": args.epoch_seconds,
        "overlap_seconds": args.overlap_seconds,
        "cross_validation": f"GroupKFold({n_splits}) by participant",
        "classification_report": report_dict,
    }
    (reports / "metrics.json").write_text(
        json.dumps(metrics, indent=2),
        encoding="utf-8",
    )

    matrix = confusion_matrix(y, predicted)
    display = ConfusionMatrixDisplay(
        confusion_matrix=matrix,
        display_labels=["rest", "mental_arithmetic"],
    )
    display.plot(values_format="d")
    plt.tight_layout()
    plt.savefig(figures / "confusion_matrix.png", dpi=180)
    plt.close()

    model.fit(X, y)
    Path("models").mkdir(exist_ok=True)
    joblib.dump(
        {
            "pipeline": model,
            "feature_names": feature_names,
            "label_map": {0: "rest", 1: "mental_arithmetic"},
        },
        "models/baseline_model.joblib",
    )
    save_feature_importance(model, feature_names, figures / "feature_importance.png")

    print("\nGrouped cross-validation report\n")
    print(report_text)
    print(f"Features saved to: {args.features_out}")
    print("Model saved to: models/baseline_model.joblib")
    print("Report saved to: reports/")


if __name__ == "__main__":
    main()
