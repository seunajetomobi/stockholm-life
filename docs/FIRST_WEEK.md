# M4 design: the first playable week

Status: **approved by the owner on 2026-11-29** ("approve the first week as recommended"). Design written by the game-design agent on 2026-11-29; nothing here is built yet. It was written from `main` `a0cb0ea` and the unmerged working-day branch `feat/workday`; search code by name.

## Owner decisions (2026-11-29)

| # | Question | Decision |
| --- | --- | --- |
| 1 | The newcomer's permit, given the café job | A **partner permit** for new lives (relabel the newcomer background); old saves unchanged |
| 2 | How time passes during the week | The **normal game clock**. Real time is not the default until R3 (owner, 2026-11-26). Where this document assumes real time, the game clock applies; the real-time rules below matter only for testing with real time on |
| 3 | Permit-card and personnummer waits | Shortened, with the real durations shown |
| 4 | Home and rent | A new Vasastan sublet; research a real rent before building it |
| 5 | Arrival | Keep Arlanda; the first step ends at Stockholm Central; update the vision |
| 6 | Skatteverket office | Verify an office that does identity checks before building it, even outside the area |
| 7 | Grocery prices | Dated online prices (Mathem) |
| 8 | Who plays the guided week | New newcomer lives only, skippable, behind a flag until the whole week passes |
| 9 | Bank account with a passport, no ID card | Yes for week 1, labelled as a simplification; fix the outdated ID-card text separately |

