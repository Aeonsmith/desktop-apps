# Genosis BioTech Engineering

> **GENOSIS-Class Combat Cyborg — Blueprint, Preset & Diagnostics Engine**

A fictional design-bureau application that models a combat cyborg chassis as an
interactive engineering blueprint: subsystem dataclasses, combat mechanics,
deployment certification, invariant verification, a themed preset system, and
deterministic mission simulation.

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
Three presets ship in the `PRESETS` registry (original homage configurations):

| Key | Theme | Brain mods (reflex/motor/cognitive) | Talon crush | Governor | Signature loadout | Auto-split |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `doom` | DOOM — Latverian Sovereign | 3.0 / 2.5 / **4.5** | 45 kN | **12** strikes | Regent Saber | No |
| `hela` | HELA — Goddess of the Fallen | **4.0 / 4.0** / 2.0 | **90 kN** | 20 strikes | Necroblade-I, Necroblade-II | No |
| `rainbow_factory` | RAINBOW FACTORY — Spectra Line | 3.0 / 3.5 / 2.0 | 45 kN | 20 strikes | Spectra-I … Spectra-IV | **Yes** |

Design intent:
- **`doom`** — a precision duelist: maximum cognitive enhancement, a single
  blade, and a deliberately restrictive 12-strike governor.
- **`hela`** — overwhelming physical dominance: boosted reflexes, doubled talon
  crush force, twin blades at full rotation speed.
- **`rainbow_factory`** — factory throughput: the LX-44 limbs auto-split
  longitudinally and all four grips come online with Spectra blades.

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
Projects text on the `AUDIBLE` (intelligible speech) or `ULTRASONIC`
(Liltrasonic band) channel, returning an `EmissionResult`. Offline channels
report `delivered=False`.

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

## 5. Usage

```powershell
# Blueprint + diagnostic sweep (stock frame)
python genosis_biotech.py

# Apply a themed preset
python genosis_biotech.py --preset hela --designation GEN-HEL

# Combat systems demonstration (quad-split, governed rotation)
python genosis_biotech.py --preset rainbow_factory --demo

# Export the full engineering blueprint (incl. cosmetics) to JSON
python genosis_biotech.py --preset doom --export blueprint.json

# Restore a previously exported unit (preset, loadout, damage state)
python genosis_biotech.py --import-blueprint blueprint.json

# Run a mission (composes with --preset / --import-blueprint)
python genosis_biotech.py --mission foundry_sweep --seed 42
python genosis_biotech.py --preset hela --mission drift_salvage

# Same missions from the packaged desktop build
.\dist\Genosis_BioTech_Engineering\Genosis_BioTech_Engineering.exe --mission hull_breach --seed 7
```

Deployment certification covers `ATMOSPHERIC`, `VACUUM`, and `ZERO_G`
environments; `run_diagnostics()` reports PASS/FAIL per check plus a global
invariant verdict.

---

## 6. Testing

```powershell
python test_genosis_biotech.py -v
```

55 unit tests across eight suites: arm mechanics, rotation governor, deployment
& invariants, diagnostics & export, presets (registry contents, per-preset
invariants, loadout resets on swap, case-insensitive lookup, telemetry
cosmetics), field operations (damage floors, repair, mobility, vocablator,
event log), blueprint import round-trips, and missions (deterministic replay,
preflight aborts, repair accounting, governor enforcement, unit-disabled path).
