"""Genosis BioTech Engineering — Cybernetic Chassis Blueprint & Diagnostics Engine.

Fictional design-bureau application for the GENOSIS-class combat cyborg:
a Shecmatic-lattice duranium endoskeleton driven by internal repulsorlift
propulsion, commanded by a modified organic brain, and armed with LX-44
"Dustin" quad-split manipulator limbs.

Usage:
    python genosis_biotech.py                 # Render blueprint + diagnostics
    python genosis_biotech.py --preset hela   # Apply themed preset (doom / hela / rainbow_factory)
    python genosis_biotech.py --export bp.json
    python genosis_biotech.py --import-blueprint bp.json  # Restore an exported unit
    python genosis_biotech.py --mission foundry_sweep --seed 42  # Run a mission
    python genosis_biotech.py --merge-brains donor.json --anchor base  # Helix brain merge
    python genosis_biotech.py --autonomous    # Unit picks and runs its own mission
    python genosis_biotech.py --guidance      # Render the twin-pyramid guidance frame
    python genosis_biotech.py --preset void_stalker --mission void_recon  # Covert op
    python genosis_biotech.py --pipeline foundry_sweep,hull_breach  # Chain ops (Pipeline Jack)
    python genosis_biotech.py --dictate "ink runs true" --inscribe cert.txt  # Pen Flow
"""

import argparse
import json
import math
import random
import sys
from dataclasses import asdict, dataclass, field, replace
from typing import Dict, List, Optional, Tuple

MANUFACTURER = "Genosis BioTech Engineering"
CHASSIS_CLASS = "GENOSIS-CLASS COMBAT CYBORG"
MAX_ROTATION_STRIKES = 20  # Hard governor limit: strikes per full arm rotation
MIN_REPULSOR_OUTPUT_PCT = 40.0  # Below this, adhesion / zero-G ops are unsafe
HELIX_RECESSIVE_RATE = 0.25  # Per-locus recessive crossover chance in a brain merge
HELIX_LOCI = ("reflex_enhancement", "motor_enhancement", "cognitive_enhancement")


@dataclass
class SkeletalFrame:
    """Shecmatic alloy lattice endoskeleton cast in duranium."""
    alloy: str = "Duranium"
    lattice_type: str = "Shecmatic"
    rib_encasement: bool = True  # Duranium ribs encase the pressurized synthskin
    synthskin_pressurized: bool = True
    internal_pressure_kpa: float = 101.3
    integrity: float = 1.0


@dataclass
class RepulsorCore:
    """Internal repulsorlift propulsion (torso-mounted, limbs slaved)."""
    kind: str = "Internal repulsorlift"
    output_pct: float = 100.0
    throttle_cap_pct: float = 100.0  # Field-setting ceiling; repairs restore to this
    hover_capable: bool = True
    zero_g_capable: bool = True


@dataclass
class AcousticSuite:
    """Liltrasonic Vocablator — vocal projection & ultrasonic band emission."""
    designation: str = "Liltrasonic Vocablator"
    ultrasonic_band: bool = True
    intelligible_speech: bool = True
    infrasonic_band: bool = True  # Herd-rumble channel below hearing


@dataclass
class CranialAssembly:
    """Armorplast helmet/death mask over an enhanced organic brain."""
    helmet_material: str = "Armorplast"
    mask_pattern: str = "Death mask"
    brain_type: str = "Organic (housed in cranium)"
    reflex_enhancement: float = 3.0    # Multiplier vs baseline organic
    motor_enhancement: float = 3.0
    cognitive_enhancement: float = 2.0
    eyes_vacuum_sealed: bool = True


@dataclass
class VisceraPack:
    """Gutsack housing heart, lungs, and liver inside pressurized synthskin."""
    housing: str = "Gutsack"
    organs: List[str] = field(default_factory=lambda: ["heart", "lungs", "liver"])
    viability: float = 1.0


@dataclass
class LegAssembly:
    """Avian-style repulsor legs with adhesion and crushing talon claws."""
    morphology: str = "Avian digitigrade"
    repulsor_equipped: bool = True
    surface_adhesion: bool = True
    zero_g_capable: bool = True
    talon_claws: bool = True  # Grasping claws rated for crush attacks
    crush_force_kn: float = 45.0


@dataclass
class ArmAssembly:
    """LX-44 'Dustin' limbs: interlock, split in two, or split longitudinally."""
    model: str = "LX-44 Dustin"
    interlocked: bool = True
    split_longitudinally: bool = False
    magnetic_grips: bool = True  # Lightsaber retention under rotation
    equipped_weapons: List[str] = field(default_factory=list)
    max_rotation_strikes: int = MAX_ROTATION_STRIKES

    @property
    def weapon_slots(self) -> int:
        """2 wielded weapons standard; 4 when limbs split longitudinally."""
        return 4 if self.split_longitudinally else 2


@dataclass
class RotationResult:
    weapons_active: int
    strikes_requested: int
    strikes_delivered: int
    governed: bool  # True if the 20-strike governor clamped the request
    retention_held: bool


@dataclass
class MobilityResult:
    mode: str
    engaged: bool
    requirements: Dict[str, bool]


@dataclass
class EmissionResult:
    band: str
    delivered: bool
    length: int


@dataclass
class HelixMergeResult:
    """Outcome of a Spiral Helix brain merge (per-locus strand expression)."""
    loci: Dict[str, str]     # Locus -> expressing parent ("BASE" / "DONOR")
    stats: Dict[str, float]  # Locus -> expressed enhancement multiplier
    anchor: str
    seed: int
    eyes_vacuum_sealed: bool


@dataclass
class GuidanceFrame:
    """Twin-pyramid meditation geometry: earth below, reception above.

    The pink pyramid rises from the earth base to the shared apex at the
    origin; the inverted blue pyramid mirrors it skyward. The sitter rests on
    the red lotus one-third above the earth base. Geometry is invariant.
    """
    apex: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    earth_base_z: float = -9.0
    receive_base_z: float = 9.0
    lotus_z: float = -6.0  # One-third of the earth pyramid's height above base

    def align_guidance(self) -> Dict[str, bool]:
        """Assert the X/Y/Z geometry (subject = invariant, objects = state)."""
        earth_height = self.apex[2] - self.earth_base_z
        receive_height = self.receive_base_z - self.apex[2]
        checks = {
            "apex_at_origin": tuple(self.apex) == (0.0, 0.0, 0.0),
            "pyramids_positive": earth_height > 0.0 and receive_height > 0.0,
            "heights_mirrored": earth_height == receive_height,
            "lotus_at_third": self.lotus_z == self.earth_base_z + earth_height / 3.0,
        }
        if not all(checks.values()):
            raise AssertionError(f"Guidance frame misaligned: {checks}")
        return checks


@dataclass
class CoherenceResult:
    """Mirror Principle readout: heart -> brain -> field."""
    frequency: float
    coherence: float
    heart_signal: float
    brain_alignment: float
    reflection: float
    synchronicity: bool
    dense_matter: bool


