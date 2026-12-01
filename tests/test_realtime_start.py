"""Real time is off by default (owner, 2026-11-26: not the public default until R3, timed activities, is implemented and verified).

Without flags a new life starts on the game clock (day 1 = Saturday 24 October 2026, 08:00) and a saved life keeps its day and hour.
Real time turns on only with the developer flag stockholmsliv-dev=1 and ?realtime=1 or stockholmsliv-realtime=1; then the game starts
at once, with no intro, the clock and date are Stockholm's own (src/rules/realtime.js), and the life is marked with flags.rt.
The new tests run on a fake clock: the device clock and the server's Date header both say 2027-03-10 14:30 in Stockholm."""
import calendar, email.utils, json, time
from pathlib import Path
import pytest
import game

STOCKHOLM_NOW = """() => { const p = window.StockholmLife['stockholm-time'].partsAt(Date.now());
  return {y: p.year, m: p.month, d: p.day, h: p.hour, min: p.minute} }"""


def test_starts_at_once_on_stockholm_time(browser, server):
    ctx, page, err = game.new_page(browser, hook=True, realtime=True)
    try:
        game.boot(page)
        # no intro: a life exists without clicking Start, and no start dialog is open
        assert game.wait_for(page, "() => window.__TS && window.__TS.S && window.__TS.S.name", 60), 'no life started by itself'
        assert page.evaluate("() => !document.querySelector('.modal.open, #modal.open, .modal:not(.hidden) #go')"), 'the intro is showing'
        now = page.evaluate(STOCKHOLM_NOW)
        got = page.evaluate("() => { const S = window.__TS.S; return {day: S.day, hour: S.hour, t0: S.t0, time: document.getElementById('time').textContent, date: document.getElementById('date').textContent} }")
        assert got['day'] == 1, got
        assert page.evaluate("() => window.__TS.S.flags.rt") == 1, 'a new life on real time must carry flags.rt'
        hh, mm = got['time'].split(':')
        assert abs((int(hh) * 60 + int(mm)) - (now['h'] * 60 + now['min'])) <= 2, (got, now)
        assert str(now['d']) in got['date'], (got['date'], now)
        assert err.uncaught == []
    finally:
        ctx.close()


def test_old_clock_still_available_with_realtime_off(browser, server):
    ctx, page, err = game.new_page(browser, hook=True)
    try:
        game.boot(page)
        game.start_life(page)
        assert page.evaluate("() => window.__TS.S.day") == 1
        assert 'okt' in page.evaluate("() => document.getElementById('date').textContent")
        assert page.evaluate("() => window.__TS.S.flags.rt") is None, 'a life on the game clock must not carry flags.rt'
        assert err.uncaught == []
    finally:
        ctx.close()


def test_sick_pay_is_added_once_per_calendar_day(browser, server):
    """Sleeping twice on the same real-time day must not pay sjukpenning twice (Codex review of #53)."""
    ctx, page, err = game.new_page(browser, hook=True, realtime=True)
    try:
        game.boot(page)
        assert game.wait_for(page, "() => window.__TS && window.__TS.S && window.__TS.S.name", 60)
        pays = page.evaluate("""() => { const S = window.__TS.S;
          S.job = 'barista'; S.docs.fk = 1; S.flags.karens = 1; S.sick = S.day + 5; S.pay = 0; S.home = S.home === 'none' ? 'room' : S.home;
          const out = [];
          for (let i = 0; i < 3; i++) { window.__TS.sleep(false); out.push(S.pay) }
          return out }""")
        assert pays[1] == pays[0] and pays[2] == pays[0], pays
        assert err.uncaught == []
    finally:
        ctx.close()


# ---------- the default (owner, 2026-11-26) on a fake clock ----------
FAKE_MS = calendar.timegm((2027, 3, 10, 13, 30, 0)) * 1000  # 2027-03-10 14:30 in Stockholm (CET, UTC+1; summer time starts on 28 March 2027)
T0_MS = calendar.timegm((2027, 3, 4, 23, 0, 0)) * 1000      # 2027-03-05 00:00 in Stockholm: a life that began five days before FAKE_MS
FIXTURE = Path(__file__).resolve().parent / 'fixtures' / 'saves' / 'v5-3eb5711-street.json'
READY = "() => !document.getElementById('loading') && window.__TS && window.__TS.S"
CLOCK = """() => { const S = window.__TS.S, T = window.StockholmLife['stockholm-time'], p = T.partsAt(T.nowMs());
  return {day: S.day, hour: S.hour, rt: S.flags.rt === undefined ? null : S.flags.rt, time: document.getElementById('time').textContent,
          date: document.getElementById('date').textContent, now: {y: p.year, m: p.month, d: p.day, h: p.hour, min: p.minute}, nowMs: T.nowMs()} }"""


