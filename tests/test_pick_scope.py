"""`pickR` lives inside buildWorld(); code outside it must use the top-level `pickA` (same body). Found by the component scope analysis, 2026-11-26.
Run alone with: python3 -m pytest tests/test_pick_scope.py"""
import os
import re
from pathlib import Path
import pytest
import game

EXPOSE = 'window.__P={friendHome,goFamily,contactsForCall,pickA,get S(){return S}};return API;'


def test_no_pickr_outside_buildworld():
    html = Path(os.environ.get('SL_INDEX_HTML') or game.ROOT / 'index.html').read_text(encoding='utf-8')
    start = html.index('function buildWorld(')
    end = html.index('return API;', start)
    outside = html[:start] + html[end:]
    assert 'const pickR=' in html[start:end]
    assert not re.search(r'\bpickR\(', outside), 'pickR( used outside buildWorld: ' + str(re.findall(r'.{0,40}\bpickR\(', outside))


@pytest.fixture(scope='module')
def page(browser):
    ctx = game.new_context(browser, viewport={'width': 1366, 'height': 768})
    body = game.hooked_html().replace('return API;', EXPOSE)
    ctx.route('**/index.html', lambda route: route.fulfill(status=200, content_type='text/html; charset=utf-8', body=body))
    p = ctx.new_page()
    p.err = game.Errors(p)
    game.boot(p, timeout=240)
    game.start_life(p)
    game.clear_overlays(p)
    yield p
    ctx.close()


def fresh(page):
    game.clear_overlays(page)
    page.evaluate("() => { const S = window.__P.S; S.hour = 12; S.flags.famCall = -1; S.people = []; S.job = null }")
    page.err.uncaught.clear()


@pytest.mark.browser
@pytest.mark.hook
def test_incoming_family_call_opens_its_dialog(page):
    fresh(page)
    assert page.evaluate("() => window.__P.contactsForCall().length") == 1   # only the family, so the random pick is certain
    page.evaluate("() => { const r = Math.random; Math.random = () => 0.5; try { window.__T.incomingCall() } finally { Math.random = r } }")
    assert game.wait_for(page, "() => !!document.querySelector('.ringing .ok')", 20)
    page.evaluate("() => document.querySelector('.ringing .ok').click()")
    # textContent, not innerText: the dialog is shown in capitals by CSS
    assert game.wait_for(page, "() => { const m = document.querySelector('#modalRoot .modal'); return !!m && /Hang up/.test(m.textContent) }", 20), page.err.uncaught
    line = page.evaluate("() => document.querySelector('#modalRoot .modal p').textContent")
    assert line.startswith('"') and line.endswith('"') and len(line) > 5, line
    assert page.err.uncaught == [], page.err.uncaught


@pytest.mark.browser
@pytest.mark.hook
def test_friend_without_a_home_gets_an_address(page):
    fresh(page)
    h = page.evaluate("() => window.__P.friendHome({n: 'Test', fr: 50})")
    assert h and isinstance(h['x'], (int, float)) and isinstance(h['z'], (int, float)), h
    assert page.err.uncaught == [], page.err.uncaught


@pytest.mark.browser
@pytest.mark.hook
def test_family_video_call_from_abroad(page):
    fresh(page)
    page.evaluate("() => { const S = window.__P.S; S.bg = 'newcomer'; S.fam = {n: 'Mamma', where: 'Lagos'} }")
    assert not page.evaluate("() => ['local','over'].includes(window.__P.S.bg)")
    page.evaluate("() => window.__P.goFamily()")
    assert game.wait_for(page, "() => !!document.querySelector('#modalRoot #go')", 20)
    page.evaluate("() => document.querySelector('#modalRoot #go').click()")
    # the family's message comes after the pick, so it shows the whole handler ran
    assert game.wait_for(page, "() => { const L = (window.__P.S.chats || {}).fam || [], x = L[L.length - 1]; return !!x && /Vi saknar dig|Kul att se dig|Ring snart igen/.test(x.t) }", 20), page.err.uncaught
    assert page.err.uncaught == [], page.err.uncaught
