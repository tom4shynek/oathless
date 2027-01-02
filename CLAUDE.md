# OATHLESS – notes for Claude / AI collaborators

Survival RPG in a 3D forest, **Wildwood** (open world, gathering, action combat;
equipment, levels, talents, crafting and building). Realistic, moody, procedural
look: every model and texture is generated in Blender by our own scripts. PC first,
iOS later.

- Engine: **Godot 4.8**, typed GDScript, **Forward+**. The game starts in `scenes/title/title.tscn` (menu over a living bear); New Game, Continue and Load Game open `scenes/main/main_3d.tscn`:
  the 1056 × 1152 m Wildwood world (meadows, ponds, plateau, homesteads, the goblin encampment, the Corrupted Forest in the north with
  seven glades of treants, at its end the Guardian's Hollow with the boss and the Ancient Grove with its one great chest; further places: wolves, ruins, cave, shrine, bears, bandits, battlefield, witches, robbers' hamlet, serpent stones – each twice, the second mirrored under its own name, with outskirts round it), walking, gathering (axe / pickaxe, plants by
  hand with E), combat (sword, lightning wand with auto-target), 20 kinds of animals and enemies (and the rare White Stag that leaves the Enchanting Stone: dropped on a weapon in the backpack it enchants it, +1 to +9) with
  their own tempers, attacks and loot, about 750 small finds in the woods (camps, ruined cottages, rune stones, towers...), about 300 treasure chests, minimap and the full map on M (zoom with the wheel or + / −, small things show only when zoomed in), character and backpack on I, talents on K, the quest journal by its button, three active skills on Q / right mouse / R, the pause menu on Esc, eleven crafting stations (E) the player makes with the people of his camp, carries in the backpack and puts up anywhere (`Story`; without the story they stand by the homestead), the Crafting page on C (campfire and workbench by hand), storage chests, the Waystone by them (click its sign on the full map to travel home), building with the hammer (key 6): walls, floors and roofs of building materials made at the Builder's Bench, furniture made piece by piece.
  East of it, through three passages in the Boundary Rocks, lie the equally big **Gloamfields** (working name): foggy abandoned farmland, levels 16–28, 27 great places, the boss Hollow Reeve.
- This is the only version. The old 2D game and the Brightwood kit were removed;
  Brightwood is kept, unused, in `archive/brightwood/` (ignored by Godot).
- Godot binary on this machine: `/Applications/Godot.app/Contents/MacOS/Godot`
- Read `docs/GDD.md` (game design, MVP plan, AI rules – the source of truth for
  *what* to build; working title in it is WILDEROOT; written for the earlier 2D plan, the
  design still holds), `docs/Forest_Biome_Content_Bible_v5.pdf` (the content of this biome, with the quests; made by `docs/bible_src/make_bible.py`, also private: items, recipes,
  creatures and drops, chests, places, prices – look here first for any content; private, never commit it: local only, ignored by git; text with
  macOS PDFKit if no PDF tool is installed), `docs/TECHNICAL_SPEC.md` (architecture as built) and
  `docs/DEVELOPMENT_LOG.md` (what was done, known issues) before changing anything.

## Working rules (from GDD §14–15)

- The user waived GDD §14's "plan → wait for approval": just build, and explain
  the architecture in the summary afterwards. Ask first only when they request it.
- Every system testable on its own; run tests and an error check after each change.
- Don't rewrite working systems without a reason; follow the existing structure.
- No game content hardcoded in system logic – content lives in `data/` Resources
  with stable unique string IDs.
- Systems talk through signals.
- Everything in the world must match the Wildwood style (realistic, weathered, moody).
- Done = implemented, runs in Godot, no known runtime errors, tested, docs and
  `docs/DEVELOPMENT_LOG.md` updated, nothing existing broken.

## Commands (run from the project folder)