def coherence_loop(frequency: float, coherence: float) -> CoherenceResult:
    """Mirror Principle: heart (source) -> brain (align) -> field (reflect).

    Deterministic replacement for the field-notes pseudo-code: a sine-derived
    pulse, normalized alignment, and frequency-derived resistance (floored).
    """
    if frequency <= 0.0:
        raise ValueError("Frequency must be positive.")
    if not 0.0 <= coherence <= 100.0:
        raise ValueError("Coherence must be within 0..100.")
    heart_signal = (math.sin(frequency) + 1.0) / 2.0
    brain_alignment = coherence / 100.0
    resistance = max(0.05, 1.0 - min(frequency, 1000.0) / 1000.0)
    reflection = heart_signal * brain_alignment / resistance
    return CoherenceResult(
        frequency=frequency,
        coherence=coherence,
        heart_signal=heart_signal,
        brain_alignment=brain_alignment,
        reflection=reflection,
        synchronicity=coherence > 80.0,
        dense_matter=frequency < 20.0,
    )


@dataclass
class EncounterWave:
    """One engagement wave: incoming intensity and strikes needed to clear."""
    threat_rating: float     # 0.0..1.0 incoming attack intensity
    evasion_difficulty: int  # Strikes required to clear the wave


@dataclass
class MissionSpec:
    """A scripted multi-wave deployment in a certified environment."""
    name: str
    environment: str
    waves: List[EncounterWave]
    repair_charges: int = 1
    seed: int = 42

    def __post_init__(self):
        if self.environment not in ("ATMOSPHERIC", "VACUUM", "ZERO_G"):
            raise ValueError(f"Unknown mission environment '{self.environment}'.")
        if not self.waves:
            raise ValueError("Mission requires at least one encounter wave.")
        if self.repair_charges < 0:
            raise ValueError("Repair charges must be non-negative.")
        for wave in self.waves:
            if not 0.0 <= wave.threat_rating <= 1.0:
                raise ValueError("Wave threat rating must be within 0.0..1.0.")
            if wave.evasion_difficulty < 1:
                raise ValueError("Wave evasion difficulty must be at least 1.")


@dataclass
class MissionReport:
    mission: str
    environment: str
    seed: int
    waves_total: int
    waves_cleared: int
    strikes_delivered: int
    damage_events: int
    repairs_used: int
    final_status: str  # COMPLETED / ABORTED_PREFLIGHT / UNIT_DISABLED
    event_log: List[str]


@dataclass
class CampaignReport:
    """Pipeline Jack debrief: chained ops flown by one persistent unit."""
    pipeline: List[str]
    ops_run: List[MissionReport]
    skipped: List[str]
    final_status: str  # COMPLETED / HALTED
    halted_at: Optional[str]
    waves_cleared: int
    waves_total: int   # All pipeline waves, including skipped ops
    total_strikes: int
    total_damage_events: int
    total_repairs: int


@dataclass
class CosmeticSuite:
    """Preset-driven finish, heraldry, and voice profile."""
    preset: str = "FACTORY STANDARD"
    paint_scheme: str = "Bare duranium"
    mask_motif: str = "Death mask"
    insignia: str = "Genosis sigil"
    voice_profile: str = "Liltrasonic neutral"


@dataclass
class ChassisPreset:
    """Cosmetic + functional package applied over the stock GENOSIS frame."""
    display_name: str
    paint_scheme: str
    mask_motif: str
    insignia: str
    voice_profile: str
    reflex: float
    motor: float
    cognitive: float
    crush_force_kn: float
    rotation_strikes: int
    signature_weapons: List[str] = field(default_factory=list)
    auto_split: bool = False
    throttle_cap_pct: float = 100.0  # Repulsor ceiling for field presets
    cycle_limit: int = 0             # 0 = no cycle lock; else strikes per coolant cycle


