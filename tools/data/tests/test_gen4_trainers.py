"""The Gen 4 trainer personality port (tgxdata/gen4_trainers.py) against hand-worked values.

    python3 -I -m unittest discover -s tools/data/tests -t tools/data

The goldens follow TrainerData_BuildParty (pokeplatinum src/trainer_data.c) step by step. Roark is
trainer 246 (his line in generated/trainers.txt, TRAINER_NONE = 0) of class 62
(TRAINER_CLASS_LEADER_ROARK, male); his party is Geodude Lv12, Onix Lv12 and Cranidos Lv14, all at
iv_scale 50. The same natures are asserted on the generated data by validate.py and PlatinumTest.
"""

import unittest

from tgxdata import gen4_trainers as G4

NATURES = ["hardy", "lonely", "brave", "adamant", "naughty", "bold", "docile", "relaxed", "impish", "lax", "timid", "hasty",
           "serious", "jolly", "naive", "modest", "mild", "quiet", "bashful", "rash", "calm", "gentle", "sassy", "careful", "quirky"]


def reference_pid(trainer_id, class_id, female_class, iv_scale, level, species):
    """A second, literal transcription of the C loop, kept apart from the module under test."""
    seed = iv_scale + level + species + trainer_id
    rnd = seed
    for _ in range(class_id):
        seed = (seed * 0x41C64E6D + 0x6073) % (1 << 32)
        rnd = seed >> 16
    return (rnd << 8) + (120 if female_class else 136)


class LcrngTest(unittest.TestCase):
    def test_constants_and_first_steps(self):
        self.assertEqual((0x41C64E6D, 0x6073), (G4.LCRNG_MULTIPLIER, G4.LCRNG_INCREMENT))
        self.assertEqual((24691, 0), G4.lcrng_next(0))
        self.assertEqual((1103539936, 16838), G4.lcrng_next(1))
        self.assertEqual(0xFFFFFFFF, G4.lcrng_next(0xFFFFFFFF)[0] | 0xFFFFFFFF)  # stays 32-bit


class PersonalityTest(unittest.TestCase):
    def test_roark(self):
        party = [("geodude", 74, 12, 0x6C8788, "lax"), ("onix", 95, 12, 0x461D88, "bold"), ("cranidos", 408, 14, 0x05ED88, "jolly")]
        for name, dex, level, pid, nature in party:
            with self.subTest(name):
                got = G4.personality(246, 62, "male", 50, level, dex)
                self.assertEqual(pid, got)
                self.assertEqual(reference_pid(246, 62, False, 50, level, dex), got)
                self.assertEqual(nature, G4.nature(got, NATURES))
        self.assertEqual(6, G4.ivs(50))  # 50 * 31 / 255

    def test_low_byte_is_the_gender_modifier(self):
        for cls_gender, low in (("male", 136), ("female", 120)):
            for tid in (1, 77, 900):
                self.assertEqual(low, G4.personality(tid, 9, cls_gender, 0, 20, 25) & 0xFF)

    def test_matches_reference_over_many_inputs(self):
        for tid in range(1, 929, 37):
            for cls in (0, 1, 2, 31, 62, 104):
                for female in (False, True):
                    got = G4.personality(tid, cls, "female" if female else "male", 100, 30, 150)
                    self.assertEqual(reference_pid(tid, cls, female, 100, 30, 150), got)

    def test_form_bits_do_not_seed(self):
        self.assertEqual(G4.personality(5, 3, "male", 0, 10, 479), G4.personality(5, 3, "male", 0, 10, 479 | (1 << 10)))


class GenderAbilityTest(unittest.TestCase):
    def test_gender(self):
        male_pid, female_pid = 0x1234_88, 0x1234_78  # low bytes 136 and 120
        self.assertEqual("male", G4.gender(male_pid, 127))   # 50% female: 127 > 136 is false
        self.assertEqual("female", G4.gender(female_pid, 127))  # 127 > 120
        self.assertEqual("female", G4.gender(male_pid, 191))  # 75% female
        self.assertEqual("male", G4.gender(female_pid, 63))  # 25% female
        self.assertEqual("male", G4.gender(female_pid, 31))  # 12.5% female (starters)
        self.assertEqual("male", G4.gender(female_pid, 0))  # male only
        self.assertEqual("female", G4.gender(male_pid, 254))  # female only
        self.assertIsNone(G4.gender(male_pid, 255))  # genderless

    def test_ability(self):
        self.assertEqual("sturdy", G4.ability(0x89, ["rock_head", "sturdy"]))
        self.assertEqual("rock_head", G4.ability(0x88, ["rock_head", "sturdy"]))
        self.assertEqual("levitate", G4.ability(0x89, ["levitate"]))
        self.assertIsNone(G4.ability(0x89, []))


if __name__ == "__main__":
    unittest.main()
