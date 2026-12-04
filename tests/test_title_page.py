"""A title page with Start, How to play, Settings and Saves; a short introduction shown once; settings that are remembered (index.html, showTitle)."""
import game
import pytest

STOCKHOLM_NOW = """() => { const p = window.StockholmLife['stockholm-time'].partsAt(Date.now());
  return {y: p.year, m: p.month, d: p.day, h: p.hour, min: p.minute} }"""
VISIBLE = "() => { const t = document.getElementById('title'); return !!t && !t.hidden && t.innerText }"


def test_title_intro_settings_flow(browser, server):
    ctx, page, err = game.new_page(browser, hook=True, realtime=True, title=True)
    page.set_default_timeout(90000)  # the software-GL browser is slow when the machine is busy
    try:
        game.boot(page)
        assert game.wait_for(page, "() => { const t = document.getElementById('title'); return t && !t.hidden && /Start/i.test(t.innerText) }", 60), 'no title page'
        text = page.evaluate(VISIBLE)
        for word in ('Stockholms', 'Start', 'Options', 'How to play'):
            assert word.lower() in text.lower(), (word, text)
        for gone in ('Settings', 'Saves', 'Load saved game'):
            assert gone.lower() not in text.lower(), (gone, text)   # Settings and saved games are inside Options
        # Settings: choose Low graphics and Live data off; both are remembered and survive a reload
        page.click('#tOpt')
        page.click('#oSet')
        page.fill('#sQ', '0')
        page.click('.tog[data-k="live"]')
        saved = page.evaluate("() => JSON.parse(localStorage.getItem('stockholmsliv-settings'))")
        assert saved['quality'] == 'low' and saved['live'] is False, saved
        page.click('#sBack')
        assert 'Control hints' in page.evaluate(VISIBLE)           # Back from Settings returns to Options
        page.click('#oBack')
        assert 'start' in page.evaluate(VISIBLE).lower()   # the main menu's labels are shown in capitals (LIV look)
        # Start: the first time the introduction shows; Skip goes straight into the game
        page.click('#tPlay')
        page.click('#cNew')
        _page1(page, name='Test Person')
        page.click('#nfGo')
        page.click('#nfGo')
        assert game.wait_for(page, "() => { const t = document.getElementById('title'); return t && !t.hidden && /Skip/.test(t.innerText) }", 20), 'no introduction'
        game.shot(page, 'title_intro')
        page.click('#iSkip')
        assert game.wait_for(page, "() => document.getElementById('title').hidden && window.__TS.S && window.__TS.S.name", 30), 'game did not start'
        assert page.evaluate("() => localStorage.getItem('stockholmsliv-intro-seen')") == '1'
        # the brand opens the title page again, now with Continue
        # (the arrival cutscene hides the control buttons for a while, so press it from the page)
        page.evaluate("() => window.__T.showTitle(false)")
        assert game.wait_for(page, "() => { const t = document.getElementById('title'); return t && !t.hidden && /Start/i.test(t.innerText) }", 10)
        page.click('#tPlay')
        # Continue is always listed now (owner, 2026-11-25), so check it can be pressed and is the main action
        assert game.wait_for(page, "() => { const t = document.getElementById('title'), c = document.getElementById('cCont'); return t && !t.hidden && c && !c.disabled && c.classList.contains('primary') }", 10)
        # in the game a Quit button asks whether to save, then returns to a fresh title page
        page.click('#cBack')
        assert page.locator('#tQuit').count() == 0, 'quit does not belong on the title page'
        page.evaluate("() => document.getElementById('quitBtn').click()")
        assert game.wait_for(page, "() => /save your game/i.test(document.querySelector('#modalRoot').innerText)", 10), 'no save prompt'
        page.click('#qCancel')
        assert page.evaluate("() => !document.querySelector('#modalRoot .modal')"), 'cancel did not close the prompt'
        page.evaluate("() => document.getElementById('quitBtn').click()")
        page.click('#qSave')
        page.wait_for_load_state('load')
        game.boot(page)
        assert game.wait_for(page, "() => { const t = document.getElementById('title'); return t && !t.hidden && /Start/i.test(t.innerText) }", 60), 'no title page after quitting'
        assert page.evaluate("() => !!localStorage.getItem('stockholm-life-v4')"), 'life not saved on quit'
        assert err.uncaught == [], err.uncaught
    finally:
        ctx.close()


def _jpeg_size(path):
    b = path.read_bytes()
    i = 2
    while i < len(b):
        assert b[i] == 0xFF, 'not a JPEG marker stream'
        m = b[i + 1]
        n = int.from_bytes(b[i + 2:i + 4], 'big')
        if m in (0xC0, 0xC1, 0xC2):
            return int.from_bytes(b[i + 7:i + 9], 'big'), int.from_bytes(b[i + 5:i + 7], 'big')
        i += 2 + n
    raise AssertionError('no size found')


def test_background_photos_are_there_in_three_sizes_and_credited():
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    html = (root / 'index.html').read_text(encoding='utf-8')
    for name, size in (('3840', (3840, 2160)), ('1920', (1920, 1080)), ('1280', (1280, 720))):
        f = root / 'assets' / 'title' / f'stadshuset-{name}.jpg'
        assert f.is_file(), f
        assert _jpeg_size(f) == size, (f, _jpeg_size(f))
        assert f'assets/title/stadshuset-{name}.jpg' in html
    # the 4K picture stays a sensible download
    assert (root / 'assets' / 'title' / 'stadshuset-3840.jpg').stat().st_size < 2_000_000
    # the owner asked for no label on the title page; the origin is recorded in assets/title/CREDITS.md
    assert 'imgcredit' not in html  # no label on the page (assets/title/CREDITS.md still records where the picture came from)


def test_title_is_one_row_on_a_phone(browser, server):
    ctx, page, err = game.new_page(browser, hook=True, realtime=True, title=True, width=390, height=800, mobile=True)
    page.set_default_timeout(90000)
    try:
        game.boot(page)
        assert game.wait_for(page, "() => { const t = document.getElementById('title'); return t && !t.hidden && /Start/i.test(t.innerText) }", 60)
        h = page.evaluate("() => { const e = document.querySelector('#title h1'); const r = e.getBoundingClientRect(); return {h: r.height, fs: parseFloat(getComputedStyle(e).fontSize), w: r.width, vw: innerWidth} }")
        assert h['h'] < h['fs'] * 1.4, h          # one line, not wrapped
        assert h['w'] <= h['vw'] - 16, h           # and it fits the screen
        assert err.uncaught == []
    finally:
        ctx.close()


