"""Generates the save fixtures in tests/fixtures/saves/ (docs: tests/fixtures/saves/README.md). Run by hand, never by pytest:

    SL_PORT=8123 python3 tests/fixtures/generate_saves.py [--only ID ...]

Each authentic fixture is a save written by the real game at a named commit. The generator extracts that commit's index.html with
`git show`, starts it in headless Chrome, creates a life named "Fixture Anna" through the character-creation form, plays a few real
actions through the buttons (requests public documents three times, adds a to-do, joins a list), and for the v5 fixtures enters a
place. What the game wrote to localStorage is stored as it was: no field is edited, added or removed. The game uses unseeded
random numbers, so running this again gives different files; the committed files are the evidence, with their hashes in manifest.json.
The one synthetic fixture (v3-legacy) is written by hand from the shape the migration expects, and is labelled as such.

Needs the full git history (git show of old commits), Playwright and Chrome, as the tests do. The old builds read the current data/ folder
(a superset of what they read), except the builds in ARCHIVED, which are served from their own tree (git archive), with their own
src/ and data/.

The two-slot set (SLOT_SET) is the browser storage of one browser at that commit: a life in slot 1, then a second life in slot 2
(opened and renamed with the game's slot functions through the test hook), stored as {storage key: the text the game wrote}."""
import argparse, contextlib, hashlib, io, json, os, re, socket, subprocess, sys, tarfile, tempfile, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT = HERE / 'saves'
sys.path.insert(0, str(ROOT / 'tests'))
import game  # noqa: E402  (reads SL_PORT)

NAME = 'Fixture Anna'
SAVE_KEY = 'stockholm-life-v4'
# Real actions, through the buttons, the same in every build: time passes and needs drop, the log fills, a to-do is added,
# a civic list is joined.
ACTIONS = [('civic', 'Request public documents')] * 3 + [('here', '+ Find a job'), ('civic', 'Bostadslistan')]
CLICK = """([tab, text]) => { const t = document.querySelector('#dock button[data-tab=' + tab + ']'); if (t) t.click();
  const b = [...document.querySelectorAll('.pane:not([hidden]) button')].find(x => (x.innerText||'').trim().replace(/\\s+/g,' ').startsWith(text));
  if (!b) return false; b.click(); return true }"""
# id, source commit, place to enter before saving (None = on the street), whether the build has the test hook (window.__T and __TS)
SPECS = [
    ('v4-55c196b', '55c196b', None, False),
    ('v4-870fe30', '870fe30', None, False),
    ('v5-3eb5711-street', '3eb5711', 'street', True),
    ('v5-3eb5711-station', '3eb5711', 'station', True),
    ('v5-3eb5711-train', '3eb5711', 'train', True),
    ('v5-3eb5711-interior', '3eb5711', 'interior', True),
    ('v6-76ec825-street', '76ec825', 'street', True),
    ('v6-76ec825-station', '76ec825', 'station', True),
    ('v6-76ec825-train', '76ec825', 'train', True),
    ('v6-76ec825-interior', '76ec825', 'interior', True),
]
SLOT_SET = ('v6-76ec825-two-slots', '76ec825')
SLOT_LABEL = 'Fixture slot two'
ARCHIVED = {'76ec825'}      # served from the commit's own tree
NIGHTS = {'76ec825': 3}     # nights slept (the game's sleep(), through the hook) so that the saved day is not day 1
AUTHENTIC = 'authentic: written by the real game at the source commit; the life and its actions through the game\'s UI, '
# the v3 life of tests/test_save.py, kept as a file: written by hand, not by any build (no build in the history ever wrote the v3 key)
V3_LEGACY = {'name': 'Old', 'bg': 'newcomer', 'day': 3, 'hour': 10, 'money': 1200, 'energy': 70, 'mood': 50, 'social': 10,
             'svenska': 5, 'skill': 40, 'queue': 0, 'home': 'rinkebyRoom', 'loc': 'tc', 'job': None, 'flags': {}, 'log': [], 'applied': {}}


def git(*args):
    return subprocess.run(['git', '-C', str(ROOT), *args], capture_output=True, text=True, check=True).stdout