```bash
# Play (add -- --hq for MSAA + sharper shadows)
/Applications/Godot.app/Contents/MacOS/Godot --path .
# ... straight on with the last saved journey (or a new one), without the title screen; --saves=/abs/dir = another folder of saves, for trying things out
/Applications/Godot.app/Contents/MacOS/Godot --path . -- --play
# ... happenings (storm, raiders, hunt, robbed wagon) every 30 s instead of every 4-8 min: add --events=fast
# ... starting at dusk (night quests, the Lantern Man): add --night
# ... a new journey without the main story's start (every station stands, the old starting kit): add --unlock-all
# ... with things in the backpack for trying out (item ids; +N = enchanted, *N = how many): add --give=forestheart_staff,iron_sword+9,enchanting_stone*20
# ... with every look, companion and glowing thing for the house: add --all-cosmetics (use --saves= too, so that it stays out of the real journeys)
# Open the editor
/Applications/Godot.app/Contents/MacOS/Godot --path . -e
# Tests: world, walking, gathering, combat, encampment, maps (exit code 0 = all passed)
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . --script res://tools/tests/test_world3d.gd
# ... a part of them (four such runs side by side are the quickest): add -- --part=1 (2, 3, 4); some tests only: -- --only=cosmetics,quest_world (names of the `_test_` functions)
# Did a change alter the picture, and how fast is it? 128 pictures at fixed places + fingerprints of everything placed (shots,data), frame costs (cost,walk); then compare two folders
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top --resolution 1600x900 --script res://tools/perf/world_look.gd -- --out=/abs/dir --do=shots,data
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . --script res://tools/perf/look_compare.gd -- --a=/abs/before --b=/abs/after
# Re-import after adding/changing assets (also refreshes the class_name cache)
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . --import
# Screenshots of a scripted play-through, then quit (`--lazy` = creatures are made only near the player, as in the game: far less memory; without it all 8000 at once can choke the graphics card and every picture shows the loading screen)
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top -- --shots=/abs/dir
# ... some parts only: hero (he alone, close, in motion and in armour), walk, gather, fight, places, wild, maps, ui, chests, finds, craft, skills, bow, boss, grove, blight, lands, stag, enchanting, lively, lively_life, build, build_kit, quests, quests_live, map_looks, map_zoom, quest_marks, waystone, waystone_travel, ramps, map_quests, map_people (marks of people and places, story and side), foe_looks (foes standing out from the forest, its frame cost), reserves (mana and stamina), clearing_wood (felled wood, stumps dug out, a floor in their place), houses (whole from outside, open inside, shapes behind them), glade_heal, loose_looks, hares, sheep_count, bush_looks, half_kit, build_grid, enemy_levels, encampment, oaths (the whole main story played through, everybody won and placed in the camp; --story=tale_edric,tale_maud = pictures of these alone; prints STUCK where it would not go on), home_ores, mines, quest_lists, carried, mooncaps, journal, journal_variants, ui_variants (proposals of the other windows → docs/proposals/ui; --cards=map,skills_A_book for some), cards (the talk with everybody, the storage chest, the build menu), wonders (the glowing things in a house), wonders_near, settings (pause menu, the four parts of the Settings, frame cost of each quality), cosmetics (merchant, shop, wardrobe, drops in the journal), cosmetics_worn (looks on the hero, their frame cost), cosmetics_journal (the journal's Cosmetics); perf prints frame costs
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top -- --shots=/abs/dir --only=places,maps
# Forest viewer (free camera WASD/QE/wheel, screenshots, perf probes; see docs/forest_3d/README.md)
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top res://scenes/world/forest_viewer.tscn -- --shots=/abs/dir
# Kit contact sheets → docs/wildwood/ (needs a window; --groups=trees,undergrowth,rocks,wood,built,goblin,wolf,ancient,cave,shrine,rune,old,camp,giant,lore,folk,war,hex,dell,lost,boss,grove,rare,blight,mine)
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top --script res://tools/render/kit_sheet_3d.gd
# The small locations put together from their sets → docs/locations/ (needs a window; --only=forest_cave)
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top --script res://tools/render/location_sheet.gd
# Portraits with triangle counts → docs/ (needs a window; -- --sheet=creatures|minerals|plants|items|stations|weapons|armor|treasure|elites; --only=, --out=)
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top --script res://tools/render/model_sheet.gd
# Item icons from the models → assets/icons, docs/wildwood/item_icons.png (needs a window; then re-import)
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top --script res://tools/render/item_icons.gd
# Round talent pictures from the models → assets/icons/talents (needs a window; then re-import)
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top --script res://tools/render/talent_icons.gd
# The skill tree (texts, effects, places, links) from tools/talents/talent_plan.gd → data/talents/<path>.tres
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . --script res://tools/talents/build_talents.gd

# The OATHLESS lettering and emblems, buttons of the title menu (needs only Blender's Python; out=/dir only=gold) → docs/title/logo; the used ones live in assets/title
$(ls /Applications/Blender.app/Contents/Resources/*/python/bin/python3* | head -1) tools/blender/title_logo.py
$(ls /Applications/Blender.app/Contents/Resources/*/python/bin/python3* | head -1) tools/blender/title_buttons.py
# The icon of the game in the Dock and the taskbar, from the golden emblem → icon.png; then re-import
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . --script res://tools/render/app_icon.gd
# Proposals of the title menu, whole screens (needs a window; scenes in tools/render/title_scenes.gd)
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top --script res://tools/render/title_variants.gd -- --out=/abs/dir --art=/dir/with/logos --only=buttons_1_steel

# Blender generators (headless; add only=name,name to rebuild some families/models), then re-import:
# the Wildwood kit (trees, plants, rocks, logs) → assets/source_models/wildwood, ground → assets/textures/ground
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/wildwood.py -- textures models
# its built things (huts, well, fences, ruins, crates...) into the same folder
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/wildwood_build.py -- textures models
# the goblin encampment (palisade, gate, tents, long hut, tower, totems...) into the same folder
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/goblin_camp.py -- textures models
# sets for the small locations (wolf_, anc_, cave_, shrine_) into the same folder (only=wolf_,anc_gate for some)
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/locations.py
# the main story's Chapter I: the Company's banner, the shamans' war totems, the burnt farm (only=story_banner)
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/story_ch1.py
# the oaths of the camp's people, round tokens with their signs → items (then item_icons.gd, build_pieces.py, re-import)
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/oath_tokens.py
# ... Chapter II: oath stones, pages of the chronicle, the Oath (only=story_oathstone)
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/story_ch2.py
# things to find in the woods (rune_, old_, camp_, giant_) into the same folder, then bake_footprints.gd (textures = repaint canvas; only=rune_,camp_tent)
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/forest_finds.py
# the second set (lore_, folk_, war_, hex_, dell_), same folder and options
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/forest_finds2.py
# the mines (mine_: adits, carts, rails, ore crates, heaps, headframe, bloomery ...) into the same folder (only=mine_adit), then bake_footprints.gd
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/mines.py
# the Waystone by the homestead (waystone_01; `-- proposals` also builds the three other proposals, shown with the showcase's --waystone=NN)
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/waystone.py
# the third set for the bigger world (lost_: tower, stone knight, aqueduct, burnt cottage, lookout, lean-to, cistern, tomb, shrine, walls)
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/forest_finds3.py
# the sounds of the wood (birds, wind, brook, rain) → assets/audio, then re-import
$(ls /Applications/Blender.app/Contents/Resources/*/python/bin/python3* | head -1) tools/audio/ambience.py
# effects and voices: the list (docs/audio) → ElevenLabs (spends credits only with --go; the key is in .elevenlabs_key, never in git) → times of the spoken lines → menu signs by script → trimmed, levelled, cut into assets/audio/sfx and voices with data/audio/sound_bank.tres; then re-import. Raw takes: tools/audio/raw (not in git)
python3 tools/audio/sound_plan.py; python3 tools/audio/elevenlabs.py sfx --go; python3 tools/audio/elevenlabs.py voices --go; python3 tools/audio/cut_voices.py --go
P=$(ls /Applications/Blender.app/Contents/Resources/*/python/bin/python3* | head -1); $P tools/audio/signs.py; $P tools/audio/prepare.py
# a song (wav, mp3) → assets/audio/music/home.ogg (home_night = the night's), then re-import; where and when it plays = CampMusic
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/audio/song.py -- /abs/song.wav home
# hand tools → assets/source_models/tools
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/tools3d.py
# the hero without armour: the body and clothes of hero_body.py (a_wanderer) made light, skeleton and first clips from hero.py → assets/source_models/hero/wanderer.gltf (~10 min, run nothing big beside it; look=/dir = pictures of the light model, out=/dir = elsewhere). hero_sculpt.py = his body until 2026-12-29, still the measure the armour and cosmetics are made to
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/hero_game.py
# the hero's movements (walk, run, roll, cuts, spell ...) into wanderer.gltf; always after hero_game.py; frames → docs/hero/hero_moves.png
$(ls /Applications/Blender.app/Contents/Resources/*/python/bin/python3* | head -1) tools/blender/hero_moves.py
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top --script res://tools/render/hero_moves_sheet.gd
# ... cloaks in motion, frame by frame (needs a window; --only=own,forest_guardian,stag_cloak --yaw=70)
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top --script res://tools/render/cape_sheet.gd -- --out=/abs/dir
# sword, wand, coins + icons → assets/source_models/gear, assets/icons
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/combat3d.py -- preview
# wildlife and enemies, detailed originals → tools/blender/creatures.blend, pictures → docs/creatures
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/creatures.py -- blend lineup portraits
# ... and their light game versions (baked textures) → assets/source_models/creatures (only=wolf,bear for some)
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/creatures_game.py
# ... their skeletons and animations (runs after both; needs only Blender's Python) → into the same files
$(ls /Applications/Blender.app/Contents/Resources/*/python/bin/python3* | head -1) tools/blender/creatures_rig.py
# ... frame sheets of every clip → docs/creatures/anim (needs a window; -- --only=wolf)
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top --script res://tools/render/anim_sheet.gd
# outlines that big location objects block by → wildwood/footprints.json (after changing those models)
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . --script res://tools/world/bake_footprints.gd
# elite enemies, built from the parts of the common ones → the same folder (look=/dir = check pictures only)
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/elites.py
# THE SECOND BIOME, Gloamfields (working name; foggy abandoned farmland, a dark fairy tale in the forest's greens, no autumn colours; in the same world, east of the forest; list and rules in docs/gloam/GLOAM_PLAN.md). Its kit is separate: assets/source_models/gloam (materials GL_*), ground → assets/textures/ground_gloam.
# All through blend.sh (see Windy Plains below), each takes only=family,family; textures: gloam_tex.py
tools/blender/blend.sh tools/blender/gloam_wood.py
# ... the others the same way: gloam_fields (crops, wild plants), _yard, _crofts, _village (with the kirk and graves), _harvest (pumpkin farm, scarecrows, camp of the Hexed), _witches, _gather (ores, herbs, fibres, food), _items (chests, raw materials), _lairs, _threshing (boss arena), _pits (quarry, peat, clay, cellar)
# ... creatures with skeletons and clips → assets/source_models/creatures: gloam_beasts, _folk, _monsters, _boss (only=black_goat; after a change of movement only: `gloam_boss.py rig`, `gloam_monsters.py rig only=<id>`, `gloam_folk.py check` measures sliding feet)
tools/blender/blend.sh tools/blender/gloam_folk.py only=hedge_witch
# ... contact sheets → docs/gloam, scenes with the kit together (field, croft, village, kirk, pumpkins, hexed, arena, cellar, quarry, witch; --view=game = the game camera), creatures' clips in frames (gloam_beasts_sheet, _folk_sheet, _monsters_sheet, _boss_sheet; --clip=walk --n=8)
tools/blender/blend.sh tools/render/gloam_sheet.gd --only=witch_ --out=$PWD/docs/gloam --name=witches --cols=8
tools/blender/blend.sh tools/render/gloam_vista.gd --shot=witch,hexed --out=$PWD/docs/gloam
# ... its items, creatures' data, who lives where, what is gathered, chests → data/ (never edit those by hand); then icons, re-import
python3 tools/gloam/build_gloam.py
# ... photographs: the land alone (great places, gate_0 to gate_2), and the real game with its creatures and the map (--at=x,z,name --dist=26)
tools/blender/blend.sh tools/render/gloam_world.gd --out=/abs/dir --only=tithe_hold,gate_1
tools/blender/blend.sh tools/render/gloam_live.gd --out=/abs/dir --only=tithe_hold,map
# ... outlines its big objects block by
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . --script res://tools/world/bake_footprints.gd -- --kit=gloam
# A LATER BIOME, Windy Plains (a land of lakes, green to slightly blue, close to the forest; models and textures only, not in any world yet; list and rules in docs/plains/PLAINS_PLAN.md). Its kit is separate: assets/source_models/plains (materials PL_*), ground → assets/textures/ground_plains. The first, dry version lies in archive/windy_plains_v1.
# blend.sh queues Blender/Godot runs so that at most three Blenders and one Godot work at once. Each script takes only=family,family; `plains.py textures only=reed_thatch` repaints a texture
tools/blender/blend.sh tools/blender/plains_nature.py
# ... the others the same way: plains_gather (ores, herbs, fibres), _lakefolk (stilt village), _moon (ruins, wonders), _croakers (camp, reed witch), _court (Moon Court, battlefield), _drowned (sunken barrows), _mine (with the grotto), _starfall (with the boss arena), _lairs (with the titans), _items (chests, raw materials)
# ... animals, humanoids, monsters and the boss, with skeletons and clips → assets/source_models/creatures (only=croaker_raider; look=/dir = check pictures)
tools/blender/blend.sh tools/blender/plains_beasts.py; tools/blender/blend.sh tools/blender/plains_folk.py; tools/blender/blend.sh tools/blender/plains_monsters.py; tools/blender/blend.sh tools/blender/plains_boss.py
# ... contact sheets → docs/plains, and scenes with the kit together (lake, village, camp, court, ruins, star; --view=game = the game camera); both read the source files, no import needed
tools/blender/blend.sh tools/render/plains_sheet.gd --only=croak_ --out=$PWD/docs/plains --name=croakers_camp --cols=7
tools/blender/blend.sh tools/render/plains_vista.gd --shot=village,camp --out=$PWD/docs/plains
# the boss: detailed original in guardian.py, light baked game version (~10 min, then creatures_rig.py -- only=corrupted_guardian; movements in guardian_rig.py)
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/guardian_game.py
# ... his arena into the wildwood kit (then bake_footprints.gd); old trees, mooncap, forest bloom → kit, what he leaves → items (only=elder,forest_heart)
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/guardian_arena.py -- kit
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/grove.py
# the Corrupted Forest's trees, thorns, caps and the Hollow Giant → kit (then bake_footprints.gd); its treants are in elites.py
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/blight_wood.py
# minerals to mine + plants to pick → the wildwood kit
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/resources3d.py -- textures
# raw materials as they lie on the ground → assets/source_models/items (then item_icons.gd for their icons)
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/items3d.py
# crafting stations → assets/source_models/stations (only=workbench,furnace for some; textures = repaint timber and suede)
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/stations3d.py
# weapon, armor and arcane station → stations; hardwood, mooncap, forest bloom, primal essence → items
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/stations_gear.py
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/items_gear.py
# all gear in four tiers (items, weapons, sets, arrows, recipes) → data/; then re-import
python3 tools/gear/build_gear.py
# chests (Body + hinged Lid) → assets/source_models/chests; unique finds, processed materials, the menu buttons' backpack and book → items
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/treasure3d.py
# potions, meals, bandage, water, spirit essence, bear claw → items (then item_icons.gd)
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/provisions3d.py
# weapons, arrows, shields → assets/source_models/weapons (only=iron_sword,hunter_bow for some)
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/arms3d.py
# staves and wands in four tiers → weapons; the twelve sets on his new body → armor (only=<set>, to=/dir; ~2-8 min a set, two at once at most, then re-import). Their makers stay in armor3d.py, war_sets.py, druid_sets.py: never run those by themselves, they would write the old models over the new ones
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/gear_magic.py
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/hero_sets.py -- game only=iron_armor
# ... clubs, swords, daggers, bows, shields in four tiers → weapons (same options)
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/gear_arms.py
# ... one line of gear in its tiers, side by side → docs/gear (needs a window; --lines=staves,wands,clubs,swords,daggers,bows,shields,magic,heavy,light --views=front,back,close,moves)
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top --script res://tools/render/gear_tiers.gd -- --out=/abs/dir
# glowing cosmetics (masks, shoulders, cloaks, weapons; whole outfits = cosmetics_body.py, look=/dir = their check pictures) → assets/source_models/cosmetics, then re-import (only=stag_mask or a whole theme only=stag_); their photographs (needs a window; --do=cards,looks,friends --only=stag_)
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/cosmetics.py
/Applications/Godot.app/Contents/MacOS/Godot --path . --script res://tools/render/cosmetics_photos.gd -- --out=/abs/dir
# ... how each is earned, names, prices: tools/cosmetics/cosmetics_plan.py → data/cosmetics; their icons → assets/icons/cosmetics (needs a window; then re-import)
python3 tools/cosmetics/build_cosmetics.py
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top --script res://tools/render/cosmetic_icons.gd
# ... any finished pictures into one sheet
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . --script res://tools/render/photo_tiles.gd -- --out=/abs/sheet.jpg --cols=3 --width=700 /abs/a.jpg /abs/b.jpg
# building pieces: structure kit + Builder's Bench (building_kit.py), more shapes, materials and the building materials' piles (building_kit_shapes.py) and furniture, lights, decor (building_kit_furnish.py, both imported by it) → wildwood kit + stations
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/building_kit.py
# ... their items, recipes (Builder's Bench) and data/build pieces; then icons (needs a window), then build_pieces.py again and re-import
python3 tools/build/build_pieces.py
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top --script res://tools/render/build_icons.gd
# ... the Wonders, glowing things for the house given by finished collections → assets/source_models/wonders (only=owl_of_the_hunt; preview=/dir = quick pictures), then re-import, build_pieces.py, icons as above (--only=wonder_owl_of_the_hunt)
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/wonders.py
# side quests (quest_plan.py) and the main story (main_story.py), people and quests → data/npcs, data/quests; the lists → docs/quests/QUESTS.md, NPCS.md
python3 tools/quests/build_quests.py
python3 tools/quests/quest_docs.py
# ... the 18 people's models (since 2027-01-02: bodies from Meshy, clothes, faces and hair by our scripts; each person = a function in wardrobe.py; Grimble = the forest goblin): one person ~2-4 min, at most three at once on 8 GB; the finished ones are kept in ours_all/, install.py puts them into assets/source_models/npcs; then re-import and journal_art.gd for their small faces; sheet → docs/quests/npc_sheet.jpg. tools/blender/npcs.py made the old people: never into the game again
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python archive/hero_adventurer/meshy_people/ours.py -- bram /abs/out [redo of pieces: coat,face|all]   # then copy npc_bram.* and its _textures into ours_all/
python3 archive/hero_adventurer/meshy_people/install.py bram
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top --script res://tools/render/model_sheet.gd -- --sheet=npcs
# the recipe of the faces: the hero's (hero_game.py takes `FACE` = a_wanderer) and the people's (npc_faces.py); by itself it makes the five proposed heads (only=a_wanderer; look = quick, not baked)
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/hero_faces.py -- out=/abs/dir
# the tip cards (words, picture, keys) → data/tips; then re-import
python3 tools/tips/build_tips.py
# the journal's Collections: sets, texts, rewards from tools/collections/collections_plan.py → data/collections
python3 tools/collections/build_collections.py
# ... portraits of creatures, plants, treasures, faces of people → assets/journal/portraits, small (needs a window; then re-import, mipmaps on)
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top --script res://tools/render/journal_art.gd
# ... photographs of places → assets/journal/places (angles = VIEWS in showcase_journal.gd; --photo=forest_cave,ashford = only these; --look = four small ones of each into the shots' folder to choose from; then re-import, mipmaps on)
/Applications/Godot.app/Contents/MacOS/Godot --path . --always-on-top --resolution 1000x600 -- --shots=/abs/dir --only=journal_photos
# the omen crow, a companion with its own clips → creatures/crow.gltf
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/crow.py
```