def test_top_widgets_language_and_options(browser, server):
    """SV | EN top right, map credit bottom left, an Options screen (reference design from the owner)."""
    ctx, page, err = game.new_page(browser, hook=True, realtime=True, title=True)
    page.set_default_timeout(90000)
    try:
        game.boot(page)
        assert game.wait_for(page, "() => { const t = document.getElementById('title'); return t && !t.hidden && /Start/i.test(t.innerText) }", 60)
        now = page.evaluate(STOCKHOLM_NOW)
        # nothing top left any more: no date, clock or weather box
        assert page.evaluate("() => !document.getElementById('tWx')")
        # the map credit sits in the bottom-left corner and the AI label is gone
        r = page.evaluate("() => { const e = document.getElementById('tOsm'), b = e.getBoundingClientRect(); return {l: b.left, bot: innerHeight - b.bottom, txt: e.innerText, all: document.getElementById('title').innerText} }")
        assert r['l'] < 40 and r['bot'] < 40, r
        assert 'OpenStreetMap' in r['txt'] and 'contributors' in r['txt'], r
        assert 'AI' not in r['all'] and 'generated' not in r['all'].lower(), r
        # the in-world main menu's buttons, in the order of the design (owner, 2026-12-04: Load and New life on the edge HUD)
        order = page.evaluate("() => [...document.querySelectorAll('#titleCard button')].map(b => b.id)")
        assert order == ['tPlay', 'tLoad', 'tNew', 'tOpt', 'tHow'], order
        # language: Swedish changes the page and is remembered
        page.click('#tLang button[data-l="sv"]')
        # the main menu is in capitals through CSS, so innerText reads "STARTA": compare in lower case
        sv = page.evaluate("() => document.getElementById('titleCard').innerText").lower()
        assert 'starta' in sv and 'så spelar du' in sv, sv
        assert page.evaluate("() => localStorage.getItem('stockholmsliv-lang')") == 'sv'
        page.click('#tLang button[data-l="en"]')
        en = page.evaluate("() => document.getElementById('titleCard').innerText").lower()
        assert 'start' in en and 'how to play' in en and 'starta' not in en, en
        # options: switching the control hints off hides the hint line, and it is saved
        page.click('#tOpt')
        page.click('.tog[data-k="hints"]')
        assert page.evaluate("() => document.body.classList.contains('nohints')")
        assert page.evaluate("() => JSON.parse(localStorage.getItem('stockholmsliv-settings')).hints") is False
        assert err.uncaught == [], err.uncaught
    finally:
        ctx.close()


def test_title_name_uses_the_swedish_flag_colours(browser, server):
    ctx, page, err = game.new_page(browser, hook=True, realtime=True, title=True)
    page.set_default_timeout(90000)
    try:
        game.boot(page)
        assert game.wait_for(page, "() => { const t = document.getElementById('title'); return t && !t.hidden && /Start/i.test(t.innerText) }", 60)
        c = page.evaluate("() => { const h = document.querySelector('#title h1'), s = h.querySelector('span'), g = e => getComputedStyle(e); return {a: g(h).color, as: g(h).webkitTextStrokeColor, b: g(s).color, bs: g(s).webkitTextStrokeColor} }")
        assert c['a'] == 'rgb(254, 204, 2)' and c['as'] == 'rgb(0, 106, 167)', c   # STOCKHOLMS: flag yellow, flag-blue outline
        assert c['b'] == 'rgb(0, 106, 167)' and c['bs'] == 'rgb(254, 204, 2)', c   # LIV: flag blue, flag-yellow outline
        assert err.uncaught == [], err.uncaught
    finally:
        ctx.close()


def test_title_blocks_the_game_and_buttons_animate(browser, server):
    """Until the player chooses on the title page nothing else answers; the buttons animate on hover."""
    ctx, page, err = game.new_page(browser, hook=True, realtime=True, title=True)
    page.set_default_timeout(90000)
    try:
        game.boot(page)
        assert game.wait_for(page, "() => { const t = document.getElementById('title'); return t && !t.hidden && /Start/i.test(t.innerText) && window.__TS && window.__TS.S }", 60)
        before = page.evaluate("() => JSON.stringify(window.__TS.S.pos)")
        for k in ('w', 'a', 's', 'd', 'e', 'ArrowUp'):
            page.keyboard.down(k)
        page.wait_for_timeout(1500)
        for k in ('w', 'a', 's', 'd', 'e', 'ArrowUp'):
            page.keyboard.up(k)
        assert page.evaluate("() => JSON.stringify(window.__TS.S.pos)") == before, 'the avatar moved behind the title page'
        assert page.evaluate("() => document.body.classList.contains('titleopen')")
        assert page.evaluate("() => !document.querySelector('.modal')"), 'a dialog opened behind the title page'
        # hover: the button lifts and widens its lettering
        t0 = page.evaluate("() => { const b = document.getElementById('tOpt'); const s = getComputedStyle(b); return [s.transform, s.letterSpacing] }")
        page.hover('#tOpt')
        page.wait_for_timeout(500)
        t1 = page.evaluate("() => { const b = document.getElementById('tOpt'); const s = getComputedStyle(b); return [s.transform, s.letterSpacing] }")
        assert t0 != t1 and t1[0] != 'none', (t0, t1)
        assert err.uncaught == [], err.uncaught
    finally:
        ctx.close()


