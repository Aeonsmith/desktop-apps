"""Unit tests for the Genosis BioTech Engineering chassis engine."""

import contextlib
import io
import json
import os
import tempfile
import unittest

from genosis_biotech import (
    MAX_ROTATION_STRIKES,
    MISSIONS,
    PRESETS,
    EncounterWave,
    GenosisChassis,
    GuidanceFrame,
    MissionSimulator,
    MissionSpec,
    coherence_loop,
    import_blueprint,
    render_campaign_report,
    render_guidance_frame,
)


class TestArmMechanics(unittest.TestCase):
    def setUp(self):
        self.chassis = GenosisChassis(designation="TEST-01")

    def test_default_interlocked_two_slots(self):
        self.assertTrue(self.chassis.arms.interlocked)
        self.assertEqual(self.chassis.arms.weapon_slots, 2)

    def test_split_longitudinally_yields_four_slots(self):
        self.assertEqual(self.chassis.split_arms(), 4)
        self.assertFalse(self.chassis.arms.interlocked)
        self.assertTrue(self.chassis.arms.split_longitudinally)

    def test_equip_over_capacity_raises(self):
        self.chassis.equip_weapon("Saber-I")
        self.chassis.equip_weapon("Saber-II")
        with self.assertRaises(ValueError):
            self.chassis.equip_weapon("Saber-III")

    def test_quad_wield_after_split(self):
        self.chassis.split_arms()
        for name in ("Saber-I", "Saber-II", "Saber-III", "Saber-IV"):
            self.chassis.equip_weapon(name)
        self.assertEqual(len(self.chassis.arms.equipped_weapons), 4)
        with self.assertRaises(ValueError):
            self.chassis.equip_weapon("Saber-V")

    def test_interlock_blocked_with_excess_weapons(self):
        self.chassis.split_arms()
        for name in ("A", "B", "C", "D"):
            self.chassis.equip_weapon(name)
        with self.assertRaises(ValueError):
            self.chassis.interlock_arms()
        self.chassis.arms.equipped_weapons = self.chassis.arms.equipped_weapons[:2]
        self.chassis.interlock_arms()
        self.assertTrue(self.chassis.arms.interlocked)
        self.assertEqual(self.chassis.arms.weapon_slots, 2)

    def test_equip_requires_magnetic_grips(self):
        self.chassis.arms.magnetic_grips = False
        with self.assertRaises(ValueError):
            self.chassis.equip_weapon("Saber-I")


class TestRotationGovernor(unittest.TestCase):
    def setUp(self):
        self.chassis = GenosisChassis()
        self.chassis.equip_weapon("Saber-I")

    def test_rotation_clamped_at_twenty(self):
        result = self.chassis.execute_saber_rotation(strikes_requested=32)
        self.assertEqual(result.strikes_delivered, MAX_ROTATION_STRIKES)
        self.assertTrue(result.governed)
        self.assertTrue(result.retention_held)

    def test_rotation_under_limit_passes_through(self):
        result = self.chassis.execute_saber_rotation(strikes_requested=12)
        self.assertEqual(result.strikes_delivered, 12)
        self.assertFalse(result.governed)

    def test_rotation_without_weapons_raises(self):
        empty = GenosisChassis()
        with self.assertRaises(ValueError):
            empty.execute_saber_rotation(strikes_requested=5)

    def test_negative_strikes_raise(self):
        with self.assertRaises(ValueError):
            self.chassis.execute_saber_rotation(strikes_requested=-1)


class TestDeploymentAndInvariants(unittest.TestCase):
    def setUp(self):
        self.chassis = GenosisChassis()

    def test_all_environments_certified_by_default(self):
        for env in ("ATMOSPHERIC", "VACUUM", "ZERO_G"):
            with self.subTest(env=env):
                self.assertTrue(all(self.chassis.deploy(env).values()))

    def test_vacuum_fails_unsealed_eyes(self):
        self.chassis.cranium.eyes_vacuum_sealed = False
        self.assertFalse(self.chassis.deploy("VACUUM")["eyes_vacuum_sealed"])

    def test_zero_g_fails_weak_repulsor(self):
        self.chassis.repulsor.output_pct = 10.0
        self.assertFalse(self.chassis.deploy("ZERO_G")["repulsor_online"])

    def test_unknown_environment_raises(self):
        with self.assertRaises(ValueError):
            self.chassis.deploy("HYPERSPACE")

    def test_invariants_pass_on_fresh_chassis(self):
        self.assertTrue(all(self.chassis.verify_system_invariants().values()))

    def test_invariant_violation_raises(self):
        self.chassis.frame.internal_pressure_kpa = 5.0
        with self.assertRaises(AssertionError):
            self.chassis.verify_system_invariants()

    def test_talon_crush_rating(self):
        self.assertEqual(self.chassis.talon_crush(), 45.0)
        self.chassis.legs.talon_claws = False
        with self.assertRaises(ValueError):
            self.chassis.talon_crush()


class TestDiagnosticsAndExport(unittest.TestCase):
    def test_diagnostics_all_pass_default(self):
        chassis = GenosisChassis()
        rows = chassis.run_diagnostics()
        self.assertTrue(rows)
        self.assertTrue(all(r["status"] == "PASS" for r in rows))

    def test_diagnostics_report_failure(self):
        chassis = GenosisChassis()
        chassis.viscera.viability = 0.0
        rows = chassis.run_diagnostics()
        self.assertTrue(any(r["status"] == "FAIL" for r in rows))

    def test_blueprint_export_roundtrip(self):
        chassis = GenosisChassis(designation="EXPORT-99")
        chassis.split_arms()
        chassis.equip_weapon("Saber-I")
        fd, path = tempfile.mkstemp(suffix=".json")
        os.close(fd)
        try:
            chassis.export_blueprint(path)
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            self.assertEqual(data["designation"], "EXPORT-99")
            self.assertEqual(data["arms"]["weapon_slots"], 4)
            self.assertEqual(data["frame"]["alloy"], "Duranium")
            self.assertEqual(data["viscera"]["organs"], ["heart", "lungs", "liver"])
            self.assertEqual(data["arms"]["equipped_weapons"], ["Saber-I"])
        finally:
            os.remove(path)