## Folder layout

| Folder | Contents |
|---|---|
| `scenes/` | `title/` (the first scene), `main/` (the world), `player/`, `enemies/`, `world/` (forest viewer), `ui/` (toolbar, item slot) |
| `scripts/` | `title/` (title screen: stage, backdrop, fireflies, menu), `main/` (composition root), `world/` (terrain, scatter, settlement, harvest, fx, map data), `player/` (Player3D, gathering, targeting, tool belt), `enemies/` (Enemy3D, camps, fireball, EnemyDefinition), `camera/`, `combat/` (health, hits, weapons, lightning), `items/`, `inventory/`, `treasure/` (chests), `skills/` (active skills: belt, caster, effects), `crafting/` (stations, recipes, rules), `progression/` (stats, levels, talents, rewards), `ui/` (HUD, windows, minimap, full map) |
| `systems/` | Cross-cutting systems independent of any scene (today: `input/`, `save/`, `settings/`) |
| `data/` | Content as resources: `items/`, `weapons/`, `sets/` (armour sets), `talents/`, `enemies/`, `spawns/` (who lives where), `chests/` (loot tables), `stations/`, `recipes/`, `harvestables/`, `skills/` |
| `assets/` | `source_models/` (glTF/glb from our Blender scripts: `wildwood` kit + `catalog.json`, `hero`, `creatures` (all animals and enemies, rigged), `gear`, `tools`, `items` (drops, named by item id), `stations`, `chests`, `weapons`, `armor` (put on with `HeroOutfit`)), `textures/ground/`, `shaders/` (`world/`, `ui/`), `icons/` (item icons) |
| `tools/` | Not used at runtime: `blender/` (generators, ignored by Godot), `render/kit_sheet_3d.gd`, `tests/test_world3d.gd` |
| `docs/` | GDD, spec, development log; screenshots `forest_3d/`, kit sheets `wildwood/`, `hero/`, `goblins/` |
| `archive/` | Unused material kept for reference (Brightwood kit). Ignored by Godot (`.gdignore`) |
| `game-assets-test/` | Raw downloaded packs, local only. Ignored by Godot and git |

