"""Save compatibility fixtures (quality strategy A7, task save-fixtures): saves written by earlier builds still load and migrate.

The fixtures in tests/fixtures/saves/ are real saves: written by the game at named commits (55c196b; 870fe30, live until
2026-11-22; 3eb5711; 76ec825, the live site, checked 2026-12-01; life and actions through its UI, place entry and the save trigger
through test hooks; one two-slot set from 76ec825), with the provenance and a hash of each file in manifest.json (see tests/fixtures/saves/README.md). The one
exception is v3-legacy, written by hand and labelled synthetic: no build in the history ever wrote the v3 key.

What is checked, for every fixture the current build can import (a v3 life has no `flags.started`, so it goes through load() only):
  - migration keeps every key and value (only `v` changes, to 6), adds only `bills` and `t0`, drops nothing, and is idempotent
    (a version 6 life keeps its version and t0 and gains only `bills`);
  - the file checks of an import: a bad hash, an unsupported or missing version and a bad format are refused;
  - loading the save at start: no intro, version 6, no uncaught error, the same values apart from the live weather and, in a station
    or a train, the station time (the hour, the needs that drain with it, the place stamp) and the log line of the entry (M19), and the
    place comes back;
  - saving writes every field of the fixture (nothing dropped), and saving and reloading is stable, and exporting then importing a life gives the same life;
  - the two-slot set: the slot in use loads, the other life stays as stored, switching both ways keeps both lives and the slot's name;
  - the live build's lives with the game's own clock setting (what a player has): the saved day and hour are still there.
Run on another index.html with SL_INDEX_HTML=<file> for a negative control (tests/fixtures/saves/README.md lists the mutations)."""
import hashlib, json, re, time
import pytest
import game
from fixture_common import *  # noqa: F401,F403 (the helpers and constants of the save fixture tests)


# ---------- the fixture files themselves (no browser) ----------
def test_manifest_matches_the_files():
    listed = {e['file'] for e in MANIFEST}
    on_disk = {p.name for p in FX.glob('*.json')} - {'manifest.json'}
    assert listed == on_disk, f'manifest and folder differ: {sorted(listed ^ on_disk)}'
    for e in MANIFEST:
        raw = (FX / e['file']).read_text(encoding='utf-8')
        assert hashlib.sha256(raw.encode('utf-8')).hexdigest() == e['sha256'], f"{e['file']} was changed after it was recorded"
        assert len(raw.encode('utf-8')) == e['bytes'] and len(json.loads(raw)) == e['keys'], e['file']
        assert json.loads(raw).get('v') == e['save_version'], e['file']
        common = ('id', 'file', 'storage_key', 'save_version', 'sha256', 'bytes', 'keys', 'name', 'place', 'authenticity', 'generator')
        if e['authenticity'] == 'synthetic':
            assert all(k in e for k in common + ('source',)), e['id']
            assert e['id'].startswith('v3-') and e['storage_key'] == 'stockholm-life-v3', e['id']
        else:
            assert all(k in e for k in common + ('source_commit', 'source_date', 'generator_commit', 'actions')), e['id']
            assert e['authenticity'].startswith('authentic'), e['id']
            assert re.fullmatch(r'[0-9a-f]{40}', e['source_commit']) and re.fullmatch(r'\d{4}-\d\d-\d\d', e['source_date']), e['id']
            assert re.fullmatch(r'[0-9a-f]{40}', e['generator_commit']), e['id']
            assert e['source_commit'].startswith(e['id'].split('-')[1]), f"{e['id']} is not named after its source commit"