def test_time_is_stockholm_even_when_the_device_clock_is_wrong(browser, server):
    """The device clock is set three hours wrong; the game still gets the true time from the server's Date header."""
    import time
    skew = "const R = Date, OFF = 3 * 3600e3; class D extends R { constructor(...a) { a.length ? super(...a) : super(R.now() + OFF) } static now() { return R.now() + OFF } } Date = D;"
    ctx, page, err = game.new_page(browser, hook=True, realtime=True, title=True, init_script=skew)
    page.set_default_timeout(90000)
    try:
        game.boot(page)
        assert game.wait_for(page, "() => { const t = document.getElementById('title'); return t && !t.hidden && /Start/i.test(t.innerText) }", 60)
        got = page.evaluate("() => ({device: Date.now(), true_: window.StockholmLife['stockholm-time'].nowMs(), off: window.StockholmLife['stockholm-time'].getOffset()})")
        real = time.time() * 1000
        assert abs(got['device'] - real - 3 * 3600e3) < 5000, got        # the device really was three hours ahead
        assert abs(got['true_'] - real) < 4000, (got, real)               # and the game's time is still the true time
        assert err.uncaught == [], err.uncaught
    finally:
        ctx.close()


def test_no_ringing_on_the_title_page(browser, server):
    ctx, page, err = game.new_page(browser, hook=True, realtime=True, title=True)
    page.set_default_timeout(90000)
    try:
        game.boot(page)
        assert game.wait_for(page, "() => { const t = document.getElementById('title'); return !!(t && !t.hidden && window.__T && window.__T.incomingCall) }", 60)
        for _ in range(5):
            page.evaluate("() => window.__T.incomingCall()")
        page.wait_for_timeout(800)
        assert page.evaluate("() => document.querySelectorAll('.callscr,.ringing').length") == 0, 'a phone call showed on the title page'
        assert err.uncaught == [], err.uncaught
    finally:
        ctx.close()


HOVER_YELLOW = 'rgb(255, 216, 58)'          # #ffd83a, the main-menu button under the mouse
START_YELLOW = 'rgb(254, 204, 2)'           # --yellow, Start when no other button is under the mouse
LIV_BLUE = 'rgb(0, 106, 167)'                  # --blue: the other buttons, like LIV in the title
BG = "getComputedStyle(document.getElementById('{}')).backgroundColor"


def test_only_the_main_menu_button_under_the_mouse_is_yellow(browser, server):
    """Owner, 2026-11-25: Start, Options and How to play look like the title's LIV (blue, a yellow outline, capitals); the
    one under the mouse turns yellow, not only Start; while the mouse is on Options or How to play, Start turns blue like
    the others, so only one button is yellow; when the mouse leaves, Start is yellow again. The mouse is moved to each
    button's centre (no wait for the animated button to be still)."""
    ctx, page, err = game.new_page(browser, hook=True, realtime=True, title=True, width=1366, height=768)
    page.set_default_timeout(90000)
    try:
        game.boot(page)
        assert game.wait_for(page, "() => { const t = document.getElementById('title'); return t && !t.hidden && /Start/i.test(t.innerText) && document.getElementById('tHow') }", 60), 'no title page'
        page.evaluate("() => document.activeElement && document.activeElement.blur()")  # keyboard focus also turns a button yellow
        look = page.evaluate("() => ['tPlay', 'tOpt', 'tHow'].map(i => { const s = getComputedStyle(document.getElementById(i)); return [s.textTransform, s.borderTopColor, s.color] })")
        assert look == [['uppercase', 'rgb(0, 106, 167)', 'rgb(20, 35, 58)']] + [['uppercase', 'rgb(254, 204, 2)', 'rgb(255, 255, 255)']] * 2, look

        def colours_become(want):
            js = '() => ' + ' && '.join(f"{BG.format(b)} === '{c}'" for b, c in want.items())
            ok = game.wait_for(page, js, 60)
            got = page.evaluate('() => ({' + ', '.join(f"{b}: {BG.format(b)}" for b in want) + '})')
            return ok, got

        for b in ('tPlay', 'tOpt', 'tHow'):
            box = page.evaluate(f"() => {{ const r = document.getElementById('{b}').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2] }}")
            page.mouse.move(*box)
            want = {k: HOVER_YELLOW if k == b else LIV_BLUE for k in ('tPlay', 'tOpt', 'tHow')}
            ok, got = colours_become(want)
            assert ok, f'mouse on {b}: want {want}, got {got}'
        page.mouse.move(5, 760)
        want = {'tPlay': START_YELLOW, 'tOpt': LIV_BLUE, 'tHow': LIV_BLUE}
        ok, got = colours_become(want)
        assert ok, f'mouse away: want {want}, got {got}'
        assert err.uncaught == [], err.uncaught
    finally:
        ctx.close()


def test_title_buttons_are_a_narrow_column(browser, server):
    ctx, page, err = game.new_page(browser, hook=True, realtime=True, title=True, width=1366, height=768)
    page.set_default_timeout(90000)
    try:
        game.boot(page)
        assert game.wait_for(page, "() => { const t = document.getElementById('title'); return t && !t.hidden && /Start/i.test(t.innerText) }", 60)
        w = page.evaluate("() => [...document.querySelectorAll('#titleCard .btns button')].map(b => b.offsetWidth)")  # layout width: a focused button is drawn slightly larger
        assert len(w) == 5 and max(w) <= 262, w
        assert err.uncaught == [], err.uncaught
    finally:
        ctx.close()


def _page1(page, nat='SE', status=None, name='Tester', age='30', gender='woman'):
    page.fill('#nfName', name)
    if age:
        page.select_option('#nfAge', age)
    if gender:
        page.select_option('#nfGender', gender)
    if nat != 'SE':
        page.select_option('#nfNat', nat)
        if status:
            page.select_option('#nfStatus', status)


