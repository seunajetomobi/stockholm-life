# Task queue

The single source of the current task and the tasks after it. Project status (commits, live site, milestone) is in [`docs/PROJECT_STATUS.md`](../docs/PROJECT_STATUS.md); rules, roles and the report format in [`AGENTS.md`](../AGENTS.md).

How to use it: one task is **Current**. The coordinator (ChatGPT, through the user) adds and orders tasks; the user approves them. An agent starts only the current task, moves it to **Done** with a link to its pull request or report when the user has accepted it, and does not start the next one without approval. A task that needs more than a few lines gets a spec in `.agent/tasks/<task-id>.md`.

Updated 2026-11-20.

## Current

| ID | Task | Owner | Status | Needs approval for |
| --- | --- | --- | --- | --- |
| m0-desktop-checks | The remaining manual desktop checks in [TEST_PLAN.md §4](../docs/TEST_PLAN.md), results recorded. First, by hand: "Sit down?" with the mouse, the HUD button, E, Enter and Y. Automated simulated mouse presses did not activate it (1 of 40, then 0 of 40). In the manual session, the mouse on 'Sit down?' failed; the cause is not confirmed. | User, with Claude Code recording | Current — paused; awaiting explicit owner approval to resume. Paused 2026-11-04 by the user; no task is active until then. Started and not finished; detailed results are private and are not reported here, and testing resumes from the recorded stopping point. M15 stays open | Resuming; any fix is a separate pull request |
| travel-portals-s0 | Slice 0 of [travel-portals](tasks/travel-portals.md): remove the pendeltåg platform and ride, interim "Go to the pendeltåg platforms?" prompt; branch `feat/central-travel-portals`, pushed, no PR | Claude Code | Done on the branch, awaiting the user's review | A pull request and any merge |
| m1c-save-slot-ui | M1c part B: the five-slot Save slots window (open, new life, rename, delete, start over, per-slot export and import, restore a kept copy) on the part A storage; `tests/test_save_slot_ui.py` (52 tests). **Status: merged 2026-11-20 as `73d52e2` (PR #35); not deployed.** Branch `feat/save-slot-ui` from `main` `3316b68` | Claude Code | Owner approved the merge on 2026-11-20 once all three checks pass on the exact head | Done; deployment is not approved |

## Gameplay: the first playable week (M4)

Owner, 2026-11-29: start building the gameplay; the design [FIRST_WEEK.md](../docs/FIRST_WEEK.md) is approved as recommended, ahead of M1 to M3. Slices P0 to P7 (design §8): **P0** the working day (`feat/workday`) in progress; **P1** the mission step machine (`feat/m4-missions`) in progress; P2 to P7 planned. Componentisation is paused by the owner.

## Componentisation (approved 2026-11-27)

The plan, the target and the decisions D1 to D9 are in [`docs/COMPONENTS_PLAN.md`](../docs/COMPONENTS_PLAN.md). Move-only pull requests, bundled per area (about 30). One region is in move at a time; the lead records it here. **Paused by the owner on 2026-11-27**; unfinished work is kept on local branches.

| Slice | What | Status |
| --- | --- | --- |
| G1 | Guard rails: `tools/modcheck.js` (scope, move, strict), `tests/sources.py` | Paused by the owner |
| G3 | Fold the `log`, `spendTime`, `addBill` and `sleep` wrappers | Paused by the owner |
| B1 | Fix the three `pickR` calls outside `buildWorld` (a bug fix), branch `fix/pickr-scope` | Paused by the owner |
| D | Data tables: `BG` and `NODOCS` first | Planned |
| L | Live fetchers: SL and weather first | Planned |
| G2, G4, G5, U1, S1, S2, R, UI, W0 to W10, E1, E2 | As in the sequence table of the plan | Planned |

## Up next

In order. Apart from the part of `m0-devices` noted below, none of these has started. `m1-save` depends on M0 being closed; `m1a-save-safety` went ahead before that as an approved exception.

| ID | Task | Owner | Notes | Needs approval for |
| --- | --- | --- | --- | --- |
| m0-devices | Real-device checks of the pendeltåg camera and the message strip ([TEST_PLAN.md §4](../docs/TEST_PLAN.md)), results recorded | User, with Claude Code recording | Follows `m0-desktop-checks`. Needs a real iPhone, Android phone and tablet. Seated-train comparison done on one laptop ([TEST_PLAN.md §6](../docs/TEST_PLAN.md)). A manual desktop session took place on 2026-11-02. Remaining manual desktop checks and physical-device checks have not yet been completed. No physical iPhone, Android or tablet test has run; M15 stays open | — |
| tram-journeys | Playable trams: at a `tram_stop` (Nockebybanan, Spårväg City) or at a station that a tram serves (Tvärbanan, Lidingöbanan) the player can take a tram to a later stop, paying the SL fare as for a bus; the bus-journey system is reused (`transitLinesAt`, `busRide` with rail cars and no kerb shift); `tests/test_transit_rides.py`. **Status: merged as PR #25 (`2bb277b`, 2026-11-18, head `8a6228c`, all three checks passed); not deployed; the human visual check of a ride is outstanding ([KNOWN_ISSUES.md](../docs/KNOWN_ISSUES.md) L16)** Branch `feat/tram-journeys` from `main` `4b2e88a`. No change to saves, the clock or traffic. Commuter boats are a separate later feature | Claude Code | Does not replace `m0-desktop-checks`. Limits in KNOWN_ISSUES L16 | Merging, any deployment |
| boat-journeys | Playable commuter boats: at a ferry terminal on pendelbåt 80 or Djurgårdsfärjan 82 the player can take a boat to a later pier, paying the SL fare as for a bus; the same journey system (`transitLinesAt` with the ferry mode, `busRide` with the boat model, `wetRide`); `tests/test_boat_rides.py`. **Status: merged as PR #26 (`7066e60`, 2026-11-18, head `e8b86bd`, all three checks passed); not deployed; the human visual check is outstanding ([KNOWN_ISSUES.md](../docs/KNOWN_ISSUES.md) L17)** | Claude Code | Båt 89 is outside the city map ([KNOWN_ISSUES.md](../docs/KNOWN_ISSUES.md) L17) | Merge |
| m2-prep | M2 preparation: [M2_SPEC.md](../docs/M2_SPEC.md) (how time works today, what must be preserved, decisions for the owner) and `tests/test_time_rules.py` (21 tests pinning the current behaviour); no gameplay change. **Status: implemented and tested locally (2026-11-18); pull request open.** M2 itself stays blocked by M1 and M0 | Claude Code | The owner's decisions in M2_SPEC §6 | Merge |
| fix-bus-pavement | Vehicles on the pavement (the owner's standing defect). Investigated in the browser: ordinary cars stay inside the carriageway (948 of 948 samples); buses were moved out of the street by their kerb shift (24 of 540 samples, up to 3.7 m). Fix: the shift is capped by the depth of the route line inside the carriageway (`busKerb` in `index.html`); `tests/test_vehicle_lanes.py`; KNOWN_ISSUES M25 and M24. **Status: implemented and tested locally (2026-11-17); on its pull request, awaiting CI and review. Not merged, not deployed.** Branch `fix/vehicles-on-pavements` from `main` `2cd7a9a`. No change to saves, the clock or traffic rules | Claude Code | Does not replace `m0-desktop-checks`. Bus route lines that are themselves off the modelled carriageway (M24) are not changed | Merging, any deployment |
| m0-deploy | Deploy `main` with the "Deploy to GitHub Pages" workflow and verify it live with `tools/live_check.py` (before: against the live commit; after: against the deployed one, over at least the 10-minute cache window) | User approves; Claude Code verifies | Live is still `870fe30`. `main` now includes M1a, so deploying it publishes M1a too. Should not go ahead until the "Sit down?" mouse failure from `m0-desktop-checks` is resolved | Deploying |
| m0-relay | Redeploy the flights relay (`tools/flights-worker.js`) with `/waittime` and the `SWEDAVIA_KEY` secret | User | Needs Cloudflare access; KNOWN_ISSUES M1. Independent of the other M0 tasks, so it can be done at any point | Deploying the Worker |
| m26-csn-rules | M26 part 2: CSN paid independent of lön, needs a bank account on the payment date and permanent residence (permit card + personnummer, `csnResident()`), stops with the course; `tests/test_time_rules.py` extended. **Status: implemented and tested locally (2026-11-19); on its pull request, awaiting CI. Not merged, not deployed.** Branch `fix/csn-rules` from `main` `d68f32b`. Loan repayment added on the same PR: 10% of the net lön on payday, capped at the balance, no interest. The permanent-residence approximation (permit card + personnummer) is accepted by the owner; a real status is future work | Claude Code | Approved by the owner on 2026-11-19 | Merging, any deployment |
| m3-tables-open-courses-items | M3 step 5, second slice: `OPEN`, `COURSES` and `ITEMS` moved unchanged into `src/tables.js` (no new module), `tests/test_tables.py` extended. **Status: merged as PR #31 on 2026-11-19 (merge `d68f32b`; not deployed).** Branch `refactor/data-open-courses-items`. Deferred: `HOMES`, `BG`, `SVC`, `ACTS`, the synthetic `parseHours` PH test, M26 part 2 | Claude Code | Approved by the owner on 2026-11-19 | Merging, any deployment |
| m3-tables-jobs-countries | M3 step 5, first slice ([MODULES.md §6](../docs/MODULES.md)): `JOBS` and `COUNTRIES` moved unchanged into `src/tables.js`, with `tests/test_tables.py`. **Status: merged as PR #29 on 2026-11-19 (merge `79ee5f5`; not deployed).** Branch `refactor/data-jobs-countries`. Deferred: `HOMES`, `BG`, `SVC`, `ACTS`, the synthetic `parseHours` PH test. Does not touch `S`, saves or the clock | Claude Code | Approved by the owner on 2026-11-18 | Merging, any deployment |
| m3-city-data | M3 step 4 ([MODULES.md §6](../docs/MODULES.md)): `gunzipFetch` and `parseHours` moved unchanged into `src/city-data.js`, with `tests/test_city_data.py`. **Status: merged as PR #28 on 2026-11-18 (merge `874ce40`, head `179922e`; not deployed).** Branch `refactor/city-data-step4`. Does not touch `S`, saves or the game clock; step 5 data tables not started | Claude Code | Approved by the owner on 2026-11-18 | Merging, any deployment |
| m3-sun-rules | M3 step 3 ([MODULES.md §6](../docs/MODULES.md)): the sun and daylight rules (`sunInfo`, `daylight`, `sunrise`, `sunset`, `isLight`) and the WMO weather-code tables moved out of `index.html` into `src/rules/sun.js`, behaviour-preserving, with `tests/test_sun.py`. **Status: implemented and tested locally (2026-11-17); on its pull request, awaiting CI and review. Not merged, not deployed.** Branch `refactor/sun-rules` from `main` `2cd7a9a`. Does not touch saves, the game clock or M0/M1 | Claude Code | Approved by the owner on 2026-11-17. Does not replace `m0-desktop-checks`, which stays Current and paused. M2 is not started | Merging, any deployment |
| m2-clock | M2, the unified game clock, in stages: (1) tests that pin today's time rules (`tests/test_time_rules.py`); (2) `src/clock.js`; (3) one writer of the hour; (4) one clock for city, station and train; (5) idle time at 4×. **Status: planned and approved in principle; not started. Stage 1 is drafted on branch `test/m2-characterisation` (not run).** Starts after PR B merges | Claude Code | The owner approved the seven default decisions on 2026-11-20 ([M2_SPEC.md §6](../docs/M2_SPEC.md)); the doctor drop-in line (a sixth writer) is not yet confirmed | Merging each stage |
| m1-save | The rest of the M1 save and state foundation ([MASTER_ROADMAP.md](../docs/MASTER_ROADMAP.md#m1--save-and-state-foundation)): save format v5, slots (part A merged, part B above), export and import, restoring the place, the state module | Claude Code | Spec to be written in `.agent/tasks/` when M0 is closed | Starting, then merging |

## Proposed, not approved

Follow-ups from the seated-train comparison ([TEST_PLAN.md §6](../docs/TEST_PLAN.md)). None has started: investigate the You camera's above-ground cost; repeat on a stronger GPU; run the frame-cap-off test; check r02's reading again with GPU clock recorded.

## Done

| ID | Result |
| --- | --- |
| save-fixtures | PR #21, merged as `2cd7a9a` on 2026-11-17 (head `9f0cd50`, one commit kept; **not deployed**). A7, the save compatibility gate before the rest of M1: seven fixtures (six written by the real game at `55c196b`, `870fe30` and `3eb5711`; one synthetic v3), `tests/test_save_fixtures.py` (13 tests), a generator and negative controls; tests, fixtures and documentation only, no game code. CI on the head: run `43693961090`, `tests-browser` 275 collected, 274 passed, 1 xpassed (L10), 0 failed, 1 h 01 min 9 s. Local qualification on 2026-11-17: 8 of 8 negative controls detected, a `docs` mutant caught by the new assertion, and a `slUntil` differential showing it catches a save-side omission the earlier checks miss ([PROJECT_STATUS.md](../docs/PROJECT_STATUS.md)). Limit: `migrate-not-idempotent` fails first on the `points` change, so it does not independently prove the later idempotence assertion |
| m3-modules-first | PR #20, merged as `b3305d3` on 2026-11-14 (head `b010ad1`, four commits kept; **not deployed**). The first two steps of M3: `src/geography.js` and `src/util/format.js` as classic scripts, and `deploy.yml` and `tools/live_check.py` publish and verify `src/` ([MODULES.md](../docs/MODULES.md)). CI on the head: run `43639764164`, `tests-browser` 262 collected, 261 passed, 1 xpassed (L10), 46 min 6 s. M3 overall stays open |
| local-qualification | An isolated local test runner qualified, 2026-11-05 to 2026-11-07: injected runtime and syntax errors detected, and the full suite passed on `6e9ac76` (syntax 3 passed; 218 collected, 217 passed, 1 xpassed for L10), with the checkouts and earlier results unchanged. The runner is kept outside this repository; adding it is an open decision. [Report](reports/2026-11-07-local-qualification.md); [TEST_PLAN.md §7](../docs/TEST_PLAN.md). Not a game change, so M0 is unaffected |
| m1a-save-safety | PR #12, merged as `44c455d` (head `c5eb610`; not deployed). First slice of M1, approved on 2026-11-04 as a narrow exception to "M1 after M0"; no change to the save format. Limits are in KNOWN_ISSUES M19 and M20. The rest of M1 still waits for M0 |
| status-after-pr10 | PR #11, merged as `492a8e5` |
| m15-docs | PR #10, merged as `2d9d753` (documentation only, not deployed), with the L15 row. M15 overall stays open |
| m15-three-arm | Automated seated-train comparison complete: 22 sessions ran, all 18 required results exist, 4 invalid sessions preserved and excluded ([TEST_PLAN.md §6](../docs/TEST_PLAN.md); evidence private, outside this repository). M15 overall stays open |
| status-after-pr8 | PR #9, merged as `3ac8b53` |
| m0-live-check | PR #8, merged as `d91a5d4` (a tool and its tests; it does not change the published files) |
| agent-workspace | PR #7, merged as `bb93709` |
| local-cleanup | The user's local checkout brought up to `main` `bb93709` (2026-11-01); local files kept in the user's private backup; local branches kept |
| m14-layout-timing | PR #6, merged as `d9b8882` (not deployed) |
| project-docs | PR #5, merged as `b0ad590` |
