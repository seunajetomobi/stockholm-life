"""Vehicles stay on the road: buses are moved over to the kerb side of their route line inside the street, not out of it onto the pavement.

The route line of a bus comes from the route data and can run close to the edge of the carriageway. The game used to move every bus a fixed
distance to the kerb side of that line (half way to the edge on a two-way street), so where the line already hugged the edge the bus ended up
outside the street (measured in Vasastan: a bus 3.7 m outside the carriageway, on the pavement). The shift is now capped at the depth the
line has inside the carriageway, less the bus's half width (`busKerb`, `BUS_HALF` in index.html).

test_bus_keeps_inside_the_street is geometry on the loaded city, without randomness: it walks the bus routes near a place where the old rule put
a bus outside, calls the game's own busPlace (the function updateTransit calls) on each point and checks the result, and it shows that the old rule (the uncapped
shift) does leave the street there. Taking the cap out of busPlace, or out of busKerb, makes it fail.
test_traffic_stays_on_carriageways is a guard: cars driving on the ordinary road classes (4 to 9) stay inside the carriageway. Neither test changes
anything in the game.
test_street_of_a_tile_not_built_yet_is_known is the cause of that guard failing now and then (KNOWN_ISSUES M27): a car on a street whose
tile was not built yet was measured against another street. It takes a built tile's road grid away and gives it back in one step.
Run alone with: python3 -m pytest tests/test_vehicle_lanes.py"""
import time
import pytest
import game

# a place in Vasastan (world units, 1 unit = 50 m) where a bus route line runs along the edge of a carriageway
SPOT = (-11.37, -25.59)
EXPOSE = 'window.__V={busKerb,busPlace,roadDepth,roadByTile,edgePts,CITY,TRANSIT,agents,agentEdge,RW,get G(){return G}};return API;'

# every bus route line within 8 units of the spot, in steps of 0.02 units (1 m): where the game's own busPlace puts a bus (the same function updateTransit calls) and,
# for the old rule, where the uncapped shift would have put it. A bus is given a large smoothed shift (v.lo = 1) first, as one that has just come from a wide
# street would have, so that the cap, not the smoothing, has to keep it in the street.
WALK = """([sx, sz]) => { const V = window.__V, out = {points: 0, newOut: [], oldOut: [], routes: 0};
  for (const R of V.TRANSIT) { if (R.m !== 'bus') continue; const P = R.pts; let used = false;
    for (let i = 1; i < P.length; i++) { const ax = P[i-1][0], az = P[i-1][1], bx = P[i][0], bz = P[i][1], L = Math.hypot(bx - ax, bz - az); if (L < 1e-6) continue;
      const dx = (bx - ax) / L, dz = (bz - az) / L;
      for (let s = 0; s < L; s += 0.02) { const x = ax + dx * s, z = az + dz * s; if (Math.hypot(x - sx, z - sz) > 8) continue;
        const k = V.busKerb(x, z), pre = V.roadDepth(x, z)[0]; if (!k || pre < 0) continue; used = true; out.points++;
        const q = {x, z, dx, dz}, v = {lo: 1}; V.busPlace(v, q);
        if (V.roadDepth(q.x, q.z)[0] < 0) out.newOut.push([x, z, k.lo, k.cap]);
        if (V.roadDepth(x - dz * k.lo, z + dx * k.lo)[0] < 0) out.oldOut.push([x, z, k.lo]) } }
    if (used) out.routes++ }
  return out }"""

CARS = """() => { const V = window.__V, out = []; for (const a of V.agents) { if (a.kind !== 'car' || !a.g.visible || a.e < 0) continue;
  const cls = V.G.E[a.e][2]; if (cls < 4 || cls > 9) continue; const r = V.roadDepth(a.g.position.x, a.g.position.z);
  if (!r[1]) continue;   // no road data here yet (the tile is not built): nothing to compare with
  out.push([cls, r[0], a.v || 0]) } return out }"""


@pytest.fixture(scope='module')
def city(browser):
    body = game.hooked_html().replace('return API;', EXPOSE)
    ctx = game.new_context(browser, viewport={'width': 1366, 'height': 768})
    ctx.route('**/index.html', lambda route: route.fulfill(status=200, content_type='text/html; charset=utf-8', body=body))
    page = ctx.new_page()
    err = game.Errors(page)
    game.boot(page, timeout=240)
    game.start_life(page)
    game.clear_overlays(page)
    page.evaluate("([x, z]) => window.__TS.W.placeAvatar(x, z, true)", list(SPOT))
    # the spot's tile has been built (roadDepth alone also knows the streets of tiles that are not)
    assert game.wait_for(page, f"""() => {{ const V = window.__V; if (!V) return false; const TS = V.CITY.b.ts;
        return V.roadByTile.has(Math.floor({SPOT[0]} / TS) + ',' + Math.floor({SPOT[1]} / TS)) }}""", 120), 'the streets around the spot did not load'
    time.sleep(3)
    yield page
    ctx.close()
    assert err.uncaught == []


@pytest.mark.browser
@pytest.mark.hook
def test_bus_keeps_inside_the_street(city):
    r = city.evaluate(WALK, list(SPOT))
    assert r['points'] > 200 and r['routes'] >= 1, f'too few bus route points near the spot to mean anything: {r["points"]} on {r["routes"]} routes'
    assert r['newOut'] == [], f'with the cap, a bus is still moved out of the street at {r["newOut"][:3]}'
    # the old rule really did put a bus outside the street here (otherwise this test would not notice it coming back)
    assert len(r['oldOut']) >= 5, f'the uncapped shift stays inside the street at this spot: {len(r["oldOut"])} points; choose another spot'