## Conventions

- Typed GDScript everywhere (`var x: float = 0.0`, typed loops, typed returns).
- One responsibility per script; keep scripts small. Composition happens in
  `scripts/main/main_3d.gd`, not inside gameplay scripts.
- Gameplay never reads devices directly – go through an `InputProvider`
  (`systems/input/`). New control schemes = new provider under `InputRouter`.
- Blender front is −Y = Godot +Z. Kit models are `<family>_<nn>`; `ForestScatter` finds
  families from `catalog.json`. A new kit family = a model in a generator + a rule where it
  grows (`ForestScatter`) or is built (`ForestSettlement`).
- The world is built in steps behind `LoadingScreen`: a slow new pass in `ForestScatter.run()` / `ForestWorld._ready()` gets its own `await _tell(part, words)`; without `progress` (tests) nothing waits.
- The finished world is kept in `user://world` (`ForestCache`), named by a fingerprint of its `sources()`: all of `scripts/world/` but `NOT_SOURCES`, harvestables, stations, the kit's catalog ... A new file that decides what stands where must be among them;
  a new variable of `ForestTerrain` / `ForestScatter` that is used after building belongs in its lists (`_test_kept_world` misses it otherwise). `-- --new-world` makes the world without it.
- Trees and plants have nodes only round the camera (`ForestChunks`), trunks are solid only round the player (`ForestColliders`), far creatures are only records (`EnemyBands3D.lazy`). Never keep or look for their nodes: a plant is `(name, square, index)` through `ForestScatter.instance()` / `hide_instance()` / `set_instance()`,
  an obstacle its index through `world.colliders.set_radius()`, creatures `present()` (there now), `alive_in()`, `total()`; `enemies()` makes all 2 859 and is for tests and tools.
