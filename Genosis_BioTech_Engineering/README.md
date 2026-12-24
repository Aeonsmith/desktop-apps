# Genosis BioTech Engineering

> **GENOSIS-Class Combat Cyborg — Blueprint, Preset & Diagnostics Engine**

A fictional design-bureau application that models a combat cyborg chassis as an
interactive engineering blueprint: subsystem dataclasses, combat mechanics,
deployment certification, invariant verification, a themed preset system,
deterministic mission simulation, and Spiral Helix brain merging.

---

## 1. Chassis Specification

| Subsystem | Designation | Notes |
| :--- | :--- | :--- |
| Skeletal frame | Shecmatic lattice, duranium alloy | Duranium ribs encase pressurized synthskin |
| Propulsion | Internal repulsorlift | Torso-mounted; limbs slaved; zero-G capable |
| Acoustics | Liltrasonic Vocablator | Vocal projection + ultrasonic band |
| Cranium | Armorplast helmet / death mask | Organic brain; reflex, motor & cognitive enhancement; vacuum-sealed eyes |
| Viscera | Gutsack | Heart, lungs, liver inside pressurized synthskin |
| Legs | Avian digitigrade, repulsor-equipped | Surface adhesion, zero-G ops, crushing talon claws |
| Arms | LX-44 "Dustin" robotic limbs | Interlock/split in two; longitudinal split for 4 weapons; magnetic grips for lightsaber retention |

**Rotation governor:** all presets and manual configurations are hard-capped at
**20 strikes per full arm rotation**. Excess requests are clamped, never exceeded.

---

## 2. Preset System

Presets are themed cosmetic + functional packages applied over the stock frame.
Eight presets ship in the `PRESETS` registry (original homage configurations):

| Key | Theme | Brain mods (reflex/motor/cognitive) | Talon crush | Governor | Signature loadout | Auto-split |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `doom` | DOOM — Latverian Sovereign | 3.0 / 2.5 / **4.5** | 45 kN | **12** strikes | Regent Saber | No |
| `hela` | HELA — Goddess of the Fallen | **4.0 / 4.0** / 2.0 | **90 kN** | 20 strikes | Necroblade-I, Necroblade-II | No |
| `rainbow_factory` | RAINBOW FACTORY — Spectra Line | 3.0 / 3.5 / 2.0 | 45 kN | 20 strikes | Spectra-I … Spectra-IV | **Yes** |
| `bane` | BANE — Carapace Warlord | 3.5 / **4.5** / 3.0 | **120 kN** | 18 strikes | Orbalisk Maul | No |
| `void_stalker` | VOID STALKER — Override 1177 | 3.0 / 3.0 / 2.0 | 47.7 kN | **11** strikes | Whisper Edge | No |
| `whale_corpse` | WHALE CORPSE — Abyssal Sovereign | 2.0 / 2.5 / **4.0** | 60 kN | **8** strikes | Marrow Requiem | No |
| `banana_royale` | BANANA ROYALE — Violet Crown | 3.5 / 3.0 / 3.5 | 50 kN | 16 strikes | Split Crown-I, Split Crown-II | No |
| `matriarch` | MATRIARCH — Elder of the Herd | 2.5 / 3.5 / **4.0** | **110 kN** | 14 strikes | Tusk-I, Tusk-II | No |

Design intent:
- **`doom`** — a precision duelist: maximum cognitive enhancement, a single
  blade, and a deliberately restrictive 12-strike governor.
- **`hela`** — overwhelming physical dominance: boosted reflexes, doubled talon
  crush force, twin blades at full rotation speed.
- **`rainbow_factory`** — factory throughput: the LX-44 limbs auto-split
  longitudinally and all four grips come online with Spectra blades.
- **`bane`** — siege brute under living carapace: the heaviest talon crush in
  the registry (120 kN), a single Orbalisk Maul, and a sealed respirator mask.
- **`void_stalker`** — covert field override `11-77`: whisper Vocablator,
  blacked-out insignia, darkened duranium, 77% silent-drop throttle, and a
  **64-strike Cycle Lock** (11×4 rotations + 20 reserve, then coolant).