class TestPresets(unittest.TestCase):
    def test_registry_contains_all_themes(self):
        self.assertEqual(
            set(PRESETS),
            {"doom", "hela", "rainbow_factory", "bane", "void_stalker", "whale_corpse",
             "banana_royale", "matriarch"},
        )

    def test_all_presets_hold_invariants_and_governor_cap(self):
        for key in PRESETS:
            with self.subTest(preset=key):
                chassis = GenosisChassis()
                chassis.apply_preset(key)
                self.assertTrue(all(chassis.verify_system_invariants().values()))
                self.assertLessEqual(chassis.arms.max_rotation_strikes, MAX_ROTATION_STRIKES)
                self.assertEqual(chassis.cosmetics.preset, PRESETS[key].display_name)

    def test_doom_cognitive_focus_and_precision_governor(self):
        chassis = GenosisChassis()
        chassis.apply_preset("doom")
        self.assertEqual(chassis.cranium.cognitive_enhancement, 4.5)
        self.assertEqual(chassis.arms.equipped_weapons, ["Regent Saber"])
        self.assertFalse(chassis.arms.split_longitudinally)
        result = chassis.execute_saber_rotation(strikes_requested=20)
        self.assertEqual(result.strikes_delivered, 12)
        self.assertTrue(result.governed)

    def test_hela_crush_and_dual_necroblades(self):
        chassis = GenosisChassis()
        chassis.apply_preset("hela")
        self.assertEqual(chassis.talon_crush(), 90.0)
        self.assertEqual(chassis.arms.equipped_weapons, ["Necroblade-I", "Necroblade-II"])
        self.assertEqual(chassis.cranium.reflex_enhancement, 4.0)
        result = chassis.execute_saber_rotation(strikes_requested=20)
        self.assertEqual(result.strikes_delivered, 20)
        self.assertFalse(result.governed)

    def test_rainbow_factory_auto_split_quad_wield(self):
        chassis = GenosisChassis()
        chassis.apply_preset("rainbow_factory")
        self.assertTrue(chassis.arms.split_longitudinally)
        self.assertEqual(chassis.arms.weapon_slots, 4)
        self.assertEqual(len(chassis.arms.equipped_weapons), 4)
        result = chassis.execute_saber_rotation(strikes_requested=25)
        self.assertEqual(result.weapons_active, 4)
        self.assertEqual(result.strikes_delivered, MAX_ROTATION_STRIKES)

    def test_preset_swap_resets_loadout(self):
        chassis = GenosisChassis()
        chassis.apply_preset("rainbow_factory")  # 4 weapons, split
        chassis.apply_preset("hela")  # must shed to 2 and interlock cleanly
        self.assertTrue(chassis.arms.interlocked)
        self.assertFalse(chassis.arms.split_longitudinally)
        self.assertEqual(len(chassis.arms.equipped_weapons), 2)

    def test_unknown_preset_raises(self):
        with self.assertRaises(ValueError):
            GenosisChassis().apply_preset("thanos")

    def test_preset_name_case_insensitive(self):
        chassis = GenosisChassis()
        chassis.apply_preset("HELA")
        self.assertEqual(chassis.cosmetics.preset, PRESETS["hela"].display_name)

    def test_telemetry_includes_cosmetics(self):
        chassis = GenosisChassis()
        chassis.apply_preset("rainbow_factory")
        telemetry = chassis.get_telemetry()
        self.assertIn("cosmetics", telemetry)
        self.assertEqual(
            telemetry["cosmetics"]["paint_scheme"],
            PRESETS["rainbow_factory"].paint_scheme,
        )


class TestFieldOperations(unittest.TestCase):
    def setUp(self):
        self.chassis = GenosisChassis()

    def test_damage_reduces_and_floors(self):
        self.assertEqual(self.chassis.apply_damage("frame", 1.0), 0.05)
        self.assertEqual(self.chassis.apply_damage("viscera", 1.0), 0.1)
        self.assertEqual(self.chassis.apply_damage("repulsor", 1.0), 0.0)
        # Floors keep invariants intact even at maximum severity.
        self.assertTrue(all(self.chassis.verify_system_invariants().values()))

    def test_damage_invalid_target_raises(self):
        with self.assertRaises(ValueError):
            self.chassis.apply_damage("cranium", 0.5)

    def test_damage_invalid_severity_raises(self):
        for severity in (-0.1, 1.5):
            with self.assertRaises(ValueError):
                self.chassis.apply_damage("frame", severity)

    def test_damage_degrades_deployment_checks(self):
        self.chassis.apply_damage("repulsor", 0.9)
        self.assertFalse(self.chassis.deploy("ZERO_G")["repulsor_online"])
        rows = self.chassis.run_diagnostics()
        self.assertTrue(any(r["status"] == "FAIL" for r in rows))

    def test_field_repair_restores_certification(self):
        for target in ("frame", "viscera", "repulsor"):
            self.chassis.apply_damage(target, 0.8)
        self.chassis.field_repair()
        self.assertEqual(self.chassis.frame.integrity, 1.0)
        self.assertEqual(self.chassis.viscera.viability, 1.0)
        self.assertEqual(self.chassis.repulsor.output_pct, 100.0)
        rows = self.chassis.run_diagnostics()
        self.assertTrue(all(r["status"] == "PASS" for r in rows))

    def test_mobility_modes_engage_by_default(self):
        for mode in ("WALK", "HOVER", "ADHESION", "ZERO_G"):
            with self.subTest(mode=mode):
                self.assertTrue(self.chassis.engage_mobility(mode).engaged)

    def test_mobility_denied_when_unpowered(self):
        self.chassis.apply_damage("repulsor", 0.9)
        self.assertFalse(self.chassis.engage_mobility("HOVER").engaged)
        self.assertFalse(self.chassis.engage_mobility("ZERO_G").engaged)
        self.assertTrue(self.chassis.engage_mobility("WALK").engaged)

    def test_walk_denied_on_critical_frame_damage(self):
        self.chassis.apply_damage("frame", 1.0)
        self.assertFalse(self.chassis.engage_mobility("WALK").engaged)

    def test_unknown_mobility_mode_raises(self):
        with self.assertRaises(ValueError):
            self.chassis.engage_mobility("TELEPORT")

    def test_vocablator_bands_deliver(self):
        audible = self.chassis.emit_utterance("Unit online.")
        ultrasonic = self.chassis.emit_utterance("ping", band="ULTRASONIC")
        self.assertTrue(audible.delivered)
        self.assertEqual(audible.band, "AUDIBLE")
        self.assertTrue(ultrasonic.delivered)
        self.assertEqual(ultrasonic.length, 4)

    def test_vocablator_offline_flag_and_invalid_input(self):
        self.chassis.acoustics.ultrasonic_band = False
        self.assertFalse(self.chassis.emit_utterance("ping", band="ULTRASONIC").delivered)
        with self.assertRaises(ValueError):
            self.chassis.emit_utterance("ping", band="TELEPATHIC")
        with self.assertRaises(ValueError):
            self.chassis.emit_utterance("")

    def test_event_log_records_operations(self):
        self.chassis.apply_damage("frame", 0.3)
        self.chassis.field_repair()
        self.chassis.engage_mobility("HOVER")
        self.chassis.emit_utterance("ping", band="ULTRASONIC")
        self.assertGreaterEqual(len(self.chassis.event_log), 4)
        self.assertIn("event_log", self.chassis.get_telemetry())