- The world is seeded: `ForestSettlement` uses its own random stream so the shared layout
  keeps its places; don't add random draws to the shared passes without a reason.
- The world is a rectangle: x ±`WIDE`, z from `-TOP` (north) to `BOTTOM`; the first square (±`HALF`) still holds the first great places, the encampment and the homestead; their copies stand in the new land round it. The shared scatter passes cover all of it.
  Since the world doubled (2026-12-18) the forest is not kept tree for tree: what is added later should still get its own random stream (`ForestBlight`, `SpawnGroup.own_stream`, `PlaceOutskirts` per place) so that the rest does not move without a reason.
  A great place = `WorldPlaces` + `LocationLayouts` (its heart) + `PlaceOutskirts` (the ring round it); a copy names its original in `"copy"` and is mirrored with `"flip"`.
  In the Corrupted Forest (`terrain.taint(p) > 0`) live only treants (and the White Stag passing through, `SpiritStag3D`); nothing lives or grows to be gathered in the Ancient Grove.
- The Gloamfields are the eastern half (x from `ForestTerrain.WIDE` to `EAST`): `GloamTerrain` (`terrain.east`, own arrays), `GloamPlaces` (places, ponds, woods, gates), `GloamLayouts` (hearts), `GloamSiteLayouts` (small finds), `GloamLand` (planting and building), `BlightAir` (the mist).
  They are made after the forest from random streams of their own; nothing of theirs may draw from the forest's. `SIZE` and `WIDE` still mean the forest alone. Their data lie apart (`data/spawns_gloam`, `data/harvestables_gloam` = `HarvestableDefinition.GLOAM`), written by `tools/gloam/build_gloam.py`.
  Their kit's models come while the player is on the way there (`GloamLoader`). New textures must be compressed for the graphics card (import mode 2, mipmaps), and never make all creatures at once in a windowed run (`enemies()`): 8 GB machines run out of memory.
- Physics layers (3D): 1 `world`, 2 `player`, 3 `enemies`, 4 `built` (what the hammer picks).
- Saving: whoever holds something a journey must keep has `save_state() -> Dictionary` and `load_state(Dictionary)` (plain JSON values, items by id, things in the
  world by `SaveGames.spot()`, never by index) and is listed in `main_3d.gd` `_add_saver()`; something that matters calls `saver.want()`. Never let a missing or unknown entry break loading.
  The player's saves are in `user://saves`; tests and tools use their own folder (`SaveGames.folder`).
- The hero is animated by `HeroAnimator` (not by his AnimationPlayer): actions go through `Player3D.play_action()`, the legs
  go on by themselves. New movement = a clip in `hero_moves.py`. `Player3D.facing()` is where he aims, not where his legs go.