- **`whale_corpse`** — a whale-fall homage: the body that sinks and becomes
  a kingdom (beggar consciousness to royal consciousness). The deliberate
  leviathan: lowest governor in the registry (8), an elder mind (×4.0),
  55% long-descent throttle (still above the mobility floor), whale-song
  CHOIR voice, and a **96-strike Cycle Lock** (8×12).
- **`banana_royale`** — court ceremonial build in royal violet with
  banana-gold trim: balanced stats all round, twin Split Crown regalia,
  a velvet-and-horns CHOIR voice, and **no field restrictions** — full
  throttle, no cycle lock. Ceremony, not siegecraft.
- **`matriarch`** — pachyderm siege build, the elder who remembers the way
  to water: twin tusks, 110 kN grasp (second heaviest — Bane keeps the
  crown), an elder mind (×4.0), and an infrasonic herd-rumble voice on the
  `INFRASONIC` band.

### Cosmetic fields

Each preset also sets a `CosmeticSuite` shown on the dashboard and in exports:
`preset` (display name), `paint_scheme`, `mask_motif`, `insignia`, `voice_profile`.
Untouched chassis report `FACTORY STANDARD` (bare duranium, Genosis sigil).

### Application semantics (`GenosisChassis.apply_preset`)

1. Look up the key (case-insensitive); unknown keys raise `ValueError`.
2. Replace the `CosmeticSuite` and apply stat modifiers.
3. **Reset the weapon loadout** — all weapons are shed before the limbs
   interlock, so switching presets never violates the 2-grip interlock rule.
4. Auto-split and equip the signature loadout, if defined.
5. Re-run `verify_system_invariants()` — presets can never push the chassis
   outside its certified envelopes (pressure band, governor cap, slot limits).

### Adding a custom preset

```python
from genosis_biotech import PRESETS, ChassisPreset

PRESETS["my_theme"] = ChassisPreset(
    display_name="MY THEME — Custom Line",
    paint_scheme="Matte crimson over duranium",
    mask_motif="Visored death mask",
    insignia="Custom sigil",
    voice_profile="Flat synth tenor",
    reflex=3.5, motor=3.0, cognitive=2.5,
    crush_force_kn=60.0,
    rotation_strikes=16,          # must be 1..20
    signature_weapons=["Twin Edge-I", "Twin Edge-II"],
    auto_split=False,
)
```

New registry entries are automatically available to `--preset` and covered by
the preset invariant sweep in the test suite.

---

## 3. Field Operations

### Battle damage & field repair
`apply_damage(target, severity)` applies fractional damage (`0.0..1.0`) to the
`frame`, `viscera`, or `repulsor`. Floors (integrity 0.05, viability 0.1) keep
the unit restorable and system invariants intact — deployment checks and
mobility requirements degrade instead. `field_repair()` restores all three
subsystems to factory certification levels.

### Mobility modes (`engage_mobility`)
| Mode | Requirements |
| :--- | :--- |
| `WALK` | Frame integrity above 0.2 |
| `HOVER` | Repulsor output ≥ 40%, hover capability |
| `ADHESION` | Repulsor output ≥ 40%, leg adhesion + repulsor legs |
| `ZERO_G` | Full `ZERO_G` deployment certification |

Returns a `MobilityResult` with per-requirement checks; denied modes are
logged, never silently ignored.

### Vocablator emissions (`emit_utterance`)
Projects text on the `AUDIBLE` (intelligible speech), `ULTRASONIC`
(Liltrasonic band), `INFRASONIC` (herd-rumble, below hearing), or `CHOIR`
(stacked harmonics — requires **both** speech and ultrasonic channels online)
channel, returning an `EmissionResult`. Offline channels report
`delivered=False`.

### Pen Flow — dictation & inscription
`take_dictation(text, tag="VERSE")` records spoken-word lines onto the unit's
dictation ledger (repeatable `--dictate`); entries round-trip through
telemetry and blueprints, and the dashboard shows the line count.

`inscribe_certificate()` renders the bureau's flowing-ink certificate —
designation, regalia, brain mods, field posture, Rule-of-Two bloodline, last
deed, and dictation — fully deterministic (no timestamps: same state, same
certificate). `--inscribe PATH` writes it beside the blueprint export.

