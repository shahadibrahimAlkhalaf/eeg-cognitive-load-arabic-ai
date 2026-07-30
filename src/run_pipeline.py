from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import joblib
os.environ.setdefault("MPLCONFIGDIR", str(Path(".cache/matplotlib").resolve()))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mne
import numpy as np
import pandas as pd
from scipy.signal import welch
from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GroupKFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

try:
    from download_physionet import parse_edf_filename
except ImportError:  # permits importing as src.run_pipeline in tests
    from src.download_physionet import parse_edf_filename

BANDS = {"theta": (4.0, 8.0), "alpha": (8.0, 13.0), "beta": (13.0, 30.0)}
META_COLUMNS = {"subject", "label", "condition", "recording", "epoch_index"}


def make_epochs(data_uv: np.ndarray, sfreq: float, epoch_seconds: float, overlap_seconds: float) -> np.ndarray:
    if data_uv.ndim != 2 or sfreq <= 0 or epoch_seconds <= 0:
        raise ValueError("EEG must be channels×samples with positive sampling rate and duration")
    if overlap_seconds < 0 or overlap_seconds >= epoch_seconds:
        raise ValueError("overlap_seconds must be nonnegative and smaller than epoch_seconds")
    window = int(round(epoch_seconds * sfreq))
    step = int(round((epoch_seconds - overlap_seconds) * sfreq))
    if data_uv.shape[1] < window:
        return np.empty((0, data_uv.shape[0], window), dtype=data_uv.dtype)
    starts = range(0, data_uv.shape[1] - window + 1, step)
    return np.stack([data_uv[:, start : start + window] for start in starts])


def relative_band_features(epoch_uv: np.ndarray, sfreq: float) -> dict[str, float]:
    if epoch_uv.ndim != 2 or epoch_uv.shape[1] < 2 or not np.isfinite(epoch_uv).all():
        raise ValueError("Epoch must be a finite channels×samples array")
    freqs, psd = welch(epoch_uv, fs=sfreq, nperseg=min(epoch_uv.shape[-1], int(2 * sfreq)), axis=-1)
    total_mask = (freqs >= 1.0) & (freqs <= 40.0)
    if total_mask.sum() < 2:
        raise ValueError("Sampling rate/epoch too short for 1–40 Hz feature extraction")
    total_power = np.trapezoid(psd[:, total_mask], freqs[total_mask], axis=-1)
    total_power = np.maximum(total_power, np.finfo(float).eps)
    features: dict[str, float] = {}
    means: dict[str, float] = {}
    for name, (low, high) in BANDS.items():
        mask = (freqs >= low) & (freqs < high)
        power = np.trapezoid(psd[:, mask], freqs[mask], axis=-1)
        relative = power / total_power
        means[name] = float(relative.mean())
        features[f"{name}_relative_mean"] = means[name]
        features[f"{name}_relative_std_channels"] = float(relative.std())
    features["theta_alpha_ratio"] = means["theta"] / max(means["alpha"], 1e-12)
    features["theta_beta_ratio"] = means["theta"] / max(means["beta"], 1e-12)
    features["signal_rms_uv"] = float(np.sqrt(np.mean(np.square(epoch_uv))))
    return features


def inspect_and_prepare(path: Path) -> tuple[mne.io.BaseRaw, dict[str, object]]:
    raw = mne.io.read_raw_edf(path, preload=True, verbose="ERROR")
    mapping = {name: name.strip().removeprefix("EEG ").removesuffix("-REF") for name in raw.ch_names}
    raw.rename_channels(mapping)
    auxiliary_types = {
        name: "ecg"
        for name in raw.ch_names
        if name.upper().startswith("ECG")
    }
    if auxiliary_types:
        raw.set_channel_types(auxiliary_types, verbose="ERROR")
    raw.pick(picks="eeg")
    if not raw.ch_names:
        raise ValueError(f"No EEG channels in {path.name}")
    sfreq = float(raw.info["sfreq"])
    # The 40 Hz low-pass removes 50/60 Hz mains interference, so an additional
    # notch would be redundant for these features.
    raw.filter(1.0, 40.0, picks="eeg", verbose="ERROR")
    info = {
        "recording": path.name,
        "channels": raw.ch_names,
        "channel_types": sorted(set(raw.get_channel_types())),
        "sampling_rate_hz": sfreq,
        "duration_seconds": float(raw.times[-1]),
        "mne_internal_unit": "V",
        "epoch_processing_unit": "uV",
    }
    return raw, info