class TestBlueprintImport(unittest.TestCase):
    def _write_json(self, data) -> str:
        fd, path = tempfile.mkstemp(suffix=".json")
        os.close(fd)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        return path

    def test_import_roundtrip_preserves_state(self):
        chassis = GenosisChassis(designation="ROUND-TRIP")
        chassis.apply_preset("rainbow_factory")
        chassis.apply_damage("frame", 0.3)
        fd, path = tempfile.mkstemp(suffix=".json")
        os.close(fd)
        try:
            chassis.export_blueprint(path)
            restored = import_blueprint(path)
            self.assertEqual(restored.designation, "ROUND-TRIP")
            self.assertEqual(restored.cosmetics.preset, chassis.cosmetics.preset)
            self.assertTrue(restored.arms.split_longitudinally)
            self.assertEqual(restored.arms.equipped_weapons, chassis.arms.equipped_weapons)
            self.assertAlmostEqual(restored.frame.integrity, chassis.frame.integrity)
            self.assertTrue(all(restored.verify_system_invariants().values()))
        finally:
            os.remove(path)

    def test_import_without_cosmetics_defaults_to_factory_standard(self):
        data = GenosisChassis().get_telemetry()
        data.pop("cosmetics")
        path = self._write_json(data)
        try:
            restored = import_blueprint(path)
            self.assertEqual(restored.cosmetics.preset, "FACTORY STANDARD")
        finally:
            os.remove(path)

    def test_import_malformed_blueprint_raises(self):
        data = GenosisChassis().get_telemetry()
        data.pop("frame")
        path = self._write_json(data)
        try:
            with self.assertRaises(ValueError):
                import_blueprint(path)
        finally:
            os.remove(path)


class TestMissions(unittest.TestCase):
    def test_registry_contains_builtin_scenarios(self):
        self.assertEqual(
            set(MISSIONS),
            {"foundry_sweep", "hull_breach", "drift_salvage", "mustafar_forge", "void_recon",
             "forty_eight"},
        )

    def test_deterministic_replay(self):
        spec = MISSIONS["hull_breach"]
        first = MissionSimulator(GenosisChassis(), spec).run()
        second = MissionSimulator(GenosisChassis(), spec).run()
        self.assertEqual(first, second)

    def test_different_seeds_diverge(self):
        base = MISSIONS["drift_salvage"]
        from dataclasses import replace
        a = MissionSimulator(GenosisChassis(), replace(base, seed=1)).run()
        b = MissionSimulator(GenosisChassis(), replace(base, seed=999)).run()
        self.assertNotEqual(a, b)

    def test_stock_unit_completes_foundry_sweep(self):
        report = MissionSimulator(GenosisChassis(), MISSIONS["foundry_sweep"]).run()
        self.assertEqual(report.final_status, "COMPLETED")
        self.assertEqual(report.waves_cleared, report.waves_total)

    def test_preflight_abort_on_failed_certification(self):
        chassis = GenosisChassis()
        chassis.apply_damage("repulsor", 0.9)
        report = MissionSimulator(chassis, MISSIONS["drift_salvage"]).run()
        self.assertEqual(report.final_status, "ABORTED_PREFLIGHT")
        self.assertEqual(report.waves_cleared, 0)
        self.assertEqual(report.strikes_delivered, 0)

    def test_repair_charge_accounting(self):
        chassis = GenosisChassis()
        chassis.apply_damage("frame", 0.6)  # Below half certification pre-mission
        report = MissionSimulator(chassis, MISSIONS["foundry_sweep"]).run()
        self.assertEqual(report.final_status, "COMPLETED")
        self.assertEqual(report.repairs_used, 1)
        self.assertLessEqual(report.repairs_used, MISSIONS["foundry_sweep"].repair_charges)

    def test_unit_disabled_in_extreme_mission(self):
        grinder = MissionSpec(
            name="grinder",
            environment="ATMOSPHERIC",
            waves=[EncounterWave(1.0, 200)] * 6,
            repair_charges=0,
            seed=1,
        )
        report = MissionSimulator(GenosisChassis(), grinder).run()
        self.assertEqual(report.final_status, "UNIT_DISABLED")
        self.assertLess(report.waves_cleared, report.waves_total)

    def test_governor_enforced_mid_mission(self):
        chassis = GenosisChassis()
        chassis.apply_preset("doom")  # 12-strike governor
        gauntlet = MissionSpec("gauntlet", "ATMOSPHERIC", [EncounterWave(0.1, 30)], 0, seed=1)
        report = MissionSimulator(chassis, gauntlet).run()
        self.assertEqual(report.final_status, "COMPLETED")
        self.assertEqual(report.strikes_delivered, 30)
        for entry in chassis.event_log:
            if entry.startswith("rotation:"):
                delivered = int(entry.split(":")[1].split("/")[0])
                self.assertLessEqual(delivered, 12)

    def test_telemetry_includes_last_mission(self):
        chassis = GenosisChassis()
        self.assertIsNone(chassis.get_telemetry()["last_mission"])
        MissionSimulator(chassis, MISSIONS["foundry_sweep"]).run()
        self.assertEqual(chassis.get_telemetry()["last_mission"]["mission"], "foundry_sweep")

    def test_invalid_specs_raise(self):
        with self.assertRaises(ValueError):
            MissionSpec("bad", "HYPERSPACE", [EncounterWave(0.5, 10)])
        with self.assertRaises(ValueError):
            MissionSpec("bad", "ATMOSPHERIC", [])
        with self.assertRaises(ValueError):
            MissionSpec("bad", "ATMOSPHERIC", [EncounterWave(1.5, 10)])
        with self.assertRaises(ValueError):
            MissionSpec("bad", "ATMOSPHERIC", [EncounterWave(0.5, 0)])
        with self.assertRaises(ValueError):
            MissionSpec("bad", "ATMOSPHERIC", [EncounterWave(0.5, 10)], repair_charges=-1)

    def test_auto_armory_issues_standard_rack(self):
        chassis = GenosisChassis()
        self.assertEqual(chassis.arms.equipped_weapons, [])
        MissionSimulator(chassis, MISSIONS["foundry_sweep"]).run()
        self.assertEqual(chassis.arms.equipped_weapons, ["Saber-I", "Saber-II"])


