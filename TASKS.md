# Implementation checklist

- [x] Inspect every starter file
- [x] Initialize Git and create baseline backup commit (`fc7ca3d`)
- [x] Create Python virtual environment and install dependencies
- [x] Validate official PhysioNet RECORDS manifest and EDF naming (72 EDFs)
- [x] Download three participants and run smoke pipeline
- [x] Implement EEG inspection, preprocessing, epoching, rejection, and features
- [x] Implement participant-grouped Logistic Regression and Random Forest evaluation
- [x] Save features, metrics, reports, matrices, effects, and trained models
- [x] Add unit tests for filenames, epochs, features, and grouped splits
- [x] Run unit tests (4 passed)
- [x] Download and run ten-participant validation (20 EDF files)
- [x] Generate and inspect real research report
- [x] Finish macOS README and next-phase Arabic study protocol
- [x] Record final verified results and limitations

## Verified ten-participant result

- 1,143 accepted epochs; 51 rejected
- 853 rest epochs; 290 mental-arithmetic epochs
- Logistic Regression: accuracy 0.5871, balanced accuracy 0.6220, F1 0.4600, ROC-AUC 0.6080
- Random Forest: accuracy 0.6780, balanced accuracy 0.5840, F1 0.3826, ROC-AUC 0.6602
- Final test run: 4 passed