def process_recording(path: Path, epoch_seconds: float, overlap_seconds: float, max_abs_uv: float) -> tuple[list[dict], dict]:
    subject, label = parse_edf_filename(path.name)
    raw, recording_info = inspect_and_prepare(path)
    epochs = make_epochs(raw.get_data(units="uV"), float(raw.info["sfreq"]), epoch_seconds, overlap_seconds)
    # EEGMAT includes occasional channels that are persistently much larger than
    # the rest. Mark channels exceeding the threshold in >20% of candidate
    # epochs as recording-level bads, then reject transient contaminated epochs.
    peak_to_peak = np.ptp(epochs, axis=2)
    bad_channel_mask = (peak_to_peak > max_abs_uv).mean(axis=0) > 0.20
    if bad_channel_mask.all():
        raise ValueError(f"All EEG channels were marked bad in {path.name}")
    bad_channels = np.asarray(raw.ch_names)[bad_channel_mask].tolist()
    clean_epochs = epochs[:, ~bad_channel_mask, :]
    rows: list[dict] = []
    rejected = 0
    for epoch_index, epoch in enumerate(clean_epochs):
        if not np.isfinite(epoch).all() or np.ptp(epoch, axis=1).max() > max_abs_uv:
            rejected += 1
            continue
        rows.append({
            "subject": subject,
            "label": label,
            "condition": "rest" if label == 0 else "mental_arithmetic",
            "recording": path.name,
            "epoch_index": epoch_index,
            **relative_band_features(epoch, float(raw.info["sfreq"])),
        })
    recording_info.update({
        "bad_channels": bad_channels,
        "artifact_rule": f"drop channels exceeding {max_abs_uv:g} uV peak-to-peak in >20% epochs; reject remaining epochs exceeding threshold",
        "candidate_epochs": len(epochs), "accepted_epochs": len(rows), "rejected_epochs": rejected
    })
    return rows, recording_info


def grouped_splits(groups: pd.Series, n_splits: int):
    dummy = np.zeros(len(groups))
    return list(GroupKFold(n_splits=n_splits).split(dummy, dummy, groups))


def save_confusion(y: pd.Series, predicted: np.ndarray, output: Path) -> None:
    display = ConfusionMatrixDisplay(confusion_matrix=confusion_matrix(y, predicted), display_labels=["rest", "mental_arithmetic"])
    display.plot(values_format="d", cmap="Blues")
    plt.tight_layout()
    plt.savefig(output, dpi=180)
    plt.close()


def save_importance(model: Pipeline, feature_names: list[str], output_csv: Path, output_png: Path) -> None:
    classifier = model.named_steps["classifier"]
    values = classifier.feature_importances_ if hasattr(classifier, "feature_importances_") else classifier.coef_[0]
    label = "importance" if hasattr(classifier, "feature_importances_") else "coefficient"
    table = pd.DataFrame({"feature": feature_names, label: values}).sort_values(label)
    table.to_csv(output_csv, index=False)
    plt.figure(figsize=(9, 5))
    plt.barh(table["feature"], table[label])
    plt.xlabel(label.title())
    plt.tight_layout()
    plt.savefig(output_png, dpi=180)
    plt.close()


def evaluate_model(name: str, model: Pipeline, X: pd.DataFrame, y: pd.Series, groups: pd.Series, splits, reports: Path, figures: Path) -> tuple[dict, Pipeline]:
    predicted = cross_val_predict(model, X, y, groups=groups, cv=splits, method="predict", n_jobs=1)
    probabilities = cross_val_predict(model, X, y, groups=groups, cv=splits, method="predict_proba", n_jobs=1)[:, 1]
    metrics = {
        "accuracy": float(accuracy_score(y, predicted)),
        "balanced_accuracy": float(balanced_accuracy_score(y, predicted)),
        "precision": float(precision_score(y, predicted, zero_division=0)),
        "recall": float(recall_score(y, predicted, zero_division=0)),
        "f1": float(f1_score(y, predicted, zero_division=0)),
        "roc_auc": float(roc_auc_score(y, probabilities)) if y.nunique() == 2 else None,
        "confusion_matrix": confusion_matrix(y, predicted).tolist(),
    }
    (reports / f"classification_report_{name}.txt").write_text(
        classification_report(y, predicted, target_names=["rest", "mental_arithmetic"], digits=4, zero_division=0), encoding="utf-8"
    )
    save_confusion(y, predicted, figures / f"confusion_matrix_{name}.png")
    fitted = clone(model).fit(X, y)
    return metrics, fitted