@pytest.mark.browser
@pytest.mark.hook
def test_traffic_stays_on_carriageways(city):
    seen = []
    for _ in range(8):
        seen += city.evaluate(CARS)
        time.sleep(1.5)
    assert len(seen) >= 8 and any(v > 0.01 for _, _, v in seen), f'no moving cars to check: {len(seen)} samples'
    out = [s for s in seen if s[1] < 0]
    assert out == [], f'cars on road classes 4 to 9 outside the carriageway: {out[:5]}'


# A car that has just left a wide road keeps its sideways offset and eases it to the new road's lane. On a narrow street that
# offset lay beyond the carriageway for a moment (CI run 45521784213: a car 1.1 m outside a class-9 street, test above).
# This puts a car with the outer-lane offset of a four-lane road onto residential edges near the spot through the game's own
# agentEdge, then checks the offset it starts with and, two frames later, where it is drawn.
OFFSET = """() => { const V = window.__V, G = V.G, out = {edges: 0, wide: [], drawn: []};
  const car = V.agents.find(a => a.kind === 'car' && a.g.visible && a.e >= 0); if (!car) return null;
  const near = []; for (let ei = 0; ei < G.E.length && near.length < 6; ei++) { const e = G.E[ei]; if (e[2] !== 9) continue;
    const x = G.nx(e[0]), z = G.nz(e[0]); if (Math.hypot(x - car.g.position.x, z - car.g.position.z) > 3) continue;
    if (V.roadDepth(x, z)[1]) near.push(ei) }
  out.edges = near.length; out.car = V.agents.indexOf(car); out.list = near; return out }"""


@pytest.mark.browser
@pytest.mark.hook
def test_a_car_from_a_wide_road_starts_inside_a_narrow_one(city):
    found = city.evaluate(OFFSET)
    assert found and found['edges'] >= 1, f'no loaded residential street next to a visible car: {found}'
    measured = 0
    # the car is a live agent of the shared city page: keep its state and put it back afterwards
    city.evaluate("(ci) => { const a = window.__V.agents[ci]; window.__carWas = Object.assign({}, a) }", found['car'])
    try:
        measured = _probe(city, found)
    finally:
        city.evaluate("(ci) => { Object.assign(window.__V.agents[ci], window.__carWas); delete window.__carWas }", found['car'])
    assert measured >= 1, 'the car left every test edge before it was drawn: nothing was measured'


def _probe(city, found):
    measured = 0
    for ei in found['list']:
        r = city.evaluate("""([ci, ei]) => { const V = window.__V, a = V.agents[ci], e = V.G.E[ei], wide = V.RW[4] / 2 - V.RW[4] / 8;
            a.offS = wide; a.pull = 0; V.agentEdge(a, ei, e[0], a.ok);
            return {off: a.offS, lim: V.RW[9] / 2} }""", [found['car'], ei])
        assert abs(r['off']) <= r['lim'], f'edge {ei}: the car starts {r["off"]:.3f} from the centre line of a street {r["lim"]:.3f} half wide'
        depth = city.evaluate("""([ci, ei]) => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => {
            const V = window.__V, a = V.agents[ci]; done(a.e === ei ? V.roadDepth(a.g.position.x, a.g.position.z)[0] : null) })))""", [found['car'], ei])
        assert depth is None or depth >= 0, f'edge {ei}: the car is drawn {-depth * 50:.1f} m outside the carriageway'
        measured += depth is not None
    return measured


# The road grid is made when a tile is built, so on a busy or slow machine a car could be on a street whose tile had none yet; roadDepth
# then answered from a neighbouring tile's street and read the car as outside the carriageway (CI: 1.3 to 2.5 m off a class-9 street).
# One synchronous step, so no frame runs in between: take the grid of the spot's tile away, as before that tile is built, ask the game's
# roadDepth about the furthest points a car may be drawn (RW/2 - 0.01 either side of its line) on every car street of the tile, put it back.
UNBUILT = """([sx, sz]) => { const V = window.__V, G = V.G, TS = V.CITY.b.ts, key = Math.floor(sx / TS) + ',' + Math.floor(sz / TS);
  const was = V.roadByTile.get(key); if (!was) return null;
  const out = {key, points: 0, off: 0, otherStreet: 0, worst: []};
  V.roadByTile.delete(key);
  try { for (const ei of V.CITY.r.tiles[key]) { const e = G.E[ei], cls = e[2]; if (cls < 4 || cls > 9 || e[4] & 2) continue;
      const P = V.edgePts(ei, e[0]), lim = V.RW[cls] / 2 - 0.01;
      for (let i = 1; i < P.length; i++) { const ax = P[i-1][0], az = P[i-1][1], bx = P[i][0], bz = P[i][1], L = Math.hypot(bx - ax, bz - az); if (L < 1e-6) continue;
        for (const u of [0, 0.25, 0.5, 0.75, 1]) for (const o of [-lim, 0, lim]) {
          const r = V.roadDepth(ax + (bx - ax) * u - (bz - az) / L * o, az + (bz - az) * u + (bx - ax) / L * o); out.points++;
          if (r[0] < 0) { out.off++; if (r[1]) out.otherStreet++; if (out.worst.length < 3) out.worst.push([ei, cls, r[0]]) } } } }
  } finally { V.roadByTile.set(key, was) }
  return out }"""


@pytest.mark.browser
@pytest.mark.hook
def test_street_of_a_tile_not_built_yet_is_known(city):
    r = city.evaluate(UNBUILT, list(SPOT))
    assert r and r['points'] > 500, f'too few street points in the tile to mean anything: {r}'
    assert r['off'] == 0, (f"{r['off']} of {r['points']} points inside a carriageway read as outside it while their tile is not built "
                           f"({r['otherStreet']} measured against another street); edge, class, depth: {r['worst']}")