### Field settings & Cycle Lock
`apply_field_setting(strikes, throttle_pct)` tunes the `NN-PP` field code:
governor strikes (1..20) plus a repulsor throttle ceiling (0..100%). Factory
ships **20-100**; `11-77` is the Void Stalker silent-running unlock. Repairs
restore the repulsor to its cap, never past it.

**Cycle Lock** (`cycle_limit`, 0 = off) budgets strikes across rotations: at
exactly the limit the servos auto-fire `coolant_cycle()` and the budget resets.
Delivery is clamped to the remaining budget but never zero for a positive
request, so missions can't stall under the lock. Cycle state (`limit`, strikes
since coolant, cycles served) round-trips through telemetry and blueprints.

### Event log & blueprint import
Every damage, repair, mobility, emission, and rotation event is recorded in
`event_log` (last 10 entries surface in telemetry and exports).
`import_blueprint(path)` / `--import-blueprint` restores an exported unit —
preset, loadout, damage state, and cosmetics — and re-verifies invariants.
Malformed blueprints raise `ValueError`; pre-cosmetic exports fall back to
`FACTORY STANDARD`.

---

## 4. Mission Simulation

`MissionSimulator` deploys a configured unit into a scripted multi-wave
engagement and produces a deterministic `MissionReport`.

### Built-in scenarios (`MISSIONS` registry)
| Key | Environment | Waves | Repair charges | Default seed |
| :--- | :--- | :--- | :--- | :--- |
| `foundry_sweep` | ATMOSPHERIC | 3 | 2 | 42 |
| `hull_breach` | VACUUM | 4 | 2 | 7 |
| `drift_salvage` | ZERO_G | 5 (high threat) | 1 | 13 |
| `mustafar_forge` | ATMOSPHERIC (volcanic forge) | 4 (escalating) | 2 | 2006 |
| `void_recon` | VACUUM (covert insertion) | 3 | 1 | 1177 |
| `forty_eight` | ATMOSPHERIC (calibration gauntlet) | 3 | 1 | 48 |

### Engagement rules
- **Preflight** — the mission environment must pass full `deploy()`
  certification or the run reports `ABORTED_PREFLIGHT` before wave 1.