- Cloaks fly by `CapeCloth` (a net of 20 bones `cape_<row>_<column>` in the hero's skeleton, `hero.py` `cape_weights`): any piece whose part is named "cloak" is bound to it in Blender and needs nothing else. A new copy of the hero in a window asks for it with `CapeCloth.on(hero)`.
- Detailed figures become game models through `tools/blender/lighten.py` (hero, sets, people, outfits): hidden faces are cut away, stitches painted, the rest baked. Judge the result by photographs from the game.
- What moves every drawn frame (camera, effects at the hand) has `physics_interpolation_mode = OFF` and asks others for
  `get_global_transform_interpolated()`; after a teleport call `reset_physics_interpolation()`.
- Anything hittable implements `receive_hit(hit: HitInfo) -> bool`. Combat goes through
  `HealthComponent` + `HitInfo`; never subtract HP directly.
- Settings (Esc, or the title): one for all journeys, `user://settings.cfg`. A new one = a row in `GameSettings.PARTS` (the page draws itself from it) + what it does: in `GameSettings._apply` if it belongs to no scene, else in `WorldSettings`, or ask `GameSettings.on(id)` where it matters. Tests use their own file, `--shots=` always the defaults.
  Keys: `GameSettings.KEYS`; never write a key's letter into the UI, draw it with `UiStyle.draw_action()`. Every sound plays on a bus: `GameSettings.bus(GameSettings.FOREST / WEATHER / EFFECTS / SIGNS / VOICES / MUSIC)`.
- Sounds: `SoundPlayer.at(id, where)` in the world, `SoundPlayer.tell(id)` for menus and signs, `SoundPlayer.speak(npc, words, from)` for recorded lines; safe anywhere (without a player of sounds nothing happens). What a signal can tell is wired in `GameSounds` (added by main), what flies and bursts says it itself. Loudness, reach and who makes which sound: tables in `tools/audio/prepare.py`, not in scripts. Who calls at night, how often and from how far: `NightVoices.CALLS`. A new creature, station or skill needs its sound there (a test says so). The ears are the hero's, not the camera's.
- New item = `ItemDefinition` in `data/items/` (icon in `assets/icons/`). New harvestable
  = `HarvestableDefinition` in `data/harvestables/` with `families_3d`. Kind "stump" = stumps and fallen logs (worked with the axe).
  Felled trees grow again after `ForestHarvest.REGROW_DAYS`, never near what is built (`ROOM`).
- A new model of a house: add its family to `ForestScatter.HOUSES`, and its room to `HouseView.INSIDE` if one can walk in. Items live only in
  the player's `Inventory`.
- New tool or weapon = `WeaponDefinition` in `data/weapons/` (`harvest_damage` per harvestable
  `kind`, model, swing) + `ItemDefinition` with `weapon` set and `max_stack = 1`; add it to the
  player's `Tools.start_items` / `Inventory.starting_items` in `scenes/player/player_3d.tscn`.
- The tiered gear (12 sets × 5 pieces, 28 weapons, 4 shields, arrows) and its recipes are written by `tools/gear/build_gear.py`: change it there, never in the .tres. Rare = the old three sets. Renamed ids go to `ItemDefinition.RENAMED`.
- A bow (`WeaponDefinition.is_bow`) is held in the left hand and takes `ArrowDefinition` items from the backpack (`Gatherer3D.best_arrow()`).
- New thing to wear = `ItemDefinition` with `equipment` (slot, bonus, set); armour also needs its mesh in `HeroOutfit.SETS`.
- The skill tree is one web of 202 nodes written by `tools/talents/build_talents.gd`: change a talent in `talent_plan.gd` (line = kind, name, ranks, text, picture, `stat=amount`), never in `data/talents/`.
  `sleeps` instead of a bonus = the game can't do it yet (5 of them, all need the wolf companion); give it its stat when it can.
  Bonuses are `{stat: amount}` with the names in `Stats`; gameplay asks `player.stats.total()` / `scale()`, never the items or talents.
  What depends on the moment of a fight (backstab, third cut, hidden ...) lives in `Prowess` (`player.prowess`), effects of a blow travel in `HitInfo`.
  A weapon's `kind` says which attribute it goes by; armour has a `material`.
- Active skill = a SKILL talent with `skill` instead of a bonus + `data/skills/<talent id>.tres` (`SkillDefinition`: rest, mana (spells only), needs, movement, numbers) + its branch in `SkillCaster._land()`;
  blows go through `SkillCaster.deal()`, lasting effects through `Prowess.grant()`, pictures of it through `SkillFx`. Three are carried (`player.skills`, `SkillBelt`): Q, right mouse, R. E stays for picking and opening.
- A thing is on a key of the action bar or in the backpack, never in both: the bar's slots lie in the player's `Inventory` behind the backpack's (`bar_at(key)`); loop to `size()` for the backpack, to `all_size()` for everything he carries.
- New UI = the minimap's tones and serif through `UiStyle` (`draw_key`, `title`, `rule`), `WoodPanel` and `GameWindow`, but quiet:
  the bold gold frame belongs to the minimap alone; windows have a hairline edge, the action bar no panel at all.
- Enemies' strength comes from where they live: `WorldLevels` (`world.levels.level_at(p)`, bands from home + `WorldPlaces` `"level"`), `Enemy3D.level` against `EnemyDefinition.base_level`
  (`scaled_health`, `hit_damage`, `experience_for`); damage an enemy deals goes through `hit_damage()`. The level shows by its bar (`EnemyMarks3D`, colours `WorldLevels.tier`).
  What stronger places give besides their own loot: `LevelFinds` (`data/loot/level_finds.tres`, by `WorldLevels.loot_tier`), rolled by `Enemy3D.loot_roll` and `TreasureChest3D.level_find`.
- Loot an enemy may give by its level: `Enemy3D.may_drop` (rare gear from level 10, epic from 15; materials not, but those in `LATE`).
- A right click in the backpack opens `ItemMenu` (what the thing can do, Split, Discard); a new action on things = an entry in `CharacterWindow.open_menu` and `_on_menu`.
- New enemy = `EnemyDefinition` in `data/enemies/` (with its `base_level`) + a rigged model (`creatures_rig.py`), and a
  `SpawnGroup` in `data/spawns/` saying where it lives. Goblin camps: `EnemyCamps3D` in the main scene. A boss has its own scene (`scene_3d`) and its own band script (`GuardianHollow3D`).
- New chest or its loot = `ChestDefinition` in `data/chests/`; where chests stand = `WorldChests3D.SPOTS` (offset from a place or site). `refill_time = 0` = opens once in a journey; `grand` = stands exactly there.
- The maps know only what the player has seen: `ExploredMap` (`main.explored`). A new mark on the map must ask `MapView._visible()` / `_known()`; tools that need the whole map call `explored.reveal_all()`.
- New building piece = a model in `building_kit.py` / `building_kit_furnish.py` (front −Y, base at z 0, walls 3 m wide on the edge line; the grid is 1.5 m, `BuildPieceDefinition.STEP`, a piece smaller than 3 m says its `size` in `build_pieces.py`) + a line in `tools/build/build_pieces.py` (snap kind, tab, and a recipe, or for a shape of a house its building material and cost); never edit `data/build/`. A new building material = a line in `MATERIALS` there + its pile in `gen_block` (`building_kit_shapes.py`) + `BuildIcons.BLOCKS`. Snap rules live in `BuildSnap`, what a placed piece is in `BaseBuilder`. Physics layer 4 (value 8) = built pieces.
- Side quests (`docs/quests/`): change people and quests in `tools/quests/quest_plan.py`, never in `data/npcs/` or `data/quests/`; a new look = a function in `archive/hero_adventurer/meshy_people/wardrobe.py` (one mesh `Body` with the face in it, `Prop` = what they hold).
  `QuestLog` keeps the state and hears what happens (`killed`, `talked`, `touched`, `reached`, `built`, `crafted`, `refresh`); `QuestWorld3D` (`main.quests`) puts it in the world (givers, quest things, talks, rewards) and the game feeds it through its `on_*` functions; UI: `DialogueWindow` (the game camera stays), `QuestTracker`, `QuestJournal` (no key, a button in `MenuButtons`), `MapView.quest_pins`, the sign over a head `QuestMarker3D` (shapes in `quest_mark.gdshader`).
  The map's look and what shows at which zoom = `MapLook` (`DEFAULT`). On the full map a tracked quest's goal is a gold zone with its number on a gold coin, the same as in the tracker (`MapView._goal`, `quest_badge`, `GOAL_ZONE` m;
  pins from `QuestWorld3D.pins()` are `[where, kind, title, line, number]`), and pointing at a sign shows a dark tooltip (`MapView.tips`: whatever draws a sign calls `_hit()` with its name and words).
  The legend is short, in groups (`WorldMap._fill_legend`): a new kind of sign gets a line there only if hovering it is not enough.
  Gather steps that follow one another are worked on together (`QuestLog.step_span`: shown, counted and pinned at once); ore asked for points to its mine (`ORE_MINES` in `build_quests.py`).
  A new kind of step = a branch in `QuestLog` + who tells it in `QuestWorld3D`. A side quest asking for things made at a station waits for it (`QuestDefinition.stations`, worked out by `build_quests.py`, which also raises its level). Day and night: `WorldClock` (`main.clock`; `break_day()` = a smooth dawn now, after `tale_stone`).
- Windows in the journal's style: a `BookPage` paints, `LiveStage` shows a person (`show_person`) or a thing (`show_thing`, `still` = drawn only after a change) in 3D. Done so: journal, `DialogueWindow`, `StorageWindow` (a chest's name = `rec["title"]`), `BuildMenu` (a shelf at the foot; `main_3d._settle_hud()` hides the action bar under it). Proposals of the rest: `docs/proposals/ui/`.
- The journal (`QuestJournal`) has four parts, `JournalQuests`, `JournalCollections`, `JournalCosmetics` (the looks by theme, live figures in a `LiveStage` that sleeps when not seen) and `JournalTips` (the tip cards shown so far), each a `BookPage`: painted by hand in `_paint()`, what can be clicked or pointed at = `spot(rect, do, tell)`.
  A new thing a quest step asks for needs its great picture too: run `journal_art.gd -- --only=<item or model id>` (else its small icon is shown).
  Collections: change sets in `tools/collections/collections_plan.py`, never in `data/collections/`. A new creature, treasure, plant or place worth collecting = an entry there + its picture (`journal_art.gd`, or a view in `ShowcaseJournal.VIEWS`); a set must have its reward (a thing for the home, a stat). A renamed entry id loses its count.
