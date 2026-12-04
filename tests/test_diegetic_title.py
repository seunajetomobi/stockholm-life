"""The in-world title page (owner, 2026-12-04): LOADING -> MENU_IDLE (the live city behind an edge HUD) -> TRANSITION_IN ->
GAMEPLAY. A tap on the open city continues a saved life (the camera eases from the menu anchor to the follow camera) or,
with no life yet, opens the new-life form; the edge buttons do their own thing; the panels keep the photograph; quitting to
the title page returns to MENU_IDLE."""
import pytest
import game

pytestmark = [pytest.mark.browser, pytest.mark.hook]

MENU = "() => { const t = document.getElementById('title'); return !!t && !t.hidden && t.classList.contains('live') && !!document.getElementById('tTap') }"
STATE = "() => window.__gameState()"
# every visible element of the title page, except the tap prompt, outside the centre 60 % of the screen
CENTRE = """() => { const W = innerWidth, H = innerHeight, x0 = W * 0.2, x1 = W * 0.8, y0 = H * 0.2, y1 = H * 0.8, hit = [];
  for (const e of document.querySelectorAll('#title *')) { if (e.closest('#tTap')) continue; const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    if (!r.width || !r.height || s.visibility === 'hidden' || s.display === 'none' || e.children.length) continue;
    if (r.right > x0 && r.left < x1 && r.bottom > y0 && r.top < y1) hit.push((e.id || e.tagName) + ' ' + Math.round(r.left) + ',' + Math.round(r.top)) }
  return hit }"""


def _menu(page):
    game.boot(page)
    assert game.wait_for(page, MENU, 90), 'no in-world title page'


def _new_life(page):
    """Tap on the open city with no life yet: the new-life form; fill it and start (Skip the introduction)."""
    page.mouse.click(683, 384)
    assert game.wait_for(page, "() => !!document.getElementById('nfName')", 20), 'the tap did not open the new-life form'
    assert page.evaluate("() => !document.getElementById('title').classList.contains('live')"), 'the form keeps the photograph'
    page.fill('#nfName', 'Tester'); page.select_option('#nfAge', '30'); page.select_option('#nfGender', 'woman')
    page.click('#nfGo'); page.click('#nfGo')
    assert game.wait_for(page, "() => /Skip/.test(document.getElementById('title').innerText)", 20)
    page.click('#iSkip')
    assert game.wait_for(page, "() => document.getElementById('title').hidden && window.__TS.S.flags.started", 60), 'the life did not start'


def test_menu_is_the_live_city_with_an_open_centre(browser, server):
    ctx, page, err = game.new_page(browser, 1366, 768, hook=True, realtime=True, title=True)
    page.set_default_timeout(120000)
    states = []
    page.expose_function('__rec', lambda s: states.append(s))
    page.add_init_script("addEventListener('stockholmsliv-state', e => window.__rec(e.detail))")
    try:
        _menu(page)
        assert page.evaluate(STATE) == 'MENU_IDLE'
        assert game.wait_for(page, "() => !document.getElementById('loading')", 30)
        assert 'MENU_IDLE' in states and 'GAMEPLAY' not in states, states
        bg = page.evaluate("() => getComputedStyle(document.getElementById('title')).backgroundImage")
        assert 'stadshuset' not in bg, 'the photograph is still behind the in-world menu'
        assert page.evaluate(CENTRE) == [], page.evaluate(CENTRE)
        # the game's own HUD is out of the picture; the menu camera frames the character
        assert page.evaluate("() => getComputedStyle(document.getElementById('board')).visibility") == 'hidden'
        assert page.evaluate("() => window.__TS.W.menuState()") == 'menu'
        assert page.evaluate("() => document.getElementById('tTap').innerText").lower() in ('tap to start a life', 'tryck för att börja ett liv')
        # an edge button opens its own screen and does not start play
        page.click('#tOpt')
        assert game.wait_for(page, "() => !!document.getElementById('oBack')", 10)
        assert page.evaluate(STATE) == 'MENU_IDLE' and not page.evaluate("() => document.getElementById('title').classList.contains('live')")
        page.click('#oBack')
        assert game.wait_for(page, MENU, 10)
        assert err.uncaught == [], err.uncaught
    finally:
        ctx.close()


def test_tap_continues_the_life_through_the_transition(browser, server):
    ctx, page, err = game.new_page(browser, 1366, 768, hook=True, realtime=True, title=True)
    page.set_default_timeout(120000)
    try:
        _menu(page)
        _new_life(page)
        assert game.wait_for(page, "() => window.__gameState() === 'GAMEPLAY'", 10)
        page.evaluate("() => window.__TS.save()")
        # back to the title page (as the Quit button does): the in-world menu again, with the life on the edge HUD
        page.evaluate("() => window.__T.showTitle(false)")
        assert game.wait_for(page, MENU, 30)
        assert page.evaluate(STATE) == 'MENU_IDLE'
        assert 'Tester' in page.evaluate("() => document.querySelector('#title .tlife').innerText")
        assert page.evaluate("() => document.getElementById('tTap').innerText").lower() in ('tap to play', 'tryck för att spela')
        pos = page.evaluate("() => JSON.stringify(window.__TS.S.pos)")
        cam0 = page.evaluate("() => window.__TS.W.camAt()")
        page.mouse.click(683, 300)
        assert game.wait_for(page, "() => window.__gameState() === 'TRANSITION_IN' || window.__gameState() === 'GAMEPLAY'", 5)
        assert game.wait_for(page, "() => window.__gameState() === 'GAMEPLAY' && document.getElementById('title').hidden", 15), page.evaluate(STATE)
        assert page.evaluate("() => window.__TS.W.menuState()") == 'off'
        cam1 = page.evaluate("() => window.__TS.W.camAt()")
        assert cam1 != cam0, 'the camera did not move from the menu anchor'
        assert page.evaluate("() => getComputedStyle(document.getElementById('board')).visibility") == 'visible'
        assert page.evaluate("() => JSON.stringify(window.__TS.S.pos)") == pos, 'the character moved'
        assert err.uncaught == [], err.uncaught
    finally:
        ctx.close()