**Further decisions (owner, 2026-11-29, "yes to all"):**
- **Rent:** the Vasastan sublet costs 6,500 kr a month, furnished, bills included. This is a game value, not a published average: no official room average was found. It assumes the lodger has about half of a rented flat; do not promise a rent refund in game text.
- **Identity check:** Skatteverket's service centre at Odenplan, Odengatan 54, booking required (statenssc.se, read 2026-11-29; normal Friday hours not confirmed).
- **Upgrade brief of 2026-11-29**, to be built in this order: (1) needs that affect play, one name for hunger, a daily intention; (2) phone folders and gradual unlocking; (3) next steps that respect office hours; (4) arrival choice (friend's sofa or hotel for the first nights, then the sublet) and airport transfers; (5) station discovery; (6) Blocket listings, viewings and scams; (7) transit events, pant, bike deliveries, laundry; (8) night and winter lighting. Constraints: the normal game clock (real time stays off by default until R3); classic `src/` scripts now, ES modules at the end (D1); the current save is extended with defaults, with no format change; tests use pytest and never port 8000. Every new price, fine and opening hour needs a checked source.

**Facts:** the sources in §7 are the design agent's; several were read only as search excerpts. Open each page and confirm it before it ships in the game.

## 0. Findings that shape the design
1. **The newcomer cannot legally take the café job as written.** `BG.newcomer` holds a work permit. A new work permit needs at least 34,470 kr a month [F1]; the café minimum is 26,580 [F5]; changing employer within two years needs a new application [F2]. Recommended: a partner (family) permit, which gives the right to work [F3].
2. **Update, 2026-12-01:** real time is now off by default (decision 2), so this finding applies only with real time on. When the document was written: **real time was the default and R3 timed activities were not in a0cb0ea.** With real time on, `spendTime()` advances no time, a workday shift would finish instantly at full pay, and every "wait a day" is a real day.
3. Daily bookkeeping (letters, bills, payday) runs inside `sleep()`; the real-time interval only renders. A player who never sleeps may get no letters (from reading code; not tested).
4. Skatteverket ID cards move to the Police from 1 December; the Police fee is 500 kr; Skatteverket stops on 29 January 2027 [F8, F9]. The game says Skatteverket, 400 kr. File separately; the week leaves ID cards out.

## 1. The player's week
Goal: from arrival to a life that works (a home, papers started, a job, food, money understood). Daily loop: read the journal, go there, do it in the room, end on a day card (what changed, money in and out, tomorrow's goal), sleep.

A "day" is a **chapter** gated by state, never by weekday. One chapter unlocks per life day (`S.day` above the day the previous one finished). Closed offices show their opening time (`isOpen`).

| Ch | Goal | Steps (all from world state) | Satisfying end |
|---|---|---|---|
| 1 Arrive | A bed | clear Arlanda (`flags.arlanda`); reach Vasastan; view the room with the host; sign; unpack; sleep there | key and "You live here" |
| 2 Settle | Permit card started; eat | give photo and fingerprints; shop; cook; eat at home | first home dinner; Skatteverket time booked on the phone |
| 3 Official | Move reported; job lead | card letter; identity check at Skatteverket; hand CV to café manager; get interview time | "Interview tomorrow 10:00" |
| 4 Job | Hired | attend interview (at the café, in window); paid 4 h trial shift | hire mail with rate and hours |
| 5 Exist | Personnummer, bank, SFI | personnummer letter; open account with passport; apply to SFI | personnummer on the Papers card |
| 6 Work | BankID; full shift | activate BankID at bank; alarm; commute; shift 07–15 | payslip mail; neighbour greets you |
| 7 First week | Understand money | second shift; settle rent bill; cook; open ledger at the table | week summary: money, papers, people, next goals |

Order inside a chapter is free. Real rules: card up to four weeks [F4]; Skatteverket about 5 weeks before a case is handled [F6]; visa-required applicants give biometrics before travel [F4]. **Game compression, shown on screen:** the newcomer is visa-free (or gives biometrics here regardless of nationality), card arrives next life day, personnummer two life days after the check. Today's code uses +4 and +5 days; only a life in the week mission uses the compressed values. Identity checks need a booking and only equipped offices do them [F7]. BankID needs personnummer, bank customer and an official ID [F11]; accepting a passport at the bank is a simplification (banks vary [F10]). Today's `ACTS.bank` requires `id`; waive it for mission lives.

If the 25th falls in the week and an account exists, pay arrives; otherwise it shows as "earned, paid on the 25th".

## 2. Mission system
New pure module `src/rules/missions.js`; data in `src/data/week1.js`.

```js
{id:'week1', title, chapters:[{id:'c1', title, end:{title,text},
  steps:[{id:'sign', l, hint, nav:{place:'sublet'}, after:['view'],
    when:{all:[{ev:'contract_signed'}]},          // also {path:'docs.pn',eq:1}, {path,gte}, any, not
    reward:{mood:4}, effect:'grantRent',           // named handler, runs once
    expire:{days:1, onExpire:'rescheduleInterview'}, optional:false}]}]}
```
API: `evaluate(S,def) -> {done:[],expired:[],chapterDone}` (no DOM, no clock reads; `S.day`, `S.hour` are inputs) and `emit(S,name,data)`, which counts events in `S.missions.ev`. Only world code calls `emit` (interior spots, `sleep`, shift checkout, till, stove). `nav` only travels or walks; no mission button writes a doc, item or event.

- Call `missionTick()` from `after()`, end of `sleep()`, `exitInterior()`, `restorePlace()` and when `syncClock()` reports a new day.
- Rewards apply when `done` is first set, so reload cannot repeat them. Events before a step unlocks still count.
- No dead ends. Missed interview: new slot next weekday, manager SMS. Short of rent: existing `addBill` chain. Missed shifts: `workClose`; if let go, the café application step reopens. Closed office or illness: expiry pauses. "Leave the guided week" in the journal keeps all state.
- **Goals and Next up are kept.** `goals()` and `check()` are untouched. `nextSteps()` adds the active step at urgency 65, so exhaustion (100), hunger (85) and overdue bills (80) still win. While the week is active, suppress the generic permit/pn/id/bank/job/AF lines (they contradict it). `todoHTML` gets mission chips; auto items carry `auto:true` so `todoRoll` drops them.
- Permit, register, bank and BankID `ACTS` become hidden outside their interior for mission lives; the interior spot calls the same effect function.
- **Journal** phone app (`PHONE_APPS`): chapter list, current steps with Go, finished days with end cards, Money tab, leave button.

**Save (flag for `sl-save-guard`).** No change to `v` (6) or keys. Added in `migrate`/`lifeInit` only if missing:

| Field | New newcomer | Old save |
|---|---|---|
| `S.missions` | `{active:'week1',m:{week1:{ch:0,done:{},chDay:{},ev:{}}}}` | `{active:null,m:{},ev:{}}` (never auto-enrolled) |
| `S.pantry` | `{}` | `{}`; `S.fridge` kept and still cookable |
| `S.ledger` | `{open:{day,money},rows:[]}` | same, opened at current money; cap 200 rows |
| `S.cafe` | `null` | `null` (`{day,block}` only; an interrupted block restarts) |
| `S.rentPaid` | month paid at signing | absent |
| workday: `alarm, morning, dress, work, attend` | `wdInit` | `wdInit` |

`S.place` already restores interiors (`placeState`); add fixtures proving reload at every step, and that an older build keeps the unknown fields.

## 3. Four interiors
Add `src/data/interiors.js`: `{id,walls,solids,spots:[{id,x,z,r,label,act}],npcs}`, built by `buildRoom` using `solid`, `spot`, `npc`. Coordinates are room units, x within ±0.34, z within ±0.25; exit (0,0.23), spawn (0,0.19). Doors are 0.10 gaps in wall solids. One prompt at a time. Places are real OSM POIs near Odenplan, pinned by name and index at implementation (not chosen or verified here); café and host are fictional.

- **Sublet** (`home`, new `HOMES.vasaRoom`). Wall x=0.06 with door z −0.02..0.08: room left, shared kitchen right; bathroom corner behind z=0.12, x>0.18. Spots: bed (−0.24,−0.02), desk (−0.10,−0.14), wardrobe (−0.24,0.12), table/contract/ledger (0.18,0.03), fridge (0.28,−0.14), stove (0.16,−0.14), bathroom (0.25,0.17). NPCs: host (0.12,0.10, viewing only), neighbour (0.20,0.08, evenings from ch2). Before signing, entry is the viewing: only table and exit active.
- **Café** (`cafe_vasa`). Counter 0.36 wide at z=−0.14, passable at |x|>0.19; four tables at x ±0.13/±0.25, z 0.05 and 0.14. Spots: staff clock (−0.29,−0.19), till (−0.10,−0.19), coffee machine (0.04,−0.21), pastry case (0.14,−0.19), dishes (0.27,−0.20), customer order (−0.10,−0.08). NPCs: manager (0.28,−0.08), coworker (0.14,−0.21), queue at x=−0.10, z −0.07/−0.01/0.05, two seated. `isWorkplace(p)` adds the clock spot calling `shiftMenu()`.
- **Skatteverket** (`skv`, branch before generic `office`). Ticket machine (−0.25,0.12) via `takeQueue`; booking check-in (−0.25,0.03); form table (0.24,0.10); three desks z=−0.18, identity-check desk spot (0,−0.12), requiring ticket, booking, card; two bench rows. NPCs: three clerks, three waiting.
- **Grocery** (`grocery_vasa`). Baskets (−0.28,0.18); three shelf rows z −0.15/−0.05/0.05, 0.38 wide; spots dry (−0.06,−0.10), bread (0.08,0), produce (−0.06,0.10), chilled wall (0.27,−0.05), checkout (−0.22,0.12). NPCs: cashier (−0.27,0.17), two shoppers.

## 4. Café shift
Job `cafeVasa` in `tables.js`: rate **153.64 kr/h**, Gröna Riksavtalet "yrkesarbete" (no prior training), adult 20+, from 2026-04-01 [F5]; no svenska requirement (design choice). `SHIFTS.cafeVasa=[7,15]`, 30 min unpaid lunch (workday values) = 7.5 h. Trial 4 h.

Use workday for alarm, morning, dressing, check-in, lateness, lunch, checkout, payslip, absence. Replace only `shiftBlock` for style `cafe`: `cafeBlock(i,until)`, sharing a new `finishBlock(i,until,q)`.

- A block is 8 orders, about 3–4 real minutes (simplification). Order mix from `menuFor` café items: fika (coffee, bun, till), bun (pastry, till), latte (coffee, till), shrimp sandwich (pastry/kitchen, till); one dish round after every fourth order.
- Visit stations in order, then hand over. Work times: coffee 3 s, pastry 1 s, till 1.5 s, dishes 3 s. Patience 45 s; arrivals every 15–25 s, seeded from life seed, `S.day`, block.
- Order score: wrong or lost 0; correct 60 + 40×(patience left ÷ 45). Block score = mean − 10 if hygiene<50 − 10 if hunger<35, clamped 0–100. Energy<40 makes work times 1.25×; a worn coffee boost gives 0.9×.
- `q=clamp(round((score−50)/7),−5,7)`; existing thresholds, `S.perf+=q*0.8` and `afterShift` apply. Score never changes pay in week 1.
- Accessibility: tap-the-station mode with the same order; "relaxed pace" doubles patience.
- Pay `Math.round(hours*153.64)`: trial 615, full 1,152. `jobPay()` rounds the rate to 154, so keep öre for this job. Week: 615+2×1,152 = **2,919 gross**, about 2,043 net at the game's `TAX=0.30` (simplification; Stockholm local tax is 30.55% [F13], real withholding follows tax tables).
- Agreement limits: at most 10 h per 24 h, 11 h daily rest; OB 27.59 kr/h weekdays 20–06, Saturday from 16, Sunday from 06 [F5]. Weekday day shifts earn none. Holiday pay is not modelled.
- Real time (until R3): check-in only inside the real window; the two blocks credit the shift once; leaving early pays nothing. Disclosed compression.

## 5. Groceries and cooking
Prices from **Mathem** (online; not ICA/Coop/Willys, pages undated, checked 11-29) [F14]; I found no dated official or chain shelf prices. Rounded to whole kronor in play. Units and effects are game design.

| Pantry id | Product | kr | Units |
|---|---|---|---|
| oats | AXA havregryn 1.5 kg | 22.50 | 20 |
| milk | Garant 1.5 l | 16.95 | 6 |
| spaghetti | Zeta 800 g | 28.35 | 8 |
| mince | blandfärs 500 g | 66.50 | 4 |
| puree | Mutti tomatpuré 200 g | 23.95 | 4 |
| meatballs | Garant 1 kg | 66.50 | 8 |
| potatoes | 2 kg | 21.95 | 8 |
| eggs | frigående M, 10 | 36.86 | 10 |
| bread | Skogaholmslimpa 775 g | 25.95 | 16 |
| coffee | Löfbergs 450 g | 73.95 | 45 |

Basket of all ten: 383.46 (385 rounded per item).

| Recipe | Uses (1 unit each unless noted) | Ingredient cost | Time | Effect |
|---|---|---|---|---|
| Porridge | oats, milk | 3.95 | 0.25 h | hunger +30, energy +6 |
| Egg sandwiches | 2 eggs, 2 bread | 10.62 | 0.2 h | hunger +28 |
| Spaghetti and meat sauce | spaghetti, mince, puree | 26.16 | 1 h | hunger +45, mood +3 |
| Meatballs and potatoes | meatballs, potatoes | 11.06 | 0.75 h | hunger +45, mood +2 |
| Coffee | coffee | 1.64 | 0.1 h | energy +12, mood +2 |

Loop: take a basket, add at shelves, pay at checkout (`S.basket`; leaving unpaid empties it), items enter `S.pantry` (home storage; spoilage ignored). Stove lists recipes with missing items and emits `cooked`. A cooked portion can be packed as `bag.hemmat` for the workday lunch. `groceryMenu` stays for other shops; `ACTS.cook` and `homeMenu('kitchen')` use recipes first, then legacy `fridge`.

## 6. Weekly ledger
`src/rules/ledger.js`: `post(S,cat,amount,label)` changes money and appends a row; categories income, rent, food, transport, bills, other. Instrument rent, checkout, tickets (`SL_PRICE`, `TICKET`), `openBills`, payday/`garnish`. Day close adds one "other" row for any unrecorded difference, so **opening + sum(rows) = money** always; a scripted week must have zero "other". Earned-unpaid `S.pay` is shown separately.

Rent R: **no sourced Vasastan room rent found.** `R` is data; the example borrows the unsourced game value 6,200. The contract creates `addBill('rent for <month>',R)` due at chapter 7 (add an optional due argument); `rentPaid` stops the monthly charge billing the same month again; signing near the 1st covers the next month. Rent bills keep the existing reminder and eviction chain.

SL: single 43 kr (75 min), 24 h 180, 30 days 1,060; autumn half price 530, last purchase and activation 2 December [F12]. Break-even against singles is 25 trips (13 at half price). Use actual purchases.

| Example week | kr |
|---|---|
| Opening (`BG.newcomer`) | 18,000 |
| Rent (placeholder) | −6,200 |
| Groceries, one basket | −385 |
| Transport, 10 singles | −430 |
| Two bought lunches at 125 (unsourced workday value) | −250 |
| Wages received in the week | 0 |
| **Closing** | **10,735** |
| Earned, unpaid: 2,919 gross, about 2,043 net | not in balance |

## 7. Facts (all checked 2026-11-29). "Search" means read as a search excerpt: open the page before shipping.
| ID | Fact | Source |
|---|---|---|
| F1 | Work-permit wage 34,470 kr/month from 2026-06-16; some occupations exempt | https://www.migrationsverket.se/nyheter/nyhetsarkiv/2026-06-16-ny-medianlon-paverkar-lonekravet-for-arbetstillstand.html |
| F2 | Under two years, new employer needs new permit (search) | https://www.migrationsverket.se/arbetsgivare/under-anstallningstiden/forandringar-i-anstallningen.html |
| F3 | Partner permit gives right to work (search) | https://www.migrationsverket.se/du-vill-ansoka/bo-med-nagon/bo-med-partner-barn-eller-annan-slakting/bo-med-partner.html |
| F4 | Card up to four weeks; biometrics abroad if visa needed (page is about work permits; verify for partner) | https://www.migrationsverket.se/du-har-fatt-beslut/arbeta/du-har-fatt-ja-pa-din-ansokan.html |
| F5 | Visita–HRF Gröna Riksavtalet 2025–2027: pp. 59 (wages), 21 (OB), 16 (hours, rest) | https://www.hrf.net/app/uploads/2025/05/Grona-riksen-2025-2027-1.pdf |
| F6 | About 5 weeks to a case handler; another excerpt says 6; page undated | https://www.skatteverket.se/privat/folkbokforing/handlaggningstidhurlangtidtardet.4.1e51632f18a42f4ff651367.html |
| F7 | In-person identity check, card, passport, address proof; one-year stay; booking | https://www.skatteverket.se/privat/folkbokforing/flyttatillsverige/medborgareutanforeuees.4.5a85666214dbad743ff1210.html |
| F8 | ID card to Police from 1 December; Skatteverket until 2027-01-29 | https://www.skatteverket.se/privat/folkbokforing/skatteverketsidkort.4.7dd11e17188c71ebf173c4c.html |
| F9 | Police ID card for non-citizens, 500 kr | https://polisen.se/tjanster-tillstand/pass-och-nationellt-id-kort/id-kort-for-folkbokforda-utan-svenskt-medborgarskap/ |
| F10 | Lacking personnummer alone is no ground to refuse a basic account (search) | https://www.konsumenternas.se/konsumentstod/lag-ratt/vad-sager-lagen/ratt-till-betalkonto/ |
| F11 | BankID requirements | https://www.bankid.com/privat/skaffa-bankid |
| F12 | SL prices and discount (search; direct fetch was empty) | https://sl.se/biljetter/sortiment-och-regler/tillfallig-prissankning and https://sl.se/en/fares-and-tickets/visitor-tickets/travelcards |
| F13 | Stockholm local tax 30.55% in 2026 (search) | https://www.skatteverket.se/privat/skatter/beloppochprocent/2026.4.1522bf3f19aea8075ba21.html |
| F14 | Grocery prices | https://www.mathem.se/se/recipes/4589-spagetti-kottfarsas/ (spaghetti, mince, purée) and https://www.mathem.se/varor/ + mellanmjolk, havregryn, kottbullar, agg, potatis, brod, bryggkaffe |
| F15 | Stockholm SFI: registered in the city, should have personnummer | https://vuxenutbildning.stockholm/en/learn-swedish/svenska-for-invandrare-sfi/ |

For F15, a search excerpt of https://www.skolverket.se/regler-och-ansvar/ansvar-i-skolfragor/ratt-till-sfi says municipalities may not require a personnummer. The week follows the city's order (apply in ch5). The current `ACTS.sfi` offers instant classes on Kungsholmen; mission lives apply first, test visit "next week". Not verified: Vasastan office, bank or school hours; sublet rent; the existing game values for SIM, lunch and opening hours.

## 8. Slices (each one PR, full suite, negative control with `SL_INDEX_HTML`)
| PR | Content | Proof |
|---|---|---|
| P0 | Rebase and land feat/workday on current main; fix instant shifts under real time | `test_workday.py` on both clocks; shift cannot be checked out outside its window or paid twice |
| P1 | `missions.js`, no UI | Node: conditions, ordering, once-only rewards, expiry, pause, early events, old-save defaults |
| P2 | `ledger.js`, `post()`, rent bill and double-charge guard | Node: invariant, reconciliation, cap; browser: rent at month boundary, garnishment |
| P3 | Week data, journal, Next up and to-do wrap, save fields | save fixtures old/new/older-build; urgent needs outrank; no step completes by menu clicks alone |
| P4 | Interior data format, sublet and Skatteverket, chapters 1–3 | walk each spot by condition waits; collision and exit; reload at every step |
| P5 | Grocery, pantry, recipes | unit costs and consumption; leave unpaid; legacy fridge still cooks |
| P6 | Café, interview, `cafeBlock`, job and wage | Node: scoring, seed, q bounds, pay 615/1,152; browser: reload mid-block pays once |
| P7 | Chapters 4–7, summary, enrolment for new newcomers behind `?week1=1` until accepted | one test drives seven days via `window.__TS` and the fake clock (also `?realtime=0`), checks mission and save daily, zero "other"; measured 30 fps on laptop and phone |

Test hook: add `missionTick, emit, post, cafeBlock, enterInterior` to `SAVE_HOOK`; time skips use `?fakeclock=` with the dev flag.

**Conflicts.**
- *R2/R3:* real time is off by default and runs only with the developer flag (2026-12-01); R3 is the timed-activity engine. Do not add new `S.hour` writes; new actions go through `spendTime`. Moving paperwork to a day-change handler touches the same code: do it once, with the R2 owner, before P3.
- *Start day:* chapters never require a weekday; tests cover a Saturday start and a start at 03:00.
- *feat/ui-v2:* touches `PHONE_APPS`, icons, places bar, CSS and `render`; land it before P3.
- *Componentisation:* G3 folds the `spendTime`/`addBill`/`sleep` wrappers (before P2); D slices move `BG` and tables, whose hashes get pinned (coordinate vasaRoom, cafeVasa); U1 moves CSS. New code goes straight into new `src/` files, with thin edits in index.html; record each region in QUEUE.md.
- *Roadmap:* M4 depends on M1–M3, which are incomplete; the owner should accept the overlap explicitly. M5 NPC schedules are out of scope: coworker and neighbour are timed slots.

## 9. The questions as asked (decided above)
| # | Question | Recommendation |
|---|---|---|
| 1 | Newcomer's permit, given the café? | Partner permit for new lives, relabel `BG.newcomer`; old saves unchanged. Alternative: keep work permit and replace the café |
| 2 | Time during the week? | Real calendar (at least 7 real days), disclosed compressed shifts; schedule R3 next. Alternatives: R3 first (slower), or a per-life game clock (reverses your real-time decision) |
| 3 | Compress card and personnummer waits? | Yes, with the real durations shown |
| 4 | Home and rent? | New Vasastan sublet; either you set R as a game value or we research a sourced figure first |
| 5 | Vision says arrive at Stockholm Central; game starts at Arlanda | Keep Arlanda, first step ends at Central; update the vision |
| 6 | Which Skatteverket office? | Verify one equipped for identity checks before P4; excerpts named Globen, Brommaplan, Sollentuna, none in Norrmalm. Allow travel outside the area |
| 7 | Grocery price source? | Accept dated Mathem values, or collect one Vasastan store's shelf prices by hand before P5 |
| 8 | Enrolment | New newcomer lives only, skippable; flag until P7 passes |
| 9 | Bank by passport, no ID card | Yes for week 1, marked simplification; fix the outdated ID-card text separately and soon |

Sources are the links in section 7.
