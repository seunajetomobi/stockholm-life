"""Save fixtures from the live build (76ec825): load at start, save and reload, export and import.
See test_save_fixtures.py for what the fixtures are and what is checked; the helpers are in fixture_common.py."""
import json, time
import pytest
import game
from fixture_common import *  # noqa: F401,F403 (the helpers and constants of the save fixture tests)


@pytest.mark.browser
@pytest.mark.hook
@pytest.mark.parametrize('fid', LIVE_IDS)
def test_fixture_loads_saves_reloads_and_round_trips(browser, fid):
    check_roundtrip(browser, fid)
