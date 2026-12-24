"""Shared by the save fixture tests (test_save_fixtures*.py): the fixture and manifest helpers and the round trip check.

The tests are split over several files so that CI runs them in parallel shards: each loads the whole world in a fresh browser and
takes minutes, and one file of all of them ran past the 60-minute job limit. See test_save_fixtures.py for what is checked."""
import hashlib, json, re, time
from pathlib import Path
import pytest
import game

FX = Path(__file__).resolve().parent / 'fixtures' / 'saves'
DATA = json.loads((FX / 'manifest.json').read_text(encoding='utf-8'))
MANIFEST, SETS = DATA['fixtures'], DATA['slot_sets']
IDS = [e['id'] for e in MANIFEST]
TS = 'window.__TS'
CURRENT = 6
ENVELOPE = 5                                       # the version an exported file carries (exportGame), also for a version 6 life
LIVE_BUILD = '76ec825'                             # the build the live site runs (checked 2026-12-01)
LIVE_IDS = [i for i in IDS if i.split('-')[1] == LIVE_BUILD]
SLOTS_KEY = 'stockholm-life-slots-v1'
# what the game rewrites at start from live data, and what restoring a place changes; nothing else may differ
LIVE = ['temp', 'weather', 'wx']                   # the weather reading from Open-Meteo is applied at start (applyLiveWeather)
# in a station or a train the clock keeps running (M19): the hour moves on, the needs drain with it (needsTick), the saved place stamp holds
# the hour, and restoring the place logs the entry. Every other fixture is compared strictly.
STATION_TIME = ['hour', 'log', 'hunger', 'hygiene', 'fun', 'place']
RESTORE = {'station': STATION_TIME, 'train': STATION_TIME}
ONCE = "try {{ if (!sessionStorage.getItem('t')) {{ localStorage.setItem({k}, {v}); sessionStorage.setItem('t', 1) }} }} catch (e) {{}}"
# diff(a, b, skip): the paths of a whose value is missing or different in b, ignoring the top-level keys in skip
DIFF = """const diff = (a, b, skip) => { const out = [], same = (x, y) => JSON.stringify(x) === JSON.stringify(y);
  const walk = (x, y, p) => { if (x && typeof x === 'object' && y && typeof y === 'object' && Array.isArray(x) === Array.isArray(y)) {
      for (const k of Object.keys(x)) { if (p === '' && skip.includes(k)) continue; if (!(k in y)) out.push(p + k + ' MISSING'); else walk(x[k], y[k], p + k + '.') } }
    else if (!same(x, y)) out.push(p.slice(0, -1) + ': ' + String(JSON.stringify(x)).slice(0, 40) + ' -> ' + String(JSON.stringify(y)).slice(0, 40)) };
  walk(a, b, ''); return out };"""


def fixture(fid):
    e = next(e for e in MANIFEST if e['id'] == fid)
    raw = (FX / e['file']).read_text(encoding='utf-8')
    return e, raw, json.loads(raw)


def importable(fid):
    """A life the file import accepts (it must have started and have a position); a v3 life does not, and goes through load()."""
    g = fixture(fid)[2]
    return bool(g.get('flags', {}).get('started') and g.get('pos'))


IMPORTABLE = [i for i in IDS if importable(i)]


def envelope(fid):
    return min(fixture(fid)[0]['save_version'] or 4, ENVELOPE)


def slot_set(sid):
    e = next(e for e in SETS if e['id'] == sid)
    raw = (FX / e['file']).read_text(encoding='utf-8')
    return e, raw, json.loads(raw)


# an e-mail address, web address, file path or phone number
PERSONAL = r'https?://|[\w.+-]+@[\w-]+\.[a-z]{2,}|/home/|/Users/|[A-Za-z]:\\\\|\+\d[\d -]{8,}'


def hungry_skip(e, fx):
    """In a station or a train the clock runs on (M19), and while hunger is under 20 needsTick also lowers mood, 1.5 an hour."""
    return ['mood'] if e['place'] in RESTORE and fx.get('hunger', 100) < 20 else []