def test_start_choice_load_and_new_life_form(browser, server):
    """Start opens: load saved game or start a new life; Back returns; the form decides born-in-Sweden, the home town and the status."""
    ctx, page, err = game.new_page(browser, hook=True, realtime=True, title=True)
    page.set_default_timeout(90000)
    try:
        game.boot(page)
        assert game.wait_for(page, "() => { const t = document.getElementById('title'); return t && !t.hidden && /Start/i.test(t.innerText) }", 60)
        page.click('#tPlay')
        txt = page.evaluate("() => document.getElementById('titleCard').innerText")
        # Owner, 2026-11-25: Start always offers Continue, Load and a new life (before, Continue only appeared once a life
        # existed and Load only inside Options). Nothing saved yet: Continue is there, greyed, and says why.
        for want in ('Continue your life', 'Load a saved game', 'Start a new life', 'Back'):
            assert want in txt, (want, txt)
        assert page.evaluate("() => document.getElementById('cCont').disabled") is True
        assert 'No life yet' in page.evaluate("() => document.getElementById('cNote').innerText")
        assert page.evaluate("() => document.getElementById('cNew').classList.contains('primary')"), 'with no life, a new life is the main action'
        # Load opens the saved games (nothing saved yet); Back returns to Start
        page.evaluate("() => document.getElementById('cLoad').click()")
        assert game.wait_for(page, "() => /No saved lives yet/.test(document.getElementById('titleCard').innerText) && document.getElementById('lBack')", 30)
        page.evaluate("() => document.getElementById('lBack').click()")
        assert game.wait_for(page, "() => !!document.getElementById('cLoad')", 30), 'Back from Load did not return to Start'
        # Saved games are also inside Options: nothing saved yet, Back returns to Options
        page.click('#cBack')
        page.click('#tOpt')
        page.click('#oSaves')
        assert 'No saved lives yet' in page.evaluate("() => document.getElementById('titleCard').innerText")
        page.click('#lBack')
        assert 'Control hints' in page.evaluate("() => document.getElementById('titleCard').innerText")
        page.click('#oBack')
        page.click('#tPlay')
        page.click('#cNew')
        disp = lambda q: page.evaluate("(q) => getComputedStyle(document.querySelector(q)).display", q)
        # placeholders: nothing is prefilled
        assert page.evaluate("() => document.getElementById('nfName').placeholder") == 'Fill in your name'
        assert page.evaluate("() => document.getElementById('nfName').value") == ''
        # age is a drop-down, 16 to 90
        ages = page.evaluate("() => [...document.querySelectorAll('#nfAge option')].map(o => o.value).filter(Boolean)")
        assert ages[0] == '16' and ages[-1] == '90' and len(ages) == 75, (ages[:2], ages[-2:], len(ages))
        # every gender identity is on offer
        gens = page.evaluate("() => [...document.querySelectorAll('#nfGender option')].map(o => o.value).filter(Boolean)")
        for g in ('woman', 'man', 'nonbinary', 'transwoman', 'transman', 'genderqueer', 'genderfluid', 'agender', 'bigender', 'twospirit', 'intersex', 'questioning', 'other', 'nosay'):
            assert g in gens, (g, gens)
        # validation messages come one at a time, before a gender is chosen
        page.click('#nfGo')
        assert page.evaluate("() => document.getElementById('nfErr').innerText") == 'Please enter a name.'
        page.fill('#nfName', 'Aisha')
        page.click('#nfGo')
        assert page.evaluate("() => document.getElementById('nfErr').innerText") == 'Please select your age.'
        page.select_option('#nfAge', '30')
        page.click('#nfGo')
        assert page.evaluate("() => document.getElementById('nfErr').innerText") == 'Please select your gender identity.'
        assert disp('#nfGenderTextRow') == 'none'
        page.select_option('#nfGender', 'other')
        assert disp('#nfGenderTextRow') != 'none'
        # all the world's countries, Sweden first
        n = page.evaluate("() => [...document.querySelectorAll('#nfNat option')].map(o => o.value)")
        assert len(n) == 197 and n[0] == 'SE' and 'NG' in n and 'VA' in n and 'TW' in n, (len(n), n[:3])
        # Swedish nationality: born here, a Swedish home town, no immigration status
        assert 'Born in Sweden: yes' in page.evaluate("() => document.getElementById('nfBorn').innerText")
        assert disp('#nfStatusRow') == 'none' and disp('#nfTownRow') != 'none'
        towns = page.evaluate("() => [...document.querySelectorAll('#nfTown option')].map(o => o.value)")
        assert towns[0] == 'Stockholm' and 'Göteborg' in towns, towns
        # another nationality: born abroad, the home town list becomes that country's, and the four statuses appear
        page.select_option('#nfNat', 'NG')
        assert 'Born in Sweden: no' in page.evaluate("() => document.getElementById('nfBorn').innerText")
        assert disp('#nfStatusRow') != 'none'
        towns = page.evaluate("() => [...document.querySelectorAll('#nfTown option')].map(o => o.value)")
        assert 'Lagos' in towns and 'Stockholm' not in towns and towns[-1] == '__other', towns
        opts = page.evaluate("() => [...document.querySelectorAll('#nfStatus option')].map(o => o.value)")
        assert opts == ['temporary', 'asylum', 'permanent', 'student'], opts
        page.select_option('#nfTown', '__other')
        assert disp('#nfTownTextRow') != 'none'
        # an EU citizen gets the two statuses that make sense
        page.select_option('#nfNat', 'DE')
        opts = page.evaluate("() => [...document.querySelectorAll('#nfStatus option')].map(o => o.value)")
        assert opts == ['eu', 'student'], opts
        page.select_option('#nfGender', 'transwoman')
        page.click('#nfGo')
        # step 2: background and about you
        assert 'step 2 / 2' in page.evaluate("() => document.getElementById('titleCard').innerText").lower()
        edu = page.evaluate("() => [...document.querySelectorAll('#nfEdu option')].map(o => o.value)")
        assert edu == ['none', 'basic', 'upper', 'uni', 'phd'], edu          # including no formal education
        # languages: add as many as you speak; each added one leaves the list; tap one to remove it
        langs = lambda: page.evaluate("() => [...document.querySelectorAll('#nfLangList button')].map(b => b.dataset.c)")
        assert langs() == [], langs()
        page.select_option('#nfLang', 'sv'); page.click('#nfLangAdd')
        page.select_option('#nfLang', 'en'); page.select_option('#nfLangLv', 'fluent'); page.click('#nfLangAdd')
        page.select_option('#nfLang', 'ar'); page.click('#nfLangAdd')
        assert langs() == ['sv', 'en', 'ar'], langs()
        assert page.evaluate("() => document.querySelector('#nfLang option[value=\"en\"]') === null"), 'an added language must leave the list'
        page.click('#nfLangList button[data-c="ar"]')
        assert langs() == ['sv', 'en'], langs()
        page.click('.chips[data-k="skills"] button:nth-child(1)')
        for i in range(2, 6):
            page.click(f'.chips[data-k="skills"] button:nth-child({i})')
        assert 'most you can' in page.evaluate("() => document.getElementById('nfErr').innerText")
        page.click('#nfBack')
        assert page.evaluate("() => document.getElementById('nfName').value") == 'Aisha'   # step 1 kept what you wrote
        page.click('#nfBack')
        assert page.evaluate("() => !!document.getElementById('cNew')")
        assert err.uncaught == [], err.uncaught
    finally:
        ctx.close()