class GenosisChassis:
    """Assembly, combat mechanics, and diagnostics for one GENOSIS unit."""

    def __init__(self, designation: str = "GEN-01"):
        self.designation = designation
        self.frame = SkeletalFrame()
        self.repulsor = RepulsorCore()
        self.acoustics = AcousticSuite()
        self.cranium = CranialAssembly()
        self.viscera = VisceraPack()
        self.legs = LegAssembly()
        self.arms = ArmAssembly()
        self.cosmetics = CosmeticSuite()
        self.event_log: List[str] = []
        self.last_mission: Optional[Dict] = None
        self.helix_lineage: Optional[Dict] = None
        self.cycle_limit: int = 0
        self.strikes_since_coolant: int = 0
        self.coolant_cycles: int = 0
        self.dictation_ledger: List[Dict] = []

    # ------------------------------------------------------------------
    # Arm mechanics
    # ------------------------------------------------------------------
    def split_arms(self) -> int:
        """Split each LX-44 limb longitudinally: 2 arms become 4 weapon arms."""
        self.arms.interlocked = False
        self.arms.split_longitudinally = True
        return self.arms.weapon_slots

    def interlock_arms(self):
        """Recombine limbs. Raises if more than 2 weapons are still gripped."""
        if len(self.arms.equipped_weapons) > 2:
            raise ValueError(
                "Cannot interlock: shed down to 2 weapons before recombining limbs."
            )
        self.arms.split_longitudinally = False
        self.arms.interlocked = True

    def equip_weapon(self, name: str) -> int:
        """Magnetically lock a weapon into the next free grip. Returns slot count."""
        if not self.arms.magnetic_grips:
            raise ValueError("Magnetic grips offline: weapon retention impossible.")
        if len(self.arms.equipped_weapons) >= self.arms.weapon_slots:
            raise ValueError(
                f"All {self.arms.weapon_slots} grips occupied. "
                "Split limbs longitudinally to wield 4 weapons."
            )
        self.arms.equipped_weapons.append(name)
        return len(self.arms.equipped_weapons)

    def execute_saber_rotation(self, strikes_requested: int) -> RotationResult:
        """Spin all gripped weapons; the governor clamps output at 20 strikes."""
        if not self.arms.equipped_weapons:
            raise ValueError("No weapons equipped for rotation.")
        if strikes_requested < 0:
            raise ValueError("Strike count must be non-negative.")
        delivered = min(strikes_requested, self.arms.max_rotation_strikes)
        if self.cycle_limit > 0:
            # Cycle Lock clamps to the remaining budget, then auto-cools at the
            # limit — delivery is never zero for a positive request.
            delivered = min(delivered, self.cycle_limit - self.strikes_since_coolant)
            self.strikes_since_coolant += delivered
            if self.strikes_since_coolant >= self.cycle_limit:
                self.coolant_cycle()
        self._log(f"rotation:{delivered}/{strikes_requested} strikes")
        return RotationResult(
            weapons_active=len(self.arms.equipped_weapons),
            strikes_requested=strikes_requested,
            strikes_delivered=delivered,
            governed=delivered < strikes_requested,
            retention_held=self.arms.magnetic_grips,
        )

    def talon_crush(self) -> float:
        """Grasping-claw crush rating in kN (requires adhesion-capable legs)."""
        if not (self.legs.talon_claws and self.legs.surface_adhesion):
            raise ValueError("Talon crush unavailable: claws or adhesion offline.")
        return self.legs.crush_force_kn

    # ------------------------------------------------------------------
    # Field operations
    # ------------------------------------------------------------------
    def _log(self, event: str):
        self.event_log.append(event)

    def apply_damage(self, target: str, severity: float) -> float:
        """Apply fractional battle damage (0.0..1.0) to a subsystem.

        Floors keep the unit restorable and invariants intact; deployment
        checks and mobility requirements degrade instead.
        """
        if target not in ("frame", "viscera", "repulsor"):
            raise ValueError(f"Unknown damage target '{target}'.")
        if not 0.0 <= severity <= 1.0:
            raise ValueError("Severity must be within 0.0..1.0.")
        if target == "frame":
            self.frame.integrity = max(0.05, self.frame.integrity * (1.0 - severity))
            level = self.frame.integrity
        elif target == "viscera":
            self.viscera.viability = max(0.1, self.viscera.viability * (1.0 - severity))
            level = self.viscera.viability
        else:
            self.repulsor.output_pct = max(0.0, self.repulsor.output_pct * (1.0 - severity))
            level = self.repulsor.output_pct
        self._log(f"damage:{target} severity={severity:.2f} -> {level:.2f}")
        return level

    def field_repair(self):
        """Restore subsystems to certification levels (repulsor to its cap)."""
        self.frame.integrity = 1.0
        self.viscera.viability = 1.0
        self.repulsor.output_pct = self.repulsor.throttle_cap_pct
        self._log("field_repair: all subsystems restored")

    def coolant_cycle(self):
        """Servo lock + coolant flush: resets the strike-cycle budget."""
        self.strikes_since_coolant = 0
        self.coolant_cycles += 1
        self._log(f"coolant: cycle lock @{self.cycle_limit} served — servos cooled")

    def apply_field_setting(self, strikes: int, throttle_pct: float) -> str:
        """Field setting NN-PP: governor strikes + repulsor throttle ceiling.

        Factory ships 20-100; field commanders tune down for silent running
        (e.g. 11-77). Never exceeds the certified 20-strike governor.
        """
        if not 1 <= strikes <= MAX_ROTATION_STRIKES:
            raise ValueError(f"Strikes must be within 1..{MAX_ROTATION_STRIKES}.")
        if not 0.0 <= throttle_pct <= 100.0:
            raise ValueError("Throttle must be within 0..100.")
        self.arms.max_rotation_strikes = strikes
        self.repulsor.throttle_cap_pct = throttle_pct
        self.repulsor.output_pct = min(self.repulsor.output_pct, throttle_pct)
        self._log(f"field: setting {strikes}-{throttle_pct:g}")
        self.verify_system_invariants()
        return f"{strikes}-{throttle_pct:g}"

    def engage_mobility(self, mode: str) -> MobilityResult:
        """Attempt a locomotion mode: WALK, HOVER, ADHESION, or ZERO_G."""
        key = mode.upper()
        powered = self.repulsor.output_pct >= MIN_REPULSOR_OUTPUT_PCT
        modes = {
            "WALK": {"legs_operational": self.frame.integrity > 0.2},
            "HOVER": {
                "repulsor_online": powered,
                "hover_capable": self.repulsor.hover_capable,
            },
            "ADHESION": {
                "repulsor_online": powered,
                "surface_adhesion": self.legs.surface_adhesion,
                "repulsor_legs": self.legs.repulsor_equipped,
            },
            "ZERO_G": self.deploy("ZERO_G"),
        }
        if key not in modes:
            raise ValueError(f"Unknown mobility mode '{mode}'.")
        requirements = modes[key]
        result = MobilityResult(mode=key, engaged=all(requirements.values()), requirements=requirements)
        self._log(f"mobility:{key} {'ENGAGED' if result.engaged else 'DENIED'}")
        return result

    def emit_utterance(self, text: str, band: str = "AUDIBLE") -> EmissionResult:
        """Project speech through the Liltrasonic Vocablator on the given band."""
        key = band.upper()
        if key == "AUDIBLE":
            capable = self.acoustics.intelligible_speech
        elif key == "ULTRASONIC":
            capable = self.acoustics.ultrasonic_band
        elif key == "INFRASONIC":
            # Herd-rumble: carried below the range of hearing.
            capable = self.acoustics.infrasonic_band
        elif key == "CHOIR":
            # Stacked harmonics: both channels must be online.
            capable = self.acoustics.intelligible_speech and self.acoustics.ultrasonic_band
        else:
            raise ValueError(f"Unknown emission band '{band}'.")
        if not text:
            raise ValueError("Utterance must be non-empty.")
        result = EmissionResult(band=key, delivered=capable, length=len(text))
        self._log(f"vocablator:{key} {'DELIVERED' if capable else 'OFFLINE'} ({len(text)} chars)")
        return result

    # ------------------------------------------------------------------
    # Themed presets
    # ------------------------------------------------------------------
    def apply_preset(self, preset_name: str) -> ChassisPreset:
        """Apply a cosmetic + functional preset. Resets the weapon loadout."""
        key = preset_name.lower()
        if key not in PRESETS:
            raise ValueError(
                f"Unknown preset '{preset_name}'. Available: {', '.join(sorted(PRESETS))}"
            )
        preset = PRESETS[key]
        self.cosmetics = CosmeticSuite(
            preset=preset.display_name,
            paint_scheme=preset.paint_scheme,
            mask_motif=preset.mask_motif,
            insignia=preset.insignia,
            voice_profile=preset.voice_profile,
        )
        self.cranium.reflex_enhancement = preset.reflex
        self.cranium.motor_enhancement = preset.motor
        self.cranium.cognitive_enhancement = preset.cognitive
        self.legs.crush_force_kn = preset.crush_force_kn
        self.arms.max_rotation_strikes = preset.rotation_strikes
        self.repulsor.throttle_cap_pct = preset.throttle_cap_pct
        self.repulsor.output_pct = min(self.repulsor.output_pct, preset.throttle_cap_pct)
        self.cycle_limit = preset.cycle_limit
        self.strikes_since_coolant = 0
        # Loadout reset: shed all weapons before recombining limbs.
        self.arms.equipped_weapons.clear()
        self.interlock_arms()
        if preset.auto_split:
            self.split_arms()
        for weapon in preset.signature_weapons:
            self.equip_weapon(weapon)
        self.verify_system_invariants()
        return preset

    # ------------------------------------------------------------------
    # Spiral Helix brain merge
    # ------------------------------------------------------------------
    def helix_merge(self, donor: "GenosisChassis", anchor: str = "BASE",
                    seed: int = 2008) -> HelixMergeResult:
        """Splice two craniums into an heir brain along a spiral helix.

        Loci are walked in helix order on alternating strands starting at the
        anchor parent; each locus has a seeded recessive-crossover chance
        (HELIX_RECESSIVE_RATE) of flipping to the other parent. Cranial scope
        only: governor, crush force, and weapon loadout stay with the base
        unit. Vacuum-sealed eyes require BOTH parents sealed (cert safety).
        """
        side = anchor.upper()
        if side not in ("BASE", "DONOR"):
            raise ValueError(f"Unknown anchor '{anchor}'. Use BASE or DONOR.")
        base_designation = self.designation
        donor_designation = donor.designation
        parents = {"BASE": self, "DONOR": donor}
        opposite = "DONOR" if side == "BASE" else "BASE"
        rng = random.Random(seed)
        loci: Dict[str, str] = {}
        stats: Dict[str, float] = {}
        for index, locus in enumerate(HELIX_LOCI):
            strand = side if index % 2 == 0 else opposite
            if rng.random() < HELIX_RECESSIVE_RATE:
                strand = opposite if strand == side else side
            loci[locus] = strand
            stats[locus] = getattr(parents[strand].cranium, locus)
            setattr(self.cranium, locus, stats[locus])
        self.cranium.eyes_vacuum_sealed = (
            self.cranium.eyes_vacuum_sealed and donor.cranium.eyes_vacuum_sealed
        )
        if not self.designation.endswith("-HEIR"):
            self.designation = f"{self.designation}-HEIR"
        self.cosmetics = CosmeticSuite(
            preset="SPIRAL HELIX — Pride Heir",
            paint_scheme="Twin-strand helix over ember-black plate",
            mask_motif="Crowned death mask with twin mane ridges",
            insignia="Twin-strand pride sigil",
            voice_profile="Young sovereign over a twin chorus",
        )
        prior_chain = list((self.helix_lineage or {}).get("succession", []))
        succession = prior_chain + [{
            "generation": len(prior_chain) + 1,
            "base_parent": base_designation,
            "donor_parent": donor_designation,
            "anchor": side,
            "seed": seed,
        }]
        self.helix_lineage = {
            "base_parent": base_designation,
            "donor_parent": donor_designation,
            "anchor": side,
            "seed": seed,
            "loci": dict(loci),
            "succession": succession,  # Rule of Two ledger: two parents per generation
        }
        strand_report = " ".join(
            f"{locus.split('_')[0]}<-{strand}" for locus, strand in loci.items()
        )
        self._log(f"helix: {strand_report} (anchor={side} seed={seed})")
        self.verify_system_invariants()
        return HelixMergeResult(
            loci=loci,
            stats=stats,
            anchor=side,
            seed=seed,
            eyes_vacuum_sealed=self.cranium.eyes_vacuum_sealed,
        )

    # ------------------------------------------------------------------
    # Autonomy
    # ------------------------------------------------------------------
    def run_autonomous_sortie(self, seed: int = 2018) -> "MissionReport":
        """The unit picks its own mission: seeded free will within invariants."""
        rng = random.Random(seed)
        choice = rng.choice(sorted(MISSIONS))
        self._log(f"autonomy: unit selected {choice}")
        return MissionSimulator(self, MISSIONS[choice]).run()

    # ------------------------------------------------------------------
    # Campaign pipeline
    # ------------------------------------------------------------------
    def run_campaign(self, mission_keys: List[str]) -> CampaignReport:
        """Pipeline Jack: chain ops back-to-back with one persistent unit.

        Damage, repairs-to-cap, loadout, and cycle-lock state carry between
        ops; each op keeps its own seed. The first non-COMPLETED op halts
        the pipeline and the remaining ops are skipped, never flown.
        """
        keys = [key.strip().lower() for key in mission_keys]
        if not keys or any(not key for key in keys):
            raise ValueError("Pipeline requires at least one mission key.")
        for key in keys:
            if key not in MISSIONS:
                raise ValueError(
                    f"Unknown mission '{key}'. Available: {', '.join(sorted(MISSIONS))}"
                )
        self._log(f"pipeline: jacked in — {' -> '.join(keys)}")
        ops: List[MissionReport] = []
        skipped: List[str] = []
        halted_at: Optional[str] = None
        status = "COMPLETED"
        for key in keys:
            if halted_at is not None:
                skipped.append(key)
                continue
            report = MissionSimulator(self, MISSIONS[key]).run()
            ops.append(report)
            if report.final_status != "COMPLETED":
                halted_at = key
                status = "HALTED"
        if halted_at is not None:
            self._log(f"pipeline: halted at {halted_at} — {len(skipped)} op(s) skipped")
        else:
            self._log(f"pipeline: campaign {status} ({len(ops)} ops)")
        return CampaignReport(
            pipeline=keys,
            ops_run=ops,
            skipped=skipped,
            final_status=status,
            halted_at=halted_at,
            waves_cleared=sum(op.waves_cleared for op in ops),
            waves_total=sum(len(MISSIONS[key].waves) for key in keys),
            total_strikes=sum(op.strikes_delivered for op in ops),
            total_damage_events=sum(op.damage_events for op in ops),
            total_repairs=sum(op.repairs_used for op in ops),
        )

    # ------------------------------------------------------------------
    # Pen Flow — dictation & inscription
    # ------------------------------------------------------------------
    def take_dictation(self, text: str, tag: str = "VERSE") -> int:
        """Record a spoken-word line onto the unit's dictation ledger."""
        if not text.strip():
            raise ValueError("Dictation must be non-empty.")
        if not tag.strip():
            raise ValueError("Dictation tag must be non-empty.")
        entry = {"tag": tag.strip().upper(), "text": text, "length": len(text)}
        self.dictation_ledger.append(entry)
        self._log(f"dictation:{entry['tag']} recorded ({entry['length']} chars)")
        return len(self.dictation_ledger)

    def inscribe_certificate(self) -> str:
        """Flowing-ink certificate of the unit's build, bloodline, and deeds.

        Deterministic: no timestamps — same unit state, same certificate.
        """
        rule = "=" * 78
        lines = [
            rule,
            f" {MANUFACTURER.upper()} — CERTIFICATE OF INSCRIPTION",
            rule,
            f" Unit          : {self.designation}",
            f" Preset        : {self.cosmetics.preset}",
            f" Paint scheme  : {self.cosmetics.paint_scheme}",
            f" Mask motif    : {self.cosmetics.mask_motif}",
            f" Insignia      : {self.cosmetics.insignia}",
            f" Voice profile : {self.cosmetics.voice_profile}",
            f" Brain mods    : reflex x{self.cranium.reflex_enhancement:.1f} | "
            f"motor x{self.cranium.motor_enhancement:.1f} | "
            f"cognitive x{self.cranium.cognitive_enhancement:.1f}",
            f" Governor      : {self.arms.max_rotation_strikes} strikes | "
            f"talon crush {self.legs.crush_force_kn:.1f} kN",
        ]
        if self.repulsor.throttle_cap_pct < 100.0 or self.cycle_limit > 0:
            limit = self.cycle_limit or "OFF"
            lines.append(
                f" Field setting : {self.arms.max_rotation_strikes}-{self.repulsor.throttle_cap_pct:g}"
                f" | cycle lock {limit} ({self.coolant_cycles} cooled)"
            )
        if self.helix_lineage:
            chain = self.helix_lineage.get("succession", [])
            lines.append(f" Bloodline     : {len(chain)} generation(s), Rule of Two")
            for record in chain:
                lines.append(
                    f"   Gen {record['generation']}: {record['base_parent']} × {record['donor_parent']}"
                    f" (anchor {record['anchor']}, seed {record['seed']})"
                )
        if self.last_mission:
            m = self.last_mission
            lines.append(
                f" Last deed     : {m['mission']} — {m['final_status']}, "
                f"{m['strikes_delivered']} strikes, {m['repairs_used']} repairs"
            )
        if self.dictation_ledger:
            last = self.dictation_ledger[-1]
            lines.append(f" Dictation     : {len(self.dictation_ledger)} line(s) on ledger")
            lines.append(f'   Last line   : "{last["text"]}" [{last["tag"]}]')
        lines += [
            "-" * 78,
            " Inscribed by the Design Bureau — pen flow steady, ink runs true.",
            rule,
        ]
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Deployment & verification
    # ------------------------------------------------------------------
    def deploy(self, environment: str) -> Dict[str, bool]:
        """Certify the chassis for ATMOSPHERIC, VACUUM, or ZERO_G operation."""
        env = environment.upper()
        checks = {
            "ATMOSPHERIC": {
                "ribs_pressurized": self.frame.synthskin_pressurized,
                "organs_viable": self.viscera.viability > 0.5,
            },
            "VACUUM": {
                "eyes_vacuum_sealed": self.cranium.eyes_vacuum_sealed,
                "synthskin_pressurized": self.frame.synthskin_pressurized,
                "gutsack_sealed": self.frame.rib_encasement,
                "organs_viable": self.viscera.viability > 0.5,
            },
            "ZERO_G": {
                "repulsor_online": self.repulsor.output_pct >= MIN_REPULSOR_OUTPUT_PCT,
                "legs_zero_g": self.legs.zero_g_capable and self.legs.repulsor_equipped,
                "adhesion_grasp": self.legs.surface_adhesion,
            },
        }
        if env not in checks:
            raise ValueError(f"Unknown environment '{environment}'.")
        return checks[env]

    def verify_system_invariants(self) -> Dict[str, bool]:
        """Runtime invariant assertions (mirrors BarbellEngine idiom)."""
        invariants = {
            "frame_integrity_valid": 0.0 < self.frame.integrity <= 1.0,
            "pressure_in_band": 90.0 <= self.frame.internal_pressure_kpa <= 120.0,
            "rotation_governor_bounded": 0 < self.arms.max_rotation_strikes <= MAX_ROTATION_STRIKES,
            "weapon_slots_respected": len(self.arms.equipped_weapons) <= self.arms.weapon_slots,
            "enhancements_positive": (
                self.cranium.reflex_enhancement >= 1.0
                and self.cranium.motor_enhancement >= 1.0
                and self.cranium.cognitive_enhancement >= 1.0
            ),
            "organs_viable": self.viscera.viability > 0.0,
            "throttle_cap_valid": 0.0 <= self.repulsor.throttle_cap_pct <= 100.0,
            "cycle_lock_valid": self.cycle_limit >= 0,
        }
        if not all(invariants.values()):
            raise AssertionError(f"Chassis invariant violation detected: {invariants}")
        return invariants

    def run_diagnostics(self) -> List[Dict[str, str]]:
        """Per-subsystem PASS/FAIL sweep across all deployment envelopes."""
        rows: List[Dict[str, str]] = []
        for env in ("ATMOSPHERIC", "VACUUM", "ZERO_G"):
            for check, ok in self.deploy(env).items():
                rows.append({
                    "subsystem": env,
                    "check": check,
                    "status": "PASS" if ok else "FAIL",
                })
        try:
            self.verify_system_invariants()
            rows.append({"subsystem": "INVARIANTS", "check": "all", "status": "PASS"})
        except AssertionError:
            rows.append({"subsystem": "INVARIANTS", "check": "all", "status": "FAIL"})
        return rows

    def get_telemetry(self) -> Dict:
        """Full chassis state snapshot."""
        return {
            "manufacturer": MANUFACTURER,
            "chassis_class": CHASSIS_CLASS,
            "designation": self.designation,
            "cosmetics": asdict(self.cosmetics),
            "frame": asdict(self.frame),
            "repulsor": asdict(self.repulsor),
            "acoustics": asdict(self.acoustics),
            "cranium": asdict(self.cranium),
            "viscera": asdict(self.viscera),
            "legs": asdict(self.legs),
            "arms": {**asdict(self.arms), "weapon_slots": self.arms.weapon_slots},
            "event_log": self.event_log[-10:],
            "last_mission": self.last_mission,
            "helix_lineage": self.helix_lineage,
            "cycle_lock": {
                "limit": self.cycle_limit,
                "strikes_since_coolant": self.strikes_since_coolant,
                "coolant_cycles": self.coolant_cycles,
            },
            "dictation": self.dictation_ledger,
        }

    def export_blueprint(self, path: str):
        """Serialize the complete engineering blueprint to JSON."""
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(self.get_telemetry(), fh, indent=2)


