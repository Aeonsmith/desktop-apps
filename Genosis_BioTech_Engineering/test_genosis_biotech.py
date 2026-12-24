"""Unit tests for the Genosis BioTech Engineering chassis engine."""

import json
import os
import tempfile
import unittest

from genosis_biotech import (
    MAX_ROTATION_STRIKES,
    PRESETS,
    GenosisChassis,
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
        self.assertEqual(set(PRESETS), {"doom", "hela", "rainbow_factory"})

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


if __name__ == "__main__":
    unittest.main()