def test_manifest_matches_the_slot_sets():
    listed = {e['file'] for e in SETS}
    on_disk = {'slots/' + p.name for p in (FX / 'slots').glob('*.json')}
    assert listed == on_disk, f'manifest and folder differ: {sorted(listed ^ on_disk)}'
    for e in SETS:
        _, raw, store = slot_set(e['id'])
        assert hashlib.sha256(raw.encode('utf-8')).hexdigest() == e['sha256'], f"{e['file']} was changed after it was recorded"
        assert len(raw.encode('utf-8')) == e['bytes'] and sorted(store) == e['storage_keys'], e['file']
        assert all(k in e for k in ('active', 'save_version', 'name', 'authenticity', 'source_commit', 'source_date', 'generator', 'generator_commit', 'actions')), e['id']
        assert e['authenticity'].startswith('authentic'), e['id']
        assert re.fullmatch(r'[0-9a-f]{40}', e['source_commit']) and re.fullmatch(r'[0-9a-f]{40}', e['generator_commit']), e['id']
        assert e['source_commit'].startswith(e['id'].split('-')[1]), f"{e['id']} is not named after its source commit"
        index = json.loads(store[SLOTS_KEY])
        assert index['active'] == e['active'] and [m['id'] for m in index['slots']] == [1, 2], index
        assert [json.loads(store[k])['v'] for k in store if k != SLOTS_KEY] == [e['save_version']] * 2, e['id']


def test_readme_lists_every_fixture():
    """The provenance table in the README must name every hash and source commit of the manifest."""
    readme = (FX / 'README.md').read_text(encoding='utf-8')
    for e in MANIFEST + SETS:
        assert e['file'] in readme and e['sha256'] in readme, f"README does not list {e['file']} with its hash"
        assert e.get('source_commit', '(none: written by hand)') in readme, f"README does not list the source commit of {e['id']}"


def test_fixtures_cover_every_save_version_and_place():
    assert {e['save_version'] for e in MANIFEST} == {None, 4, 5, 6}, 'a save version has no fixture'
    builds = {e['source_commit'][:7] for e in MANIFEST if e['authenticity'] != 'synthetic'}
    assert {'55c196b', '870fe30', '3eb5711', LIVE_BUILD} <= builds, builds
    for v in (5, 6):
        assert {e['place'] for e in MANIFEST if e['save_version'] == v} == {'street', 'station', 'train', 'interior'}, v
    assert any(e['source_commit'].startswith(LIVE_BUILD) and e['save_version'] == 6 for e in SETS), 'no two-slot set from the live build'


def test_fixtures_hold_no_personal_data():
    """Synthetic lives named "Fixture Anna" (v3-legacy: "Old"). No e-mail address, web address, file path or phone number."""
    for e in MANIFEST:
        raw = (FX / e['file']).read_text(encoding='utf-8')
        assert e['name'] in ('Fixture Anna', 'Old') and json.loads(raw)['name'] == e['name'], e['id']
        assert not re.search(PERSONAL, raw), e['id']
    for e in SETS:
        _, raw, store = slot_set(e['id'])
        assert not re.search(PERSONAL, raw), e['id']
        assert [json.loads(store[k])['name'] for k in store if k != SLOTS_KEY] == ['Fixture Anna'] * 2, e['id']
        assert all(m['name'] == 'Fixture Anna' and m.get('label', 'Fixture slot two') == 'Fixture slot two' for m in json.loads(store[SLOTS_KEY])['slots']), e['id']


# ---------- migration and import, on the current build (one page, every fixture) ----------
@pytest.fixture(scope='module')
def lab(browser):
    """A running game with the test hook, used to call the game's own importCheck on every fixture."""
    ctx, page, err = game.new_page(browser, 1366, 768, hook=True)
    game.boot(page)
    yield page
    ctx.close()
    assert err.uncaught == []


MIGRATE = DIFF + """async ([fixtures]) => { const T = window.__TS, out = {};
  const env = async (g, v) => JSON.stringify({format: T.SAVE_FILE, v, game: g, sha256: await T.saveHash(g)});
  for (const [id, g, v] of fixtures) { const r1 = await T.importCheck(await env(g, v));
    if (r1.err) { out[id] = {err: r1.err}; continue }
    const r2 = await T.importCheck(await env(r1.game, 5));
    out[id] = {v: r1.game.v, changed: diff(g, r1.game, []), added: Object.keys(r1.game).filter(k => !(k in g)), dropped: Object.keys(g).filter(k => !(k in r1.game)),
               again: r2.err || diff(r1.game, r2.game, []).concat(diff(r2.game, r1.game, [])) } }
  return out }"""