def sha256(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def enter_place(page, place):
    if place == 'station':
        game.enter_station(page)
    elif place == 'train':
        raise RuntimeError('the pendeltåg ride is no longer in the game: the stored "train" fixtures are kept as they are '
                           'and load into the SL hall; they cannot be regenerated')
    elif place == 'interior':
        name = page.evaluate("""() => { const W = window.__TS.W; for (let i = 0; i < 50000; i++) { const p = W.poi(i); if (!p) break;
            if (p.type === 'cafe' && p.name) { W.enterPlace(p); return p.name } } return null }""")
        assert name, 'no café in the city data'
        assert game.wait_for(page, "() => window.__TS.W.inside()", 30), 'did not go inside'
    time.sleep(1)


@contextlib.contextmanager
def old_page(br, sha, hooked):
    """A page running the game at commit sha."""
    html = git('show', f'{sha}:index.html')
    names = game.HOOK_NAMES
    path = None
    if hooked:
        with tempfile.NamedTemporaryFile('w', suffix='.html', delete=False, encoding='utf-8') as f:
            f.write(html)
        path = f.name
        os.environ['SL_INDEX_HTML'] = path   # tests/game.py hooks this file instead of the current index.html
        # a build older than today's hook lacks some names (showTitle before the title page): leave those out
        game.HOOK_NAMES = [n for n in names if re.search(rf'(function\s+{n}\b|\b(const|let|var)\b[^;\n]*\b{n}\b\s*[=,;]|[,\s]{n}=)', html)]
        ctx, page, err = game.new_page(br, 1366, 768, hook=True)
    else:
        ctx = br.new_context(viewport={'width': 1366, 'height': 768})
        ctx.route('**/index.html', lambda route, _request: route.fulfill(status=200, content_type='text/html; charset=utf-8', body=html))
        page = ctx.new_page()
        err = game.Errors(page)
    try:
        yield page, err
    finally:
        ctx.close()
        game.HOOK_NAMES = names
        os.environ.pop('SL_INDEX_HTML', None)
        if path:
            os.unlink(path)


def play(page, nights):
    """Create a life through the character-creation form, play the actions and sleep the nights."""
    assert game.intro_shown(page), 'no character creation on a fresh profile'
    page.fill('#modalRoot [data-f=name]', NAME)
    game.start_life(page)
    for tab, text in ACTIONS:
        assert page.evaluate(CLICK, [tab, text]), f'button not found: {tab} / {text}'
        time.sleep(1.2)
        game.clear_overlays(page)
        time.sleep(0.5)
    for _ in range(nights):
        page.evaluate("() => window.__TS.sleep()")
        time.sleep(2)
        game.clear_overlays(page)


def generate(br, fid, sha, place, hooked):
    with old_page(br, sha, hooked) as (page, err):
        game.boot(page, timeout=240)
        play(page, NIGHTS.get(sha, 0))
        if place and place != 'street':
            enter_place(page, place)
        if hooked:
            page.evaluate("() => window.__TS.save()")
        else:
            page.evaluate("() => window.dispatchEvent(new Event('pagehide'))")   # the game saves when the page is hidden
        time.sleep(1)
        raw = page.evaluate(f"() => localStorage.getItem('{SAVE_KEY}')")
        assert raw, 'nothing was saved'
        s = json.loads(raw)
        assert s.get('name') == NAME and s.get('flags', {}).get('started') and err.uncaught == [], (s.get('name'), err.uncaught)
        assert s.get('day') == 1 + NIGHTS.get(sha, 0), s.get('day')
        if place:
            assert (s.get('place') or {}).get('kind', 'street') == place, s.get('place')
        return raw, s


def generate_slots(br, sha):
    """Two lives in one browser: slot 1 after the nights, slot 2 new and renamed; slot 2 is the one in use."""
    with old_page(br, sha, True) as (page, err):
        game.boot(page, timeout=240)
        play(page, NIGHTS.get(sha, 0))
        with page.expect_navigation(timeout=120000):
            page.evaluate("() => { setTimeout(() => window.__TS.slotSwitch(2), 0) }")   # saves slot 1, then reloads into the empty slot
        page.wait_for_function("() => !document.getElementById('loading')", timeout=240000)
        time.sleep(2)
        play(page, 0)
        assert page.evaluate("(l) => window.__TS.slotRename(2, l)", SLOT_LABEL) is None, 'the slot was not renamed'
        page.evaluate("() => window.__TS.save()")
        time.sleep(1)
        store = page.evaluate("() => Object.fromEntries(Object.keys(localStorage).filter(k => k.startsWith('stockholm-life')).sort().map(k => [k, localStorage.getItem(k)]))")
        assert sorted(store) == ['stockholm-life-slots-v1', SAVE_KEY, SAVE_KEY + '-slot-2'] and err.uncaught == [], (sorted(store), err.uncaught)
        return store


@contextlib.contextmanager
def serve(sha):
    """The local server: of this checkout, or (sha in ARCHIVED) of that commit's own tree, extracted into a temporary folder."""
    with tempfile.TemporaryDirectory() as d:
        root = ROOT
        if sha in ARCHIVED:
            tar = subprocess.run(['git', '-C', str(ROOT), 'archive', sha, 'index.html', 'src', 'data'], capture_output=True, check=True).stdout
            with tarfile.open(fileobj=io.BytesIO(tar)) as t:
                t.extractall(d, filter='data')
            root = d
        # a server left on the port would hand the old build its own src/ and data/: refuse it, and check whose files are served
        with socket.socket() as probe:
            if probe.connect_ex(('127.0.0.1', game.PORT)) == 0:
                raise SystemExit(f'port {game.PORT} is in use by another server')
        srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(game.PORT), '--bind', '127.0.0.1'], cwd=root,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(50):
                try:
                    served = urllib.request.urlopen(game.BASE + '/index.html', timeout=3).read()
                    break
                except Exception:
                    time.sleep(0.3)
            else:
                raise SystemExit(f'could not start a server on port {game.PORT}')
            assert srv.poll() is None and served == (Path(root) / 'index.html').read_bytes(), f'port {game.PORT} does not serve {sha}'
            yield
        finally:
            srv.terminate()
            srv.wait(10)