- What the game tells the player: an event = the great announcement (`Announcer`: short, never an instruction, never a key); how a thing works = a tip card at the left (`TipCard`), each once in a journey.
  A card = a line in `tools/tips/build_tips.py` → `data/tips` + in `TipWatch.wire()` when it is called for (`calls`), what puts it away (`tips.know(id)`), and what shows an older journey knows it already (`knows`). The rules (one at a time, never over an announcement, a window or in a fight) are in `Tips`; screenshots (`--shots=`) run without them. `Story.swore` = "X stands by you", `Story.taught` = "New recipe" (not for what is made by hand).
  Never a pile of announcements: they wait while somebody talks (`Announcer.hush`), `minor` ones (Quest Complete, The story goes on, Discovered) are left out when more than two wait; a quest handed over in a talk has no "Quest Complete", and "The story goes on" is not said when the same person goes on.
- Cosmetics (`scripts/cosmetics/`): change them in `cosmetics_plan.py`, never in `data/cosmetics/`. A look has no stats and is never an item: `player.wardrobe.give(id)` owns it, `wear(id)` puts it on, `look_of(slot)` is asked by `HeroOutfit` / `Gatherer3D`.
  A theme is earned by felling its foes (`FOES` in the plan, source `fell`: the n-th fall gives the piece, a boss the next one at once), counted by `CosmeticFinds` in `Wardrobe.felled`; the single things (Curiosities) are sold by Silas (source `shop`); a companion comes with its whole theme. No chances, no quests. A new way to earn = a `source` in the plan + its branch there (and in `JournalCosmetics.progress` / `way_to`). Renamed ids are lost from saves. Themes, their place and line = `THEMES` in the plan → `data/cosmetic_themes/`. Glowcap, Nightbloom, Luna Moth and Foxfire were taken out (`archive/cosmetics/`, `SHELVED`), so were the dyes (colours of light).
  A whole outfit (slot `body`, `cosmetics_body.py`) covers his clothes and all armour but the headgear (`CosmeticLook.dress`); it belongs to its theme like any other piece, so its companion waits for it too.