def import_blueprint(path: str) -> GenosisChassis:
    """Reconstruct a chassis from an exported blueprint JSON (round-trip)."""
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    try:
        chassis = GenosisChassis(designation=data["designation"])
        chassis.frame = SkeletalFrame(**data["frame"])
        chassis.repulsor = RepulsorCore(**data["repulsor"])
        chassis.acoustics = AcousticSuite(**data["acoustics"])
        chassis.cranium = CranialAssembly(**data["cranium"])
        chassis.viscera = VisceraPack(**data["viscera"])
        chassis.legs = LegAssembly(**data["legs"])
        arms_data = dict(data["arms"])
        arms_data.pop("weapon_slots", None)  # Derived property, not a field
        chassis.arms = ArmAssembly(**arms_data)
        chassis.cosmetics = CosmeticSuite(**data.get("cosmetics", {}))
        chassis.helix_lineage = data.get("helix_lineage")
        cycle = data.get("cycle_lock", {})
        chassis.cycle_limit = cycle.get("limit", 0)
        chassis.strikes_since_coolant = cycle.get("strikes_since_coolant", 0)
        chassis.coolant_cycles = cycle.get("coolant_cycles", 0)
        chassis.dictation_ledger = data.get("dictation", [])
    except (KeyError, TypeError) as err:
        raise ValueError(f"Malformed blueprint: {err}") from err
    chassis.verify_system_invariants()
    return chassis