def _start(page, nat='SE', status=None, extra=None):
    page.click('#tPlay')
    page.click('#cNew')
    _page1(page, nat, status)
    page.click('#nfGo')
    if extra:
        extra(page)
    page.click('#nfGo')
    game.wait_for(page, "() => { const t = document.getElementById('title'); return t && !t.hidden && /Skip/.test(t.innerText) }", 20)
    page.click('#iSkip')
    assert game.wait_for(page, "() => document.getElementById('title').hidden && window.__TS.S && window.__TS.S.name === 'Tester'", 60), 'the life did not start'


@pytest.mark.parametrize('nat,status,bg,permit', [
    ('SE', None, 'local', 1), ('NG', 'temporary', 'newcomer', 0), ('NG', 'asylum', 'asylum', 'asylum'),
    ('NG', 'permanent', 'permanent', 1), ('NG', 'student', 'student', 0), ('NO', 'eu', 'newcomer', 1)])
def test_form_choices_start_the_right_kind_of_life(browser, server, nat, status, bg, permit):
    ctx, page, err = game.new_page(browser, hook=True, realtime=True, title=True)
    page.set_default_timeout(90000)
    try:
        game.boot(page)
        assert game.wait_for(page, "() => { const t = document.getElementById('title'); return t && !t.hidden && /Start/i.test(t.innerText) }", 60)
        _start(page, nat, status)
        got = page.evaluate("() => ({bg: window.__TS.S.bg, permit: window.__TS.S.docs.permit, status: (window.__TS.S.origin || {}).status || '', age: window.__TS.S.me && window.__TS.S.me.age, gl: window.__TS.S.me && window.__TS.S.me.genderLabel, g: window.__TS.S.me && window.__TS.S.me.gender})")
        assert got['bg'] == bg and got['permit'] == permit, got
        assert got['status'] == ({'eu': ''}.get(status, status) or ''), got
        assert got['age'] == 30 and got['gl'] == 'Woman' and got['g'] == 'f', got
        langs = page.evaluate("() => window.__TS.S.me.languages")
        assert langs == ([{'l': 'Swedish', 'lv': 'fluent'}] if nat == 'SE' else []), langs   # a person born here starts with Swedish
        assert err.uncaught == [], err.uncaught
    finally:
        ctx.close()


def test_background_details_reach_the_life(browser, server):
    """Education, profession, skills, personality, interests, about-you text, home town and gender identity are kept."""
    ctx, page, err = game.new_page(browser, hook=True, realtime=True, title=True)
    page.set_default_timeout(90000)
    try:
        game.boot(page)
        assert game.wait_for(page, "() => { const t = document.getElementById('title'); return t && !t.hidden && /Start/i.test(t.innerText) }", 60)

        def extra(pg):
            pg.select_option('#nfEdu', 'uni')
            pg.fill('#nfProf', 'nurse')
            pg.click('.chips[data-k="skills"] button:nth-child(4)')       # Care work
            pg.click('.chips[data-k="traits"] button:nth-child(10)')      # Kind
            pg.click('.chips[data-k="hobbies"] button:nth-child(4)')      # Music
            pg.select_option('#nfLang', 'sv'); pg.select_option('#nfLangLv', 'basic'); pg.click('#nfLangAdd')
            pg.select_option('#nfLang', 'fr'); pg.select_option('#nfLangLv', 'fluent'); pg.click('#nfLangAdd')
            pg.fill('#nfBio', 'I want to work in care in Stockholm.')
        # a non-Swedish life with a chosen home town: Lagos
        page.click('#tPlay'); page.click('#cNew'); _page1(page, 'NG', 'temporary', gender='nonbinary'); page.select_option('#nfTown', 'Lagos'); page.click('#nfGo')
        extra(page)
        page.click('#nfGo')
        game.wait_for(page, "() => { const t = document.getElementById('title'); return t && !t.hidden && /Skip/.test(t.innerText) }", 20)
        page.click('#iSkip')
        assert game.wait_for(page, "() => document.getElementById('title').hidden && window.__TS.S && window.__TS.S.name === 'Tester'", 60)
        me = page.evaluate("() => window.__TS.S.me")
        assert me['edu'] == 'uni' and me['prof'] == 'nurse' and me['skills'] == ['Care work'] and me['traits'] == ['kind'] and me['hobbies'] == ['Music'], me
        assert me['homeTown'] == 'Lagos' and me['genderLabel'] == 'Non-binary' and me['gender'] == 'x' and me['bornSweden'] is False, me
        assert me['bio'] == 'I want to work in care in Stockholm.', me
        assert me['languages'] == [{'l': 'Swedish', 'lv': 'basic'}, {'l': 'French', 'lv': 'fluent'}], me['languages']
        assert page.evaluate("() => window.__TS.S.svenska") >= 15
        assert err.uncaught == [], err.uncaught
    finally:
        ctx.close()


