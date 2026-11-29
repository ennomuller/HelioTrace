"""
Target selection for the sidebar.

The target is resolved from the *current* selection on every script run, so the
simulated target can never lag behind what the user sees:

- Planets are computed locally and instantly.
- Spacecraft need a JPL Horizons request, triggered by a button. Its result is stored
  together with the selection it belongs to and ignored as soon as that changes.
- Custom targets use the entered coordinates directly.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Any

import streamlit as st

from heliotrace.config import PLANET_TARGETS, SATELLITE_TARGETS, TARGET_CATEGORIES
from heliotrace.i18n import t
from heliotrace.models.schemas import TargetConfig
from heliotrace.physics.ephemeris import EphemerisError, get_target_coordinates

#: Last spacecraft lookup. Not a widget key: Streamlit discards the state of widgets
#: that are not rendered, which used to reset computed positions to 1 AU.
_KEY_LOOKUP = "target_spacecraft_lookup"

EXAMPLE_TARGET_STATE: dict[str, Any] = {
    "sb_target_category": "Planet",
    "sb_target_body": "Earth",
    "sb_target_datetime": datetime(2023, 10, 28, 12, 0),
}

_WIDGET_DEFAULTS: dict[str, Any] = {
    **EXAMPLE_TARGET_STATE,
    "sb_custom_name": "Custom",
    "sb_custom_lon": 0.0,
    "sb_custom_lat": 0.0,
    "sb_custom_dist": 1.0,
}


@st.cache_data(ttl=3600, show_spinner=False)
def _cached_target_coordinates(
    body: str, obstime: datetime, is_planet: bool
) -> tuple[float, float, float]:
    """Cache ephemeris lookups for an hour (spacecraft lookups hit the network)."""
    lon, lat, dist = get_target_coordinates(body, obstime, is_planet)
    return float(lon), float(lat), float(dist)


def _body_options(category: str) -> list[str]:
    return SATELLITE_TARGETS if category == "Spacecraft" else PLANET_TARGETS


def init_target_state() -> None:
    """Set defaults and keep the state of inputs that are currently not rendered."""
    for key, default in _WIDGET_DEFAULTS.items():
        # Re-assigning marks the key as used, so hidden inputs keep their value.
        st.session_state[key] = st.session_state.get(key, default)

    options = _body_options(st.session_state["sb_target_category"])
    if st.session_state["sb_target_body"] not in options:
        st.session_state["sb_target_body"] = options[0]


def resolve_target() -> tuple[TargetConfig | None, str | None]:
    """
    Resolve the current selection.

    :return: ``(target, error)``. ``target`` is ``None`` while the position is unknown;
             ``error`` is set if looking it up failed.
    """
    state = st.session_state
    category = state["sb_target_category"]

    if category == "Custom":
        return (
            TargetConfig(
                name=state["sb_custom_name"].strip() or "Custom",
                lon=float(state["sb_custom_lon"]),
                lat=float(state["sb_custom_lat"]),
                distance=float(state["sb_custom_dist"]),
            ),
            None,
        )

    body, obstime = state["sb_target_body"], state["sb_target_datetime"]
    if obstime is None:
        return None, None

    if category == "Planet":
        try:
            lon, lat, dist = _cached_target_coordinates(body, obstime, True)
        except EphemerisError as exc:
            return None, str(exc)
        return TargetConfig(name=body, lon=lon, lat=lat, distance=dist), None

    lookup = state.get(_KEY_LOOKUP)
    if lookup is None or lookup["selection"] != (body, obstime):
        return None, None
    return lookup["target"], lookup["error"]


def _look_up_spacecraft() -> None:
    """Button callback: fetch the selected spacecraft position from JPL Horizons."""
    body = st.session_state["sb_target_body"]
    obstime = st.session_state["sb_target_datetime"]
    target, error = None, None
    try:
        lon, lat, dist = _cached_target_coordinates(body, obstime, False)
        target = TargetConfig(name=body, lon=lon, lat=lat, distance=dist)
    except EphemerisError as exc:
        error = str(exc)
    st.session_state[_KEY_LOOKUP] = {
        "selection": (body, obstime),
        "target": target,
        "error": error,
    }


def render_target_inputs(
    target: TargetConfig | None, error: str | None, on_change: Callable[[], None]
) -> None:
    """
    Render the target widgets and the resolved position.

    :param target:    Resolved target from :func:`resolve_target`.
    :param error:     Lookup error from :func:`resolve_target`.
    :param on_change: Called whenever the user changes the selection.
    """
    category_labels = {
        "Planet": t("sidebar.cat_planet"),
        "Spacecraft": t("sidebar.cat_spacecraft"),
        "Custom": t("sidebar.cat_custom"),
    }
    category = st.selectbox(
        t("sidebar.target_category"),
        options=TARGET_CATEGORIES,
        format_func=lambda option: category_labels.get(str(option), str(option)),
        key="sb_target_category",
        on_change=on_change,
    )

    if category == "Custom":
        _render_custom_inputs(on_change)
    else:
        st.selectbox(
            t("sidebar.target_body"),
            options=_body_options(str(category)),
            key="sb_target_body",
            on_change=on_change,
        )
        obstime = st.datetime_input(
            t("sidebar.target_datetime"), key="sb_target_datetime", on_change=on_change
        )
        if category == "Spacecraft":
            st.button(
                t("sidebar.calculate_position"),
                help=t("sidebar.calculate_position_help"),
                key="sb_calculate_position",
                use_container_width=True,
                disabled=obstime is None,
                on_click=_look_up_spacecraft,
            )

    if target is not None:
        st.markdown(
            t(
                "sidebar.target_caption",
                name=target.name,
                lon=target.lon,
                lat=target.lat,
                dist=target.distance,
            )
        )
    else:
        if error:
            st.error(error)
        st.warning(t("sidebar.target_unresolved"))


def _render_custom_inputs(on_change: Callable[[], None]) -> None:
    st.text_input(t("sidebar.target_name"), key="sb_custom_name", on_change=on_change)
    col_lon, col_lat = st.columns(2)
    col_lon.number_input(
        t("sidebar.target_lon"),
        min_value=-180.0,
        max_value=180.0,
        step=0.5,
        format="%.1f",
        key="sb_custom_lon",
        on_change=on_change,
    )
    col_lat.number_input(
        t("sidebar.target_lat"),
        min_value=-90.0,
        max_value=90.0,
        step=0.5,
        format="%.1f",
        key="sb_custom_lat",
        on_change=on_change,
    )
    st.number_input(
        t("sidebar.target_dist"),
        min_value=0.01,
        max_value=5.0,
        step=0.01,
        format="%.3f",
        key="sb_custom_dist",
        on_change=on_change,
    )
