"""Frozen public analysis configuration for schema 0.1."""

from __future__ import annotations

SCHEMA_VERSION = "0.1"

BANDS_HZ = {
    "bass": (20.0, 250.0),
    "low_mid": (250.0, 500.0),
    "mid": (500.0, 2000.0),
    "upper_mid": (2000.0, 4000.0),
    "treble": (4000.0, 7500.0),
    "air": (7500.0, 11025.0),
}

DEFAULT_CONFIG = {
    "schema_version": SCHEMA_VERSION,
    "sample_rate": 22050,
    "timeline_hz": 50.0,
    "hop_length": 441,
    "fft_size": 1024,
    "mel_bins": 64,
    "rolloff_fraction": 0.85,
    "onset_refractory_seconds": 0.18,
    "tempo_min_bpm": 60.0,
    "tempo_max_bpm": 200.0,
    "beats_per_bar": 4,
    "normalization": {
        "method": "robust_percentile",
        "lower_percentile": 5.0,
        "upper_percentile": 95.0,
        "clamp": [0.0, 1.0],
        "constant_series_value": 0.0,
        "degenerate_relative_span": 0.10,
    },
    "sectioning": {
        "minimum_bars": 2,
        "boundary_mad_multiplier": 1.5,
        "repeat_cosine_distance": 0.18,
    },
}

FRAME_ARRAYS = [
    "timestamps",
    "mel",
    "chroma",
    "rms",
    "db_rms",
    "peak",
    "energy_norm",
    "energy_slope",
    "bands",
    "centroid_hz",
    "bandwidth_hz",
    "rolloff_hz",
    "flatness",
    "spectral_flux",
    "onset_strength",
    "onset_event",
    "chroma_change",
    "harmonic_energy",
    "percussive_energy",
    "harmonic_ratio",
    "percussive_ratio",
    "left_rms",
    "right_rms",
    "pan",
    "mid_energy",
    "side_energy",
    "stereo_width",
]
