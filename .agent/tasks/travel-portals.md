# Task: travel portals (replace built platforms with prompts and shared platform scenes)

Status: spec written 2026-12-24 for owner approval. Owner decisions so far: keep everything in Stockholm Central except the platforms; no seated ride; same pattern for buses later. Architectural change: it needs the owner's approval before each slice merges (AGENTS.md).

## Why

Built platforms and the seated pendeltåg ride cost many draw calls, a large amount of code and many tests, and every station would need its own model. The player's actual need is: reach a train, pay, arrive somewhere else. One shared scene per service type and one prompt replace all of it.

## What the player sees

1. **Trigger.** A lantern (tunnelbana T, pendeltåg train pictogram, and so on) at a station entrance on the street, a gate escalator or elevator in Stockholm Central, or a track door without gates in Stockholm Central, shows a prompt: "Take the <service>?".
2. **Ticket.** If a gate already checked the ticket (`csGatePass`), nothing more is asked. Otherwise the prompt checks the SL card or ticket (`csTicket`, `S.tix`, `S.slUntil`) and offers to buy one, or to risk fare dodging where the bus ride already allows it.
3. **Destination.** The player picks a stop on a line that serves the lantern's station. The fare, time and mood effects use the existing journey functions unchanged (see "Reuse").
4. **Origin platform.** A shared platform scene for the service type, with this station's name, line colours and next departure. About 5 seconds of real time, during which the game clock advances to the real timetable departure. A train arrives, doors open, the player boards.
5. **Destination platform.** The same scene type, with the destination's name. A marker says "Exit the platform".
6. **Street.** Fade out. The player appears at that station's entrance on the street (entrances come from `data/e.json`).

Buses use the same pattern with the bus-stop sign as the trigger and a bus-stop scene as the platform. Buses are a later slice.

## Platform scene types (four, plus Arlanda Express)

| Type | Services | Notes |
| --- | --- | --- |
| tunnelbana | T-bana lines | tunnel vault, tiled walls, T-bana name sign, hanging destination displays |
| main line | pendeltåg, Mälartåg, SJ | long high platform, train-pictogram signs; SJ and Mälartåg may use a longer platform setting |
| light rail | Nockebybanan, Tvärbanan, Roslagsbanan | low platform, small shelter, street or open surroundings; settings per line |
| Arlanda Express | Arlanda Express | its own scene |

Each scene is built once, loaded on demand, and disposed on leaving. Settings per use: station name, line number and colour, direction, next departures, tunnel or open sky, day or night, platform length and height. The depot models (T lantern, pendeltåg lantern, displays, benches, trains) are the visual sources.

## Stockholm Central

Kept: halls, shops, ticket machines, information desk, exchange office, SL gates and their ticket check, the tunnelbana spot, the facade, the entrances and the walk between them.
Removed: the Stockholm City platform and everything attached to it (floor, walls, vault, glass edge, benches, boards, trains outside, the passengers on the platform), the escalators and elevator down to it, the seated ride (the X60 interior, the tunnel and underground stations seen from inside, the tunnel-exit cinematic, the seat and camera systems) and the code and tests for them.
Added: prompts where the escalators and the track doors led to platforms. Tracks 1 to 19 have no ticket gates, so their prompts do the ticket check themselves.

## Reuse (do not rewrite)

- Journey logic: `pickBusStop`, `busLinesAt`, `transitLinesAt`, fares, SL card, fare dodging, time, mood, log. A new flow only changes what the player sees. `tests/test_transit_rides.py` and `tests/test_boat_rides.py` must keep passing unchanged.
- Timetable data: `PTT`, `ptDep`, `ptNext`, `MLT`, `mlDeps` (the information boards and the next-departure text keep working).
- Existing travel: `csToMetro` (leave the station and open the travel picker) is the model for the interim prompts in slice 0.
- `data/e.json` for station entrances.

## Slices (each its own branch; the owner approves each merge)

0. **Cleanup** (this branch): remove the City platform, the trains outside, the passengers on the platform and the seated ride; restore old saves to a valid place; put interim prompts where the escalators were (leave the station and open the travel picker, as `csToMetro` does). Update the tests that depended on them.
1. **Tunnelbana slice:** lantern, prompt, ticket check, shared platform, train arrives, destination platform, exit marker, street.
2. **Main line:** pendeltåg, Mälartåg, SJ; Stockholm Central's gates, escalators and track doors become portals.
3. **Light rail.**
4. **Arlanda Express.**
5. **Buses.**

## Save safety

Players can have a save in the City platform or on a train (`placeState` kinds `station` and `train`). After slice 0 a save of kind `train`, or a station position on the platform level, must load into Stockholm Central's SL hall (the level above) with a short message, never an error. Old save fixtures that hold a train place (see `tests/fixtures/saves/`) must still load, and the test that says "the place comes back" is changed to say where it comes back to. `sl-save-guard` reviews this.

## Acceptance for slice 0

- No code, data or CSS for the City platform or the ride remains: grep for `jrStart`, `JR`, `x60Ext`, `kind:'plat'`, `'plat'` zones and the cinematic names returns nothing.
- Stockholm Central still opens, the gates still check tickets, the tunnelbana spot and the new pendeltåg spot both leave the station and open the travel picker.
- A save made on the platform or on a train loads into the SL hall with a message.
- `test_syntax`, `test_smoke`, `test_save*`, `test_transit_rides`, `test_boat_rides`, `test_layout`, `test_m14` pass; tests for the deleted features are removed, not skipped, with the reason in the commit message.
- `docs/FEATURE_INVENTORY.md`, `docs/KNOWN_ISSUES.md` (M15, L15 and the train-camera entries), `docs/TEST_PLAN.md` and `docs/PROJECT_STATUS.md` say what was removed.

## Risks

- The code is dense one-line functions inside the `buildWorld` closure; a cut can leave a reference to a deleted name. Mitigation: grep for each removed name, run the page headless and watch for `ReferenceError`.
- The test hook (`tests/game.py` `HOOK_NAMES`) exposes ride names; names that no longer exist make the hooked page fail at boot, so the list is updated in the same commit.
- Removing the ride removes a feature players may like. The owner has decided this (2026-12-24, "no sit and ride").