def _page(browser, realtime=None, title=False, dev=False, seed=False, change=None):
    """A hooked page on the fake clock. realtime=None leaves the real-time flag unset (the game's own default); dev=True sets only the
    developer flag. The page is routed with **/index.html* so that an address with a query string gets the hooked copy too."""
    ctx = game.new_context(browser, realtime=realtime, title=title, viewport={'width': 1366, 'height': 768})
    off = int(FAKE_MS - time.time() * 1000)
    ctx.add_init_script("(() => { const R = Date, OFF = %d; class D extends R { constructor(...a) { a.length ? super(...a) : super(R.now() + OFF) } "
                        "static now() { return R.now() + OFF } } Date = D })();" % off)
    manifest = (game.ROOT / 'manifest.webmanifest').read_bytes()
    ctx.route('**/manifest.webmanifest*', lambda route: route.fulfill(status=200, body=manifest, headers={
        'Content-Type': 'application/manifest+json', 'Date': email.utils.formatdate((time.time() * 1000 + off) / 1000, usegmt=True)}))
    if dev:
        ctx.add_init_script("try{localStorage.setItem('stockholmsliv-dev','1')}catch(e){}")
    if seed:
        # a real v5 save (tests/fixtures/saves), made a v6 life on day 10 at 14:00 that began five days before the fake now
        life = json.loads(FIXTURE.read_text(encoding='utf-8'))
        life.update(v=6, day=10, hour=14, t0=T0_MS)
        life.update(change or {})
        ctx.add_init_script("try{if(!sessionStorage.getItem('seeded')){localStorage.setItem(%s,%s);sessionStorage.setItem('seeded','1')}}catch(e){}"
                            % (json.dumps(game.SAVE_KEY), json.dumps(json.dumps(life))))
    body = game.hooked_html()
    ctx.route('**/index.html*', lambda route: route.fulfill(status=200, content_type='text/html; charset=utf-8', body=body))
    page = ctx.new_page()
    page.set_default_timeout(90000)
    return ctx, page, game.Errors(page)


def _boot(page, query=''):
    page.goto(game.BASE + '/index.html' + query, wait_until='load', timeout=120000)
    page.wait_for_function(READY, timeout=180000)


def _fake_clock_holds(got):
    # the harness itself: the game's Stockholm time is the fake one (so the server's Date header was the fake one too)
    assert (got['now']['y'], got['now']['m'], got['now']['d'], got['now']['h']) == (2027, 3, 10, 14) and got['now']['min'] >= 30, got['now']


def _saved_flags(page):
    page.evaluate("() => window.__TS.save()")
    return (game.saved(page) or {}).get('flags', {})


@pytest.mark.parametrize('title', [False, True], ids=['intro', 'title-page'])
def test_default_is_the_game_clock_for_a_new_life(browser, server, title):
    """No flags: the intro (or the title page) appears, and a new life starts on day 1 at 08:00 in October, not on the fake real date."""
    ctx, page, err = _page(browser, title=title)
    try:
        _boot(page)
        if title:
            assert game.wait_for(page, "() => { const t = document.getElementById('title'); return t && !t.hidden && /Start/i.test(t.innerText) }", 60), 'no title page'
            page.click('#tPlay'); page.click('#cNew')
            page.fill('#nfName', 'Default Clock'); page.select_option('#nfAge', '30'); page.select_option('#nfGender', 'woman')   # all three are required
            page.click('#nfGo')
            assert game.wait_for(page, "() => /step 2 \\/ 2/i.test(document.getElementById('titleCard').innerText)", 20), 'the form did not reach step 2'
            page.click('#nfGo')
            assert game.wait_for(page, "() => { const t = document.getElementById('title'); return t && !t.hidden && /Skip/.test(t.innerText) }", 20), 'no introduction'
            page.click('#iSkip')
        else:
            assert game.wait_for(page, "() => !!document.querySelector('#modalRoot #go')", 30), 'the intro did not appear (with real time on, a life starts by itself)'
            page.click('#modalRoot #go')
        assert game.wait_for(page, "() => window.__TS.S.flags.started && document.getElementById('title').hidden && !document.querySelector('#modalRoot #go')", 30), 'no life started'
        page.wait_for_timeout(3000)   # with real time on, the clock would be rewritten at start and then every second
        got = page.evaluate(CLOCK)
        _fake_clock_holds(got)
        assert (got['day'], got['hour'], got['time']) == (1, 8, '08:00'), got
        assert 'lör 24 okt' in got['date'] and 'dag 1' in got['date'], got['date']
        assert got['rt'] is None and 'rt' not in _saved_flags(page), got
        assert err.uncaught == [], err.uncaught
    finally:
        ctx.close()