class TestPipelineJack(unittest.TestCase):
    def _hela(self):
        chassis = GenosisChassis(designation="GEN-PJ")
        chassis.apply_preset("hela")
        return chassis

    def test_pipeline_completes_and_totals(self):
        report = self._hela().run_campaign(["foundry_sweep", "void_recon"])
        self.assertEqual(report.final_status, "COMPLETED")
        self.assertIsNone(report.halted_at)
        self.assertEqual(report.skipped, [])
        self.assertEqual(len(report.ops_run), 2)
        self.assertEqual(report.waves_cleared, report.waves_total)
        self.assertEqual(report.waves_total, 6)
        self.assertEqual(report.total_strikes, sum(op.strikes_delivered for op in report.ops_run))
        self.assertEqual(report.total_damage_events, sum(op.damage_events for op in report.ops_run))
        self.assertEqual(report.total_repairs, sum(op.repairs_used for op in report.ops_run))

    def test_damage_carries_between_ops(self):
        grind = MissionSpec("pipeline_grind", "ATMOSPHERIC", [EncounterWave(0.6, 30)], 0, seed=5)
        MISSIONS["pipeline_grind"] = grind
        self.addCleanup(MISSIONS.pop, "pipeline_grind", None)
        solo = GenosisChassis()
        MissionSimulator(solo, grind).run()
        chained = GenosisChassis()
        report = chained.run_campaign(["pipeline_grind", "pipeline_grind"])
        self.assertEqual(report.final_status, "COMPLETED")
        # No repair charges: op 2 starts at op 1's battle-worn levels.
        worn = (chained.frame.integrity, chained.viscera.viability, chained.repulsor.output_pct)
        solo_levels = (solo.frame.integrity, solo.viscera.viability, solo.repulsor.output_pct)
        self.assertTrue(all(c <= s for c, s in zip(worn, solo_levels)))
        self.assertTrue(any(c < s for c, s in zip(worn, solo_levels)))
        self.assertEqual(report.ops_run[1].damage_events, report.ops_run[0].damage_events)

    def test_coolant_cycles_carry_across_ops(self):
        chassis = GenosisChassis()
        chassis.apply_preset("void_stalker")
        report = chassis.run_campaign(["void_recon", "foundry_sweep"])
        self.assertEqual(report.final_status, "COMPLETED")
        self.assertEqual(report.total_strikes, 96)  # 48 + 48 across the op boundary
        self.assertEqual(chassis.cycle_limit, 64)
        self.assertEqual(chassis.coolant_cycles, 1)
        self.assertEqual(chassis.strikes_since_coolant, 32)

    def test_pipeline_deterministic_replay(self):
        first = self._hela().run_campaign(["void_recon", "hull_breach"])
        second = self._hela().run_campaign(["void_recon", "hull_breach"])
        self.assertEqual(first, second)

    def test_pipeline_halts_and_skips_tail(self):
        chassis = GenosisChassis()
        chassis.apply_damage("repulsor", 1.0)  # ZERO_G preflight cannot certify
        report = chassis.run_campaign(["drift_salvage", "foundry_sweep"])
        self.assertEqual(report.final_status, "HALTED")
        self.assertEqual(report.halted_at, "drift_salvage")
        self.assertEqual(report.skipped, ["foundry_sweep"])
        self.assertEqual(report.ops_run[0].final_status, "ABORTED_PREFLIGHT")
        self.assertEqual(report.total_strikes, 0)
        self.assertEqual(report.waves_cleared, 0)
        self.assertEqual(report.waves_total, 8)  # Skipped ops still count in the ledger

    def test_unknown_mission_raises_before_any_op(self):
        chassis = GenosisChassis()
        with self.assertRaises(ValueError):
            chassis.run_campaign(["foundry_sweep", "ghost_op"])
        self.assertIsNone(chassis.last_mission)  # Whole pipeline rejected up front

    def test_empty_pipeline_raises(self):
        for keys in ([], ["  "]):
            with self.assertRaises(ValueError):
                GenosisChassis().run_campaign(keys)

    def test_pipeline_keys_normalized(self):
        report = GenosisChassis().run_campaign([" FOUNDRY_SWEEP "])
        self.assertEqual(report.pipeline, ["foundry_sweep"])
        self.assertEqual(report.final_status, "COMPLETED")

    def test_single_op_matches_standalone_mission(self):
        solo_unit = GenosisChassis()
        solo = MissionSimulator(solo_unit, MISSIONS["foundry_sweep"]).run()
        chained_unit = GenosisChassis()
        chained = chained_unit.run_campaign(["foundry_sweep"])
        op = chained.ops_run[0]
        for attr in ("final_status", "waves_cleared", "strikes_delivered",
                     "damage_events", "repairs_used", "seed"):
            self.assertEqual(getattr(op, attr), getattr(solo, attr))
        self.assertEqual(chained_unit.frame.integrity, solo_unit.frame.integrity)
        self.assertEqual(chained_unit.repulsor.output_pct, solo_unit.repulsor.output_pct)

    def test_campaign_render_markers(self):
        chassis = GenosisChassis()
        chassis.apply_damage("repulsor", 1.0)
        report = chassis.run_campaign(["drift_salvage", "foundry_sweep"])
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            render_campaign_report(report)
        output = buffer.getvalue()
        for marker in ("PIPELINE JACK", "HALTED", "[Operation Ledger]", "SKIPPED"):
            self.assertIn(marker, output)


