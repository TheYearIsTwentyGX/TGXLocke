"""Gen 4 trainer Pokémon personality, gender, ability and nature, ported from pret/pokeplatinum.

A trainer's Pokémon are not random: the game seeds its RNG from the trainer and the party slot,
so each one always has the same personality value (PID), and the PID fixes its nature, gender
and ability. Sources (pokeplatinum, pinned in sources.lock.json):

- ``TrainerData_BuildParty`` in ``src/trainer_data.c``: the seed and the PID.
      genderMod = TrainerClass_Gender(class) == GENDER_FEMALE ? 120 : 136
      rnd = ivScale + level + species + trainerID      (species without its form bits)
      LCRNG_SetSeed(rnd)
      repeat class times: rnd = LCRNG_Next()
      pid = (rnd << 8) + genderMod
      ivs = ivScale * 31 / 255                          (MAX_IVS_SINGLE_STAT / MAX_IV_SCALE)
- ``LCRNG_Next`` in ``src/math_util.c``: state = state * 1103515245 + 24691 (u32); returns state >> 16.
- ``SpeciesData_GetGenderOf`` in ``src/pokemon.c``: male-only, female-only and genderless species
  are fixed; otherwise female when the species' gender-ratio byte > (pid & 0xFF).
- ``BoxPokemon_InitWith`` in ``src/pokemon.c``: the second ability when the species has one and
  pid & 1, else the first. genderMod is even, so a trainer's Pokémon always has its first ability.
- Nature: pid % 25 (``Pokemon_GetNatureOf``), in the order of shared/*/natures.json.

trainerID is the trainer's line in ``generated/trainers.txt`` (TRAINER_NONE is 0); class is its
line in ``generated/trainer_classes.txt``; the class gender is ``sTrainerClassGender`` in
``include/data/trainer_class_genders.h``. Standard library only.
"""

LCRNG_MULTIPLIER = 1103515245
LCRNG_INCREMENT = 24691
MAX_IV_SCALE = 255
MAX_IVS_SINGLE_STAT = 31
GENDER_MOD = {"female": 120, "male": 136}

# Gender-ratio bytes with a fixed gender (include/constants/pokemon.h).
RATIO_MALE_ONLY, RATIO_FEMALE_ONLY, RATIO_NO_GENDER = 0, 254, 255


def lcrng_next(state):
    """One LCRNG step: (new state, the 16-bit value LCRNG_Next returns)."""
    state = (state * LCRNG_MULTIPLIER + LCRNG_INCREMENT) & 0xFFFFFFFF
    return state, state >> 16


def personality(trainer_id, class_id, class_gender, iv_scale, level, species_num):
    """The PID TrainerData_BuildParty gives a trainer's Pokémon. class_gender is 'female' or anything else."""
    rnd = (iv_scale + level + (species_num & 0x3FF) + trainer_id) & 0xFFFFFFFF
    state = rnd
    for _ in range(class_id):
        state, rnd = lcrng_next(state)
    gender_mod = GENDER_MOD["female"] if class_gender == "female" else GENDER_MOD["male"]
    return ((rnd << 8) + gender_mod) & 0xFFFFFFFF


def ivs(iv_scale):
    return iv_scale * MAX_IVS_SINGLE_STAT // MAX_IV_SCALE


def gender(pid, ratio_byte):
    """'male', 'female' or None (genderless), as SpeciesData_GetGenderOf decides."""
    if ratio_byte == RATIO_NO_GENDER:
        return None
    if ratio_byte == RATIO_MALE_ONLY:
        return "male"
    if ratio_byte == RATIO_FEMALE_ONLY:
        return "female"
    return "female" if ratio_byte > (pid & 0xFF) else "male"


def ability(pid, abilities):
    """abilities: the species' [first, second] with ABILITY_NONE dropped (a repeat counts as one)."""
    if len(abilities) > 1 and pid & 1:
        return abilities[1]
    return abilities[0] if abilities else None


def nature(pid, natures):
    """natures: the 25 nature ids in game order."""
    return natures[pid % 25]


# HeartGold and SoulSilver (pret/pokeheartgold ``CreateNPCTrainerParty``, src/trainer_data.c) add a
# per-Pokémon override (``TrMon_OverridePidGender``) before the same seed and LCRNG steps:
#   gender override (low nibble): 1 male, 2 female; the gender byte becomes the species' gender
#       ratio + 2 (male) or - 2 (female)
#   ability override (high nibble): 1 clears bit 0 (first ability), 2 sets it (second ability)
# The override writes into the gender byte the whole party shares, so it carries over to the
# Pokémon after it (a quirk of the original code, kept here).
HGSS_GENDER_OVERRIDE = {"TRPOKE_GENDER_OVERRIDE_OFF": 0, "TRPOKE_GENDER_OVERRIDE_MALE": 1, "TRPOKE_GENDER_OVERRIDE_FEMALE": 2}
HGSS_ABILITY_OVERRIDE = {"TRPOKE_ABILITY_OVERRIDE_OFF": 0, "TRPOKE_ABILITY_OVERRIDE_FIRST": 1, "TRPOKE_ABILITY_OVERRIDE_SECOND": 2}


def hgss_personalities(trainer_id, class_id, class_gender, party):
    """PIDs for a party, in order. party: dicts with iv_scale, level, species_num, ratio_byte,
    gender_override (0-2) and ability_override (0-2)."""
    gender_byte = GENDER_MOD["female"] if class_gender == "female" else GENDER_MOD["male"]
    out = []
    for mon in party:
        g, a = mon["gender_override"], mon["ability_override"]
        if g or a:
            if g:
                gender_byte = mon["ratio_byte"] + (2 if g == 1 else -2)
            if a == 1:
                gender_byte &= ~1
            elif a == 2:
                gender_byte |= 1
        state = (mon["iv_scale"] + mon["level"] + (mon["species_num"] & 0x3FF) + trainer_id) & 0xFFFFFFFF
        rnd = state
        for _ in range(class_id):
            state, rnd = lcrng_next(state)
        out.append(((rnd << 8) + gender_byte) & 0xFFFFFFFF)
    return out