class MissionSimulator:
    """Deterministic multi-wave engagement driver for a configured chassis.

    A single seeded RNG drives all combat rolls: identical unit + spec + seed
    reproduces an identical MissionReport.
    """

    DISABLED_FRAME_THRESHOLD = 0.2

    def __init__(self, chassis: GenosisChassis, spec: MissionSpec):
        self.chassis = chassis
        self.spec = spec
        self.rng = random.Random(spec.seed)

    def _unit_disabled(self) -> bool:
        return (
            self.chassis.frame.integrity <= self.DISABLED_FRAME_THRESHOLD
            and self.chassis.repulsor.output_pct < MIN_REPULSOR_OUTPUT_PCT
        )

    def _best_mobility(self) -> MobilityResult:
        order = {
            "ATMOSPHERIC": ("HOVER", "WALK"),
            "VACUUM": ("ADHESION", "HOVER", "WALK"),
            "ZERO_G": ("ZERO_G", "ADHESION"),
        }[self.spec.environment]
        for mode in order:
            result = self.chassis.engage_mobility(mode)
            if result.engaged:
                return result
        return result

    def _needs_repair(self) -> bool:
        c = self.chassis
        return c.frame.integrity < 0.5 or c.viscera.viability < 0.5 or c.repulsor.output_pct < 50.0

    def run(self) -> MissionReport:
        c = self.chassis
        c._log(f"mission:{self.spec.name} preflight {self.spec.environment}")
        preflight = c.deploy(self.spec.environment)
        waves_cleared = 0
        strikes_total = 0
        damage_events = 0
        repairs_used = 0
        if not all(preflight.values()):
            status = "ABORTED_PREFLIGHT"
        else:
            if not c.arms.equipped_weapons:
                c.equip_weapon("Saber-I")
                c.equip_weapon("Saber-II")
                c._log("armory: standard saber rack issued")
            status = "COMPLETED"
            for index, wave in enumerate(self.spec.waves, start=1):
                mobility = self._best_mobility()
                mitigation = 0.5 if mobility.engaged and mobility.mode != "WALK" else 1.0
                remaining = wave.evasion_difficulty
                while remaining > 0:
                    rotation = c.execute_saber_rotation(strikes_requested=remaining)
                    remaining -= rotation.strikes_delivered
                    strikes_total += rotation.strikes_delivered
                    severity = wave.threat_rating * self.rng.uniform(0.1, 0.4) * mitigation
                    target = self.rng.choice(("frame", "viscera", "repulsor"))
                    c.apply_damage(target, severity)
                    damage_events += 1
                    if self._unit_disabled():
                        status = "UNIT_DISABLED"
                        break
                if status == "UNIT_DISABLED":
                    break
                waves_cleared += 1
                c._log(f"mission: wave {index} cleared")
                if self._needs_repair() and repairs_used < self.spec.repair_charges:
                    c.field_repair()
                    repairs_used += 1
        report = MissionReport(
            mission=self.spec.name,
            environment=self.spec.environment,
            seed=self.spec.seed,
            waves_total=len(self.spec.waves),
            waves_cleared=waves_cleared,
            strikes_delivered=strikes_total,
            damage_events=damage_events,
            repairs_used=repairs_used,
            final_status=status,
            event_log=c.event_log[-15:],
        )
        c.last_mission = asdict(report)
        c._log(f"mission:{self.spec.name} {status}")
        return report


