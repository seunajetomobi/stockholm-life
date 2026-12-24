"""Nothing in a saved life happens while the title page is open (KNOWN_ISSUES M31). A saved station or Arlanda arrival
is restored only when the player chooses to carry on. The waits here are fixed on purpose: they show that nothing
happens during them.
Run on an older index.html with SL_INDEX_HTML=<file> for the negative control."""
import json
import time
import pytest
import game

pytestmark = [pytest.mark.browser, pytest.mark.hook]

TS = 'window.__TS'
# Record spoken announcements, and keep what was stored when the page loaded. The title page is switched on only after
# sessionStorage 't' is set, so the life is first made the quick way, with the title page off.
INIT = f"""window.__said = []; try {{ speechSynthesis.speak = u => window.__said.push(u.text) }} catch (e) {{}}
try {{ if (sessionStorage.getItem('t')) {{ localStorage.setItem('stockholmsliv-title', '1');
  localStorage.setItem('stockholmsliv-intro-seen', '1'); window.__stored = localStorage.getItem('{game.SAVE_KEY}') }} }} catch (e) {{}}"""
KEYS = ['day', 'hour', 'money', 'energy', 'hunger', 'hygiene', 'fun', 'mood', 'social']
NOW = f"""() => {{ const S = {TS}.S, o = {{}}; for (const k of {json.dumps(KEYS)}) o[k] = S[k];
  Object.assign(o, {{log: S.log.length, mode: __T.CS.mode, pend: __T.CS.pend || 0,
    inside: !!{TS}.W.inside(), dialog: !!document.querySelector('#modalRoot .modal'), guide: !!document.getElementById('apguide'),
    said: window.__said.length}}); return o }}"""
TITLE = "() => { const t = document.getElementById('title'); return !!t && !t.hidden && !!document.getElementById('tPlay') }"
GONE = "() => document.getElementById('title').hidden"


def life(browser):
    ctx, page, err = game.new_page(browser, 1366, 768, hook=True, init_script=INIT)
    page.set_default_timeout(90000)  # the software-GL browser is slow when the machine is busy
    game.boot(page)
    if game.intro_shown(page):
        game.start_life(page)
    game.clear_overlays(page)
    return ctx, page, err


def loaded(page):
    page.wait_for_function("() => !document.getElementById('loading')", timeout=180000)
    assert game.wait_for(page, TITLE, 60), 'no title page'


def to_title(page):
    page.evaluate("() => sessionStorage.setItem('t', 1)")
    page.reload(wait_until='load')
    loaded(page)


def stored(page):
    return page.evaluate(f"() => JSON.parse(localStorage.getItem('{game.SAVE_KEY}'))")


def nothing_happens(page, seconds):
    """Stay on the title page: the life is still exactly what was stored, and nothing has been opened or said."""
    want = page.evaluate("() => JSON.parse(window.__stored)")
    time.sleep(seconds)
    now = page.evaluate(NOW)
    assert page.evaluate(TITLE), 'the title page did not stay open'
    assert {k: now[k] for k in KEYS} == {k: want[k] for k in KEYS}, ('the life changed behind the title page', now)
    assert now['log'] == len(want['log']), ('the diary grew behind the title page', page.evaluate(f"() => {TS}.S.log.slice(0, 3)"))
    assert (now['mode'], now['pend'], now['inside'], now['dialog'], now['guide'], now['said']) == \
        (None, 0, False, False, False, 0), now
    return want


def carry_on(page, how):
    """The ways off the title page into the life being played: Continue, Continue in Saved games, and "Keep playing"."""
    page.click('#tPlay')
    if how == 'continue':
        page.click('#cCont')
    elif how == 'saved games':
        page.click('#cLoad')
        page.click('#title .lcur')
    else:
        page.click('#cNew')
        page.click('#tNo')
    assert game.wait_for(page, GONE, 30), 'the title page did not close'


def station_save(page):
    game.enter_station(page)
    page.evaluate(f"() => {TS}.save()")
    s = stored(page)
    assert s['place']['kind'] == 'station', s.get('place')
    return s


