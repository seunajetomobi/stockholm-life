"""Save fixtures of the live build: the two-slot set, and the game's own clock setting.
See test_save_fixtures.py for what the fixtures are and what is checked; the helpers are in fixture_common.py."""
import json, time
import pytest
import game
from fixture_common import *  # noqa: F401,F403 (the helpers and constants of the save fixture tests)


# ---------- the live build's saves: two slots, and the game's own clock setting ----------
@pytest.mark.browser
@pytest.mark.hook
@pytest.mark.parametrize('sid', [e['id'] for e in SETS])
def test_two_slot_set_loads_and_switches_both_ways(browser, sid):
    e, _, store = slot_set(sid)
    lives = {1: json.loads(store[game.SAVE_KEY]), 2: json.loads(store[game.SAVE_KEY + '-slot-2'])}
    key = {1: game.SAVE_KEY, 2: game.SAVE_KEY + '-slot-2'}
    used, other = e['active'], 3 - e['active']
    seed = "try { if (!sessionStorage.getItem('t')) { for (const [k, v] of Object.entries(%s)) localStorage.setItem(k, v); sessionStorage.setItem('t', 1) } } catch (e) {}" % json.dumps(store)
    ctx, page, err = game.new_page(browser, 1366, 768, hook=True, init_script=seed)
    raw = lambda k: page.evaluate('(k) => localStorage.getItem(k)', k)
    differs = lambda a, b: page.evaluate(DIFF + "([a, b, skip]) => diff(a, b, skip)", [a, b, LIVE])

    def in_slot(n):
        game.clear_overlays(page)
        assert not game.intro_shown(page), f'slot {n}: the saved life was not loaded'
        assert page.evaluate(f"() => {TS}.SV.mode") == 'active'
        wait_for_place(page, 'street')
        s = page.evaluate(f"() => JSON.parse(JSON.stringify({TS}.S))")
        assert differs(lives[n], s) == [], f'slot {n}: loading changed the life'
        page.evaluate(f"() => {TS}.save()")
        assert differs(lives[n], json.loads(raw(key[n]))) == [], f'slot {n}: saving dropped or changed a field'
        index = json.loads(raw(SLOTS_KEY))
        assert index['active'] == n, index
        want = json.loads(store[SLOTS_KEY])['slots']
        assert [(m['id'], m['name'], m['day'], m.get('label')) for m in index['slots']] == [(m['id'], m['name'], m['day'], m.get('label')) for m in want], index

    def switch(n):
        with page.expect_navigation(timeout=120000):
            assert page.evaluate(f"(n) => {TS}.slotSwitch(n)", n) is None, f'switching to slot {n} was refused'
        page.wait_for_function("() => !document.getElementById('loading')", timeout=180000)
        time.sleep(3)

    try:
        game.boot(page)
        assert raw(key[other]) == store[key[other]], 'the life not in use changed at start'
        in_slot(used)
        assert raw(key[other]) == store[key[other]], 'saving touched the other slot'
        for n in (other, used):
            switch(n)
            in_slot(n)
        assert err.uncaught == [], err.uncaught
        assert err.local_failures() == []
    finally:
        ctx.close()


# What a player of the live site has: no clock setting of their own. The test harness otherwise sets the game clock.
OWN_CLOCK = "try { localStorage.removeItem('stockholmsliv-realtime') } catch (e) {}"


@pytest.mark.browser
@pytest.mark.hook
@pytest.mark.parametrize('fid', LIVE_IDS)
def test_live_life_keeps_its_day_and_hour_with_the_games_own_clock_setting(browser, fid):
    """The live build runs on the game clock only. Updating the game must not move a player's life to another day or hour."""
    e, raw, fx = fixture(fid)
    ctx, page, err = game.new_page(browser, 1366, 768, hook=True, init_script=ONCE.format(k=json.dumps(e['storage_key']), v=json.dumps(raw)) + ';' + OWN_CLOCK)
    try:
        game.boot(page)
        game.clear_overlays(page)
        assert not game.intro_shown(page), f'{fid}: the saved life was not loaded'
        wait_for_place(page, e['place'])
        s = page.evaluate(f"() => JSON.parse(JSON.stringify({TS}.S))")
        hungry = hungry_skip(e, fx)
        gone = page.evaluate(DIFF + "([a, b, skip]) => diff(a, b, skip)", [fx, s, LIVE + RESTORE.get(e['place'], []) + hungry + ['v']])
        assert gone == [], f'{fid}: loading changed the life: {gone}'
        if hungry:
            check_hungry_mood(fx, s['mood'], s['hunger'])
        if e['place'] in RESTORE:                    # station time runs on (M19), by minutes, not to another time of day
            assert 0 <= s['hour'] - fx['hour'] < 0.5, f"{fid}: saved at {fx['hour']}, loaded at {s['hour']}"
        assert err.uncaught == [], err.uncaught
    finally:
        ctx.close()
