# EEG Cognitive Load Classification — Run Report

This report contains real outputs from a foundational workload-classification prototype. Rest versus mental arithmetic is not equivalent to Arabic reading comprehension.

- Dataset: PhysioNet EEG During Mental Arithmetic Tasks v1.0.0
- Participants: 10
- Accepted epochs: 1143
- Rejected epochs: 51
- Validation: GroupKFold(5) by participant

## Model comparison

| Model | Accuracy | Balanced accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|---:|---:|
| logistic_regression | 0.5871 | 0.6220 | 0.3442 | 0.6931 | 0.4600 | 0.6080 |
| random_forest | 0.6780 | 0.5840 | 0.3725 | 0.3931 | 0.3826 | 0.6602 |

## Signal verification

Files contained 20 EEG channels sampled at 500.0 Hz. MNE stores EEG internally in volts; epochs and amplitude rejection used microvolts.

## Limitations

Epochs within a participant are correlated; grouped folds prevent participant leakage but do not make epochs independent. The conditions differ in task, time, and recording duration, and artifact handling is a simple amplitude threshold. Results are condition classification, not a direct measure of cognition, language comprehension, or clinical state.

## Future direction

The intended next phase is Multimodal EEG-Based Neuroadaptive Arabic AI for cognitive load and language comprehension, using a new ethically approved within-participant Arabic reading experiment.