def test_station_save_waits_after_save_and_quit(browser):
    """Save and quit from the station: the title page that follows leaves the station alone; Continue goes back in."""
    ctx, page, err = life(browser)
    try:
        game.enter_station(page)
        pos = page.evaluate("() => __T.av.position.toArray()")
        page.evaluate("() => { sessionStorage.setItem('t', 1); document.getElementById('quitBtn').click() }")
        with page.expect_navigation(timeout=90000):
            page.click('#qSave')
        loaded(page)
        want = nothing_happens(page, 12)
        assert want['place']['kind'] == 'station', want.get('place')
        # a save made on the title page (a hidden tab, another reload) keeps the place
        page.evaluate(f"() => {TS}.save()")
        assert stored(page)['place']['kind'] == 'station', stored(page)['place']
        page.reload(wait_until='load')
        loaded(page)
        nothing_happens(page, 3)
        carry_on(page, 'saved games')
        assert game.wait_for(page, "() => __T.CS.mode === 'station'", 60), 'Continue did not return to Stockholm Central'
        time.sleep(1)
        after = page.evaluate("() => __T.av.position.toArray()")
        assert all(abs(a - b) < 0.05 for a, b in zip(after, pos)), (pos, after)
        assert page.evaluate(f"() => {TS}.S.hour") == pytest.approx(want['hour'], abs=0.01)
        assert err.uncaught == []
    finally:
        ctx.close()


ARRIVING = f"""() => {{ const S = {TS}.S; Object.assign(S.flags, {{arlanda: 1, passport: 1, bags: 0, customs: 0}});
  Object.assign(S, {{schengen: true, euFlight: true, lastLeg: 'Copenhagen'}}); {TS}.save() }}"""


def test_arlanda_save_waits_for_continue(browser):
    """An arrival in progress: the hall, its guide and the baggage belt start when the player carries on."""
    ctx, page, err = life(browser)
    try:
        page.evaluate(ARRIVING)
        to_title(page)
        nothing_happens(page, 10)
        carry_on(page, 'keep playing')
        assert game.wait_for(page, f"() => {TS}.W.inside() && /Arlanda/.test(document.getElementById('inTitle').textContent) "
                             "&& !!document.getElementById('apguide')", 60), 'Continue did not return to the arrival hall'
        assert game.wait_for(page, "() => /suitcase|Belt 4/i.test(document.getElementById('apguide').innerText)", 30)
        assert err.uncaught == []
    finally:
        ctx.close()


def test_new_life_from_the_title_page_drops_the_waiting_station(browser):
    """The life being left keeps its station place in the copy made first; the new life never goes back in."""
    ctx, page, err = life(browser)
    try:
        station_save(page)
        to_title(page)
        time.sleep(5)  # long enough for the old page to have gone into the station behind the title page
        page.click('#tPlay')
        page.click('#cNew')
        page.click('#tYes')
        page.fill('#nfName', 'New Person')
        page.select_option('#nfAge', '30')
        page.select_option('#nfGender', 'woman')
        page.click('#nfGo')
        page.click('#nfGo')
        assert game.wait_for(page, f"() => document.getElementById('title').hidden && {TS}.S.name === 'New Person'", 30), \
            page.evaluate("() => (document.getElementById('nfErr') || {}).textContent")
        time.sleep(3)
        assert page.evaluate("() => __T.CS.mode") == None
        assert stored(page)['place']['kind'] == 'street', stored(page)['place']
        kept = page.evaluate("() => Object.keys(localStorage).filter(k => k.includes('-before-replace-'))"
                             ".map(k => JSON.parse(localStorage.getItem(k)).place.kind)")
        assert kept == ['station'], kept
        assert err.uncaught == []
    finally:
        ctx.close()


def test_opening_another_slot_from_the_title_page_keeps_the_station(browser):
    ctx, page, err = life(browser)
    try:
        station_save(page)
        to_title(page)
        time.sleep(5)
        with page.expect_navigation(timeout=90000):
            why = page.evaluate(f"() => {{ const e = {TS}.slotSwitch(2); if (e) setTimeout(() => location.reload(), 0); return e }}")
        assert why is None, why
        assert stored(page)['place']['kind'] == 'station', stored(page)['place']
        assert err.uncaught == []
    finally:
        ctx.close()
