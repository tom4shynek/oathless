"""The looks (bonus cosmetics) of the Wildwood: what each is called in the wardrobe, a line about it, and how it is earned.

The one source: tools/cosmetics/build_cosmetics.py writes it to data/cosmetics/ (change it here, never in the .tres).
Models, names, themes and lights come with the models (assets/source_models/cosmetics/<id>.json, made by tools/blender/cosmetics.py).

How a look is earned (source): (kind, of what[, number])
   ("fell", theme or pair, n)   so many of its foes felled (FOES)    ("shop", price)      the wandering merchant (Silas Wick) has two of them a day
   ("pieces", ...)              companions: every piece of the theme (or the pair) owned
"""

# Whose fall counts towards a theme: the foes, what they are called together, and a boss who gives the next piece at once.
FOES = {
    "Ghost Stag": (["white_stag"], "White Stag", ""),
    "Moon Wolf": (["wolf", "alpha_wolf"], "wolves", ""),
    "Verdant King": (["bear", "giant_bear"], "bears", ""),
    "Blight Thorn": (["blighted_treant", "elder_treant"], "Blighted or Elder Treants", ""),
    "Forest Heart": (["corrupted_treant", "corrupted_guardian"], "Corrupted Treants", "corrupted_guardian"),
    "Raven Omen": (["forest_bandit"], "Forest Bandits", ""),
    "Wyrdstone": (["ancient_guardian"], "Ancient Guardians", ""),
    "Widow": (["giant_spider"], "Giant Spiders", ""),
}
# Silas Wick's prices.
FAIR, DEAR, RICH = 300, 450, 900

LOOKS = {
    # ------------------------------------------------ the head
    "stag_mask": (("fell", "Ghost Stag", 1), "It looked back once. Now you do."),
    "raven_mask": (("fell", "Raven Omen", 10), "The ravens knew every name on that field."),
    "heart_mask": (("fell", "Forest Heart", 5), "Something still burns behind the bark."),
    "blight_helm": (("fell", "Blight Thorn", 5), "Worn by the one who walked in and walked out."),
    "wolf_mask": (("fell", "Moon Wolf", 10), "The pack stops to see who howls."),
    "verdant_mask": (("fell", "Verdant King", 5), "The old face in the leaves, older than any shrine."),
    "wyrd_helm": (("fell", "Wyrdstone", 1), "Carved by those who told the stones to wait."),
    "owl_mask": (("shop", FAIR), "It has watched you since the first night."),
    "widow_mask": (("fell", "Widow", 25), "Eight eyes, and none of them blink."),
    "lantern_head": (("shop", FAIR), "Follow it, and you will not be found."),
    "void_hood": (("shop", DEAR), "There is nobody in it. That is the trick."),
    "firefly_halo": (("shop", DEAR), "They were not caught. They were asked."),
    "sapling_crown": (("shop", FAIR), "A whole grove, and it goes where you go."),
    "ghost_flame_crown": (("shop", RICH), "The light that no more stone could hold."),
    # ------------------------------------------------ the shoulders
    "stag_shoulders": (("fell", "Ghost Stag", 2), "Two of the herd, walking beside you still."),
    "raven_shoulders": (("fell", "Raven Omen", 25), "They sit quietly, for once."),
    "heart_shoulders": (("fell", "Forest Heart", 10), "Embers that do not burn the one who freed them."),
    "blight_shoulders": (("fell", "Blight Thorn", 10), "Three hundred rings, and then thorns."),
    "wolf_shoulders": (("fell", "Moon Wolf", 25), "Two moons, two heads, one hunger."),
    "verdant_shoulders": (("fell", "Verdant King", 10), "Mother Elm's own leaves. They stay green."),
    "wyrd_shoulders": (("fell", "Wyrdstone", 2), "The stones remember how to stand. In the air, now."),
    # ------------------------------------------------ the back
    "raven_cloak": (("fell", "Raven Omen", 50), "A thousand feathers and not one of them bought."),
    "blight_back": (("fell", "Blight Thorn", 35), "A throne nobody else would sit on."),
    "wyrd_halo": (("fell", "Wyrdstone", 6), "The circle follows whoever read it."),
    "verdant_cloak": (("fell", "Verdant King", 20), "The forest's thanks, sewn leaf by leaf."),
    "owl_spirit_wings": (("shop", DEAR), "There is no place left it has not flown over."),
    "lantern_pack": (("shop", DEAR), "Somebody has to light the road."),
    "dragonfly_wings": (("shop", DEAR), "Thinner than glass, older than the ponds."),
    "stag_cloak": (("fell", "Ghost Stag", 3), "Pale light, worn soft."),
    "heart_cloak": (("fell", "Forest Heart", 35), "The tree at the middle of everything."),
    "wolf_cloak": (("fell", "Moon Wolf", 50), "One night, one moon, all of them singing."),
    "aurora_cape": (("shop", RICH), "The sky came down to see who knows it all."),
    # ------------------------------------------------ whole outfits
    "stag_suit": (("fell", "Ghost Stag", 6), "The herd runs along the hem, and never tires."),
    "wolf_suit": (("fell", "Moon Wolf", 75), "Cut by moonlight, lined by the pack."),
    "verdant_suit": (("fell", "Verdant King", 35), "Nobody sewed it. It was let grow."),
    "blight_suit": (("fell", "Blight Thorn", 45), "It closed round him, and he walked on."),
    "raven_suit": (("fell", "Raven Omen", 75), "Black for the field, violet for the names."),
    "widow_suit": (("fell", "Widow", 50), "She left it behind. She has a bigger one now."),
    # ------------------------------------------------ in the hand
    "stag_staff": (("fell", "Ghost Stag", 4), "It leans on you as much as you on it."),
    "raven_scythe": (("fell", "Raven Omen", 100), "What he reaped, he wants forgotten."),
    "heart_greatsword": (("fell", "Forest Heart", 50), "Heartwood does not break. It remembers."),
    "heart_lantern": (("fell", "Forest Heart", 20), "Wisps are like sheep, only fewer legs."),
    "blight_sword": (("fell", "Blight Thorn", 50), "It grew. Nobody forged this."),
    "wolf_axe": (("fell", "Moon Wolf", 100), "Falls like the moon does: slowly, then not."),
    "verdant_glaive": (("fell", "Verdant King", 40), "A thorn, as Mother Elm sees it."),
    "wyrd_hammer": (("fell", "Wyrdstone", 8), "The rune says: not yet."),
    "wyrd_sword": (("fell", "Wyrdstone", 4), "It hums before it cuts."),
    "tree_staff": (("shop", RICH), "Plant it anywhere. It will not mind."),
    "firefly_jar": (("shop", FAIR), "A thousand, says Silas. Count them, says Silas."),
    "widow_fang": (("fell", "Widow", 75), "A kiss, and only one."),
    "stag_bow": (("fell", "Ghost Stag", 5), "Strung with something that is not there."),
    # ------------------------------------------------ on the arm
    "blight_shield": (("fell", "Blight Thorn", 20), "The heart of it still beats, a little."),
    "verdant_shield": (("fell", "Verdant King", 30), "A hundred leaves, and each has a turn."),
}