# Themed presets: original homages to Doctor Doom, Hela, and the Rainbow Factory mythos.
PRESETS: Dict[str, ChassisPreset] = {
    "doom": ChassisPreset(
        display_name="DOOM — Latverian Sovereign",
        paint_scheme="Latverian emerald cloak over gunmetal duranium",
        mask_motif="Riveted sovereign death mask",
        insignia="Castle-and-crown sigil",
        voice_profile="Commanding baritone, zero warmth",
        reflex=3.0, motor=2.5, cognitive=4.5,
        crush_force_kn=45.0,
        rotation_strikes=12,  # Precision duelist; disdains wild rotation
        signature_weapons=["Regent Saber"],
    ),
    "hela": ChassisPreset(
        display_name="HELA — Goddess of the Fallen",
        paint_scheme="Obsidian plate with emerald edge-glow",
        mask_motif="Antlered death mask",
        insignia="Broken-helm sigil",
        voice_profile="Cold contralto, blade-edge calm",
        reflex=4.0, motor=4.0, cognitive=2.0,
        crush_force_kn=90.0,
        rotation_strikes=MAX_ROTATION_STRIKES,
        signature_weapons=["Necroblade-I", "Necroblade-II"],
    ),
    "rainbow_factory": ChassisPreset(
        display_name="RAINBOW FACTORY — Spectra Line",
        paint_scheme="Cheerful Spectra bands over industrial gray",
        mask_motif="Smiling foreman visor over death mask",
        insignia="Weather-corp roundel",
        voice_profile="Bright chorus over an industrial hum",
        reflex=3.0, motor=3.5, cognitive=2.0,
        crush_force_kn=45.0,
        rotation_strikes=MAX_ROTATION_STRIKES,
        signature_weapons=["Spectra-I", "Spectra-II", "Spectra-III", "Spectra-IV"],
        auto_split=True,  # Factory throughput: all four grips online
    ),
    "bane": ChassisPreset(
        display_name="BANE — Carapace Warlord",
        paint_scheme="Ember-veined gunmetal under living carapace",
        mask_motif="Sealed carapace respirator mask",
        insignia="Broken-chain sigil",
        voice_profile="Resonant respirator baritone",
        reflex=3.5, motor=4.5, cognitive=3.0,
        crush_force_kn=120.0,  # Heaviest grasp in the registry
        rotation_strikes=18,
        signature_weapons=["Orbalisk Maul"],
    ),
    "void_stalker": ChassisPreset(
        display_name="VOID STALKER — Override 1177",
        paint_scheme="Darkened duranium, matte void-black",
        mask_motif="Night/void tracking visor over death mask",
        insignia="Blacked out",
        voice_profile="Liltrasonic whisper",
        reflex=3.0, motor=3.0, cognitive=2.0,
        crush_force_kn=47.7,  # +6% over the factory grasp
        rotation_strikes=11,  # No reset window: precision over volume
        signature_weapons=["Whisper Edge"],
        throttle_cap_pct=77.0,  # Silent drop
        cycle_limit=64,  # 11x4 rotations + 20 reserve, then coolant
    ),
    # Whale-fall homage: the body that sinks and becomes a kingdom.
    "whale_corpse": ChassisPreset(
        display_name="WHALE CORPSE — Abyssal Sovereign",
        paint_scheme="Bleached bone-ridge over abyssal matte",
        mask_motif="Baleen-ribbed death mask",
        insignia="Whale-fall crown of ribs",
        voice_profile="Whale-song bass under stacked CHOIR harmonics",
        reflex=2.0, motor=2.5, cognitive=4.0,
        crush_force_kn=60.0,
        rotation_strikes=8,  # The deliberate leviathan: lowest governor
        signature_weapons=["Marrow Requiem"],
        throttle_cap_pct=55.0,  # The long descent — still above the mobility floor
        cycle_limit=96,  # 8x12 rotations; the fall feeds the deep for decades
    ),
    # Court ceremonial build: violet plate, banana-gold trim, twin regalia.
    "banana_royale": ChassisPreset(
        display_name="BANANA ROYALE — Violet Crown",
        paint_scheme="Royal violet plate with banana-gold trim",
        mask_motif="Gold-filigreed sovereign death mask",
        insignia="Crossed-scepter banana crest",
        voice_profile="Velvet baritone over a golden horn section",
        reflex=3.5, motor=3.0, cognitive=3.5,
        crush_force_kn=50.0,
        rotation_strikes=16,  # Court tempo: measured, unhurried
        signature_weapons=["Split Crown-I", "Split Crown-II"],  # Twin regalia
    ),
    # Pachyderm siege build: the elder who remembers the way to water.
    "matriarch": ChassisPreset(
        display_name="MATRIARCH — Elder of the Herd",
        paint_scheme="Savanna-dust gray over weathered plate",
        mask_motif="Tusk-flanked elder death mask",
        insignia="Matriarch sun-disc crest",
        voice_profile="Infrasonic herd-rumble under a low contralto",
        reflex=2.5, motor=3.5, cognitive=4.0,
        crush_force_kn=110.0,  # Second heaviest; Bane keeps the crown
        rotation_strikes=14,
        signature_weapons=["Tusk-I", "Tusk-II"],  # Twin tusks
    ),
}