- The Wonders (`BuildPieceDefinition.collection`, tab "Wonders"): one glowing thing for the house for each collection, given with its reward, never made. Model = `tools/blender/wonders.py` (own `scene`, not the kit), words and light = `WONDERS` in `build_pieces.py`, the reward = `collections_plan.py`. Their lights are short (about 4 m): overlapping lights are what costs. `CosmeticLook.enchant()` gives the mesh its spirit parts. A new collection needs one (a test asks for it).
- The wandering merchant: `trades=True` in `quest_plan.py`; he is nowhere (`QuestWorld3D.away`) till `MerchantRounds` brings him along a road near the player, as the White Stag comes, about once in a quarter of an hour, not before `tale_stone` is done; `MerchantStall` holds the day's goods, `ShopWindow` sells.
- The main story (since 2026-12-30, "the quest rework"; older than that the Content Bible's ch. 19): 15 quests `tale_*` in `tools/quests/main_story.py` (its head lists every extra a step may have), `main=True` = blue signs everywhere (`QuestMarker3D.main`, `MapView` pins' 6th field, `quest_badge(..., story)`, the journal's "Main story" group).
  Rules: each is a small adventure that ends with somebody new in the camp; none asks to gather, build or make things (tested) but the station of who was won (`("station", id, {"with": person})`, after "settle"; Bram: the workbench, by hand, a quest of its own, handed in to him; the weapon station is not asked for, it needs ingots). What is hard to come by for it the person brings (`gives` of "settle"). Made and in the backpack, the step reads "Put up the ..." (`QuestDefinition.to_put_up`). People wait a real walk from home, with no foes stronger than the quest on the way.
  Prologue (Bram, his bench `tale_bench`, then Joan the builder: hammer and Builder's Bench) → Edric, Maud and Tor in any order → Grimble, the chief → Chapter II in one line: Aldous, Wren, Ingrith, Cuthbert, the Lantern Man, Rook, Aldous's Shame. III and IV are not built.
- The oaths: a person with `oath=` in `quest_plan.py` (`NpcDefinition.of_camp()`, eleven) is nowhere (`QuestWorld3D.stand_of` = []) until a quest's `people` puts them somewhere; helped, they give `oath_<id>` (a step's "gives" or a choice), `Story.swear()`.
  The token is a piece of `BaseBuilder` (`BuildPieceDefinition.npc`): put up from the backpack like any other, the person stands there at once and for good; Talk / Craft on E; the hammer takes them down like any piece (X), the token is back in the backpack. Bram has no token to put down: `stays` of `tale_stone` (`QuestWorld3D.stand_here`). `Story._keep_tokens()` gives a lost one back. Side quests of theirs wait till they live in the camp.
  Craft = the Crafting window at `data/crafting/npc_<id>.tres`; which stations are made with whom = `teaches=` in `quest_plan.py`; a recipe whose first station is `npc_*` is made only there while the story is on (`Story.offers`), at the Workbench without it.
- In the story quests end by themselves (`QuestLog.ends_by_itself`) but those with a choice, a receiver or things to hand over; the giver's `done` lines are said at the next talk (`unsaid`). `auto=True` = it begins by itself. `chain="a+b"` = after both. `QuestLog.leads()` = the next ones still to be taken, shown in the tracker, journal and on the maps.
  `Story` also holds the empty start (`begin()`), `BY_HAND` = campfire and workbench, raids ("raid" steps; they come only when he is near; `beset` = they are there before him, round somebody they go for: `Story._beset`, `Enemy3D.beset`). Off = everybody at home, every station known (journeys from before the story, tests, showcase, `--unlock-all`).
  A story renamed or merged: old journeys are brought over by `QuestLog.OLD_STORY` / `_renewed` and `QuestWorld3D.adopt()` (whom he helped then has sworn).
  Things: extras of a step `at` / `yaw`, `stays` (`left` = as what), `early`, `flames`, `till_night` (`NightRest`), `burns`; in a quest `reads`, `visions` (`CompanyVision`), `dressing`. Spots of the story that are no place = `QuestDefinition.SPOTS`; `by_<person>` = beside their place in the camp.
  A gather step for the Enchanting Stone at a place calls the White Stag there (`SpiritStag3D.called`). A ghost stands by day too while a main quest needs him (`QuestWorld3D._ghost_wanted`).
  What an enemy drops counts as "found, not made" in `build_quests.py`: a made thing (potion, ingot) in an enemy's loot changes which quests wait for a station.
  A quest thing whose place starts with `encampment_` stands towards the encampment's middle; model `"-"` = nothing put there, the step is done at what stands (the Waystone, which takes the hero home only once `tale_chief` is done: `WaystoneTravel.allowed`).
  Steps with the same `"group"` are open at once (`any_order=True` = the whole quest; `QuestLog.open_steps`, `QuestWorld3D._together`); `shares="other_quest"` = a foe felled for that quest counts here too.
- Under what a recipe misses stands where it is to be had: `ItemSources` (read from the data; better words = `KNOWN`, `MINES`).
- The Waystone: model `StationYard.WAYSTONE` (placed by `_waystone()` beside the cottage, `sites["waystone"]`), its sign on the map `MapView.waystone_icon`, the click `WorldMap.travel_home`, the journey `WaystoneTravel` (`main.waystone`: gather, the mist eye of `waystone_veil.gdshader`, arrive; a blow breaks it).
- The plateau by the village is climbed by two ramps, `ForestTerrain.RAMPS` (height and `plateau_mask` through `_with_ramp`, no rim rocks where `ramp_weight` > 0), with paths up them in `WorldPlaces.RAMP_PATHS` (last in `paths()`, so the other paths keep their places).
- New recipe = `RecipeDefinition` in `data/recipes/` (its window, filters and test follow by themselves). New station = `StationDefinition` in
  `data/stations/` + its spot in `StationYard.SPOTS` (where it stands without the story) + `STATIONS` in `build_pieces.py` (its item, recipe and piece; cost = `build_cost`).
- Stations and chests are pieces of `BaseBuilder` (`BuildPieceDefinition.station` / `storage`): placed, turned, taken down and saved like any other; a rec has `"station"` (CraftingStation3D) or `"store"` (Inventory).
  From the backpack (Build in the menu) or the bar `BuildMode.start(item)` places one thing without the hammer. Free pieces turn by 15° (R / Q) and by 1° (Shift + wheel).
  `BaseBuilder.knows_stations` = false after loading a journey from before this: `main_3d.gd` then stands its stations in the yard once.
  The Crafting page = `CraftingWindow` opened at `data/crafting/hand.tres`; a new thing made by hand = a recipe with station `"hand"`. The chest's window = `StorageWindow`, moving things = `Inventory.hand_over()`; a chest is taken down only empty.
- A gatherable added after the forest was laid out gets `own_stream = true` (placed by `ForestScatter._own_streams`, its home patches too), so nothing else moves.
- More of an old gatherable that proved too rare = a line in `ForestScatter.MORE` (wild patches, patches near home), placed after everything.
- Things lying about near the player twinkle (`LooseGlints`, every harvestable of kind `loose`); what the Prologue needs also lies round the homestead (`home_patches`).
- A place added after the world was laid out gets `"late": true` in `WorldPlaces` (the three mines): the terrain leaves it out, `ForestLocations.build_late()` levels and builds it after everything, and only `WorldPlaces.at(..., true)` sees it, so nothing else moves.
- A clearing in the finished forest = a line in `ForestScatter.OPENED`: what grew there is taken away at the very end, nothing else moves (a new `keep_clear` before the trees would shift all of them).
- A leader who is there only once in a great place: `SpawnGroup.alone = true`.
- New plant or ore = `HarvestableDefinition` (kind `plant` / `loose` = by hand, `rock` = pickaxe) + a rule
  where it grows in `ForestScatter`. New place = `WorldPlaces` + `LocationLayouts`.
- A brook = an entry in `ForestStreams.STREAMS` (from a hill or a pond, points downhill); everything that stands somewhere asks `terrain.brook_dist(p)` to keep out of them. A landmark = `WorldPlaces.LANDMARKS`. A kind of wood = `WorldPlaces.WOODS` + its rules in `ForestScatter` (density, `tree_for`, `_bush_for`).
- Animals that wander = `SpawnGroup.roam` (m/s); a band that comes for a while (events) = `WildSpawns3D.add_travellers()`. A new happening = a branch in `WorldEvents.start()`; happenings are not saved.
- New kind of small find = an entry in `WildSiteLayouts.FIRST` or `WildSiteLayouts2.SITES`, then `bake_footprints.gd` if its models are new; `ForestWildSites` finds it room.
- Node-typed exports set in a `.tscn` need `node_paths=PackedStringArray("prop")` in the node header.
- Keep `test_world3d.gd` green; extend it when adding systems it can check.
- Do not implement systems outside the current sprint's scope.
- Update `docs/DEVELOPMENT_LOG.md` at the end of every sprint.
