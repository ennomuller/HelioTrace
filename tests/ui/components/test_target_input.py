"""
Tests for target selection: the simulated target must always be the selected one.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import pytest
from streamlit.testing.v1 import AppTest

from heliotrace.config import KEY_SIM_CONFIG, SATELLITE_TARGETS
from heliotrace.locale import de, en
from heliotrace.physics.ephemeris import EphemerisError

_PAGE = Path(__file__).resolve().parents[3] / "pages" / "01_Propagation_Simulator.py"
_LOOKUP = "heliotrace.ui.components.target_input.get_target_coordinates"

_POSITIONS = {
    "Earth": (0.0, 4.8, 0.994),
    "Venus": (10.0, -0.4, 0.720),
    "Mars": (-5.0, -3.6, 1.563),
    "Neptune": (-38.5, 5.9, 29.9),
    "STEREO-A": (5.5, 4.2, 0.964),
}


def _fake_lookup(body: str, obstime: datetime, is_planet: bool) -> tuple[float, float, float]:
    if body == "ACE":
        raise EphemerisError("lookup failed")
    lon, lat, dist = _POSITIONS[body]
    return lon + (obstime.day - 28), lat, dist


@pytest.fixture
def app():
    """The simulator page with the example event loaded and ephemerides mocked."""
    import streamlit as st

    st.cache_data.clear()
    with patch(_LOOKUP, side_effect=_fake_lookup):
        at = AppTest.from_file(str(_PAGE), default_timeout=120).run()
        at.button(key="sb_fill_example_button").click().run()
        yield at
    st.cache_data.clear()


def _run(at: AppTest) -> None:
    at.button(key="sb_run_button").click().run()


def _simulated(at: AppTest) -> tuple[str, float]:
    target = at.session_state[KEY_SIM_CONFIG].target
    return target.name, target.distance


def _warnings(at: AppTest) -> list[str]:
    return [w.value for w in at.warning]


def test_example_targets_earth_without_warnings(app: AppTest) -> None:
    assert _warnings(app) == []
    _run(app)
    assert _simulated(app) == ("Earth", 0.994)


@pytest.mark.parametrize("planet", ["Venus", "Mars"])
def test_selected_planet_is_simulated_without_extra_click(app: AppTest, planet: str) -> None:
    app.selectbox(key="sb_target_body").set_value(planet).run()
    _run(app)
    assert _simulated(app) == (planet, _POSITIONS[planet][2])


def test_changing_the_date_moves_the_planet(app: AppTest) -> None:
    app.selectbox(key="sb_target_body").set_value("Venus").run()
    app.datetime_input(key="sb_target_datetime").set_value(datetime(2023, 10, 30, 12)).run()
    _run(app)
    assert app.session_state[KEY_SIM_CONFIG].target.lon == pytest.approx(12.0)


def test_planet_survives_custom_detour_and_repeated_runs(app: AppTest) -> None:
    app.selectbox(key="sb_target_category").set_value("Custom").run()
    app.selectbox(key="sb_target_category").set_value("Planet").run()
    app.selectbox(key="sb_target_body").set_value("Venus").run()
    for _ in range(4):
        _run(app)
        assert _simulated(app) == ("Venus", 0.720)


def test_custom_detour_keeps_date_and_custom_values(app: AppTest) -> None:
    date = datetime(2021, 10, 28, 12)
    app.datetime_input(key="sb_target_datetime").set_value(date).run()
    app.selectbox(key="sb_target_category").set_value("Custom").run()
    app.number_input(key="sb_custom_lon").set_value(40.0).run()
    app.selectbox(key="sb_target_category").set_value("Planet").run()
    app.run()
    assert app.session_state["sb_target_datetime"] == date
    app.selectbox(key="sb_target_category").set_value("Custom").run()
    assert app.number_input(key="sb_custom_lon").value == 40.0


def test_distant_planet_then_custom_does_not_crash(app: AppTest) -> None:
    app.selectbox(key="sb_target_body").set_value("Neptune").run()
    app.selectbox(key="sb_target_category").set_value("Custom").run()
    assert not app.exception


def test_custom_values_are_simulated(app: AppTest) -> None:
    app.selectbox(key="sb_target_category").set_value("Custom").run()
    app.text_input(key="sb_custom_name").set_value("Probe X").run()
    app.number_input(key="sb_custom_dist").set_value(0.5).run()
    _run(app)
    assert _simulated(app) == ("Probe X", 0.5)


def test_spacecraft_blocks_run_until_position_is_calculated(app: AppTest) -> None:
    app.selectbox(key="sb_target_category").set_value("Spacecraft").run()
    assert app.button(key="sb_run_button").disabled
    assert en.EN["sidebar.target_unresolved"] in _warnings(app)

    app.button(key="sb_calculate_position").click().run()
    assert not app.button(key="sb_run_button").disabled
    _run(app)
    assert _simulated(app) == ("STEREO-A", 0.964)


def test_changing_spacecraft_date_requires_recalculation(app: AppTest) -> None:
    app.selectbox(key="sb_target_category").set_value("Spacecraft").run()
    app.button(key="sb_calculate_position").click().run()
    app.datetime_input(key="sb_target_datetime").set_value(datetime(2023, 10, 29, 12)).run()
    assert app.button(key="sb_run_button").disabled


def test_failed_lookup_blocks_run_and_shows_error(app: AppTest) -> None:
    app.selectbox(key="sb_target_category").set_value("Spacecraft").run()
    app.selectbox(key="sb_target_body").set_value("ACE").run()
    app.button(key="sb_calculate_position").click().run()
    assert app.button(key="sb_run_button").disabled
    assert any("lookup failed" in e.value for e in app.error)
    assert not any("HIT" in s.value for s in app.success)


def test_outdated_results_are_flagged_until_rerun(app: AppTest) -> None:
    stale = en.EN["page.sim.results_stale"]
    _run(app)
    assert stale not in _warnings(app)
    app.selectbox(key="sb_target_body").set_value("Venus").run()
    assert stale in _warnings(app)
    _run(app)
    assert stale not in _warnings(app)


def test_target_messages_are_translated() -> None:
    for key in ("sidebar.target_unresolved", "page.sim.results_stale"):
        assert en.EN[key] != de.DE[key]


def test_ace_uses_unambiguous_horizons_id() -> None:
    from heliotrace.physics.ephemeris import HORIZONS_IDS

    assert "ACE" in SATELLITE_TARGETS
    assert HORIZONS_IDS["ACE"] == "-92"