# Built-in mission scenarios (original). Register custom missions the same way.
MISSIONS: Dict[str, MissionSpec] = {
    "foundry_sweep": MissionSpec(
        name="foundry_sweep",
        environment="ATMOSPHERIC",
        waves=[EncounterWave(0.2, 12), EncounterWave(0.3, 16), EncounterWave(0.35, 20)],
        repair_charges=2,
        seed=42,
    ),
    "hull_breach": MissionSpec(
        name="hull_breach",
        environment="VACUUM",
        waves=[EncounterWave(0.35, 14), EncounterWave(0.4, 18), EncounterWave(0.45, 20), EncounterWave(0.5, 24)],
        repair_charges=2,
        seed=7,
    ),
    "drift_salvage": MissionSpec(
        name="drift_salvage",
        environment="ZERO_G",
        waves=[EncounterWave(0.5, 16), EncounterWave(0.55, 20), EncounterWave(0.6, 24), EncounterWave(0.65, 26), EncounterWave(0.7, 30)],
        repair_charges=1,
        seed=13,
    ),
    # Volcanic forge-world trial: molten catwalks over lava flows.
    "mustafar_forge": MissionSpec(
        name="mustafar_forge",
        environment="ATMOSPHERIC",
        waves=[EncounterWave(0.45, 16), EncounterWave(0.5, 20), EncounterWave(0.55, 24), EncounterWave(0.65, 28)],
        repair_charges=2,
        seed=2006,
    ),
    # Covert vacuum insertion: silent-drop reconnaissance.
    "void_recon": MissionSpec(
        name="void_recon",
        environment="VACUUM",
        waves=[EncounterWave(0.3, 12), EncounterWave(0.35, 16), EncounterWave(0.4, 20)],
        repair_charges=1,
        seed=1177,
    ),
    # Bureau calibration gauntlet: exactly forty-eight strikes, no more.
    "forty_eight": MissionSpec(
        name="forty_eight",
        environment="ATMOSPHERIC",
        waves=[EncounterWave(0.3, 12), EncounterWave(0.4, 16), EncounterWave(0.45, 20)],
        repair_charges=1,
        seed=48,
    ),
}


def render_mission_report(report: MissionReport):
    """House-style mission debrief dashboard."""
    print("=" * 78)
    print(f" MISSION REPORT — {report.mission.upper()}  |  {report.environment}  |  seed {report.seed}")
    print("=" * 78)
    print(f" • Final status      : {report.final_status}")
    print(f" • Waves cleared     : {report.waves_cleared}/{report.waves_total}")
    print(f" • Strikes delivered : {report.strikes_delivered}")
    print(f" • Damage events     : {report.damage_events}")
    print(f" • Repairs used      : {report.repairs_used}")
    print("-" * 78)
    print(" [Event Log Excerpt]")
    for entry in report.event_log:
        print(f"   - {entry}")
    print("=" * 78)


def render_campaign_report(report: CampaignReport):
    """House-style Pipeline Jack campaign debrief dashboard."""
    print("=" * 78)
    print(f" CAMPAIGN REPORT — PIPELINE JACK  |  {len(report.pipeline)} ops")
    print("=" * 78)
    print(f" • Final status      : {report.final_status}")
    if report.halted_at:
        print(f" • Halted at         : {report.halted_at}")
    print(f" • Waves cleared     : {report.waves_cleared}/{report.waves_total}")
    print(f" • Strikes delivered : {report.total_strikes}")
    print(f" • Damage events     : {report.total_damage_events}")
    print(f" • Repairs used      : {report.total_repairs}")
    print("-" * 78)
    print(" [Operation Ledger]")
    for index, op in enumerate(report.ops_run, start=1):
        print(f"   {index}. {op.mission:<16} | {op.final_status:<17} | "
              f"{op.waves_cleared}/{op.waves_total} waves | "
              f"{op.strikes_delivered} strikes | {op.repairs_used} repairs")
    for key in report.skipped:
        print(f"   -. {key:<16} | SKIPPED")
    print("=" * 78)


def render_helix_report(chassis: GenosisChassis, donor: GenosisChassis,
                        result: HelixMergeResult):
    """House-style Spiral Helix merge debrief."""
    print("=" * 78)
    print(f" SPIRAL HELIX MERGE — {chassis.designation}  |  anchor {result.anchor}  |  seed {result.seed}")
    print("=" * 78)
    for locus, strand in result.loci.items():
        name = locus.replace("_enhancement", "")
        print(f" • {name:<10} <- {strand:<5} : x{result.stats[locus]:.1f}")
    sealed = "YES" if result.eyes_vacuum_sealed else "NO (vacuum cert lost)"
    print(f" • Eyes sealed : {sealed}")
    print(f" • Donor unit  : {donor.designation}")
    print("=" * 78)


def render_guidance_frame(frame: GuidanceFrame):
    """House-style twin-pyramid guidance dashboard (geometry asserted)."""
    frame.align_guidance()
    print("=" * 78)
    print(" GUIDANCE FRAME — TWIN PYRAMIDS  |  apex X=0 Y=0 Z=0")
    print("=" * 78)
    indent = " " * 24
    width = 9
    lotus_row = int(frame.apex[2] - frame.lotus_z)
    for i in range(width, 0, -1):  # Inverted blue pyramid: reception
        label = "  [BLUE] receive" if i == width else ""
        print(f"{indent}{' ' * (width - i)}\\{'=' * (2 * i - 1)}/{label}")
    print(f"{indent}{' ' * (width - 1)}X   <- shared apex (0, 0, 0)")
    for i in range(1, width + 1):  # Upright pink pyramid: earth
        body = "=" * (2 * i - 1)
        label = ""
        if i == lotus_row:
            mid = len(body) // 2
            body = body[: mid - 1] + "(@)" + body[mid + 2 :]
            label = "  <- red lotus, sitter (@)"
        elif i == width:
            label = "  [PINK] earth"
        print(f"{indent}{' ' * (width - i)}/{body}\\{label}")
    print("-" * 78)
    print(f" • Earth base Z   : {frame.earth_base_z}")
    print(f" • Receive base Z : {frame.receive_base_z}")
    print(f" • Lotus Z        : {frame.lotus_z} (one-third above earth base)")
    print(" • Guidance channel : OPEN")
    loop = coherence_loop(963.0, 100.0)
    state = "SYNCHRONICITY" if loop.synchronicity else "SEEKING"
    print(f" • Coherence        : {loop.frequency:g} Hz / {loop.coherence:g}% — {state}")
    print("=" * 78)