def check_hungry_mood(fx, mood, hunger):
    """The only mood change allowed then: a quarter of the hunger lost (1.5 and 6 an hour), under half a point."""
    assert abs((fx['mood'] - mood) - (fx['hunger'] - hunger) / 4) < 1e-6 and 0 <= fx['mood'] - mood < 0.5, (fx['mood'], fx['hunger'], mood, hunger)




# ---------- loading the save at start, saving and reloading, exporting and importing (one fresh browser per fixture) ----------
def reload(page):
    page.reload(wait_until='load')
    page.wait_for_function("() => !document.getElementById('loading')", timeout=180000)
    time.sleep(3)


def stored(page):
    return page.evaluate(f"() => {{ {TS}.save(); return JSON.parse(localStorage.getItem('{game.SAVE_KEY}')) }}")


def wait_for_place(page, place):
    js = {'station': "() => __T.CS.mode === 'station'", 'train': "() => __T.CS.mode === 'station'",  # a train save restores to the SL hall in Stockholm Central (the ride was removed)
          'interior': f"() => {TS}.W.inside()"}.get(place)
    if js:
        assert game.wait_for(page, js, 120), f'the {place} was not restored'
    else:
        assert page.evaluate(f"() => __T.CS.mode === null && !{TS}.W.inside()"), 'a street life did not start on the street'


def check_roundtrip(browser, fid):
    e, raw, fx = fixture(fid)
    skip = LIVE + RESTORE.get(e['place'], []) + hungry_skip(e, fx)
    ctx, page, err = game.new_page(browser, 1366, 768, hook=True, init_script=ONCE.format(k=json.dumps(e['storage_key']), v=json.dumps(raw)))
    try:
        game.boot(page)
        game.clear_overlays(page)
        # 1. it loads, as the current version, and the life is the same life
        assert not game.intro_shown(page), f'{fid}: the saved life was not loaded'
        assert page.evaluate(f"() => {TS}.S.v") == CURRENT
        wait_for_place(page, e['place'])
        s = page.evaluate(f"() => JSON.parse(JSON.stringify({TS}.S))")
        gone = page.evaluate(DIFF + "([a, b, skip]) => diff(a, b, skip)", [fx, s, skip + ['v']])
        assert gone == [], f'{fid}: loading changed the life: {gone}'
        if 'mood' in skip:
            now = page.evaluate(f"() => {{ {TS}.save(); return [{TS}.S.mood, {TS}.S.hunger] }}")
            check_hungry_mood(fx, *now)
        # 2. saving, reloading and saving again changes nothing (a station or train keeps its clock and log, by design)
        first = stored(page)
        lost = page.evaluate(DIFF + "([a, b, skip]) => diff(a, b, skip)", [fx, first, skip + ['v']])
        assert lost == [], f'{fid}: saving dropped or changed a field of the fixture: {lost}'
        reload(page)
        wait_for_place(page, e['place'])
        second = stored(page)
        unstable = page.evaluate(DIFF + "([a, b, skip]) => diff(a, b, skip)", [first, second, skip])
        assert unstable == [], f'{fid}: save, reload, save is not stable: {unstable}'
        # 3. exporting and importing: a saved life is accepted unchanged, and the imported life is the life after a reload
        r = page.evaluate(DIFF + """async ([g]) => { const T = window.__TS;
            const r = await T.importCheck(JSON.stringify({format: T.SAVE_FILE, v: 5, game: g, sha256: await T.saveHash(g)}));
            return r.err ? {err: r.err} : {again: diff(g, r.game, []).concat(diff(r.game, g, [])), applied: T.importApply(r.game)} }""", [second])
        assert 'err' not in r and r['again'] == [], f'{fid}: export then import changed the life: {r}'
        assert r['applied'] is None, f"{fid}: import was refused: {r['applied']}"
        reload(page)
        wait_for_place(page, e['place'])
        third = stored(page)
        changed = page.evaluate(DIFF + "([a, b, skip]) => diff(a, b, skip)", [second, third, skip])
        assert changed == [], f'{fid}: the imported life is not the exported one: {changed}'
        assert err.uncaught == [], err.uncaught
        assert err.local_failures() == []
    finally:
        ctx.close()