def build_report(metrics: dict, diagnostics: list[dict], output: Path) -> None:
    lines = [
        "# EEG Cognitive Load Classification — Run Report", "",
        "This report contains real outputs from a foundational workload-classification prototype. "
        "Rest versus mental arithmetic is not equivalent to Arabic reading comprehension.", "",
        f"- Dataset: {metrics['dataset']}",
        f"- Participants: {metrics['n_subjects']}",
        f"- Accepted epochs: {metrics['n_epochs']}",
        f"- Rejected epochs: {metrics['rejected_epochs']}",
        f"- Validation: {metrics['cross_validation']}", "",
        "## Model comparison", "",
        "| Model | Accuracy | Balanced accuracy | Precision | Recall | F1 | ROC-AUC |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name, result in metrics["models"].items():
        lines.append(f"| {name} | {result['accuracy']:.4f} | {result['balanced_accuracy']:.4f} | {result['precision']:.4f} | {result['recall']:.4f} | {result['f1']:.4f} | {result['roc_auc']:.4f} |")
    first = diagnostics[0]
    lines += [
        "", "## Signal verification", "",
        f"Files contained {len(first['channels'])} EEG channels sampled at {first['sampling_rate_hz']:.1f} Hz. "
        "MNE stores EEG internally in volts; epochs and amplitude rejection used microvolts.",
        "", "## Limitations", "",
        "Epochs within a participant are correlated; grouped folds prevent participant leakage but do not make epochs independent. "
        "The conditions differ in task, time, and recording duration, and artifact handling is a simple amplitude threshold. "
        "Results are condition classification, not a direct measure of cognition, language comprehension, or clinical state.",
        "", "## Future direction", "",
        "The intended next phase is Multimodal EEG-Based Neuroadaptive Arabic AI for cognitive load and language comprehension, "
        "using a new ethically approved within-participant Arabic reading experiment.",
    ]
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run leakage-safe EEGMAT baseline models.")
    parser.add_argument("--data-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--features-out", type=Path, default=Path("data/processed/features.csv"))
    parser.add_argument("--epoch-seconds", type=float, default=4.0)
    parser.add_argument("--overlap-seconds", type=float, default=2.0)
    parser.add_argument("--max-abs-uv", type=float, default=150.0)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    try:
        files = sorted(args.data_dir.glob("Subject*_*.edf"))
        if not files:
            raise RuntimeError("No EDF files found. Run: python src/download_physionet.py --subjects 10")
        rows, diagnostics = [], []
        for index, path in enumerate(files, 1):
            print(f"[{index}/{len(files)}] Processing {path.name}", flush=True)
            recording_rows, info = process_recording(path, args.epoch_seconds, args.overlap_seconds, args.max_abs_uv)
            rows.extend(recording_rows)
            diagnostics.append(info)
        frame = pd.DataFrame(rows)
        if frame.empty:
            raise RuntimeError("No usable epochs remained after artifact rejection")
        subjects_per_class = frame.groupby("label")["subject"].nunique()
        if len(subjects_per_class) != 2 or subjects_per_class.min() < 3:
            raise RuntimeError("At least 3 participants with both conditions are required")
        args.features_out.parent.mkdir(parents=True, exist_ok=True)
        frame.to_csv(args.features_out, index=False)
        feature_names = [column for column in frame.columns if column not in META_COLUMNS]
        X, y, groups = frame[feature_names], frame["label"].astype(int), frame["subject"]
        n_splits = min(5, groups.nunique())
        splits = grouped_splits(groups, n_splits)
        models = {
            "logistic_regression": Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler()), ("classifier", LogisticRegression(class_weight="balanced", max_iter=2000, random_state=args.seed))]),
            "random_forest": Pipeline([("imputer", SimpleImputer(strategy="median")), ("classifier", RandomForestClassifier(n_estimators=400, class_weight="balanced", random_state=args.seed, n_jobs=-1))]),
        }
        reports, figures, model_dir = Path("reports"), Path("reports/figures"), Path("models")
        reports.mkdir(exist_ok=True); figures.mkdir(parents=True, exist_ok=True); model_dir.mkdir(exist_ok=True)
        results = {}
        for name, model in models.items():
            print(f"Evaluating {name} with participant-grouped CV", flush=True)
            results[name], fitted = evaluate_model(name, model, X, y, groups, splits, reports, figures)
            joblib.dump({"pipeline": fitted, "feature_names": feature_names, "label_map": {0: "rest", 1: "mental_arithmetic"}}, model_dir / f"{name}.joblib")
            save_importance(fitted, feature_names, reports / f"{name}_feature_effects.csv", figures / f"{name}_feature_effects.png")
        metrics = {
            "dataset": "PhysioNet EEG During Mental Arithmetic Tasks v1.0.0",
            "n_subjects": int(groups.nunique()), "n_epochs": int(len(frame)),
            "rejected_epochs": int(sum(item["rejected_epochs"] for item in diagnostics)),
            "epoch_seconds": args.epoch_seconds, "overlap_seconds": args.overlap_seconds,
            "artifact_threshold_uv": args.max_abs_uv,
            "cross_validation": f"GroupKFold({n_splits}) by participant",
            "models": results,
        }
        (reports / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
        (reports / "recording_diagnostics.json").write_text(json.dumps(diagnostics, indent=2), encoding="utf-8")
        build_report(metrics, diagnostics, reports / "RESEARCH_REPORT.md")
        print(json.dumps(metrics, indent=2))
        print("Pipeline complete. Results are in data/processed, reports, and models.")
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