def render_blueprint(chassis: GenosisChassis):
    """ASCII engineering schematic + telemetry, house dashboard style."""
    a = chassis.arms
    mode = "QUAD-SPLIT (4 grips)" if a.split_longitudinally else "INTERLOCKED (2 grips)"
    print("=" * 78)
    print(f" {MANUFACTURER.upper()}")
    print(f" {CHASSIS_CLASS}  |  Unit: {chassis.designation}")
    print("=" * 78)
    print("                 ___________________")
    print("                /  ARMORPLAST DEATH \\      <- Helmet / death mask")
    print("               |   MASK  [O]   [O]   |     <- Vacuum-sealed eyes")
    print("                \\___________________/      <- Organic brain, enhanced")
    print("          _____________|   |_____________")
    print("         /  LX-44      |   |      LX-44  \\ <- Dustin limbs, mag grips")
    print("        |  [grip]  ====|###|====  [grip]  |")
    print("        |          | DURANIUM RIBS |      | <- Shecmatic lattice")
    print("        |          | (synthskin,   |      |")
    print("         \\         |  gutsack:     |     /")
    print("                   |  heart/lungs/ |")
    print("                   |  liver)       |")
    print("                   | [REPULSOR]    |       <- Internal propulsion")
    print("                    \\_____________/")
    print("                     //         \\\\")
    print("                    // AVIAN     \\\\        <- Repulsor legs,")
    print("                   //_REPULSOR____\\\\          adhesion + zero-G")
    print("                  {talon}      {talon}     <- Crushing grasp claws")
    print("-" * 78)
    cos = chassis.cosmetics
    print(f" • Preset         : {cos.preset}")
    print(f" • Paint scheme   : {cos.paint_scheme}")
    print(f" • Mask motif     : {cos.mask_motif}")
    print(f" • Insignia       : {cos.insignia}")
    print(f" • Voice profile  : {cos.voice_profile}")
    print(f" • Acoustics      : {chassis.acoustics.designation} (ultrasonic + infrasonic bands)")
    print(f" • Brain mods     : reflex x{chassis.cranium.reflex_enhancement:.1f} | "
          f"motor x{chassis.cranium.motor_enhancement:.1f} | "
          f"cognitive x{chassis.cranium.cognitive_enhancement:.1f}")
    print(f" • Arm mode       : {mode}")
    print(f" • Weapons held   : {', '.join(a.equipped_weapons) if a.equipped_weapons else '(none)'}")
    print(f" • Rotation limit : {a.max_rotation_strikes} strikes max per rotation")
    print(f" • Talon crush    : {chassis.legs.crush_force_kn:.1f} kN")
    if chassis.dictation_ledger:
        print(f" • Dictation      : {len(chassis.dictation_ledger)} line(s) on ledger")
    if chassis.repulsor.throttle_cap_pct < 100.0 or chassis.cycle_limit > 0:
        limit = chassis.cycle_limit or "OFF"
        print(f" • Field setting  : {chassis.arms.max_rotation_strikes}-{chassis.repulsor.throttle_cap_pct:g}"
              f" | cycle lock {limit}"
              f" ({chassis.strikes_since_coolant} strikes, {chassis.coolant_cycles} cooled)")
    print("-" * 78)
    print(" [Diagnostic Sweep]")
    for row in chassis.run_diagnostics():
        print(f"   - {row['subsystem']:<12} | {row['check']:<24} | {row['status']}")
    print("=" * 78)


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="genosis_biotech",
        description=f"{MANUFACTURER} — combat cyborg blueprint & diagnostics",
    )
    parser.add_argument("--designation", default="GEN-01", help="Unit designation")
    parser.add_argument("--preset", choices=sorted(PRESETS), help="Themed cosmetic/functional preset")
    parser.add_argument("--export", metavar="PATH", help="Export blueprint JSON to PATH")
    parser.add_argument("--import-blueprint", metavar="PATH", help="Restore a unit from exported JSON")
    parser.add_argument("--mission", choices=sorted(MISSIONS), help="Run a built-in mission scenario")
    parser.add_argument("--seed", type=int, help="Override the mission RNG seed")
    parser.add_argument("--pipeline", metavar="OPS",
                        help="Pipeline Jack: comma-separated mission keys chained as one campaign")
    parser.add_argument("--merge-brains", metavar="PATH",
                        help="Merge a donor unit's cranium via Spiral Helix splice")
    parser.add_argument("--anchor", choices=("base", "donor"), default="base",
                        help="Dominant parent for the helix merge (default: base)")
    parser.add_argument("--merge-seed", type=int, default=2008,
                        help="Helix merge RNG seed (default: 2008)")
    parser.add_argument("--autonomous", action="store_true",
                        help="Let the unit choose and run its own mission (seed 2018)")
    parser.add_argument("--guidance", action="store_true",
                        help="Render the asserted twin-pyramid guidance frame")
    parser.add_argument("--dictate", metavar="LINE", action="append",
                        help="Pen Flow: record a dictation line onto the unit (repeatable)")
    parser.add_argument("--inscribe", metavar="PATH",
                        help="Pen Flow: write the unit's inscription certificate to PATH")
    args = parser.parse_args(argv)

    if args.pipeline and (args.mission or args.autonomous):
        parser.error("--pipeline cannot be combined with --mission or --autonomous.")
    if args.pipeline and args.seed is not None:
        parser.error("--seed does not apply to --pipeline; each op uses its own seed.")

    if args.import_blueprint:
        chassis = import_blueprint(args.import_blueprint)
        print(f"[*] Blueprint imported: {args.import_blueprint} (Unit: {chassis.designation})")
    else:
        chassis = GenosisChassis(designation=args.designation)
    if args.preset:
        chassis.apply_preset(args.preset)
        print(f"[*] Preset applied: {chassis.cosmetics.preset}")
    if args.dictate:
        for line in args.dictate:
            chassis.take_dictation(line)
        print(f"[*] Dictation recorded: {len(args.dictate)} line(s)")
    if args.merge_brains:
        donor = import_blueprint(args.merge_brains)
        result = chassis.helix_merge(donor, anchor=args.anchor, seed=args.merge_seed)
        render_helix_report(chassis, donor, result)
    if args.guidance:
        render_guidance_frame(GuidanceFrame())
    if args.pipeline:
        render_campaign_report(chassis.run_campaign(args.pipeline.split(",")))
    elif args.mission:
        spec = MISSIONS[args.mission]
        if args.seed is not None:
            spec = replace(spec, seed=args.seed)
        report = MissionSimulator(chassis, spec).run()
        render_mission_report(report)
    elif args.autonomous:
        sortie_seed = args.seed if args.seed is not None else 2018
        render_mission_report(chassis.run_autonomous_sortie(seed=sortie_seed))
    elif not args.guidance:
        render_blueprint(chassis)
    if args.export:
        chassis.export_blueprint(args.export)
        print(f"[*] Blueprint exported: {args.export}")
    if args.inscribe:
        with open(args.inscribe, "w", encoding="utf-8") as fh:
            fh.write(chassis.inscribe_certificate() + "\n")
        print(f"[*] Certificate inscribed: {args.inscribe}")
    return 0


if __name__ == "__main__":
    exit_code = main()
    if getattr(sys, "frozen", False) and len(sys.argv) == 1:
        # Double-clicked from the desktop: keep the blueprint on screen.
        input("\nPress Enter to close the design bureau...")
    sys.exit(exit_code)
