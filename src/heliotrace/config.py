"""
Application-level configuration: event presets and default GCS table rows.

This is the single source of truth for static data.  Add new preset events here.
"""

from __future__ import annotations

from datetime import datetime

# ---------------------------------------------------------------------------
# Session-state key constants — shared across UI and tests
# ---------------------------------------------------------------------------
KEY_SIM_RESULTS: str = "simulation_results"
KEY_SIM_CONFIG: str = "simulation_config"
KEY_SIM_INPUTS: str = "simulation_inputs"

# ---------------------------------------------------------------------------
# Target Catalogs
# ---------------------------------------------------------------------------
PLANET_TARGETS = ["Mercury", "Venus", "Earth", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune"]

SATELLITE_TARGETS = [
    "STEREO-A",
    "STEREO-B",
    "Parker Solar Probe",
    "Solar Orbiter",
    "SOHO",
    "ACE",
    "BepiColombo",
]

TARGET_CATEGORIES = ["Planet", "Spacecraft", "Custom"]

# We keep TARGET_PRESETS for backwards compatibility or default testing states
TARGET_PRESETS: dict[str, dict[str, float] | None] = {
    "Earth": {"lon": 0.0, "lat": 0.0, "distance": 1.0},
    "Custom": None,
}

# ---------------------------------------------------------------------------
# Default GCS rows loaded into the data editor on first visit
# ---------------------------------------------------------------------------

# Compact observation rows for the sidebar table (time + height only)
DEFAULT_OBS_ROWS: list[dict] = [
    {"datetime": datetime(2023, 10, 28, 14, 0), "height": 10.0},
    {"datetime": datetime(2023, 10, 28, 14, 30), "height": 12.1},
    {"datetime": datetime(2023, 10, 28, 15, 0), "height": 14.0},
]

# Full 7-column rows (kept for tests and legacy compatibility)
DEFAULT_GCS_ROWS: list[dict] = [
    {
        "datetime": datetime(2023, 10, 28, 14, 0),
        "lon": 5.5,
        "lat": -20.1,
        "tilt": -7.5,
        "half_angle": 30.0,
        "height": 10.0,
        "kappa": 0.42,
    },
    {
        "datetime": datetime(2023, 10, 28, 14, 30),
        "lon": 5.5,
        "lat": -20.1,
        "tilt": -7.5,
        "half_angle": 30.0,
        "height": 12.1,
        "kappa": 0.42,
    },
    {
        "datetime": datetime(2023, 10, 28, 15, 0),
        "lon": 5.5,
        "lat": -20.1,
        "tilt": -7.5,
        "half_angle": 30.0,
        "height": 14.0,
        "kappa": 0.42,
    },
]