@pytest.mark.browser
@pytest.mark.hook
def test_migration_keeps_the_life_and_is_idempotent(lab):
    r = lab.evaluate(MIGRATE, [[[i, fixture(i)[2], envelope(i)] for i in IMPORTABLE]])
    for fid in IMPORTABLE:
        version = fixture(fid)[0]['save_version'] or 4
        old = version < CURRENT
        want_changed = [f"v: {version} -> {CURRENT}"] if old else []
        got = r[fid]
        assert 'err' not in got, f'{fid} was refused: {got}'
        assert got['v'] == CURRENT, f"{fid}: version {got['v']}"
        assert got['changed'] == want_changed, f"{fid}: migration changed {got['changed']}"
        assert got['dropped'] == [], f"{fid}: migration dropped {got['dropped']}"
        # the fields a saved life may lack: bills (v4; a version 6 life that never reloaded has none either), t0 (v6, the real start of the life)
        assert got['added'] == (['bills', 't0'] if old else ['bills']), f"{fid}: migration added {got['added']}"
        assert got['again'] == [], f"{fid}: migrating again changed {got['again']}"


INVALID = """async ([fid, g, v]) => { const T = window.__TS, out = {};
  const env = async (game, ver, extra) => JSON.stringify({format: T.SAVE_FILE, v: ver, game, sha256: await T.saveHash(game), ...extra});
  const err = async text => (await T.importCheck(text)).err || '';
  out.valid = !!(await T.importCheck(await env(g, v))).game;
  out.validCurrent = !!(await T.importCheck(await env(g, 5))).game;
  out.tampered = await err(JSON.stringify({...JSON.parse(await env(g, v)), game: {...g, money: g.money + 1}}));
  out.newer = await err(await env(g, 6)); out.zero = await err(await env(g, 0)); out.text = await err(await env(g, '5'));
  out.format = await err(JSON.stringify({...JSON.parse(await env(g, v)), format: 'other'}));
  out.notJson = await err('{not json'); out.noLife = await err(JSON.stringify({format: T.SAVE_FILE, v: 5, game: [], sha256: 'x'}));
  const noPos = {...g}; delete noPos.pos; out.incomplete = await err(await env(noPos, v));
  return out }"""


@pytest.mark.browser
@pytest.mark.hook
def test_import_refuses_what_it_should_and_accepts_every_fixture(lab):
    for fid in IMPORTABLE:
        g = fixture(fid)[2]
        r = lab.evaluate(INVALID, [fid, g, envelope(fid)])
        assert r['valid'] and r['validCurrent'], f'{fid}: a good file was refused: {r}'
        assert 'check does not match' in r['tampered'], f'{fid}: a changed life was accepted: {r}'
        assert 'newer version' in r['newer'], f'{fid}: version 6 was accepted: {r}'
        assert 'no valid version' in r['zero'] and 'no valid version' in r['text'], f'{fid}: a bad version was accepted: {r}'
        assert 'not a Stockholmsliv' in r['format'] and 'not readable' in r['notJson'], f'{fid}: {r}'
        assert 'no life' in r['noLife'] and 'incomplete' in r['incomplete'], f'{fid}: {r}'


@pytest.mark.browser
@pytest.mark.hook
def test_migrated_life_gets_a_start_that_makes_today_its_saved_day(lab):
    """t0 anchors the life on the real calendar (docs/REALTIME_SPEC.md R1b): a fixture without one gets a t0 for which the Stockholm
    life day of now equals the saved day; a fixture that has one (version 6) keeps it; a good t0 is kept on the next migration."""
    r = lab.evaluate("""([fixtures]) => { const T = window.__TS, S = window.StockholmLife, out = {};
      for (const [id, g] of fixtures) { const m = T.migrate(JSON.parse(JSON.stringify(g))), now = S['stockholm-time'].nowMs();
        const again = T.migrate(JSON.parse(JSON.stringify(m)));
        out[id] = {start: 't0' in g ? m.t0 === g.t0 : S['stockholm-time'].lifeDay(m.t0, now) === g.day, kept: again.t0 === m.t0, finite: Number.isFinite(m.t0) && m.t0 > 0 && m.t0 <= now} }
      return out }""", [[[i, fixture(i)[2]] for i in IMPORTABLE]])
    for fid in IMPORTABLE:
        assert r[fid] == {'start': True, 'kept': True, 'finite': True}, f'{fid}: {r[fid]}'