def test_default_keeps_a_saved_life_on_the_game_clock(browser, server):
    """No flags: a v6 life saved on day 10 at 14:00, begun five days ago, stays day 10 at 14:00 on Monday 2 November."""
    ctx, page, err = _page(browser, seed=True)
    try:
        _boot(page)
        assert page.evaluate("() => window.__TS.S.name") == 'Fixture Anna'
        page.wait_for_timeout(3000)   # with real time on, the clock would be rewritten at start and then every second
        got = page.evaluate(CLOCK)
        _fake_clock_holds(got)
        assert (got['day'], got['hour'], got['time']) == (10, 14, '14:00'), got
        assert 'mån 2 nov' in got['date'] and 'dag 10' in got['date'], got['date']
        assert got['rt'] is None and 'rt' not in _saved_flags(page), got
        assert err.uncaught == [], err.uncaught
    finally:
        ctx.close()


def test_realtime_address_with_the_developer_flag_still_works(browser, server):
    """The developer flag and ?realtime=1: the same life is on real time (day 6 at 14:30 on 10 March) and is marked flags.rt."""
    ctx, page, err = _page(browser, dev=True, seed=True)
    try:
        _boot(page, '?realtime=1')
        assert page.evaluate("() => window.__TS.S.name") == 'Fixture Anna'
        got = page.evaluate(CLOCK)
        _fake_clock_holds(got)
        assert got['day'] == 6, got
        now = got['now']['h'] * 60 + got['now']['min']                     # the Stockholm time of day, from 14:30
        hh, mm = map(int, got['time'].split(':'))
        assert abs(got['hour'] * 60 - now) <= 2 and abs(hh * 60 + mm - now) <= 2, got
        assert 'ons 10 mar' in got['date'] and 'dag 6' in got['date'], got['date']
        assert got['rt'] == 1 and _saved_flags(page).get('rt') == 1, got
        assert err.uncaught == [], err.uncaught
    finally:
        ctx.close()


def test_realtime_address_without_the_developer_flag_is_ignored(browser, server):
    """?realtime=1 alone (a shared link) does not switch a public player's life to real time."""
    ctx, page, err = _page(browser, seed=True)
    try:
        _boot(page, '?realtime=1')
        assert page.evaluate("() => window.__TS.S.name") == 'Fixture Anna'
        page.wait_for_timeout(3000)   # with real time on, the clock would be rewritten at start and then every second
        got = page.evaluate(CLOCK)
        _fake_clock_holds(got)
        assert (got['day'], got['hour'], got['time']) == (10, 14, '14:00'), got
        assert 'mån 2 nov' in got['date'], got['date']
        assert got['rt'] is None and 'rt' not in _saved_flags(page), got
        assert err.uncaught == [], err.uncaught
    finally:
        ctx.close()


def test_a_life_saved_while_real_time_was_the_default_loads_on_the_game_clock(browser, server):
    """Such a life (main before this change, never published) has the real day and hour, flags.rolled and no flags.rt. With no flags it
    keeps that day and hour on the game's calendar, and sleeping starts the next day."""
    ctx, page, err = _page(browser, seed=True, change={'day': 6, 'hour': 14.5, 'flags': {'started': 1, 'rolled': 6}})
    try:
        _boot(page)
        assert page.evaluate("() => window.__TS.S.name") == 'Fixture Anna'
        page.wait_for_timeout(3000)   # with real time on, the clock would be rewritten at start and then every second
        got = page.evaluate(CLOCK)
        _fake_clock_holds(got)
        assert (got['day'], got['hour'], got['time']) == (6, 14.5, '14:30'), got
        assert 'tor 29 okt' in got['date'] and 'dag 6' in got['date'], got['date']
        assert got['rt'] is None, got
        page.evaluate("() => window.__TS.sleep(false)")
        assert page.evaluate("() => window.__TS.S.day") == 7
        assert err.uncaught == [], err.uncaught
    finally:
        ctx.close()