def test_sign_in_and_create_account_screens(browser, server):
    """Sign in top right beside the language switch, and inside Options; an honest screen while accounts are not switched on: nothing is sent or stored.
    Hidden since the owner's request of 2026-11-30, so this runs with SHOW_SOON on."""
    ctx, page, err = game.new_page(browser, hook=True, realtime=True, title=True, soon=True)
    page.set_default_timeout(90000)
    try:
        game.boot(page)
        assert game.wait_for(page, "() => { const t = document.getElementById('title'); return t && !t.hidden && /Start/i.test(t.innerText) }", 60)
        r = page.evaluate("() => { const b = document.getElementById('tAcctBtn').getBoundingClientRect(), l = document.getElementById('tLang').getBoundingClientRect(); return {right: innerWidth - b.right, t: b.top, txt: document.getElementById('tAcctBtn').innerText, gap: l.left - b.right, langRight: innerWidth - l.right} }")
        assert r['t'] < 60 and r['txt'] == 'Sign in', r
        assert r['langRight'] < 40 and 0 <= r['gap'] < 30, r                     # top right, next to the language switch
        page.click('#tAcctBtn')
        card = lambda: page.evaluate("() => document.getElementById('titleCard').innerText")
        assert 'Log in' in card() and 'Create account' in card(), card()
        assert page.evaluate("() => document.querySelectorAll('.prov').length") == 4
        for name in ('Google', 'Facebook', 'Apple', 'Microsoft'):
            assert f'Continue with {name}' in card(), name
        # a provider button says plainly that accounts are not on yet
        page.click('.prov[data-p="google"]')
        assert 'not switched on yet' in page.evaluate("() => document.getElementById('acNote').innerText")
        # e-mail checks
        page.click('#acGo')
        assert page.evaluate("() => document.getElementById('acErr').innerText") == 'Enter a valid e-mail address.'
        page.fill('#acEmail', 'not-an-address')
        page.click('#acGo')
        assert page.evaluate("() => document.getElementById('acErr').innerText") == 'Enter a valid e-mail address.'
        page.fill('#acEmail', 'player@example.com')
        page.click('#acGo')
        assert 'Nothing was sent or stored' in page.evaluate("() => document.getElementById('acNote').innerText")
        stored = page.evaluate("() => JSON.stringify(Object.keys(localStorage).map(k => k + '=' + localStorage.getItem(k)))")
        assert 'player@example.com' not in stored, 'the address must not be stored'
        # create account: name and both ticks are needed
        page.click('#acTabCreate')
        assert 'Create account' in page.evaluate("() => document.querySelector('#titleCard h2').innerText")
        page.click('#acGo')
        assert page.evaluate("() => document.getElementById('acErr').innerText") == 'Fill in a display name.'
        page.fill('#acName', 'Aisha')
        page.click('#acGo')
        assert page.evaluate("() => document.getElementById('acErr').innerText") == 'Please tick both boxes to continue.'
        page.check('#acAge'); page.check('#acTerms')
        page.click('#acGo')
        assert 'not switched on yet' in page.evaluate("() => document.getElementById('acNote').innerText")
        # Swedish: the pill and the screen change language and keep the tab
        page.click('#tLang button[data-l="sv"]')
        assert 'Skapa konto' in page.evaluate("() => document.querySelector('#titleCard h2').innerText")
        page.click('#tLang button[data-l="en"]')
        # a guest simply goes back
        page.click('#acGuest')
        assert page.evaluate("() => !!document.getElementById('tPlay')")
        # inside Options too, and Back returns to Options
        page.click('#tOpt')
        page.click('#oAcct')
        assert 'Log in' in card()
        page.click('#acGuest')
        assert 'Control hints' in card()
        assert err.uncaught == [], err.uncaught
    finally:
        ctx.close()


def test_sign_in_is_icon_only_on_a_phone(browser, server):
    ctx, page, err = game.new_page(browser, hook=True, realtime=True, title=True, width=390, height=800, mobile=True, soon=True)
    page.set_default_timeout(90000)
    try:
        game.boot(page)
        assert game.wait_for(page, "() => { const t = document.getElementById('title'); return t && !t.hidden && /Start/i.test(t.innerText) }", 60)
        r = page.evaluate("() => { const b = document.getElementById('tAcctBtn'), l = document.getElementById('tLang'); return {txt: b.innerText.trim(), w: b.getBoundingClientRect().width, h: b.getBoundingClientRect().height, label: b.getAttribute('aria-label'), sw: document.documentElement.scrollWidth, vw: innerWidth, overlap: b.getBoundingClientRect().right > l.getBoundingClientRect().left} }")
        assert r['txt'] == '' and r['label'] == 'Sign in', r       # icon only, but still labelled for screen readers
        assert r['w'] >= 36 and r['h'] >= 36, r                     # a comfortable touch target
        assert not r['overlap'] and r['sw'] <= r['vw'], r
        assert err.uncaught == [], err.uncaught
    finally:
        ctx.close()


def test_options_sound_settings_reload_reset_and_saved_games(browser, server):
    ctx, page, err = game.new_page(browser, hook=True, realtime=True, title=True)
    page.set_default_timeout(90000)
    try:
        game.boot(page)
        assert game.wait_for(page, "() => { const t = document.getElementById('title'); return t && !t.hidden && /Start/i.test(t.innerText) }", 60)
        card = lambda: page.evaluate("() => document.getElementById('titleCard').innerText")
        on = lambda k: page.evaluate("(k) => document.querySelector(`.tog[data-k=\"${k}\"]`).getAttribute('aria-checked')", k)
        # Options: hints, weather tips and sound are switches, with their state exposed to screen readers
        page.click('#tOpt')
        assert 'Sound' in card() and 'Station sounds' in card()
        assert page.evaluate("() => document.querySelectorAll('#titleCard .tog').length") == 3
        assert page.evaluate("() => document.querySelectorAll('#titleCard .seg[data-k=\"sound\"]').length") == 0     # no On/Off buttons any more
        assert page.evaluate("() => document.querySelector('.tog[data-k=\"sound\"]').getAttribute('role')") == 'switch'
        assert on('sound') == 'true'
        page.click('.tog[data-k="sound"]')
        assert page.evaluate("() => localStorage.getItem('sl-cs-sound')") == '0'          # the game's own station-sound switch
        assert on('sound') == 'false'
        page.click('.tog[data-k="sound"]')
        assert page.evaluate("() => localStorage.getItem('sl-cs-sound')") == '1' and on('sound') == 'true'
        # Settings: a change offers Reload now; Reset puts everything back
        page.click('#oSet')
        assert page.evaluate("() => document.getElementById('sReload').hidden")
        assert page.evaluate("() => document.getElementById('sQ').type") == 'range'
        assert page.evaluate("() => document.querySelectorAll('.seg[data-k=\"quality\"]').length") == 0     # a slider now, not three buttons
        page.fill('#sQ', '2')
        assert page.evaluate("() => document.getElementById('sQ').getAttribute('aria-valuetext')") == 'High'
        assert not page.evaluate("() => document.getElementById('sReload').hidden")
        assert 'Saved' in page.evaluate("() => document.getElementById('sNote').innerText")
        page.click('#sReset')
        assert page.evaluate("() => [document.getElementById('sQ').value, document.getElementById('sQ').getAttribute('aria-valuetext')]") == ['1', 'Auto']
        assert page.evaluate("() => document.querySelector('.tog[data-k=\"live\"]').getAttribute('aria-checked')") == 'true'
        assert page.evaluate("() => JSON.parse(localStorage.getItem('stockholmsliv-settings')).quality") == 'auto'
        page.click('#sBack')
        # Saved games: nothing saved shows only the message, no empty slots
        page.click('#oSaves')
        txt = card()
        assert 'No saved lives yet' in txt and 'Empty' not in txt and 'Slot' not in txt, txt
        # the buttons: Manage first, Back last
        order = page.evaluate("() => [...document.querySelectorAll('#titleCard button')].map(b => b.id)")
        assert order[-1] == 'lBack' and 'lManage' in order, order
        assert err.uncaught == [], err.uncaught
    finally:
        ctx.close()


