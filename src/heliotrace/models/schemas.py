"""
Pure data model definitions for the HelioTrace simulation pipeline.

Design principles:
- All dataclasses are plain Python — zero Streamlit coupling.
- All inputs live in SimulationConfig; all outputs live in SimulationResults.
- This module is safely importable in test and non-Streamlit contexts.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

# ---------------------------------------------------------------------------
# Input models
# ---------------------------------------------------------------------------


@dataclass
class TargetConfig:
    """Heliographic configuration of the impact target."""

    name: str
    lon: float  # Stonyhurst longitude [deg]
    lat: float  # Stonyhurst latitude [deg]
    distance: float  # Radial distance from Sun [AU]


@dataclass
class GCSParams:
    """The five fixed geometrical GCS parameters set once in the sidebar."""

    lon_deg: float  # Stonyhurst longitude [deg]  range: [-180, 180]
    lat_deg: float  # Stonyhurst latitude [deg]   range: [-90, 90]
    tilt_deg: float  # Flux-rope tilt [deg]        range: [-90, 90]
    half_angle_deg: float  # GCS half-angle α [deg]      range: [0, 90]
    kappa: float  # Aspect ratio κ              range: [0.01, 0.99]


@dataclass
class SimulationConfig:
    """All user-controlled inputs for one simulation run."""

    event_str: str  # Human-readable event label for display, titles, and filenames (max 100 chars)
    target: TargetConfig

    # GCS uncertainty
    height_error: float  # ± measurement error on each height [R_sun]

    # DBM parameters
    w: float  # Ambient solar wind speed [km/s]

    # MoDBM parameters
    w_type: str  # 'slow' | 'fast'
    ssn: float  # Monthly smoothed total sunspot number

    # Shared drag parameters
    c_d: float  # Drag coefficient (dimensionless)

    # Optional overrides
    toa_datetime: datetime | None = None  # Expected arrival time; None → skip
    m_override_g: float | None = None  # CME mass override [g]; None → use Pluta formula
    v0_override_kms: float | None = (
        None  # Hard override for v₀ toward target [km/s]; None → geometry
    )


# ---------------------------------------------------------------------------
# Derived / output models
# ---------------------------------------------------------------------------


@dataclass
class DerivedGCSParams:
    """Parameters extracted from the GCS data table and the linear H-T fit."""

    r0_rsun: float  # Initial apex height (max of observed) [R_sun]
    t0: datetime  # Launch reference time (time of max observed height)
    alpha_deg: float  # Median half-angle [deg]
    kappa: float  # Median aspect ratio
    lon_deg: float  # Median Stonyhurst longitude [deg]
    lat_deg: float  # Median latitude [deg]
    tilt_deg: float  # Median tilt [deg]
    v_apex_kms: float  # Apex velocity from linear fit [km/s]
    v_apex_error_kms: float  # 1σ uncertainty on v_apex [km/s]
    fit_chi_squared: float  # χ² of the linear fit
    fit_slope: float  # Raw slope [R_sun/s] (needed for plot reconstruction)
    fit_intercept: float  # Raw intercept [R_sun] (needed for plot reconstruction)


@dataclass
class PropagationSeries:
    """Pre-sampled ODE solution arrays ready for Plotly — avoids storing raw scipy objects."""

    t_hours: list[float]  # Elapsed propagation time [h]
    r_rsun: list[float]  # CME distance from Sun [R_sun]
    v_kms: list[float]  # CME radial velocity [km/s]


@dataclass
class SimulationResults:
    """All outputs from one complete simulation run."""

    derived: DerivedGCSParams
    projection_ratio: float
    v0_kms: float
    target_hit: bool
    r0_target_rsun: float | None  # Start radius toward target: apex height × ratio [R_sun]

    # DBM
    dbm_series: PropagationSeries | None
    elapsed_time_DBM_h: float | None  # Transit time [h]
    velocity_arrival_DBM_kms: float | None  # Impact speed [km/s]
    arrival_time_DBM: datetime | None

    # MoDBM
    modbm_series: PropagationSeries | None
    elapsed_time_MODBM_h: float | None
    velocity_arrival_MODBM_kms: float | None
    arrival_time_MODBM: datetime | None
