from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.download_physionet import parse_edf_filename
from src.run_pipeline import grouped_splits, make_epochs, relative_band_features


def test_dataset_filename_parsing():
    assert parse_edf_filename("Subject00_1.edf") == ("Subject00", 0)
    assert parse_edf_filename("Subject35_2.edf") == ("Subject35", 1)
    with pytest.raises(ValueError):
        parse_edf_filename("Subject36_1.edf")
    with pytest.raises(ValueError):
        parse_edf_filename("patient00_1.edf")


def test_epoch_generation_with_overlap():
    data = np.arange(2 * 1000).reshape(2, 1000)
    epochs = make_epochs(data, sfreq=100, epoch_seconds=4, overlap_seconds=2)
    assert epochs.shape == (4, 2, 400)
    np.testing.assert_array_equal(epochs[1], data[:, 200:600])


def test_feature_extraction_detects_theta():
    sfreq = 128.0
    time = np.arange(0, 4, 1 / sfreq)
    epoch = np.vstack([np.sin(2 * np.pi * 6 * time), np.sin(2 * np.pi * 6 * time)]) * 10
    features = relative_band_features(epoch, sfreq)
    assert features["theta_relative_mean"] > 0.9
    assert features["theta_relative_mean"] > features["alpha_relative_mean"]
    assert features["signal_rms_uv"] == pytest.approx(10 / np.sqrt(2), rel=0.02)


def test_grouped_splits_have_no_participant_leakage():
    groups = pd.Series(np.repeat(["S0", "S1", "S2", "S3"], 4))
    for train, test in grouped_splits(groups, n_splits=4):
        assert set(groups.iloc[train]).isdisjoint(set(groups.iloc[test]))