class TestHelixMerge(unittest.TestCase):
    def _parents(self):
        base = GenosisChassis(designation="GEN-DOOM")
        base.apply_preset("doom")
        donor = GenosisChassis(designation="GEN-HEL")
        donor.apply_preset("hela")
        return base, donor

    def test_deterministic_replay(self):
        b1, d1 = self._parents()
        b2, d2 = self._parents()
        first = b1.helix_merge(d1, anchor="BASE", seed=2008)
        second = b2.helix_merge(d2, anchor="BASE", seed=2008)
        self.assertEqual(first, second)
        self.assertEqual(b1.cranium, b2.cranium)

    def test_seed_divergence(self):
        b1, d1 = self._parents()
        b2, d2 = self._parents()
        a = b1.helix_merge(d1, seed=2008)
        b = b2.helix_merge(d2, seed=1)
        self.assertNotEqual(a.loci, b.loci)

    def test_base_anchor_strand_map_seed_2008(self):
        base, donor = self._parents()
        result = base.helix_merge(donor, anchor="BASE", seed=2008)
        self.assertEqual(result.loci, {
            "reflex_enhancement": "BASE",
            "motor_enhancement": "DONOR",
            "cognitive_enhancement": "BASE",
        })
        self.assertEqual(base.cranium.reflex_enhancement, 3.0)
        self.assertEqual(base.cranium.motor_enhancement, 4.0)
        self.assertEqual(base.cranium.cognitive_enhancement, 4.5)
        self.assertEqual(result.anchor, "BASE")
        self.assertEqual(result.seed, 2008)

    def test_donor_anchor_strand_map_seed_2008(self):
        base, donor = self._parents()
        result = base.helix_merge(donor, anchor="DONOR", seed=2008)
        self.assertEqual(result.loci, {
            "reflex_enhancement": "DONOR",
            "motor_enhancement": "BASE",
            "cognitive_enhancement": "DONOR",
        })
        self.assertEqual(base.cranium.reflex_enhancement, 4.0)
        self.assertEqual(base.cranium.motor_enhancement, 2.5)
        self.assertEqual(base.cranium.cognitive_enhancement, 2.0)

    def test_loci_values_from_parents_and_invariants(self):
        for seed in (1, 7, 2008):
            with self.subTest(seed=seed):
                base, donor = self._parents()
                reference, _ = self._parents()
                result = base.helix_merge(donor, seed=seed)
                strands = {"BASE": reference.cranium, "DONOR": donor.cranium}
                for locus, strand in result.loci.items():
                    self.assertEqual(result.stats[locus], getattr(strands[strand], locus))
                    self.assertEqual(getattr(base.cranium, locus), result.stats[locus])
                self.assertTrue(all(base.verify_system_invariants().values()))

    def test_eyes_require_both_parents_sealed(self):
        base, donor = self._parents()
        donor.cranium.eyes_vacuum_sealed = False
        result = base.helix_merge(donor)
        self.assertFalse(result.eyes_vacuum_sealed)
        self.assertFalse(base.deploy("VACUUM")["eyes_vacuum_sealed"])

    def test_loadout_and_governor_untouched(self):
        base = GenosisChassis(designation="GEN-RF")
        base.apply_preset("rainbow_factory")
        donor = GenosisChassis(designation="GEN-HEL")
        donor.apply_preset("hela")
        base.helix_merge(donor)
        self.assertTrue(base.arms.split_longitudinally)
        self.assertEqual(
            base.arms.equipped_weapons,
            ["Spectra-I", "Spectra-II", "Spectra-III", "Spectra-IV"],
        )
        self.assertEqual(base.arms.max_rotation_strikes, MAX_ROTATION_STRIKES)
        self.assertEqual(base.talon_crush(), 45.0)  # Hela's 90 kN does not transfer
        self.assertEqual(donor.talon_crush(), 90.0)  # Donor stays untouched

    def test_heir_designation_and_cosmetics(self):
        base, donor = self._parents()
        base.helix_merge(donor)
        self.assertEqual(base.designation, "GEN-DOOM-HEIR")
        self.assertEqual(base.cosmetics.preset, "SPIRAL HELIX — Pride Heir")
        base.helix_merge(donor)  # Suffix must be idempotent
        self.assertEqual(base.designation, "GEN-DOOM-HEIR")
        self.assertTrue(any(e.startswith("helix:") for e in base.event_log))

    def test_lineage_roundtrip(self):
        base, donor = self._parents()
        result = base.helix_merge(donor, anchor="BASE", seed=2008)
        telemetry = base.get_telemetry()
        self.assertEqual(telemetry["helix_lineage"]["base_parent"], "GEN-DOOM")
        self.assertEqual(telemetry["helix_lineage"]["donor_parent"], "GEN-HEL")
        self.assertEqual(telemetry["helix_lineage"]["loci"], result.loci)
        fd, path = tempfile.mkstemp(suffix=".json")
        os.close(fd)
        try:
            base.export_blueprint(path)
            restored = import_blueprint(path)
            self.assertEqual(restored.helix_lineage, base.helix_lineage)
            self.assertEqual(restored.designation, "GEN-DOOM-HEIR")
        finally:
            os.remove(path)

    def test_invalid_anchor_raises(self):
        base, donor = self._parents()
        with self.assertRaises(ValueError):
            base.helix_merge(donor, anchor="CHIMERA")

    def test_mustafar_forge_registered_and_heir_completes(self):
        self.assertIn("mustafar_forge", MISSIONS)
        base, donor = self._parents()
        base.helix_merge(donor)  # Default seed 2008 hybrid
        report = MissionSimulator(base, MISSIONS["mustafar_forge"]).run()
        self.assertEqual(report.final_status, "COMPLETED")
        self.assertEqual(report.waves_cleared, 4)
        self.assertEqual(report.strikes_delivered, 88)