- **Auto-armory** — an unarmed unit is issued the standard two-saber rack.
- **Waves** — each wave demands `evasion_difficulty` strikes, delivered through
  `execute_saber_rotation` (the unit's governor still caps every rotation).
  Each exchange inflicts seeded-random damage scaled by `threat_rating`;
  engaged non-WALK mobility halves incoming severity.
- **Mobility doctrine** — the unit automatically attempts the best available
  mode per environment: `HOVER → WALK` (ATMOSPHERIC), `ADHESION → HOVER → WALK`
  (VACUUM), `ZERO_G → ADHESION` (ZERO_G).
- **Repairs** — between waves, a finite repair charge is auto-spent when any
  subsystem drops below half certification (frame/viscera < 0.5, repulsor < 50%).
- **Disabled** — if frame integrity ≤ 0.2 **and** repulsor output < 40% at the
  same time, the mission ends as `UNIT_DISABLED`.
- **Determinism** — one `random.Random(seed)` drives all rolls: identical
  unit + mission + seed reproduces an identical report. `--seed` overrides.

### Debrief report
`MissionReport` records `final_status`, `waves_cleared`/`waves_total`,
`strikes_delivered`, `damage_events`, `repairs_used`, the mission environment
and seed, and the last 15 event-log entries. Final status is one of:
- `COMPLETED` — every wave cleared.
- `ABORTED_PREFLIGHT` — environment certification failed before wave 1.
- `UNIT_DISABLED` — frame and repulsor fell below operational thresholds mid-wave.

The report is stored on the chassis as `last_mission` and surfaces in telemetry
and blueprint exports. The packaged desktop executable produces byte-identical
reports to source runs for the same unit + seed.

Example debrief (stock frame, `--mission foundry_sweep --seed 42`):

```text
==============================================================================
 MISSION REPORT — FOUNDRY_SWEEP  |  ATMOSPHERIC  |  seed 42
==============================================================================
 • Final status      : COMPLETED
 • Waves cleared     : 3/3
 • Strikes delivered : 48
 • Damage events     : 3
 • Repairs used      : 0
```

### Autonomous sorties
`run_autonomous_sortie(seed=2018)` / `--autonomous` lets the unit choose its
own mission: a seeded `random.Random` picks from the registry, logs
`autonomy: unit selected <key>`, and runs it through the normal simulator.
Free will inside the invariants — same seed, same choice. The default seed
(2018) selects `mustafar_forge`; `--seed` overrides the choice, and combat then
uses the chosen mission's own seed.

### Campaign pipelines (Pipeline Jack)
`run_campaign([keys])` / `--pipeline op1,op2,…` jacks one unit into chained
ops flown back-to-back: damage, repairs-to-cap, loadout, and cycle-lock state
**carry between ops** — no resets at the op boundary. Each op keeps its own
default seed, so a campaign replay is deterministic.

- Keys are validated up front (unknown or empty keys raise `ValueError`
  before any op flies) and normalized (trimmed, case-insensitive).
- The first non-`COMPLETED` op **halts** the pipeline; the remaining ops are
  recorded as `SKIPPED`, never flown. Skipped ops still count toward the
  ledger's total waves.
- `--pipeline` cannot be combined with `--mission`, `--autonomous`, or `--seed`.
- `CampaignReport` carries the per-op `MissionReport` ledger plus totals;
  `render_campaign_report` prints the house-style campaign debrief.

Custom missions register like presets:

```python
from genosis_biotech import MISSIONS, EncounterWave, MissionSpec

MISSIONS["my_op"] = MissionSpec(
    name="my_op",
    environment="VACUUM",
    waves=[EncounterWave(0.4, 16), EncounterWave(0.6, 24)],
    repair_charges=1,
    seed=99,
)
```

---

## 5. Spiral Helix Merge

`helix_merge(donor, anchor="BASE", seed=2008)` splices two chassis craniums
into an **heir brain** along a spiral helix.

### Genetics model
- **Loci walk** — `reflex`, `motor`, `cognitive` are read in helix order on
  alternating strands, starting on the anchor parent's strand.
- **Anchor dominance** — the anchor (`BASE` or `DONOR`) owns the starting
  strand majority; each locus has a seeded **25% recessive crossover**
  (`HELIX_RECESSIVE_RATE`) that flips expression to the other parent.
- **Determinism** — same parents + anchor + seed → identical `HelixMergeResult`
  (strand map + expressed stats). Default seed **2008**.
- **Safety** — vacuum-sealed eyes require *both* parents sealed; invariants are
  re-verified after the splice. **Cranial scope only:** governor, talon crush,
  and weapon loadout stay with the base unit; the donor is never modified.
- **Succession (Rule of Two)** — the heir gains a `-HEIR` designation suffix
  and pride-heir cosmetics. `helix_lineage` (parents, anchor, seed, loci map)
  is recorded in telemetry and survives blueprint export/import. Repeated
  merges append a `succession` ledger — one generation record per splice,
  exactly two parents each: a master/apprentice dynasty, never more.

Example: `doom` (base) × `hela` (donor), anchor BASE, seed 2008 →
reflex x3.0 (doom), motor x4.0 (hela), cognitive x4.5 (doom) — a sovereign
intellect with a goddess's motor speed. Trial the heir on `mustafar_forge`
(seed 2006): the stock hybrid completes all 4 waves.

### Guidance frame (X Y Z. Assert.)
`GuidanceFrame` models the twin-pyramid meditation geometry: the pink pyramid
rises from the earth base (Z = −9) to the shared apex at the origin; the
inverted blue pyramid mirrors it skyward (Z = +9). The sitter rests on the red
lotus exactly one-third above the earth base (Z = −6).

`align_guidance()` asserts the geometry — apex at origin, positive mirrored
heights, exact lotus third — and raises `AssertionError` on any violation,
mirroring `verify_system_invariants()`. The subject is the invariant; the
objects are the state. `--guidance` renders the frame in house dashboard style
with the seated figure `(@)` and an open guidance channel.

The **Mirror Principle** readout comes from `coherence_loop(frequency,
coherence)`: heart (sine-derived pulse) → brain (normalized alignment) → field
(reflection through frequency-derived resistance). Coherence above 80 unlocks
`synchronicity`; frequency below 20 Hz flags `dense_matter`; invalid inputs
raise `ValueError`. Deterministic — the guidance dashboard shows the 963 Hz /
100% homage channel.

---

## 6. Usage

```powershell
# Blueprint + diagnostic sweep (stock frame)
python genosis_biotech.py

# Apply a themed preset
python genosis_biotech.py --preset hela --designation GEN-HEL

# Export the full engineering blueprint (incl. cosmetics) to JSON
python genosis_biotech.py --preset doom --export blueprint.json

# Restore a previously exported unit (preset, loadout, damage state)
python genosis_biotech.py --import-blueprint blueprint.json

# Run a mission (composes with --preset / --import-blueprint)
python genosis_biotech.py --mission foundry_sweep --seed 42
python genosis_biotech.py --preset hela --mission drift_salvage

# Breed two brains: export a donor, splice it into a doom unit, trial the heir
python genosis_biotech.py --preset hela --designation GEN-HEL --export donor.json
python genosis_biotech.py --preset doom --merge-brains donor.json --mission mustafar_forge
python genosis_biotech.py --preset doom --merge-brains donor.json --anchor donor --merge-seed 7

# Let the unit pick its own mission (seeded free will)
python genosis_biotech.py --autonomous
python genosis_biotech.py --preset bane --autonomous --seed 99

# Render the asserted twin-pyramid guidance frame
python genosis_biotech.py --guidance

# Covert field op: silent drop, whisper channel, 64-strike cycle lock
python genosis_biotech.py --preset void_stalker --mission void_recon

# Pipeline Jack: chain ops as one campaign, unit state carries between ops
python genosis_biotech.py --preset void_stalker --pipeline void_recon,foundry_sweep,hull_breach

# Abyssal Sovereign: whale-song CHOIR, slow descent through zero-G salvage
python genosis_biotech.py --preset whale_corpse --mission drift_salvage

# Violet Crown: ceremonial violet-and-gold court build, twin regalia
python genosis_biotech.py --preset banana_royale

# Pen Flow: record dictation lines, then inscribe the unit's certificate
python genosis_biotech.py --preset banana_royale --dictate "The ink runs true." --inscribe certificate.txt

# Elder of the Herd: twin tusks and the infrasonic rumble through the forge
python genosis_biotech.py --preset matriarch --mission mustafar_forge

# The 48 trial: bureau calibration gauntlet, exactly forty-eight strikes
python genosis_biotech.py --mission forty_eight

# Same missions from the packaged desktop build
.\dist\Genosis_BioTech_Engineering\Genosis_BioTech_Engineering.exe --mission hull_breach --seed 7
```

Deployment certification covers `ATMOSPHERIC`, `VACUUM`, and `ZERO_G`
environments; `run_diagnostics()` reports PASS/FAIL per check plus a global
invariant verdict.

---

## 7. Testing

```powershell
python test_genosis_biotech.py -v
```

116 unit tests across seventeen suites: arm mechanics, rotation governor,
deployment & invariants, diagnostics & export, presets (registry contents,
per-preset invariants, loadout resets on swap, case-insensitive lookup,
telemetry cosmetics), field operations (damage floors, repair, mobility,
vocablator, event log), blueprint import round-trips, missions (deterministic
replay, preflight aborts, repair accounting, governor enforcement,
unit-disabled path), helix merge (strand maps per anchor, recessive
crossovers, determinism, eyes rule, lineage round-trips, heir forge trial),
doctrine (bane stats, succession ledger, autonomous sortie determinism,
guidance geometry asserts), void stalker (11-77 field setting, exact
64-strike cycle math, missions under lock, CHOIR band, coherence gates,
cycle telemetry round-trips), pipeline jack (campaign totals, damage and
coolant carryover, halt-and-skip ledger, deterministic replay, validation),
whale corpse (8-55 field posture, exact 96-strike cycle, CHOIR delivery,
zero-G mobility under the reduced throttle, drift-salvage completion),
banana royale (twin regalia, unrestricted field posture, CHOIR delivery,
foundry-sweep completion), pen flow (dictation validation and round-trips,
deterministic certificates, bloodline/deed/verse inscription, legacy-import
defaults), matriarch (twin tusks, infrasonic band gating, forge completion),
and forty eight (exact 48-strike calibration gauntlet, deterministic replay).