def entry(fid, raw, s, **provenance):
    return {'id': fid, 'file': f'{fid}.json', 'storage_key': provenance.pop('storage_key', SAVE_KEY), 'save_version': s.get('v'),
            'sha256': sha256(raw), 'bytes': len(raw.encode('utf-8')), 'keys': len(s), 'name': s.get('name'), **provenance}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', nargs='*', help='ids to (re)generate; default: all')
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    mpath = OUT / 'manifest.json'
    manifest = json.loads(mpath.read_text(encoding='utf-8')) if mpath.exists() else {'fixtures': []}
    by_id = {e['id']: e for e in manifest['fixtures']}
    head = git('rev-parse', 'HEAD').strip()
    want = lambda fid: not args.only or fid in args.only
    if want('v3-legacy'):
        raw = json.dumps(V3_LEGACY, ensure_ascii=False, separators=(',', ':'))
        (OUT / 'v3-legacy.json').write_text(raw, encoding='utf-8')
        by_id['v3-legacy'] = entry('v3-legacy', raw, {**V3_LEGACY}, storage_key='stockholm-life-v3', save_version=None, authenticity='synthetic',
                                   source='none: written by hand from the shape migrate() expects; no build wrote the v3 key',
                                   generator='tests/fixtures/generate_saves.py (V3_LEGACY)', place=None)
        by_id['v3-legacy']['save_version'] = None   # v3 saves had no version field
    todo = [sp for sp in SPECS if want(sp[0])]
    sets = {e['id']: e for e in manifest.get('slot_sets', [])}
    jobs = [sp[1] for sp in todo] + ([SLOT_SET[1]] if want(SLOT_SET[0]) else [])
    if jobs:
        from playwright.sync_api import sync_playwright
        origin = lambda sha: dict(source_commit=git('rev-parse', sha).strip(), source_date=git('show', '-s', '--format=%cs', sha).strip(),
                                  generator='tests/fixtures/generate_saves.py', generator_commit=head,
                                  actions=['{} / {}'.format(*a) for a in ACTIONS] + ([f'sleep {NIGHTS[sha]} nights (test hook)'] if sha in NIGHTS else []))
        with sync_playwright() as p:
            br = p.chromium.launch(executable_path=game.chrome_path(), headless=True, args=game.CHROME_ARGS)
            for sha in dict.fromkeys(jobs):
                with serve(sha):
                    for fid, _, place, hooked in [sp for sp in todo if sp[1] == sha]:
                        raw, s = generate(br, fid, sha, place, hooked)
                        (OUT / f'{fid}.json').write_text(raw, encoding='utf-8')
                        by_id[fid] = entry(fid, raw, s, authenticity=AUTHENTIC + 'place entry and the save trigger through test hooks (see README)',
                                           **origin(sha), place=(s.get('place') or {}).get('kind', 'none'))
                        print(f'{fid}: v{s.get("v")}, {len(s)} keys, {len(raw)} bytes, place {by_id[fid]["place"]}, sha256 {by_id[fid]["sha256"][:12]}')
                    if sha == SLOT_SET[1] and want(SLOT_SET[0]):
                        fid = SLOT_SET[0]
                        store = generate_slots(br, sha)
                        raw = json.dumps(store, ensure_ascii=False, indent=1)
                        (OUT / 'slots').mkdir(exist_ok=True)
                        (OUT / 'slots' / f'{fid}.json').write_text(raw, encoding='utf-8')
                        lives = [json.loads(v) for k, v in store.items() if not k.startswith('stockholm-life-slots')]
                        sets[fid] = {'id': fid, 'file': f'slots/{fid}.json', 'sha256': sha256(raw), 'bytes': len(raw.encode('utf-8')), 'storage_keys': sorted(store),
                                     'save_version': lives[0]['v'], 'active': json.loads(store['stockholm-life-slots-v1'])['active'], 'name': NAME,
                                     'authenticity': AUTHENTIC + 'the slots, nights and the save through test hooks (see README)', **origin(sha)}
                        print(f'{fid}: keys {sorted(store)}, sha256 {sets[fid]["sha256"][:12]}')
            br.close()
    manifest['slot_sets'] = list(sets.values())
    order = ['v3-legacy'] + [sp[0] for sp in SPECS]
    manifest['fixtures'] = [by_id[i] for i in order if i in by_id]
    manifest['note'] = ('Synthetic lives named "Fixture Anna" (v3-legacy: "Old"), made by the game or by hand; no real player data. '
                        'See tests/fixtures/saves/README.md.')
    mpath.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print('manifest written:', len(manifest['fixtures']), 'fixtures')


if __name__ == '__main__':
    main()