class TestDoctrine(unittest.TestCase):
    def _heir(self):
        base = GenosisChassis(designation="GEN-DOOM")
        base.apply_preset("doom")
        donor = GenosisChassis(designation="GEN-HEL")
        donor.apply_preset("hela")
        base.helix_merge(donor)
        return base

    def test_bane_stats_and_governor(self):
        chassis = GenosisChassis()
        chassis.apply_preset("bane")
        self.assertEqual(chassis.talon_crush(), 120.0)
        self.assertEqual(chassis.arms.equipped_weapons, ["Orbalisk Maul"])
        self.assertEqual(chassis.cranium.motor_enhancement, 4.5)
        result = chassis.execute_saber_rotation(strikes_requested=20)
        self.assertEqual(result.strikes_delivered, 18)
        self.assertTrue(result.governed)

    def test_succession_chain_across_generations(self):
        base = self._heir()
        second_donor = GenosisChassis(designation="GEN-RF")
        second_donor.apply_preset("rainbow_factory")
        base.helix_merge(second_donor, seed=7)
        chain = base.helix_lineage["succession"]
        self.assertEqual([rec["generation"] for rec in chain], [1, 2])
        self.assertEqual(chain[0]["base_parent"], "GEN-DOOM")
        self.assertEqual(chain[1]["base_parent"], "GEN-DOOM-HEIR")
        self.assertEqual(chain[1]["donor_parent"], "GEN-RF")
        self.assertEqual(base.helix_lineage["seed"], 7)

    def test_succession_records_have_exactly_two_parents(self):
        base = self._heir()
        base.helix_merge(GenosisChassis(designation="GEN-02"), seed=7)
        for record in base.helix_lineage["succession"]:
            self.assertEqual(
                set(record),
                {"generation", "base_parent", "donor_parent", "anchor", "seed"},
            )

    def test_succession_roundtrip(self):
        base = self._heir()
        base.helix_merge(GenosisChassis(designation="GEN-02"), seed=7)
        fd, path = tempfile.mkstemp(suffix=".json")
        os.close(fd)
        try:
            base.export_blueprint(path)
            restored = import_blueprint(path)
            self.assertEqual(
                restored.helix_lineage["succession"],
                base.helix_lineage["succession"],
            )
        finally:
            os.remove(path)

    def test_autonomy_deterministic(self):
        first = GenosisChassis()
        second = GenosisChassis()
        a = first.run_autonomous_sortie(seed=2018)
        b = second.run_autonomous_sortie(seed=2018)
        self.assertEqual(a, b)
        self.assertEqual(a.mission, "mustafar_forge")
        self.assertEqual(a.final_status, "COMPLETED")

    def test_autonomy_seed_divergence(self):
        a = GenosisChassis().run_autonomous_sortie(seed=2018)
        b = GenosisChassis().run_autonomous_sortie(seed=42)
        self.assertNotEqual(a.mission, b.mission)
        self.assertEqual(b.mission, "void_recon")

    def test_autonomy_logs_selection(self):
        chassis = GenosisChassis()
        report = chassis.run_autonomous_sortie(seed=2018)
        self.assertIn(report.mission, MISSIONS)
        self.assertIn(
            f"autonomy: unit selected {report.mission}", chassis.event_log
        )
        self.assertEqual(chassis.last_mission["mission"], report.mission)

    def test_guidance_default_aligns(self):
        frame = GuidanceFrame()
        self.assertTrue(all(frame.align_guidance().values()))
        self.assertEqual(frame.lotus_z, -6.0)

    def test_guidance_misalignment_raises(self):
        with self.subTest(case="lotus"):
            with self.assertRaises(AssertionError):
                GuidanceFrame(lotus_z=-4.0).align_guidance()
        with self.subTest(case="mirrored"):
            with self.assertRaises(AssertionError):
                GuidanceFrame(earth_base_z=-8.0).align_guidance()

    def test_guidance_render_markers(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            render_guidance_frame(GuidanceFrame())
        output = buffer.getvalue()
        for marker in ("[PINK]", "[BLUE]", "(@)", "Guidance channel : OPEN"):
            self.assertIn(marker, output)


class TestVoidStalker(unittest.TestCase):
    def _stalker(self):
        chassis = GenosisChassis(designation="GEN-VS")
        chassis.apply_preset("void_stalker")
        return chassis

    def test_preset_stats_and_cosmetics(self):
        c = self._stalker()
        self.assertEqual(c.arms.max_rotation_strikes, 11)
        self.assertEqual(c.talon_crush(), 47.7)
        self.assertEqual(c.arms.equipped_weapons, ["Whisper Edge"])
        self.assertEqual(c.cosmetics.voice_profile, "Liltrasonic whisper")
        self.assertEqual(c.repulsor.throttle_cap_pct, 77.0)
        self.assertEqual(c.repulsor.output_pct, 77.0)
        self.assertEqual(c.cycle_limit, 64)

    def test_silent_drop_keeps_mobility(self):
        c = self._stalker()
        self.assertTrue(c.engage_mobility("HOVER").engaged)
        self.assertTrue(all(c.deploy("ZERO_G").values()))

    def test_cycle_lock_exact_sixty_four(self):
        c = self._stalker()
        total = 0
        for _ in range(5):
            total += c.execute_saber_rotation(11).strikes_delivered
        self.assertEqual(total, 55)
        self.assertEqual(c.strikes_since_coolant, 55)
        self.assertEqual(c.coolant_cycles, 0)
        result = c.execute_saber_rotation(20)  # Governor 11, cycle remaining 9
        self.assertEqual(result.strikes_delivered, 9)
        self.assertEqual(total + result.strikes_delivered, 64)
        self.assertEqual(c.coolant_cycles, 1)
        self.assertEqual(c.strikes_since_coolant, 0)
        self.assertTrue(any(e.startswith("coolant:") for e in c.event_log))
        self.assertEqual(c.execute_saber_rotation(11).strikes_delivered, 11)

    def test_mission_completes_under_cycle_lock(self):
        c = self._stalker()
        spec = MissionSpec("lock_trial", "ATMOSPHERIC", [EncounterWave(0.2, 80)], 2, seed=1)
        report = MissionSimulator(c, spec).run()
        self.assertEqual(report.final_status, "COMPLETED")
        self.assertEqual(report.strikes_delivered, 80)
        self.assertGreaterEqual(c.coolant_cycles, 1)

    def test_field_repair_respects_throttle_cap(self):
        c = self._stalker()
        c.apply_damage("repulsor", 0.5)
        c.field_repair()
        self.assertEqual(c.repulsor.output_pct, 77.0)

    def test_field_setting_valid_and_invalid(self):
        c = GenosisChassis()
        self.assertEqual(c.apply_field_setting(16, 88.0), "16-88")
        self.assertEqual(c.arms.max_rotation_strikes, 16)
        self.assertEqual(c.repulsor.output_pct, 88.0)
        for strikes, throttle in ((21, 100.0), (0, 100.0), (12, 101.0), (12, -1.0)):
            with self.assertRaises(ValueError):
                c.apply_field_setting(strikes, throttle)

    def test_choir_band_needs_both_channels(self):
        c = GenosisChassis()
        self.assertTrue(c.emit_utterance("We remember.", band="CHOIR").delivered)
        c.acoustics.ultrasonic_band = False
        self.assertFalse(c.emit_utterance("We remember.", band="CHOIR").delivered)

    def test_coherence_loop_deterministic_and_gates(self):
        a = coherence_loop(963.0, 100.0)
        b = coherence_loop(963.0, 100.0)
        self.assertEqual(a, b)
        self.assertTrue(a.synchronicity)
        self.assertFalse(a.dense_matter)
        self.assertGreater(a.reflection, 0.0)
        low = coherence_loop(10.0, 50.0)
        self.assertTrue(low.dense_matter)
        self.assertFalse(low.synchronicity)

    def test_coherence_loop_invalid_inputs_raise(self):
        for freq, coh in ((0.0, 100.0), (-5.0, 100.0), (963.0, 101.0), (963.0, -1.0)):
            with self.assertRaises(ValueError):
                coherence_loop(freq, coh)

    def test_void_recon_registered_and_stalker_completes(self):
        self.assertIn("void_recon", MISSIONS)
        report = MissionSimulator(self._stalker(), MISSIONS["void_recon"]).run()
        self.assertEqual(report.final_status, "COMPLETED")
        self.assertEqual(report.waves_cleared, 3)

    def test_cycle_telemetry_roundtrip(self):
        c = self._stalker()
        c.execute_saber_rotation(11)
        fd, path = tempfile.mkstemp(suffix=".json")
        os.close(fd)
        try:
            c.export_blueprint(path)
            restored = import_blueprint(path)
            self.assertEqual(restored.cycle_limit, 64)
            self.assertEqual(restored.strikes_since_coolant, 11)
            self.assertEqual(restored.repulsor.throttle_cap_pct, 77.0)
            self.assertTrue(all(restored.verify_system_invariants().values()))
        finally:
            os.remove(path)


class TestWhaleCorpse(unittest.TestCase):
    def _sovereign(self):
        chassis = GenosisChassis(designation="GEN-WC")
        chassis.apply_preset("whale_corpse")
        return chassis

    def test_preset_stats_and_cosmetics(self):
        c = self._sovereign()
        self.assertEqual(c.arms.max_rotation_strikes, 8)
        self.assertEqual(c.cranium.cognitive_enhancement, 4.0)
        self.assertEqual(c.talon_crush(), 60.0)
        self.assertEqual(c.arms.equipped_weapons, ["Marrow Requiem"])
        self.assertEqual(c.repulsor.throttle_cap_pct, 55.0)
        self.assertEqual(c.repulsor.output_pct, 55.0)
        self.assertEqual(c.cycle_limit, 96)

    def test_long_descent_keeps_mobility_and_choir(self):
        c = self._sovereign()
        self.assertTrue(c.engage_mobility("HOVER").engaged)
        self.assertTrue(all(c.deploy("ZERO_G").values()))
        self.assertTrue(c.emit_utterance("The fall feeds the deep.", band="CHOIR").delivered)

    def test_cycle_lock_ninety_six_exact(self):
        c = self._sovereign()
        total = 0
        for _ in range(11):
            total += c.execute_saber_rotation(8).strikes_delivered
        self.assertEqual(total, 88)
        self.assertEqual(c.coolant_cycles, 0)
        total += c.execute_saber_rotation(8).strikes_delivered
        self.assertEqual(total, 96)  # 8x12 rotations, then the fall rests
        self.assertEqual(c.coolant_cycles, 1)
        self.assertEqual(c.strikes_since_coolant, 0)

    def test_sovereign_completes_drift_salvage(self):
        report = MissionSimulator(self._sovereign(), MISSIONS["drift_salvage"]).run()
        self.assertEqual(report.final_status, "COMPLETED")
        self.assertEqual(report.waves_cleared, 5)
        self.assertEqual(report.strikes_delivered, 116)


class TestBananaRoyale(unittest.TestCase):
    def _royale(self):
        chassis = GenosisChassis(designation="GEN-BR")
        chassis.apply_preset("banana_royale")
        return chassis

    def test_preset_stats_and_cosmetics(self):
        c = self._royale()
        self.assertEqual(c.arms.max_rotation_strikes, 16)
        self.assertEqual(c.talon_crush(), 50.0)
        self.assertEqual(c.cranium.cognitive_enhancement, 3.5)
        self.assertEqual(c.arms.equipped_weapons, ["Split Crown-I", "Split Crown-II"])
        self.assertTrue(c.arms.interlocked)
        self.assertEqual(c.cosmetics.paint_scheme, "Royal violet plate with banana-gold trim")

    def test_ceremonial_build_unrestricted_and_combat_ready(self):
        c = self._royale()
        self.assertEqual(c.repulsor.throttle_cap_pct, 100.0)
        self.assertEqual(c.cycle_limit, 0)
        self.assertTrue(c.emit_utterance("The court is seated.", band="CHOIR").delivered)
        report = MissionSimulator(c, MISSIONS["foundry_sweep"]).run()
        self.assertEqual(report.final_status, "COMPLETED")
        self.assertEqual(report.waves_cleared, 3)


class TestPenFlow(unittest.TestCase):
    def test_dictation_records_and_logs(self):
        c = GenosisChassis()
        self.assertEqual(c.take_dictation("The ink runs true.", tag="verse"), 1)
        entry = c.dictation_ledger[0]
        self.assertEqual(entry["tag"], "VERSE")
        self.assertEqual(entry["text"], "The ink runs true.")
        self.assertEqual(entry["length"], 18)
        self.assertIn("dictation:VERSE recorded (18 chars)", c.event_log)

    def test_dictation_invalid_inputs_raise(self):
        c = GenosisChassis()
        for text, tag in (("", "VERSE"), ("   ", "VERSE"), ("line", " ")):
            with self.assertRaises(ValueError):
                c.take_dictation(text, tag=tag)

    def test_dictation_roundtrip(self):
        c = GenosisChassis(designation="PEN-01")
        c.take_dictation("First line.")
        c.take_dictation("Second line.", tag="HOOK")
        fd, path = tempfile.mkstemp(suffix=".json")
        os.close(fd)
        try:
            c.export_blueprint(path)
            restored = import_blueprint(path)
            self.assertEqual(restored.dictation_ledger, c.dictation_ledger)
            self.assertIn("dictation", restored.get_telemetry())
        finally:
            os.remove(path)

    def test_pre_penflow_import_defaults_empty(self):
        data = GenosisChassis().get_telemetry()
        data.pop("dictation")
        fd, path = tempfile.mkstemp(suffix=".json")
        os.close(fd)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        try:
            restored = import_blueprint(path)
            self.assertEqual(restored.dictation_ledger, [])
        finally:
            os.remove(path)

    def test_certificate_deterministic_and_complete(self):
        c = GenosisChassis(designation="PEN-02")
        c.apply_preset("banana_royale")
        first = c.inscribe_certificate()
        self.assertEqual(first, c.inscribe_certificate())
        for marker in ("CERTIFICATE OF INSCRIPTION", "PEN-02",
                       "BANANA ROYALE — Violet Crown",
                       "Crossed-scepter banana crest", "pen flow steady"):
            self.assertIn(marker, first)

    def test_certificate_reflects_lineage_and_deeds(self):
        base = GenosisChassis(designation="GEN-DOOM")
        base.apply_preset("doom")
        donor = GenosisChassis(designation="GEN-HEL")
        donor.apply_preset("hela")
        base.helix_merge(donor)
        MissionSimulator(base, MISSIONS["foundry_sweep"]).run()
        cert = base.inscribe_certificate()
        self.assertIn("1 generation(s), Rule of Two", cert)
        self.assertIn("GEN-DOOM × GEN-HEL", cert)
        self.assertIn("foundry_sweep — COMPLETED", cert)

    def test_certificate_carries_dictation(self):
        c = GenosisChassis()
        c.take_dictation("The court is seated.", tag="HOOK")
        cert = c.inscribe_certificate()
        self.assertIn("1 line(s) on ledger", cert)
        self.assertIn('"The court is seated." [HOOK]', cert)

    def test_certificate_field_posture_line(self):
        c = GenosisChassis()
        c.apply_preset("void_stalker")
        self.assertIn("11-77 | cycle lock 64", c.inscribe_certificate())


class TestMatriarch(unittest.TestCase):
    def _matriarch(self):
        chassis = GenosisChassis(designation="GEN-MAT")
        chassis.apply_preset("matriarch")
        return chassis

    def test_preset_stats_and_cosmetics(self):
        c = self._matriarch()
        self.assertEqual(c.arms.max_rotation_strikes, 14)
        self.assertEqual(c.talon_crush(), 110.0)
        self.assertEqual(c.cranium.cognitive_enhancement, 4.0)
        self.assertEqual(c.arms.equipped_weapons, ["Tusk-I", "Tusk-II"])
        self.assertTrue(c.arms.interlocked)
        self.assertEqual(c.cosmetics.insignia, "Matriarch sun-disc crest")

    def test_infrasonic_band_gating(self):
        c = self._matriarch()
        rumble = c.emit_utterance("The herd remembers the way.", band="INFRASONIC")
        self.assertTrue(rumble.delivered)
        self.assertEqual(rumble.band, "INFRASONIC")
        c.acoustics.infrasonic_band = False
        self.assertFalse(c.emit_utterance("ping", band="INFRASONIC").delivered)
        # The rumble is independent of the stacked-harmonics CHOIR gate.
        self.assertTrue(c.emit_utterance("ping", band="CHOIR").delivered)

    def test_matriarch_completes_mustafar_forge(self):
        report = MissionSimulator(self._matriarch(), MISSIONS["mustafar_forge"]).run()
        self.assertEqual(report.final_status, "COMPLETED")
        self.assertEqual(report.waves_cleared, 4)
        self.assertEqual(report.strikes_delivered, 88)


class TestFortyEight(unittest.TestCase):
    def test_registered_and_exactly_forty_eight(self):
        self.assertIn("forty_eight", MISSIONS)
        report = MissionSimulator(GenosisChassis(), MISSIONS["forty_eight"]).run()
        self.assertEqual(report.final_status, "COMPLETED")
        self.assertEqual(report.waves_cleared, 3)
        self.assertEqual(report.strikes_delivered, 48)
        self.assertEqual(report.seed, 48)

    def test_deterministic_replay(self):
        first = MissionSimulator(GenosisChassis(), MISSIONS["forty_eight"]).run()
        second = MissionSimulator(GenosisChassis(), MISSIONS["forty_eight"]).run()
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