# What weapon in the hand a look can lie over (WeaponDefinition.kind).
KINDS = {
    "sword": ["heart_greatsword", "blight_sword", "wyrd_sword"],
    "dagger": ["widow_fang"],
    "club": ["wolf_axe", "wyrd_hammer"],
    "staff": ["stag_staff", "tree_staff", "heart_lantern", "raven_scythe", "verdant_glaive"],
    "spear": ["raven_scythe", "verdant_glaive"],
    "wand": ["firefly_jar"],
    "bow": ["stag_bow"],
}

# Spirit animals: id -> name, creature, size, light, the theme that calls it (None: these pieces), a line
COMPANIONS = {
    "friend_stag": ("Little White Stag", "deer", 0.5, "#8ff5dc", "Ghost Stag", None, "It keeps pace. It always has."),
    "friend_wolf": ("Moon Cub", "wolf", 0.55, "#8dbfff", "Moon Wolf", None, "It has not learned to howl yet. It tries."),
    "friend_bear": ("Verdant Bear Cub", "bear", 0.38, "#7af08a", "Verdant King", None, "Mostly moss. Entirely bear."),
    "friend_piglet": ("Blight Piglet", "wild_boar", 0.42, "#b4f03a", "Blight Thorn", None, "Nobody told it that it is cursed."),
    "friend_crow": ("Omen Crow", "crow", 1.0, "#a988ff", "Raven Omen", None, "It knows your name. It will not say from whom."),
    "friend_spider": ("Dream Weaver", "giant_spider", 0.3, "#b48aff", "", ["widow_mask", "widow_suit", "widow_fang"], "It only spins at night, and only good ones."),
}

# The journal's Cosmetics, in order: theme -> the photograph of a place behind it, a line. What belongs to no theme is a curiosity.
THEMES = {
    "Ghost Stag": ("ancient_grove", "It looks back at those who did not lift the bow."),
    "Moon Wolf": ("moonfang_den", "The pack runs on, long after the wolves are gone."),
    "Verdant King": ("heron_water", "He wore the forest before anybody gave it a name."),
    "Blight Thorn": ("thornheart", "It grows on you. Then it goes on growing."),
    "Forest Heart": ("hollow_giant", "What beats at the end of the Corrupted Forest."),
    "Raven Omen": ("field_of_crows", "They come before the battle, and they stay after it."),
    "Wyrdstone": ("old_stones", "The old stones, and those who still guard them."),
    "Curiosities": ("waystone", "Single things that belong to nobody else's story."),
}
