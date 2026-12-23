"""The journal's Collections: every set with what belongs to it, the words and the rewards.
Change it here, then run  python3 tools/collections/build_collections.py  (it writes data/collections/*.tres).

A set: id, name, line under it, words when it is whole, rewards = (experience, item for the home, {stat: amount}), entries.
An entry: (id, how many, where, words). The id is an enemy's (beasts), an item's (herbs, treasures) or a place's
(WorldPlaces). where: for places "" (level and direction are worked out). words "" = the item's own description."""

CATEGORIES = ["beasts", "herbs", "treasures", "places"]

SETS = [
    # ------------------------------------------------------------ beasts
    dict(id="hoof_and_paw", category="beasts", name="Hoof and Paw", line="The old neighbours. Learn their ways before you learn their taste.",
         whole="They know your step now, and give way to it.", rewards=(250, "wonder_antler_lights", {"move_speed": 0.03}), entries=[
             ("rabbit", 10, "meadows, and always the edge of them", "It hears you long before you see it. Most of the forest lives on that difference."),
             ("deer", 8, "glades and light woods", "One of them always watches while the others eat."),
             ("wild_boar", 8, "oak woods and churned earth", "Leave it alone and it leaves you alone. Nobody remembers the second half in time."),
             ("wolf", 12, "everywhere the trees stand close", "You hear one. The other two are behind you."),
             ("bear", 5, "dens and deep woods", "It stands up before it strikes. That is the only warning you will get."),
         ]),
    dict(id="goblin_warband", category="beasts", name="The Goblin Warband", line="Small, loud and never alone.",
         whole="Tonight the drums are quiet. They are counting who is left.", rewards=(350, "wonder_warband_skull", {"melee_speed": 0.03}), entries=[
             ("forest_goblin", 20, "camps along the paths", "Everything it carries belonged to somebody else last week."),
             ("goblin_mage", 10, "at the back of any camp", "It learned one word of fire, and shouts it."),
             ("goblin_shaman", 3, "the encampment", "The old bones on its staff still have opinions."),
             ("goblin_chief", 1, "the great hut of the encampment", "It wears the lucky coin on a string. The luck was the coin's."),
         ]),
    dict(id="restless_dark", category="beasts", name="The Restless Dark", line="They come out when decent folk bar the door.",
         whole="The dark is only dark again.", rewards=(350, "wonder_dream_web", {"poison_resistance": 0.1}), entries=[
             ("giant_spider", 10, "caves and hollow stones", "The web is not the trap. The web is how it listens."),
             ("forest_slime", 10, "mires and wet hollows", "It has no eyes, no bones and no plans. It finds you anyway."),
             ("forest_skeleton", 15, "ruins and old battlefields", "It still stands its watch. Nobody came to tell it the war is over."),
             ("forest_bandit", 15, "hideouts by the roads", "Most were soldiers once. They kept the swords."),
         ]),
    dict(id="children_of_blight", category="beasts", name="Children of the Blight", line="They were trees. Some of them remember.",
         whole="What stood up in anger lies down as wood.", rewards=(600, "wonder_quiet_ember", {"crit_power": 0.1}), entries=[
             ("corrupted_treant", 8, "shrines and the Corrupted Forest", "The ember in its chest is where the birds used to nest."),
             ("blighted_treant", 8, "the glades of the Corrupted Forest", "Its roots no longer drink water."),
             ("elder_treant", 2, "deep in the Corrupted Forest", "Three hundred rings, and the last ten are black."),
             ("corrupted_guardian", 1, "the hollow at the end of the world", "It swore to keep the forest. It is keeping it still."),
         ]),
    dict(id="living_legends", category="beasts", name="Living Legends", line="Four names told by the fire. Few have seen even one.",
         whole="From tonight they tell it with your name in it.", rewards=(500, "wonder_howling_moon", {"melee_damage": 0.05, "ranged_damage": 0.05}), entries=[
             ("alpha_wolf", 1, "at the head of the largest packs", "When it lifts its head, the whole pack stops breathing."),
             ("giant_bear", 1, "the great dens", "The trees by its den are scratched higher than a man can reach."),
             ("ancient_guardian", 1, "among the oldest stones", "The builders are gone. It was told to wait."),
             ("white_stag", 1, "anywhere, and never for long", "It looked back once. Not everybody is looked back at.",
              "Hunters speak of a light between the trees. Then the light is gone."),
         ]),
    # ------------------------------------------------------------ herbs
    dict(id="healers_meadow", category="herbs", name="The Healer's Meadow", line="Five herbs every healer knows by smell alone.",
         whole="Wren would nod at this. Wren does not nod often.", rewards=(150, "wonder_healing_spring", {"food_healing": 0.1}), entries=[
             ("greenleaf", 10, "Meadows and light woods", ""),
             ("white_blossom", 10, "Meadows and birch woods", "Sweet-smelling and calming. Bees sleep in it."),
             ("bloodroot", 10, "Marshes and the edges of ponds", "Its sap is red. Likes damp soil, and does not wash off your hands."),
             ("wild_berry", 10, "Bushes at the edge of the woods", "Sour, filling, safe. The birds agree about two of the three."),
             ("sunpetal", 10, "Open meadows", "Follows the sun across the meadows, and sulks in the rain."),
         ]),
    dict(id="night_garden", category="herbs", name="The Night Garden", line="A garden nobody planted, open only after dusk.",
         whole="They open when nobody is looking. You looked.", rewards=(200, "wonder_night_garden", {"forage_yield": 0.1}), entries=[
             ("moonflower", 10, "Glades and birch woods", ""),
             ("glowcap", 10, "Old woods and mires", "A mushroom that lights dark places. Something eats them; you never see what."),
             ("nightshade", 10, "Old woods, mires and the blight", ""),
             ("mooncap", 10, "Under the oldest trees", ""),
         ]),
    dict(id="rare_and_whispering", category="herbs", name="Rare and Whispering", line="Hold them to your ear. Do not answer.",
         whole="They have stopped whispering. They are listening to you.", rewards=(300, "wonder_whisper_bells", {"regeneration": 0.1}), entries=[
             ("frost_fern", 10, "By cold water, among birches", ""),
             ("thornweed", 10, "Wolf woods and autumn woods", "Mind the thorns. They mind you."),
             ("spirit_bloom", 10, "Near old stones and shrines", ""),
             ("ancient_flower", 10, "Ruins and forgotten places", ""),
             ("forest_bloom", 10, "Beside the great old trees", "Opens once in a tree's life. The tree does not mind being asked nicely."),
         ]),
    # ------------------------------------------------------------ treasures
    dict(id="lost_keepsakes", category="treasures", name="Five Lost Keepsakes", line="Each was a promise once. The wood kept them all.",
         whole="Five promises, and somebody to hold them again.", rewards=(300, "wonder_promise_orrery", {"crit_chance": 0.03}), entries=[
             ("ring_of_vitality", 1, "", "Warm, like something alive. Nobody remembers whose hand it left."),
             ("hunters_pendant", 1, "", "For luck, and for straight aim. The hunter had one of the two."),
             ("forest_amulet", 1, "", ""),
             ("goblins_lucky_coin", 1, "", ""),
             ("ancient_ring", 1, "", ""),
         ]),
    dict(id="miners_shelf", category="treasures", name="The Miner's Shelf", line="Six stones, heaviest at the back.",
         whole="Tor says the shelf will not hold. Tor built the shelf.", rewards=(250, "wonder_dreaming_geode", {"harvest_yield": 0.05}), entries=[
             ("flint", 1, "", ""),
             ("coal", 1, "", "Burns long and hot. A forest that waited a very long time."),
             ("copper_ore", 1, "", ""),
             ("iron_ore", 1, "", "Heavy, rust-streaked stone. Every sword starts out this ugly."),
             ("crystal_shard", 1, "", ""),
             ("ancient_stone", 1, "", ""),
         ]),
    dict(id="hunters_table", category="treasures", name="The Hunter's Table", line="What is left when the hunt is over.",
         whole="Nothing wasted. That was always the bargain.", rewards=(250, "wonder_owl_of_the_hunt", {"pickup_reach": 0.5}), entries=[
             ("feather", 1, "", "For arrows. It flew once, and will again."),
             ("wolf_pelt", 1, "", ""),
             ("bear_claw", 1, "", ""),
             ("spider_silk", 1, "", ""),
             ("venom_sac", 1, "", "Handle with care. Then wash the hand."),
         ]),
    dict(id="hearts_of_forest", category="treasures", name="Hearts of the Forest", line="Put them together and the room grows warm.",
         whole="Five hearts, one beat.", rewards=(600, "wonder_heart_tree", {"health": 10.0}), entries=[
             ("treant_core", 1, "", ""),
             ("primal_essence", 1, "", ""),
             ("guardians_heart", 1, "", ""),
             ("guardian_seed", 1, "", ""),
             ("forest_heart", 1, "", "The Guardian's heart. It beats for the whole wood now."),
         ]),
    # ------------------------------------------------------------ places
    dict(id="dens_and_hollows", category="places", name="Dens and Hollows", line="Every one of them has somebody at home.",
         whole="You have knocked on every door that has teeth.", rewards=(300, "wonder_hollow_house", {"experience": 0.05}), entries=[
             ("wolf_territory", 1, "", "Bones by the door, sorted by size. Wolves are tidier than people say."),
             ("forest_cave", 1, "", "The miners left in a hurry. The lamp by the gate still burns."),
             ("bear_territory", 1, "", "The honey trees are all broken on the same side."),
             ("deepdelve", 1, "", "They dug until something down there dug back."),
             ("moonfang_den", 1, "", "On clear nights the whole hill sings."),
             ("grizzly_dell", 1, "", "A quiet green dell. Ask yourself why it is quiet."),
         ]),
    dict(id="old_stones", category="places", name="The Old Stones", line="Someone built here before there were words for it.",
         whole="Six circles, and the same star above each.", rewards=(350, "wonder_star_stones", {"ranged_speed": 0.03}), entries=[
             ("ancient_ruins", 1, "", "The stair goes up to a door, and the door to the sky."),
             ("ancient_forest_shrine", 1, "", "Somebody still sweeps the steps. Nobody has met them."),
             ("serpent_stones", 1, "", "Walk round it and the serpent's head is always behind you."),
             ("fallen_spires", 1, "", "They fell inwards, all on one night, all towards the middle."),
             ("blackroot_shrine", 1, "", "The roots grew over the altar, or out of it."),
             ("adder_stones", 1, "", "Warm at midnight. The adders know."),
         ]),
    dict(id="what_the_war_left", category="places", name="What the War Left", line="Both sides won, by their own count.",
         whole="Somebody remembers all of it now. That is something.", rewards=(350, "wonder_unnamed_sword", {"defense": 3.0}), entries=[
             ("old_battlefield", 1, "", "Nothing was ever carried home from here but the news."),
             ("forsaken_hamlet", 1, "", "The tables are still laid. Robbers eat at them now."),
             ("field_of_crows", 1, "", "The crows are the great-grandchildren of the ones who feasted."),
             ("ashford", 1, "", "One night, one torch. The river was a hundred steps away."),
         ]),
    dict(id="bad_company", category="places", name="Bad Company", line="You will be offered a drink. Say no.",
         whole="They know your face. For once that is their problem.", rewards=(350, "wonder_bottled_wisps", {"coins": 0.1}), entries=[
             ("bandit_hideout", 1, "", "Three tents, one fire and nobody's real name."),
             ("witch_hollow", 1, "", "The kettle is always on. Do not ask what for."),
             ("cutthroat_camp", 1, "", "Rook sleeps a little apart from the others, with one eye open."),
             ("crones_bog", 1, "", "The lights over the water want to show you something."),
         ]),
    dict(id="heart_of_blight", category="places", name="Heart of the Blight", line="North, where the green turns wrong.",
         whole="You walked the whole wound, and the wood felt every step.", rewards=(700, "wonder_other_wood", {"execute": 0.08}), entries=[
             ("blight_gate", 1, "", "The thorns grew into a gate. A gate means somebody is expected."),
             ("wardens_rest", 1, "", "The last wardens lie here with their faces to the north."),
             ("weeping_pools", 1, "", "The water runs up, a little, when you are not looking."),
             ("hollow_giant", 1, "", "The greatest tree of the wood, and nothing inside but light."),
             ("bone_glade", 1, "", "Every animal that came to be healed."),
             ("thornheart", 1, "", "Put a hand on the ground here. It has a pulse."),
             ("withered_circle", 1, "", "Mother Elm had sisters. They stood in a ring."),
             ("guardian_hollow", 1, "", "The oath was sworn here. So was the other one."),
             ("ancient_grove", 1, "", "Behind all of it, a few trees that never heard of the blight."),
         ]),
]