def test_saved_games_lists_only_real_lives(browser, server):
    ctx, page, err = game.new_page(browser, hook=True, realtime=True, title=True)
    page.set_default_timeout(90000)
    try:
        game.boot(page)
        assert game.wait_for(page, "() => { const t = document.getElementById('title'); return t && !t.hidden && /Start/i.test(t.innerText) }", 60)
        _start(page)
        page.evaluate("() => window.__T.showTitle(false)")
        assert game.wait_for(page, "() => { const t = document.getElementById('title'); return t && !t.hidden && /Start/i.test(t.innerText) }", 10)
        page.click('#tOpt')
        page.click('#oSaves')
        txt = page.evaluate("() => document.getElementById('titleCard').innerText")
        assert 'Slot 1' in txt and 'Tester' in txt and 'Current' in txt and 'Day 1' in txt, txt
        assert 'Empty' not in txt and 'Slot 2' not in txt, txt
        assert err.uncaught == [], err.uncaught
    finally:
        ctx.close()


def test_about_credits_done_and_resume_card(browser, server):
    ctx, page, err = game.new_page(browser, hook=True, realtime=True, title=True)
    page.set_default_timeout(90000)
    try:
        game.boot(page)
        assert game.wait_for(page, "() => { const t = document.getElementById('title'); return t && !t.hidden && /Start/i.test(t.innerText) }", 60)
        card = lambda: page.evaluate("() => document.getElementById('titleCard').innerText")
        # Settings ends with Done (changes save by themselves), Reset to defaults, and an Apply button only after a change
        page.click('#tOpt'); page.click('#oSet')
        txt = card()
        assert 'Done' in txt and 'Reset to defaults' in txt, txt
        assert page.evaluate("() => document.getElementById('sReload').hidden")      # nothing to apply until something changes
        page.fill('#sQ', '2')
        assert 'Saved' in page.evaluate("() => document.getElementById('sNote').innerText")
        assert not page.evaluate("() => document.getElementById('sReload').hidden")
        assert 'Apply now' in page.evaluate("() => document.getElementById('sReload').innerText")
        page.click('#sBack')
        # About and credits lists the real sources, and Back returns to Options
        page.click('#oAbout')
        txt = card()
        for src in ('OpenStreetMap', 'GeoNames', 'Open-Meteo', 'SL Transport API', 'frankfurter.dev', 'adsbdb.com', 'Jost', 'three.js'):
            assert src in txt, (src, txt)
        assert page.evaluate("() => document.querySelectorAll('#titleCard a[rel=noopener]').length") >= 5
        page.click('#abBack')
        assert 'Control hints' in card()
        page.click('#oBack')
        # Swedish wording
        page.click('#tLang button[data-l="sv"]')
        page.click('#tOpt'); page.click('#oSet')
        assert 'Klar' in card() and 'Återställ standard' in card()
        page.click('#sBack'); page.click('#oBack')
        page.click('#tLang button[data-l="en"]')
        # Continue shows who you would continue as
        _start(page)
        page.evaluate("() => window.__T.showTitle(false)")
        assert game.wait_for(page, "() => { const t = document.getElementById('title'); return t && !t.hidden && /Start/i.test(t.innerText) }", 10)
        page.click('#tPlay')
        r = page.evaluate("() => { const e = document.querySelector('#titleCard .resume'); return e ? e.innerText : '' }")
        assert 'Tester' in r and 'Day 1' in r, r
        assert err.uncaught == [], err.uncaught
    finally:
        ctx.close()


def test_ringing_phone_shakes_and_pulses(browser, server):
    ctx, page, err = game.new_page(browser, hook=True)
    page.set_default_timeout(90000)
    try:
        game.boot(page)
        game.start_life(page)
        page.evaluate("() => { window.__TS.S.hour = 12 }")
        shown = False
        for _ in range(40):
            page.evaluate("() => { document.querySelector('#modalRoot').innerHTML = ''; window.__T.incomingCall() }")
            if page.evaluate("() => !!document.querySelector('.ringing .ringico')"):
                shown = True
                break
        assert shown, 'no incoming call appeared'
        anim = page.evaluate("() => getComputedStyle(document.querySelector('.ringico svg')).animationName")
        assert anim == 'ringShake', anim
        assert page.evaluate("() => document.body.classList.contains('ringing-on')")
        page.evaluate("() => document.querySelector('.ringing .no').click()")
        assert page.evaluate("() => !document.body.classList.contains('ringing-on')"), 'ringing state stayed after declining'
        assert err.uncaught == [], err.uncaught
    finally:
        ctx.close()


