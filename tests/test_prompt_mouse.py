"""Station prompts answered with a real mouse (page.mouse): move, press, at least two frames, release.
Other tests call the game's functions or element.click(), so they cannot see a press and a release landing on different
elements. Run on an older index.html with SL_INDEX_HTML=<file> for the negative control."""
import json
import pytest
import game

pytestmark = [pytest.mark.browser, pytest.mark.hook]

FRAMES = "n => new Promise(r => { const f = () => n-- > 0 ? requestAnimationFrame(f) : r(); f() })"
# what the browser did with the mouse: the target of each event, and how often the prompt's contents were replaced
WATCH = """() => { const el = document.getElementById('csPrompt'), name = t => (t.className || t.id || t.tagName) + (t.isConnected ? '' : ' (removed)');
  window.__seen = {events: [], rebuilds: 0};
  for (const type of ['mousedown', 'mouseup', 'click']) document.addEventListener(type, e => window.__seen.events.push([type, name(e.target)]), true);
  new MutationObserver(l => { window.__seen.rebuilds += l.filter(m => m.type === 'childList').length }).observe(el, {childList: true}) }"""
SHOWN = "() => (document.querySelector('#csPrompt b') || {}).textContent || ''"


@pytest.fixture
def city(browser):
    ctx, page, err = game.new_page(browser, 1366, 768, hook=True)
    game.boot(page)
    if game.intro_shown(page):
        game.start_life(page)
    game.clear_overlays(page)
    yield page, err
    ctx.close()


def press_and_release(page, selector, frames=3):
    """The real input: the mouse goes to the button, presses, stays down for a few frames, and releases."""
    box = page.evaluate("s => { const b = document.querySelector(s).getBoundingClientRect(); return [b.left + b.width / 2, b.top + b.height / 2] }", selector)
    page.mouse.move(*box)
    page.evaluate(FRAMES, frames)
    page.mouse.down()
    page.evaluate(FRAMES, frames)
    page.mouse.up()


def report(page, name):
    """Kept for the review: what the browser saw, and the screen."""
    seen = page.evaluate("() => window.__seen")
    print(f'\n{name}: {json.dumps(seen)}')
    game.shot(page, f'prompt-mouse-{name}')
    return seen


def test_enter_station_with_mouse(city):
    """The street prompt at the station doors. It is rebuilt less often than the train's, so an older build can get this right by luck."""
    page, err = city
    page.evaluate("() => { const w = __T.CS_DOORS[0].w; __T.av.position.set(w.x, 0.01, w.z) }")
    assert game.wait_for(page, f"({SHOWN})() === 'Enter the station?'", 30), 'no "Enter the station?" prompt'
    page.evaluate(WATCH)
    press_and_release(page, '#csPrompt .y')
    entered = game.wait_for(page, "() => __T.CS.mode === 'station'", 60)
    seen = report(page, 'enter-station')
    assert entered, f'one click on Yes did not enter the station: {seen}'
    assert err.uncaught == []