def test_title_has_no_tagline_or_button_backgrounds_and_the_first_o_loads(browser, server):
    import pathlib
    html = (pathlib.Path(__file__).resolve().parent.parent / 'index.html').read_text()
    # the loading screen shows progress only in the first O of the wordmark
    assert 'St<em class="lo" id="loadO">o</em>ckholms' in html, 'the first o is not the loader'
    ctx, page, err = game.new_page(browser, hook=True, realtime=True, title=True)
    page.set_default_timeout(90000)
    try:
        game.boot(page)
        assert game.wait_for(page, "() => { const t = document.getElementById('title'); return t && !t.hidden && /Start/i.test(t.innerText) }", 60)
        text = page.evaluate("() => document.getElementById('title').innerText")
        assert 'real map' not in text.lower() and 'live a life' not in text.lower(), text
        pr = page.evaluate("() => { const b = document.querySelector('#tLang button[aria-pressed=true]'); const c = getComputedStyle(b), a = getComputedStyle(b, '::before'); return [c.backgroundColor, a.height, a.backgroundColor] }")
        assert pr[0] == 'rgba(0, 0, 0, 0)' and pr[1] == '3px' and pr[2] == 'rgb(254, 204, 2)', ('the selected language is a bar, not a background', pr)
        for sel in ('#tAcct', '#tLang'):
            bg = page.evaluate("s => { const c = getComputedStyle(document.querySelector(s)); return [c.backgroundColor, c.backgroundImage, c.borderTopWidth] }", sel)
            assert bg[0] in ('rgba(0, 0, 0, 0)', 'transparent') and bg[1] == 'none' and bg[2] == '0px', (sel, bg)
        assert err.uncaught == [], err.uncaught
    finally:
        ctx.close()


# ---------- nothing "coming soon" on the title page (owner, 2026-11-30: "hide the Comming soon") ----------
HIDDEN_JS = """() => { const t = document.getElementById('title'), a = document.getElementById('tAcct'), l = document.getElementById('tLang').getBoundingClientRect();
  return {gone: t.querySelectorAll('.stores,.store,.storerow,.stsoon,.prov,.soon,#tAcctBtn,#oAcct,#acEmail,#acGo').length,
          acct: [a.innerHTML, getComputedStyle(a).display], imgs: [...document.querySelectorAll('img')].filter(i => (i.getAttribute('src') || '').includes('assets/stores')).length,
          text: t.innerText, labels: [...t.querySelectorAll('[aria-label]')].map(e => e.getAttribute('aria-label')).join('|'),
          langRight: innerWidth - l.right, langTop: l.top, sw: document.documentElement.scrollWidth, vw: innerWidth} }"""


@pytest.mark.parametrize('width,height,mobile', [(1366, 768, False), (390, 844, True)], ids=['desktop', 'phone'])
def test_nothing_coming_soon_is_shown_focusable_or_loaded(browser, server, width, height, mobile):
    ctx, page, err = game.new_page(browser, hook=True, realtime=True, title=True, width=width, height=height, mobile=mobile)
    page.set_default_timeout(90000)
    asked = []
    page.on('request', lambda r: asked.append(r.url) if 'assets/stores' in r.url else None)
    try:
        # a stored value a later account feature might own stays as it was
        ctx.add_init_script("try{localStorage.setItem('stockholmsliv-account-example','keep me')}catch(e){}")
        game.boot(page)
        assert game.wait_for(page, "() => { const t = document.getElementById('title'); return t && !t.hidden && /Start/i.test(t.innerText) }", 60)

        def check(where):
            r = page.evaluate(HIDDEN_JS)
            assert r['gone'] == 0 and r['imgs'] == 0 and r['acct'] == ['', 'none'], (where, r)
            said = (r['text'] + '|' + r['labels']).lower()
            for word in ('coming soon', 'kommer snart', 'sign in', 'logga in', 'app store', 'google play'):
                assert word not in said, (where, word, said)
            assert r['langRight'] < 40 and r['langTop'] < 60 and r['sw'] <= r['vw'], (where, r)   # the language switch stays top right

        def tab_ids():
            seen = []
            for _ in range(24):
                page.keyboard.press('Tab')
                seen.append(page.evaluate("() => { const a = document.activeElement; return a.id || a.dataset.l || a.dataset.k || a.tagName }"))
            return set(seen)

        for lang in ('sv', 'en'):
            page.click(f'#tLang button[data-l="{lang}"]')
            check(lang + ' main')
            assert tab_ids() == {'tPlay', 'tLoad', 'tNew', 'tOpt', 'tHow', 'sv', 'en', 'A'}, tab_ids()   # A: the map credit
            # no empty box left under the buttons: the card ends where they do
            gap = page.evaluate("() => document.querySelector('#titleCard .card').getBoundingClientRect().bottom - document.querySelector('#titleCard .btns').getBoundingClientRect().bottom")
            assert gap < 4, gap
            page.click('#tOpt')
            check(lang + ' options')
            assert not {'oAcct', 'tAcctBtn'} & tab_ids()
            page.click('#oSaves')
            check(lang + ' saved games')
            page.click('#lBack')
            page.click('#oBack')
        assert asked == [], asked
        assert page.evaluate("() => localStorage.getItem('stockholmsliv-account-example')") == 'keep me'
        assert err.uncaught == [] and err.local_failures() == [], (err.uncaught, err.local_failures())
    finally:
        ctx.close()


def test_a_published_store_shows_its_badge_without_the_switch(browser, server):
    ctx, page, err = game.new_page(browser, realtime=True, title=True)
    page.set_default_timeout(90000)
    body = game.hooked_html()
    empty = "const STORE={ios:'',android:''};"
    assert body.count(empty) == 1
    body = body.replace(empty, "const STORE={ios:'https://example.invalid/app',android:''};")
    ctx.route('**/index.html', lambda route: route.fulfill(status=200, content_type='text/html; charset=utf-8', body=body))
    try:
        game.boot(page)
        assert game.wait_for(page, "() => { const t = document.getElementById('title'); return t && !t.hidden && /Start/i.test(t.innerText) }", 60)
        r = page.evaluate("() => ({n: document.querySelectorAll('#titleCard .store').length, href: document.querySelector('#titleCard a.store').getAttribute('href'), cap: document.querySelector('#titleCard .stsoon').innerText, acct: !!document.getElementById('tAcctBtn')})")
        assert r == {'n': 1, 'href': 'https://example.invalid/app', 'cap': '', 'acct': False}, r
        assert err.uncaught == [], err.uncaught
    finally:
        ctx.close()
