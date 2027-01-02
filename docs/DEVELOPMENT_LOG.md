# OATHLESS – Development Log


## 2027-01-02 – The wandering merchant wanders

- Silas Wick no more stands at a stop a day (often the homestead): he comes along a road 45–80 m from the player now and then, as the White Stag does (`MerchantRounds`): about once in a quarter of an hour, for four minutes or as long as somebody is near. He walks along the road, stops for who comes to him, and goes only unseen. Never into a great place, near the homestead, a goblin camp or anything the player built; in both lands; not before Bram's wolves.
- His wares still change every day. `stops` are gone from the people's data.


## 2027-01-02 – New people (branch `new-questing`)

- All 18 people have new models: bodies and proportions from Meshy (made from our own pictures, `archive/hero_adventurer/meshy_people/`), on them clothes made the way of our sets, calmer faces and hair of our locks (`ours.py`, `wardrobe.py`). Each keeps an outfit of their own. Grimble stays the forest goblin he was, like the other goblins.
- One mesh `Body` (head and all) and `Prop` instead of eight parts: 205 drawn parts of everybody together → 82, triangles 881 000 → 931 000 (42 000–69 000 a person). Same clips (idle, talk, walk, wave), 19 bones.
- `install.py` puts them into `assets/source_models/npcs`; pictures used by several are kept once in `npc_shared`, all compressed for the graphics card.
- New small faces in the journal; `journal_art.gd` photographs people without what they hold, so nobody needs a cut-out of their own.
- The Lantern Man: only his nearest surface is seen (`NpcActor3D.make_ghostly`, an unseen first pass), not all his clothes through each other, and his face can be read in the dark. In a talk a tall hat fits into the picture (`LiveStage.HAT`).
- Measured: all 18 drawn at once 15.6 ms on the graphics card of the M1, as before (15.7), the processor's part 1.7 → 1.0 ms; pictures 307 → 249 MB.
- `tools/blender/npcs.py` made the people before these (in git until 9c679a7b); it writes only where `out=` says now.


## 2026-12-31 – The hitch every half a second is gone (branch `new-questing`)

- Since the quest rework the game stood still for about 160 ms twice a second: `QuestWorld3D` looks where the camp's people are to stand, and `free_spot` went through all 151 000 obstacles of the world for every place it tried. It now looks only at the 8 m squares round it (`_is_free`) and finds the very same places.
- Measured on the M1 with a journey of today: that work 162 → 1.1 ms; standing still the slowest frame 190 → 42 ms, the usual one stays 31 ms.
- Anything that runs on a timer must not walk through `scatter.obstacles`. Tests: `_check_free_spots`.


## 2026-12-30 – The quest rework: oaths (branch `new-questing`)

- The main story is written anew: 14 quests instead of 31 (`tools/quests/main_story.py`). Each is a small adventure that ends with somebody new in the camp; nobody asks to gather, build or make things any more, and quests end by themselves.
- Oaths: whoever is helped gives a token (`oath_*`, models `oath_tokens.py`), put up like any piece; the person stands there at once and for good, and can be moved. Eleven people: Bram, Joan, Edric, Maud, Tor, Grimble, Aldous, Wren, Ingrith, Cuthbert, Rook.
- E on somebody in the camp: Talk (a story, whom to see next), Craft (the stations they teach). Bram: chest; Joan: hammer and Builder's Bench; Edric: tanning rack and Armor Station (from about level 4); Tor: furnace, weapon station; Maud: cooking station (stone instead of the iron ingot); Wren: alchemy table; Ingrith: enchanting table.
- Joan Thatcher, the builder (new person, `npc_joan`): between Bram and Edric. She sits on her half-built house (`story_frame`, 100 m north-east, level 2), boars took her ladder (`story_ladder`). A person's place in a quest may have a height (`people`, fifth number).
- New places of the story (`QuestDefinition.SPOTS`): the waking stone 50 m from the camp, Edric's camp 99 m and his trap 160 m, Maud's field 161 m, the Copper Mine 183 m on foot, no foe over the quest's level on the way.
- New: waves with cries, stacks that burn till put out, a riddle that begins anew, somebody poisoned to be led out in time, a camp that gathers round a fire, the Goblin Foreman.
- Recipes say where what is missing is to be had (`ItemSources`).
- After the second play test: the five wolves are all over Bram before the player gets there (two at a time turn on him), the quest is handed in to Bram, who gives something and at once asks for a bench (`tale_bench`, the 15th main quest); once only a station or a place in the camp is missing, the giver says that. Five proposals of a hint for the key C: `docs/proposals/ui/crafting_hint.jpg`.
- Tip cards: 17 of them (first steps, the camp, out in the wood) at the left of the screen, each once, gone when the thing is done, to be read again in the journal (its fourth part, Tips), switched off in Settings › Game. The great announcements tell events only, without instructions; new is "Bram stands by you". The list of keys no longer opens by itself while the cards are on (H still shows it).
- After the third play test: no more piles of announcements (after Bram there were six in a row, 24 s; now Level 2 and Quest Accepted). They wait for a talk to end and small ones give way (`Announcer.hush`, `minor`). "New recipe" is now also said when somebody who swore teaches their stations.
- The First Bench is handed in to Bram, who then goes on to Joan. In a new journey the full map opens near (`WorldMap.FIRST`, 180 m), then as the player leaves it.
- Places found are not announced before the first talk with Bram is over (`Announcer.no_places`; they count, with their XP). The night he wakes up in gives way to the day once the wolves' quest is handed in, smoothly in 40 s (`WorldClock.break_day`).
- The icon of the game (Dock, taskbar) is the golden OT emblem (`tools/render/app_icon.gd`), no more the little tree.
- After the first play test: Bram simply stays where he stands (no token to put down); people are moved with the Building Hammer like any piece, not through the talk.
- Added the same day: after somebody moves in, the quest asks for their station to be made and put up (Bram: workbench, Joan: Builder's Bench, Edric: tanning rack and Armor Station, Maud: Cooking Station, Tor: furnace, Wren: Alchemy Table, Ingrith: Enchanting Table). They bring what is hard to find for it. Still nothing else to gather or make; the weapon station (iron ingots) is up to the player.
- Old journeys: what was done then counts for the new quests, the helpers' tokens are in the backpack.
- Simpler than the proposal: Chapter II reuses the graves, the visions and the stag. Aldous's bounties, Cuthbert's marks on the map, Grimble's trades and Rook's stashes are not built. New words have no voices yet. The private Content Bible still describes the old story.
- Showcase part `oaths` plays the whole story through; the old parts of the Prologue and the chapters are gone.


## 2026-12-29 – Flying cloaks, sets and people on the new body, six outfits

- Cloaks: `CapeCloth` moves a net of 20 bones (`cape_<row>_<column>`) as cloth: they fly behind him at a run, swing in a turn and settle; a heel that flies up takes the cloth along (`KICKS`). All of them: his own, those of the sets, the cosmetic ones, also in the windows.
- The 12 sets are made anew for the new body with more detail (`hero_sets.py -- game`): folds, stitches, rivets, welted boots. 34 000–55 000 triangles a set, no piece over 26 000, 3072 textures, compressed for the graphics card.
- The 17 people have a real build and layered clothes (`npcs.py` rewritten, `npc_body.py`); faces stayed. Edric wears the ranger's outfit, Rook the mercenary's, Tor the northman's.
- New place of the wardrobe, `body`: whole outfits for Ghost Stag, Moon Wolf, Verdant King, Blight Thorn, Raven Omen and the Widow (`cosmetics_body.py`). Looks only, over any armour but the headgear, earned by foes felled like the rest; a companion now waits for the outfit too (who has it keeps it).
- `lighten.py`: the one way from a detailed figure to a light one, shared by the hero, sets, people and outfits. Gowns, aprons and shawls keep only their outer side (`outer`), else the two sides come through each other; fur is thinned (`fur`).
- Refreshed from the new models: icons of all armour, the people's small faces in the journal. `cosmetics_photos.gd` photographs imported models as the game has them (read raw, bones went by number and masks hung at his waist).


## 2026-12-29 – The hero's new body: the Wanderer

- The hero without armour has an anatomical build (chest, narrow waist, calves; arms close to the body) and new clothes: linen shirt, fitted quilted vest with buckles, bracers, pouches, fur and the red cloak, strapped boots. Shape in `tools/blender/hero_body.py` (`a_wanderer`), the game's model from the new `tools/blender/hero_game.py`; the head is the same.
- Made light without losing the look: faces under other layers are cut away, stitches are only painted, everything is baked into one 4096 texture set (before 2048). 95 900 triangles with head and fur (before 65 400), 657 000 in the detailed model.
- Same bones, pieces and clips, so code, armour and cosmetics are untouched. He stands at ease (`hero_body.ease`), arms hang closer when he walks and runs (`hero_moves.py`). `hero_sculpt.py` no longer exports a hero; it stays the measure the armour and cosmetics are made to.
- Showcase part `hero`, photographs in `docs/hero/game`. With both lands, `--shots=` needs about 10 GB because it wakes all 8 251 creatures; `--lazy` leaves them asleep as in the real game.


## 2026-12-28 – The action bar has its own places

- What lies on a key is no longer in the backpack as well: the player's `Inventory` has ten slots behind the backpack's sixty (`bar_count`, `bar_at(key)`, `all_size()`; `size()` stays the backpack). `ToolBelt.slots` only reads them. Counting, crafting, eating and enchanting go through all of them.
- A new weapon, tool or food still takes a free key by itself. Food that ran out on a key fills up from the backpack. Of several same weapons the least enchanted is used up first. What can't be used on a key can't get there.
- A weapon taken off the bar goes to the backpack, the hand takes the next one (never the hammer by itself). A chest is filled from the backpack only, like with armour.
- Saves: `inventory` has a `bar`; in older journeys the things that the keys named move onto them at loading (`ToolBelt.load_state`).
- The hero's bars in softer colours (`PlayerFrame.RED`, `BLUE`, `GREEN`): number 1 of the five in `docs/proposals/ui/bars_tones.jpg`.


## 2026-12-27 – Houses open only from inside

- What stands between the camera and the hero still fades in a tube round him (trees, rocks, ruins, gates, towers, tents), but houses don't: `ForestScatter.HOUSES` and the player's own walls and roofs (`HOUSE_PIECES`) have their own shaders (`surface_house`, `foliage_house`).
- `HouseView` finds the house he is in – one he built (`BaseBuilder.house_at`: roofs that touch) or a room of the world's (`HouseView.INSIDE`: goblin longhouse, three barns, byre, open shed, the thorpe house with a passage) – and melts its roof away in 0.28 s; the tube then works for its walls. Only that house opens, no longer every roof within 20 m. A house without a roof yet, and any while the hammer is in hand, is see-through round him as before.
- Behind a house the hero shows as a pale shape and the foes who know of him (or are the target) as red ones: `behind_house.gdshader` (stencil mark of houses + depth), put on by `StandOut3D` only while a house is near.
- Showcase part `houses`, test `_test_houses`.


## 2026-12-27 – Stumps, regrowing trees, cheaper building

- The stump of a felled tree is a target of its own in `ForestHarvest` (kind "stump", `data/harvestables/tree_stump.tres`): 1–2 wood, then the ground is free to build on. The wood's own stumps and fallen logs (`fallen_log.tres`) can be cleared too. BuildSnap says "Dig out the stump first".
- A felled tree is back after `REGROW_DAYS` (2 days of the WorldClock) once the player is more than 45 m away, stump or no stump. If anything built stands within `ROOM` (6 m) then, it never comes back. Saved as `felled` (key: day, stump out); trees of older journeys count from the first loading. Rocks, ores and plants still do not grow again.
- Shapes cost half the blocks (`SHARE` in `tools/build/build_pieces.py`): a wall 6, a floor 4, a roof 5, a fence 2. Good Fences asks for 16 blocks instead of 24.
- Showcase part `clearing_wood`, test `_test_regrowth`.


## 2026-12-27 – Mana and stamina

- `Reserve` (RefCounted): something the hero spends and that comes back. `player.mana` (100, full again in 25 s) and `player.stamina` (100, 0.6 s of rest, then full in 3.4 s). Both are full after loading and after a fall.
- A dodge roll takes 25 stamina (`Player3D.roll_cost`). A spell takes mana (`SkillDefinition.mana`, 20 to 45); the skills of warrior and hunter and the plain bolts of wand and staff take none. A spell broken off gives its mana back.
- A point of Intelligence adds 3 mana, a point of Vitality 3 stamina (`PlayerStats.PER_POINT`).
- The hero's frame holds three bars in the action bar's quiet style (`PlayerFrame`); one that is short flashes. Forged gold was tried and dropped: too loud beside the action bar. Spells show their price on the skill bar and turn blue-dark without mana. Nine proposals in `docs/proposals/ui/mana_round_*.jpg`.
- Showcase part `reserves`.

## 2026-12-27 – The foes stand out from the forest

- A fine red edge round a foe and its health bar with the level, from the moment it knows of the hero until it gives up (`StandOut3D.edge`, one shared material). Unaware foes look as they always did. The target keeps its gold outline; only elites have a name over them. Spirits and the bosses have no edge.
- `StandOut3D` also holds a soft lamp that shines only on the hero, weaker at night.
- Tried and dropped: a lamp of their own for the foes. They read well but looked artificial.
- Showcase part `foe_looks`.

## 2026-12-27 – The maps tell a person from a place, the story from side quests

- A tracked quest that leads to one person (talk, hand in, whom to take the next one from) has a single pin with the quest's number on them; the big zone stays for what is done somewhere round a place. One person has one mark, not the pin and a "?" over each other.
- A finished quest shows whom to return to, also from afar; before, its mark vanished from the minimap's rim.
- The minimap's pointers are bigger, clear blue for the main story and gold for side quests; two the same way stand side by side.
- Showcase part `map_people`; `--lazy` for showcase runs (creatures only near the player, as in the game).

## 2026-12-27 – The Gloamfields stand in the world, east of the forest

- **As big as the forest**: 1056 × 1152 m, joined to its eastern side (x 528 to 1584; the world is now 2112 m wide). Levels rise eastwards from 16 to 28 at the boss.
- **The border** is ragged: the Boundary Rocks wind along it, the mist and the other ground creep over it unevenly. Only three ways lead through (z about −135, 45 and 325; a test walks the whole line).
- **27 great places** (farms, villages, pumpkin fields, camps of the Hexed, mills, kirks, witches, scarecrow fields, pits, lairs, the boss), at least twice as big as the forest's, 40 and more foes in each but the boss's, with scenes round them; roads, fields with crops and hedges, 13 ponds, brooks, woods of several kinds.
- **774 small finds, 1569 bands with 5600 creatures of 21 kinds, 441 chests** (the forest: 754, 936 with 2651, 299). 32 new things to gather, the forest's ores there too; 44 new items with icons.
- **The boss**: the Hollow Reeve on the Threshing Floor (cuts, slam, roots, whirl, calls his people).
- Both maps show the new land; an old journey keeps what it has explored. Raiders, hunts and the robbed wagon stay in the forest.
- **The forest is the same**: the new land is built after it, from random streams of its own. Compared thing by thing with the last commit: of 1.35 million only about 1330 differ, all on the three paths trodden to the passages; creatures and chests are the same; 120 pictures differ by at most 0.08 % of pixels.
- **Speed and memory**: textures of the new kit are compressed for the graphics card; creatures ask only those close by when they push each other aside; in the Gloamfields those left more than 150 m behind become records again; saving asks how many of a band live instead of counting everybody. Measured on the 8 GB M1: 4.3 to 4.9 GB (the forest alone 3.4 to 3.7), mostly 30 to 45 fps in the new land, less right after a jump.
- `world_look.gd` made every creature at once for its fingerprints and took over 10 GB; it now reads the records.
- The new creatures borrow the forest's sounds at another pitch.
- Tests: 615 passed, 0 failed.
- Known: no recipes, quests, collections or gear from the new materials yet; a new world takes about 80 s to make (once, then it is kept); the name is a working one.

## 2026-12-27 – Gloamfields: all models and textures of the new second biome

- **Only the assets**; no world, no enemy data, no icons, no sounds, no footprints yet. The forest's and the lakes' kits were not touched. The name is a working one.
- **The look**: a dark fairy tale in fog: abandoned farms and fields, small woods, pumpkin farms, scarecrows, possessed peasants and witches, in the forest's greens; no autumn colours. It comes between the forest and the lakes, so it is only a little stranger than the forest, and its raw materials are plain (lead, bog iron, salt, clay, peat, flax, hemp, barley ...).
- **779 models** in 317 families in their own kit `assets/source_models/gloam`: 123 woods and rocks, 143 crops and wild plants, 104 farmyard and crofts, 70 village, kirk and graves, 69 pumpkin farm, scarecrows and the camp of the Hexed, 61 witches, 69 to gather, 83 lairs and the boss arena, 57 quarry, peat, clay and cellar. 12 ground textures.
- **22 creatures** with skeletons and clips: 10 beasts, 6 folk (three Hexed, two witches, the shroud walker), 5 monsters and the boss, the Hollow Reeve (14 clips). 5 chests, 42 raw materials.
- Generators `tools/blender/gloam*.py`, pictures in `docs/gloam`.
- Checked on a temporary copy of the project: imports without errors, all new models load with materials and clips, tests 602 passed, 0 failed.
- For whoever wires the creatures: move them at the speeds their clips were made for (m/s, walk / run): hexed_farmer 0.39 / 2.24, hexed_reaper 0.43 / 2.12, hexed_miller 0.41 / 1.72, hedge_witch 0.46 / 2.22, witch_matron 0.38 / 1.99, shroud_walker 0.49 / 2.45, field_scarecrow 0.57 / 2.81, harvest_effigy 0.73 / 2.29, pumpkin_head 0.80 / 3.14, gourd_crawler 0.73 / 2.67, mandrake 0.29 / 1.21, hollow_reeve 1.19 / 3.30.
  `field_scarecrow` hangs in `lurk` until `wake`. The Reeve's blows land at: attack 1.00 s, backhand 0.95, whirl 1.17, slam 1.18, roots 1.10, summon 1.62, phase 2.27; roots, dust and summoned foes are the game's effects.
- Known: seen straight from the front the depth of the pumpkin head's eyes stays dark (it glows from the game camera; a small light at the head would help); the reaper's eyes are faint from 12 m; the chests have 7 to 12 materials; `croft_house_02` has 9 300 triangles; the glowing materials (`glow_*`) must be told to the game's material list; big models need `bake_footprints`; open graves are painted, not dug.

## 2026-12-27 – Windy Plains: all models and textures of a later biome

- **Only the assets**; there is no plains world, no enemy data, no icons, no sounds and no footprints yet. The forest and its kit were not touched.
- **The look**: lakes, streams, flowers and quiet magic, green to slightly blue, close to our forest (style C of the variants in `docs/plains/variants`). No yellow grass. The first version, a dry steppe, was rejected and lies in `archive/windy_plains_v1`.
- **792 models** in their own kit `assets/source_models/plains` (the forest kit has 819, of which its world uses 597): 334 of nature, 63 ores, herbs and fibres, the Lakefolk's stilt village, the Moon People's ruins and wonders, the Croakers' camp and the reed witch, the Moon Court and a battlefield, drowned barrows, a mine and a crystal grotto, the Starfall, the boss arena, lairs and the bones of titans.
- **22 creatures** with skeletons and clips (the forest has 21): 8 animals, 7 humanoids, 6 monsters and the boss, the Mere Wyrm. 5 chests and 46 raw materials.
- Generators `tools/blender/plains*.py`, run through `blend.sh`; pictures in `docs/plains` (sheets, and scenes from `plains_vista.gd`).
- Known: mine adits and rock faces have plain backs (put them into slopes); the skirts of the drowned mounds must be sunk; big lairs and titans need `bake_footprints`; the camp fire's flames are simple (use the game's effect); `croaker_seer` has 31 000 triangles, the lady's gown keeps its bell shape when she lies dead.
- For whoever wires the creatures: move them at the speeds their clips were made for (Mere Wyrm walk 0.86, run 3.78 m/s; its feet do not slide then). The wyrm's `dive` ends and `rise` begins about 13 m below ground. `sky_heron` is raised and lowered by the game in `take_off` / `land`. `water_wisp.gltf.import` gives the wisp its water material: keep it.
- Checked on a temporary copy of the project: everything imports without errors, all 955 models of the four folders load, tests 602 passed, 0 failed.
- The lakes will come later in the game: another biome is to be placed between the forest and them (decided 2026-12-27; names still open).

## 2026-12-25 – A new head for the hero

- **The hero has the Wanderer's head** (`FACE` in `hero_sculpt.py`, recipe in `hero_faces.py`): the face, eyes, hair and beard of the first detailed version with the old hero's nose. His body, clothes, skeleton and all 13 clips are the same as before; only the mesh `Head` is new (39 700 triangles, before 10 100).
- All 12 helms and hoods and all 14 glowing headpieces were tried on him from three sides: nothing comes through.
- Measured: the frame costs the same at eight places in the world (within 0.6 ms).
- Tests: 593 passed, 0 failed.

## 2026-12-25 – New faces for the people

- **All 17 human quest givers have a new head** (`tools/blender/npc_faces.py`, one entry each; recipe in `hero_faces.py`): own features, age, brows, eyes, hair and beard as strands, women's faces, a braid for Wren, plaits and a child's bigger head for Tansy, a milky eye for Nan, bark for Mother Elm. Nose = the hero's. Cap, headscarf, wide hats and hoods made anew: the old ones hid the eyes or let the head through.
- The faces are not baked (a baked skin got seams): the shared skin picture and vertex colours. Skin and fur are kept once in `npcs/npc_shared`; the heads' own pictures are compressed for the graphics card, with mipmaps.
- `NpcActor3D.make_ghostly` gives every surface its own picture, so the Lantern Man has a face.
- The journal's small faces of people are new too.
- Measured, all 17 people at once in the picture (M1, 1600x900): 24 m away 5.2 -> 5.8 ms, 8 m away 5.8 -> 5.9 ms on the graphics card; video memory +36 MB. A person has 27 000 to 48 000 triangles instead of 15 000 to 25 000; Godot's own lighter versions work at a distance.
- In the world itself (eight places, `world_look.gd --do=cost`) the frame costs the same as before, within 1 ms. Tests: 593 passed, 0 failed.
- Open: a thin lit strip can show under a hat's brim in strong light. Tansy's body is still a grown-up's, made smaller. The single pictures `docs/quests/npc_<id>.jpg` still show the old faces (the sheet is new).

## 2026-12-25 – A song for the night

- **The homestead has a second song, for the night** (`assets/audio/music/home_night.ogg`, 2:28, made at ElevenLabs, third proposal; the brief is in `tools/audio/sound_plan.py`, MUSIC "night"). At dusk the day's song dies away over most of a minute, then the night's rises while the birds fall silent and the crickets begin; at dawn the other way round. All of it follows one thing, `WorldClock.darkness()`.
- Otherwise it behaves as the day's: only at the homestead, softer under a talk, silent in a fight, 90 s of the wood alone after its end.
- `tools/audio/elevenlabs.py music` makes songs (about 750 credits a minute).
- Tests: 602 passed (134 + 126 + 94 + 248), 0 failed. Dusk and dawn run through in the real game, about five times as fast: no jump, the two songs never sound together.
- Open: its loudness (-12 dB) in play.


## 2026-12-25 – The night has voices

- **`NightVoices`**: owls, a little owl, a fox, a stag, a twig in the brush, an old tree, and the wolves, each from a place of its own in the dark. One speaks at a time, a few calls, then 10 to 27 s of crickets alone; two owls may answer each other; fox and little owl belong to dusk, the stag to dusk and dawn. The wolves howl two or three times a night from where the nearest wolfwood lies, sometimes another pack answers, and all hush after. Nobody calls by day, in a storm, underground or in the Corrupted Forest.
- Crows, wings and thunder are recordings now, chosen by the author (`CHOSEN` in `tools/audio/prepare.py`); the made-up ones are gone. The day's birds are silent at night, and so are the crows.
- The night loop had an owl of its own every few seconds: it was taken out, only the crickets stayed.
- Tests: 599 passed (134 + 126 + 94 + 245), 0 failed; four whole nights in quick time among them. 73 s of a night recorded from the real game.
- Open: loudness of the new sounds in play.


## 2026-12-25 – No beeps

- After the author's first listen: clicks in the menus and in the backpack are silent now (`ui_click`, `ui_move` are gone); picking a common thing up is a soft rustle (five variants, no note in it) instead of a pluck. Coins and rare finds keep their sounds.


## 2026-12-25 – The main song

- **"Whispers of the Ancient Woods" plays at the homestead** (`CampMusic`, `assets/audio/music/home.ogg`, 3 min): it begins when the loading screen is gone, not on the title. Whole to 20 m from the middle of the clearing, gone at 46 m. Back within two minutes it goes on where it stopped, later it begins anew; after its end 90 s of the wood alone. Quieter under a talk, silent while somebody fights within 26 m.
- Settings > Sound: a slider for music.
- Tests: 593 passed (134 + 126 + 94 + 239), 0 failed, with the new models of the people. In the real game without a window: it swells after loading, steps back for a talk with Bram, dies away on the way out and goes on after the return.
- Open: its loudness (-10 dB) is a first estimate; the wav it was made from is not in the project.


## 2026-12-25 – Sounds and voices

- **The game can be heard**: 156 sounds in 328 recordings (fighting, creatures, steps by the ground underfoot, gathering, making, building, doors, chests, skills, the Guardian, the Waystone, visions, windows, quests). Loops: night, the breath of the Corrupted Forest, caves and mines, fires, furnaces. Effects and steps from ElevenLabs, the 16 menu signs by our own script.
- **18 people speak**: their greeting when a talk begins, and a line in passing to whoever walks up (13 m, at most once a minute each, one at a time). The proposals: Bram and Grimble 3 (chosen by the author), the others the one whose words came out clearest (`docs/audio/voice_takes.json`). Tansy is silent: ElevenLabs refuses a child's voice.
- **Settings > Sound** has three more sliders: blows, steps and beasts; voices; menus and signs.
- What is near is now heard from where the hero stands, not from the camera 24 m above him; brook and wings were turned down to match. Birds fall silent at night.
- Elite relatives share the sounds of their kind, deeper. Not made yet (wave 2 of `docs/audio/SOUND_LIST.md`): low health, crystal and ironwood, magic plants and others; quest lines are not spoken.
- Tests: 583 passed (134 + 126 + 94 + 229; the third part is now two, so four run side by side), 0 failed. Run in a copy of the project with the committed models of the people, as the new ones were just being made. Checked in the real game without a window (fighting six kinds of creatures, a tree felled, a talk with Bram, the Waystone, night by a fire): the right sounds, no clipping (peak 0.6).
- Open: not listened to in play; loudness against each other is a first estimate.


## 2026-12-25 – Chapter II, The Broken Oath

- **Fourteen main quests** (levels 10 to 15) after The Waystone Wakes: Bram's banner to Captain Aldous, the four graves, Cuthbert's chronicle and its five pages, Ingrith's oath stones, the White Stag and the first enchanting (Wren), potions, ironwood, armour and a first rare piece (Tor), the Lantern Man at night, the Company's old camp with three visions of the past, Garrick Vane and the stolen Oath, the lit beacon. It ends pointing north to Mother Elm (Chapter III).
- **Three stations are earned in it**: Enchanting Table, Alchemy Table, Armor Station. Only the Arcane Station still waits.
- New: Garrick Vane (elite, level 12, Cutthroat Camp, comes back after 5 minutes; loot coins, crystal shards, leather, hunter gear); oath stones, pages, the Oath; a clearing for the old camp near the Field of Crows, opened after the forest is laid out so that nothing else moved.
- The White Stag comes surely to Green Hollow while the quest wants its stone. A watch fire brings the night. The Lantern Man waits by day too while the story needs him.
- **More Enchanting Stones can be made** at the Enchanting Table: 6 Crystal Shards, 3 Spirit Essence, 1 Mooncap.
- Taken into the story, so no longer side quests: Roll Call, The Lantern on the Field, Rubbings. "Colours of the Company" of the side quests is now "Two Fields". Old journeys drop the three by themselves.
- Tests: 569 passed (134 + 126 + 309), 0 failed. Pictures: showcase part `chapter2`.
- Open: not played through by hand; Vane's strength and the amounts asked for are first estimates. The private Content Bible still lists the three old side quests. "Rest" of the Lantern Man (`lantern_rest`) must be squared with Chapter III, The Company's Debt.


## 2026-12-24 – Settings

- Esc has a new button, **Settings**, and so has the title. A window in the journal's style with four parts, kept in one file for all journeys (`user://settings.cfg`), each part with "Back to defaults".
- **Sound**: overall, the forest, weather, quiet in the background. A volume is heard while it is set. There are no sliders for music and fighting because the game has no such sounds yet.
- **Picture**: quality (Light / Balanced / Beautiful) over sharpness, shadows, edges, mist, deep shade; brightness, full screen, frames per second. Balanced = the game as it was.
- **Game**: size of windows and bars (75-100 %; larger would not fit), minimap, tracked quests, damage numbers, red edges, calm lightning, camera looking ahead, zoom turned round, pause when leaving the window, frame counter.
- **Controls**: 16 actions can have another key or mouse button; if it was another's, the two change places. The journal can have a key at last. All key signs on the screen follow, by the letters of the player's own keyboard.
- Measured at the homestead on the M1 (GPU ms a frame, showcase window): Light 23, Balanced 40, Beautiful 58.
- Known: a few texts (two quests of the Prologue, doors, announcements) name the first keys, e.g. "Crafting (C)", whatever the key is now.

## 2026-12-23 – Seventeen wonders for the house, looks for the felled

- **Every finished collection gives its own glowing thing for the house** (17): Antler Lights, The Chief's Last Word, Dream Web, The Quiet Ember, Moon of the First Wolf, Healer's Spring, Night Garden under Glass, Whispering Bells, Orrery of Five Promises, The Dreaming Stone, Owl of the Last Hunt, Little Heart Tree, The Hollow House, Circle of the Old Star, Sword of the Unnamed, Bottled Wisps, Gate to the Other Wood. Put up with the hammer (new tab Wonders), taken down again, never made. 9 000 to 17 000 triangles each (`tools/blender/wonders.py`). They replace the ordinary furniture the collections gave, which is still made at the bench. A journey that claimed a set earlier is given its thing when it is opened.
- **Looks are earned by felling foes**: each theme has its foe and counts (`FOES` in `cosmetics_plan.py`), no more chances. Raven Omen = Forest Bandits. The Corrupted Guardian gives the next piece of the Forest Heart at once. Old journeys start from what their Collections know.
- **Silas sells all twelve Curiosities** (300 / 450 / 900 coins), two a day.
- **The five demanding quests are cancelled** (in `archive/cosmetics/quests/`); left: 82 quests.
- Cost, measured by the game's own camera in a house with all seventeen at night (M1, 1080p): 25 → 33 ms a frame on the GPU, nearly all of it the lights (it was 41 ms before their reach was cut to about 4 m).
- Tests: 536 passed (134 + 126 + 276), 0 failed. Pictures: showcase parts `wonders`, `wonders_near`.
- Open: the counts and prices are first estimates, not balanced by playing.


## 2026-12-23 – Foxfire taken out

- The theme Foxfire (mask, lanterns, nine tails, blade), its companion the Foxfire Hare and the quest The Long Winter, which gave the blade, are out: the user did not like them. All in `archive/cosmetics/`. Left: 47 looks in eight themes, 6 companions, 87 quests.
- The set Hoof and Paw and the whole of Beasts & Foes no longer give a look (the set keeps its other rewards). The merchant has three looks left (450 coins each), two a day, so one of them may lie there two days running.
- Tests: 531 passed (134 + 126 + 271), 0 failed. Pictures: showcase parts `cosmetics`, `cosmetics_journal`.


## 2026-12-23 – The colours of light taken out

- The dyes are gone (the user: too much): from the merchant, the wardrobe, the looks' code and shaders. Every look and companion keeps its own light. Their data, icons and shader lie in `archive/cosmetics/dyes/`. A journey that had dyes loads without them; the coins paid for them are not given back.
- `ShopWindow` is lower, its two cards bigger; the hero in the wardrobe has more room.
- Tests: 531 passed (134 + 126 + 271), 0 failed. Pictures: showcase part `cosmetics`.


## 2026-12-22 – The journal's Cosmetics, three themes taken out, the Omen Crow

- **The journal has a third part, Cosmetics** (`JournalCosmetics`, layout A with the left list A4_mask): nine themes, each by its headpiece; the chosen theme on the hero from the front and the back, what is missing as a dark shape; every look with its words, the way to it, how far the player is and a button that leads there (collection, creature, quest); the companion of the whole theme; one button puts on all he has of it. Models are read on a thread, so opening a theme does not hold the game up (it took up to 0.57 s before).
- **Taken out: Glowcap, Nightbloom, Luna Moth** (15 looks) and the four quests that gave some of them. All kept in `archive/cosmetics/`. Left: 51 looks, 7 companions, 8 dyes. The sets that gave these looks keep their other rewards.
- **Raven Omen has a companion**, the Omen Crow (`tools/blender/crow.py`, 8 816 triangles, clips idle, graze, walk, fly): it flies when he runs.
- **Earned anew**: Forest Heart = the Guardian (and Corrupted Treants, 10 %), the set Hearts of the Forest and the great chest of the Ancient Grove (Wisp Shepherd's Crook); Wyrdstone = the Ancient Guardian (10 %) and two collections; the Sapling Crown = the whole Herbarium. The merchant sells four looks, two a day (250 / 450).
- Themes with their place and line: `CosmeticTheme`, `data/cosmetic_themes/`, written from `THEMES` in the plan.
- Tests: every one of the 532 passed. The save's time (limit 3 ms) failed at first on a Mac slowed down by stuck graphics (four windows of the game at once; never more than one) and passed when run again on its own (2.62 ms).
- Pictures: showcase parts `cosmetics`, `cosmetics_worn`, `cosmetics_journal`.
- Open: the two story looks still wait for the end of the main story; prices, amounts and chances are not balanced by playing.


## 2026-12-22 – Proposals of a third half of the journal, Cosmetics (pictures only)

`docs/proposals/ui/journal_cosmetics_*.jpg`: A a book like Collections, B an album of figures, C one great figure with threads of light. Drawn by `tools/render/ui_cards/cosmetics.gd` (showcase `--only=ui_variants --cards=cosmetics`). The journal itself is unchanged; what the player owns in them is a sample.
The user chose A, with another left page: a scrolling list of taller rows in two lines, without the small pictures of the set and the shining dot. Six of them: `journal_cosmetics_A1_words` ... `A6_stages`, side by side in `journal_cosmetics_A_menus.jpg`. Of those they liked A4 (the mask) best; three finer ones of it: `A4a_wide`, `A4b_left`, `A4c_opens` (`journal_cosmetics_A4_menus.jpg`).
B draws twelve live figures at once, too slow for the game: it would need them photographed beforehand.


## 2026-12-22 – Cosmetics in the game: 66 looks, six companions, dyes, a wandering merchant

- **Cosmetics** (I, second tab): an inventory of its own beside the backpack (`Wardrobe`, `player.wardrobe`), six places: head, shoulders, back, weapon, shield, companion. A look lies over the real gear, changes no number, is owned once and for good; what is missing is a dark shape that says how to get it.
- **How they are earned** (`tools/cosmetics/cosmetics_plan.py`): 17 whole collections, 4 whole categories, 1 everything, 12 the merchant, 13 strong foes (10 %, Widow's Kiss 3 %, never twice), 10 demanding quests, 5 White Stag (one each time it falls), 1 great chest, 1 weapon +9, 2 the end of the main story. All looks of a theme = its companion.
- **Silas Wick**, wandering merchant, in the world from the first day (`MerchantRounds`, `MerchantStall`, `ShopWindow`): another stop each game day, three looks a day (120 / 250 / 450 coins), eight colours of light (60). A coin marks him on the maps. Hobb stays a quest giver.
- **Journal**: a foe that may drop a look shows them with the chance; collections and quests show the look they give.
- **Ten quests** for a great amount of a raw material (up to 250 pieces); they run beside the others (`QuestDefinition.aside`).
- Looks in the wood: `CosmeticLook` (dyes `look_dye.gdshader`, motes `motes.gdshader`, weaker light the more are worn). Spirit parts are deeper and weaker in the wood than in windows (`IN_WOOD`, `RICH`), whose light bleached them white. Five looks at once cost about 3 ms a frame on the GPU (25.4 → 28.8 ms on the M1, measured once).
- Fixed: a quest text called Pip Thomas.
- Tests: 524 passed (134 + 126 + 264), 0 failed. Pictures: showcase parts `cosmetics`, `cosmetics_worn`.
- Open: the two story looks wait for the end of the main story, which does not exist yet; the Guardian falls once a journey, so his three looks also drop from Corrupted Treants; a weapon's enchant glow is hidden under a look; prices and amounts are not balanced by playing.


## 2026-12-22 – Proposals of glowing bonus cosmetics (models and pictures only, nothing in the game yet)

66 pieces in eleven themes and a drawer of curiosities: 18 for the head, 11 pairs of shoulders, 15 cloaks, wings and packs, 22 weapons, bows and shields; also six spirit companions made of creatures the game has, and a try of one mask in six lights.
- Themes, each with head, shoulders, back and at least one weapon: Ghost Stag, Glowcap, Luna Moth, Raven Omen, Forest Heart, Blight Thorn, Moon Wolf, Foxfire, Verdant King, Wyrdstone, Nightbloom.
- Light and baked from the first (`tools/blender/cosmetics.py` and its `cosmetics_*.py`), the worn ones on the hero's skeleton; they lie in `docs/proposals/cosmetics/models`, which Godot does not import.
- New `spirit.gdshader`: see-through spirit stuff with rising mist (glTF turns Blender's V over, so solidity = 1 - UV.y).
- Pictures: `docs/proposals/cosmetics/` (`tools/render/cosmetics_photos.gd`), overviews put together by `tools/render/photo_tiles.gd`.
- Not done: items, a slot for looks, how they are earned, how capes and wings move, shaders in the game's own materials. The game's code is unchanged.


## 2026-12-22 – The talk, the storage chest and the build menu in the journal's style

Chosen from the proposals: dialogue A, chest A, building B. The other windows wait for their turn.
- **Talk** (`DialogueWindow`): the person steps before the panel as a live figure (all 18 people, the goblin and the ghost too; "(Maud) ..." brings Maud there), beside the words the quest's card with the photograph of where it leads, its steps and rewards. Under way it shows how far each step is. A click anywhere goes on; the HUD is away while they talk.
- **Storage chest** (`StorageWindow`): the open chest in 3D (the lid lifts), a name the player gives it (saved with the journey, shown by E too), the backpack by kind, a gold mark at what the chest holds already and one button that stores all of that.
- **Build menu** (`BuildMenu`): a shelf at the foot of the screen in place of the action bar: the piece in 3D with what it takes, tabs, materials, every shape with its price.
- New `LiveStage` = one 3D thing or person in a window, drawn only when it must be. `BookPage` keeps hold of the pictures it shows.
- Fixed: "Build Walls by Old" now says "by Old Bram".
- Tests: 503 passed. Pictures: showcase part `cards`, `docs/proposals/ui/built_*.jpg`.

## 2026-12-22 – Proposals for all the other windows (pictures only)

Three variants each of the character, map, skill tree, crafting, chest, building, pause and dialogue windows in the journal's style:
`docs/proposals/ui/`, drawn by `tools/render/ui_variants.gd` and `tools/render/ui_cards/` (showcase part `ui_variants`, only when asked for).
The game's own windows are unchanged; some things in the pictures are samples (numbers in the pause menu, chest names, Settings).

## 2026-12-22 – Collections, and a new journal
- **The journal is a book of two halves now, Quests and Collections**, drawn in one style (`BookPage`: its brushes, and the spots that can be clicked or pointed at).
- **Collections**: 17 sets in four kinds (creatures, plants, treasures, places), 85 entries. What is felled, picked, found or discovered counts by itself (`Collections`, `main.collections`);
  an entry not met yet is a dark shape with a hint where to look. A whole set waits in the journal (a gold number on its button) and is claimed there: experience, a thing for the home and a small bonus for good, with a picture of the whole set together (`CollectionFeast`).
  Something new shows bottom right above the loot (`CollectionToast`).
- An old journey gets at once what it can be known to have: places seen, treasures carried or worn, plants in the backpack, foes counted by its quests. Other foes felled before this were never written down, so they count from now on.
- **Quests**: the giver's face, what is to be done now and its count already in the list; the chosen quest shows where it leads (the foe, the plant or the place), its steps as pictures alone (later ones hidden) and the reward.
  A click on a step's picture shows it in the great one, with what it asks for over it. The list has the quest's number on its coin, the same as on the maps and in the tracker; its level stands in the detail.
- Pictures: portraits from the models (`tools/render/journal_art.gd`), photographs of 51 places taken in the game (`--only=journal_photos`).
- Three other looks of the quest page were tried and not taken: `docs/proposals/journal`, drawn by `--only=journal_variants`.
- Sets, texts and rewards are written by `tools/collections/build_collections.py` from `collections_plan.py`.

## 2026-12-22 – Faster loading and smoother running, the same picture

Measured on the Apple M1 (8 GB), 1600×900, before → after:

| | before | after |
|---|---|---|
| New Game / Continue, from the click to playing | 67.5 s | about 8 s |
| Frame while running through the world: typical / worst 1 % | 72 / 305 ms | 32 / 45 ms |
| Frames over 60 ms on that run (405 m) | 382 of 644 | 3 of 1426 |
| Frame standing at 8 places | 27-45 ms | 22-34 ms |
| Memory / graphics memory | 2.3 / 3.8 GB | 0.7 / 1.7 GB |

- The finished world is kept in `user://world` (93 MB, `ForestCache`) and read at the next start. Its name is a fingerprint of all it is made from, so after a change to the world (or a new Godot) the first start makes it anew (~50 s) and keeps it. Damaged or missing = made anew. `-- --new-world` never uses it.
- Trees, plants and trunks to bump into are there only round the player (`ForestChunks`, `ForestColliders`); where everything stands lies in one block of numbers (`ForestScatter.stock`). How far is worked out from the camera's picture, with room for long shadows.
- Creatures far off are only written down (`EnemyBands3D.lazy`, `Waiting`) and made at 114 m, before they would wake (92 m).
- The ground's shader reads only the textures that show (2-3.4 ms a frame). Fires share their materials.
- The title screen fetches the kept world, creatures and people on other threads (`WorldAhead`); its frame times did not change.
- Left out: trunks and rocks without the see-through test. Measured, even without it everywhere it gives 0.2-1 ms.
- Checked with `tools/perf/world_look.gd` (128 pictures at 64 places with time standing still, fingerprints of everything placed) and `look_compare.gd`, on a run with the camera farthest out, on copies of saved journeys, and by new tests. What is left of differences: rounding in the ground's colour (1-2 of 255 on scattered pixels) and single pixels where two petals lie exactly on each other.
- Found on the way: a kept world gave some models another material, because the first to ask for a model decides its shading. The order is kept now (`ForestScatter.asked`).


## 2026-12-22 – One trip to the encampment

- "Totems Down" is now part of "Chief of the Encampment": three totems, the chief and the banner in any order, then back to Grimble once; the rewards of both together. Chapter I has eleven quests.
- "Chief Grimble" is offered along with it (after "Shiny!", as before) and the same fight counts for both, even if it is taken only after the chief fell.
- The goblin chief always drops the Lucky Coin (was 50 %); "The Luck of Goblins" counts one already in the backpack and its goal on the map is the encampment (it pointed back to Hobb).
- Old journeys go on where they were (`QuestLog._renewed`). On the maps the story's goal lies over the others and numbers in one place stand side by side.


## 2026-12-22 – The map keeps its zoom, more mooncaps

- The full map opens as near as the player last had it, round where he stands (`WorldMap.kept_size`, saved with the journey as `map`); whole, it opens whole as before. "Show on map" does not change it.
- More mooncaps: 45 patches in the wild wood and 10 in the shade 18-75 m from the homestead's clearing (`ForestScatter.MORE`), placed last so that nothing else moved.


## 2026-12-22 – The White Stag can be run down

- It flees at 4.0 m/s instead of 5.8 (the hero runs 5.0), so anybody can catch it on foot with the first sword. It comes from the start of a journey as before and always leaves the Enchanting Stone. Tested by a scripted hunt (`_hunt_stag`).


## 2026-12-22 – The main story leads on by itself

- After a main quest is handed in, the next one shows at once: a banner, on top of the tracker ("Speak with Edric Tamsworth"), in the journal and as a blue goal on the maps, also where the player has not been yet (`QuestLog.leads()`). Before, a giver's sign stayed hidden in the map's mist and the story seemed to be over.
- A quest's goal in the mist is drawn where it is, on the full map and the minimap (`MapView._in_view`); before, it was only an arrow on the map's edge until the place was discovered.
- Quest levels follow the hero's real progress: the Prologue 1-5, Chapter I 6-10 (The Furnace 7, Hides for Winter 8, the chief 10; were 3-8). A side quest is never below the one it follows or the stations it needs (`build_quests.py` `level_of`). The level is only a label.
- A quest may be handed in to somebody else than its giver (`QuestDefinition.receiver`, `receiver=` in the plan): Hides for Winter ends with Tor. When the same person has the story's next quest, they offer it in the same talk.
- Showcase part `story_leads`.

## 2026-12-22 – Stations carried and put up anywhere, the Crafting page, storage chests

- Every crafting station is a thing in the backpack and a building piece (`BuildPieceDefinition.station`, tab Stations): made at the Workbench (cost = `StationDefinition.build_cost`), put up from its key on the bar or with Build in the backpack's menu (`BuildMode.start`, no hammer needed), taken down with the hammer back into the backpack, saved with the other pieces. The fixed places by the homestead and the blue outlines are gone; the clearing's old fireplace blocks no more.
- Free pieces (stations, chests, furniture, decorations) turn by 15° (R, Q back) and by 1° (Shift + wheel, or the trackpad); the angle stands by the pointer.
- The main story teaches the recipes: a step that asks for a station makes its recipe known ("New recipe"), and it is done when the first one is put up (`Story.teach`, `on_placed`). Armor Station, Alchemy Table, Enchanting Table and Arcane Station have no quest yet and stay unknown in a story journey.
- The Crafting page (C, its own button): what is made by hand anywhere, now the campfire and the workbench (`data/crafting/hand.tres`, recipes at `"hand"`).
- Storage Chest (10 wood, 4 plant fibre at the Workbench): 24 places, E opens it beside the backpack (`StorageWindow`: drag, Shift + click or right click, Take all, Sort, "Store what's there already"); comes back to the backpack only when empty.
- Old journeys: stations stand where they stood, now to be carried off (tried on copies of seven saved journeys, also those from before building was saved).
- Later: making and building could take materials from chests nearby.
- Showcase part `carried`, picture `docs/building/stations_carried.jpg`.

## 2026-12-21 – Three mines round home: copper, iron, coal

- 39 new kit models (`tools/blender/mines.py`, families `mine_*`): three adits, a collapsed adit, headframe, winch, carts, rails, ore crates and heaps, veins in rock, spoil, chute, barrows, sheds, tools, props, bloomery, charcoal stack, washing trough, signs, a lamp. Sheet: `docs/wildwood/wildwood_mine.png`.
- Three new places (`WorldPlaces`, `LocationLayouts`, pictures `docs/locations/*_mine.jpg`): Copper Mine south (-107, 211, goblins with a shaman), Iron Mine west (-194, -46, bandits), Coal Mine north (38, -215, spiders and skeletons); levels 6, 6, 7; 13 ores of their own kind each (copper 1 iron, iron 1 coal). Own spawn groups `*_mine_*.tres` (own_stream). Map sign: two crossed picks.
- Nothing else moves: the mines are `"late"` places. Terrain leaves them out of its place list, glades and taint, `ForestLocations.build_late()` levels and builds them after the small finds and the north (random states restored), and `WorldPlaces.at(p, margin, late)` sees them only when asked (map name, events, the stag, wild spawns). The 754 small finds stand exactly where they stood. The ground inside the mines is worked almost bare (`ForestScatter._in_mine`).
- Tor's story ore quest points to the mines (a gather objective may name a place, 4th element in `quest_plan.py`). Ore twinkles over its rock (`LooseGlints.ORES`).
- Quests: gather steps that follow one another are one list, shown and counted all at once (`QuestLog.step_span`; tracker, journal). Ore a quest asks for points to its mine (`build_quests.py` `ORE_MINES`): its line reads "Copper Ore · Copper Mine" and each mine still wanted gets a gold zone on the map. Showcase part `quest_lists`.
- Tests: the mines (own ore, level, distance from home, name), free ground (no goblin camp or small find in them), 18 kinds of creatures (the goblin shaman). 427 passed.

## 2026-12-20 – Prologue: a sword at once, things to gather by the camp

- Bram gives his old sword for the bucket of water (Wake Up); it goes straight into the hand (`ToolBelt`: a new weapon goes to an empty hand or one holding food). The old chest in the yard (quest 6, now "Bram's Old Chest") holds his old leathers (Scout tunic and boots).
- Branches, stones, plant fibre and dry grass lie round the homestead's clearing (`HarvestableDefinition.home_patches`, `ForestScatter._home_supplies()` 7–55 m out, open ground too, from a stream of its own): about 28 branches, 28 stones, 15 fibre, 7 grass – enough for the whole Prologue. Before, they grew only in the shade of the woods and never near home.
- Things lying about (every harvestable of kind "loose") have a small warm twinkle over them within 22 m of the player that now and then flashes (`LooseGlints`, `assets/shaders/world/loose_glint.gdshader`; chosen of six proposals: larger things, a ring of light on the ground and their mixes were the others).
- Hares close to home for the Prologue's hunt: `data/spawns/home_rabbits.tres` (7 pairs 16–75 m from the spawn, back after 60 s); a spawn group with `max_from_spawn` < 150 m looks for its spots only round home (`WildSpawns3D._find`).
- Hares were there (about 20 within 80 m) but hard to find: they flee at 6.5 m faster than the hero runs. Now they notice him at 5 m and run 4.2 m/s (he 5), and a tracked kill step shows its nearest four foes within 80 m as small dots on the maps (`QuestWorld3D._hunted`, pin kind "hunt", `MapView.quest_icon`). Showcase part `hares`.
- A person gives one side quest at a time: the first of theirs that can be taken, and only while none of their others is under way (`QuestWorld3D.offers`; the main story is not held back). Maud, Hobb and the others no longer hand out three at once.
- The quest list on screen follows up to 8 quests (was 3; `QuestLog.TRACKED_MAX`); with more than 3 it shows only each one's current step.
- A kill step that may be done anywhere (Hobb's bandits) pointed the maps at the giver; now it points at the nearest living foe of that kind (`QuestWorld3D.nearest_foe`).
- Wolves at the Fence: five waves (3, 4, 5, 6, 8 wolves; `Story.WAVES`), the pack's leader (an alpha wolf, elite) with the last, a few seconds between waves and a word on the screen; beasts of a raid are 4 levels above what they are made for (`Story.RAID_LEVELS`: a wolf 15 HP instead of 10, blows +32 %). Kill steps that follow one another count as one fight, so the leader may fall first (`QuestLog.killed`).
- A raid that came while the player was away waited by the yard and went for him only within 18 m of it: now anywhere about the homestead (`Story.RAID_NOTICE` 50 m), with "Wolves at the fence" on the screen when the first wave comes. Kills of a step at a place count within 30 m more round it (a raid comes from 30-40 m off).
- Highwaymen are four bandits, not two (a camp of people has at least four, tested); more dry grass by the homestead (`home_patches` 14).
- Journeys from when the screen followed only three quests follow the rest of what is under way too (`QuestLog.load_state`); Seven Sheep did count wolves killed anywhere, it just was not on the screen. Showcase parts `wolf_waves`, `sheep_count`.
- Side quests wait for their stations: `build_quests.py` works out from the recipes which stations the things a side quest asks for are made at (`QuestDefinition.stations`; chests don't count as a sure source) and `QuestLog.can_take` offers it only once they stand; its level is raised to the level at which the story builds them (`station_levels()`, stations the story does not build yet: `LATER`). Shiny! waits for the furnace (lv 4), Nan's Recipe for the cooking station, Wren's Fever for the alchemy table (lv 9), Tor's Masterwork for the arcane station (lv 20).
  Good Fences: six rail fences, a gateway and a gate, all of wooden blocks (the Rail Gate costs 3 blocks, no planks), 24 blocks; build steps say whom they are built by ("Build Rail Fence by Maud"). Hollow Farm's lower fields keep their grass (only trees kept off).
- A right click on a thing in the backpack opens its menu (`ItemMenu`): wear / take in hand / eat, split, discard (asks once more; quest things can't be discarded); Shift + right click still splits at once.
  Ore within a walk of home: `ForestScatter._home_ores()` puts `HOME_ORES` (24 copper, 20 iron, 8 coal outcrops, about 30 rocks each of copper and iron) 28–130 m from the clearing, on a stream of its own.
  Quests that build with blocks (Good Fences, A Roof for the Wanderer, Ashes to Earth, Ring for Supper) only want the blocks in the backpack ("gather", keep=True), no longer crafted after the quest was taken – fences built after blocks made earlier now count. A built piece counts within 60 m of the giver (was 40). Showcase part `home_ores`.
  Fewer drops: deer, wolf, boar, bears, alpha wolf leave about half the meat, hides and bones; goblins less wood, skeletons, slimes, spiders less of their stuff.
  Rare gear (and primal essence) falls only from foes of level 10 and above, epic from 15 (`Enemy3D.may_drop`, by the level where the foe lives); the White Stag's stone and other materials as before.
- The main story's Chapter I, Ashes and Iron (12 quests, `kind="Chapter I"`): Bram knows the banner's mark (the Company's antlers round a blade) and sends you to Tor; Stone and Ore, The Furnace (built from its blue outline), Hides for Winter (Edric, the tanning rack), The Weapon Bench (Tor: the weapon station, which now costs 4 iron ingots instead of fibre; a copper sword, then the forged one), Maud's Pantry (cooking station, three stews), Burnt Fields (goblins burnt the lower fields of Hollow Farm, `farm_fields`; look over the haystack and the cart, six goblins come back, follow the tracks), The Scared Rock (Grimble behind the encampment), The Back Way (he leads you to a gap in the back of the palisade), Totems Down (three war totems by the watchtowers), Chief of the Encampment (the chief, then the Company's banner in his long hut), The Waystone Wakes (Bram tunes the Waystone: only then does it take you home, `WaystoneTravel.allowed`). New kit models `tools/blender/story_ch1.py`: the banner (proposal C chosen), war totems (B), the burnt haystack, fence and cart. The anvil is gone from the game (it had no recipes; its model, station and spot in the yard removed, `stations3d.py` no longer builds it). Tor's "Iron in the Hill" comes after the weapon bench; Grimble's own "Back Way" became the story's, his "Chief Grimble" comes after the chief falls. The goblin encampment is twice as wide (`ENCAMP_R` 40, its wall wanders in and out: `ForestTerrain.encamp_r()` / `encamp_wall()`, the same sum in the map's shader; centre moved so the gate stays at the side path), with four watchtowers, five lesser fires with rings of tents, the back way, and 12 bands of four goblins (50 with the chief and the shaman). Quest things at `encampment_*` places stand towards the middle. Pictures `docs/story/chapter1_variants.jpg`, `chapter1_world.jpg`; showcase parts `encampment`, `chapter1`. The moves test looks for open ground on its meadow.
- Smoke on the Hill (Prologue): the Plateau Ruins hold three goblin bands (9 goblins, `EnemyCamps3D.site_bands`, the other two bands 8 m round the site) and the quest only asks to reach the ruins and find the smoking camp; a journey saved at the old kill step finds the quest ready to hand in (`QuestLog.load_state` checks a quest whose steps are all done).
- Building on a grid of 1.5 m: the pieces stay 3 m, but snap to a grid half as wide (`BuildPieceDefinition.STEP`), so half walls, the new half floors and narrow roofs make houses of 4.5 m and walls can part a room. A floor covers 2 x 2 cells of it, a whole wall two edges; `BaseBuilder` finds what a piece covers from where it stands (`cells_under`, `edges_under`, `point_of`), so houses of old journeys come back as they were. `BuildSnap`: `snap_middle()`, `edge_line()` (a floor's outer edge wins over a line across it, since aiming at a wall's middle is aiming at a crossing), overlap checks for floors and roofs; the grid on the ground is drawn at 1.5 m with the piece's outline brighter. 36 new pieces (194 in all): gable, peak gable and half gable for wattle, fieldstone, board, blackstone and willow, half gables for log, stone and timber (all gables now in the Walls tab), half floors of boards, flagstones and cobbles (3 x 1.5 m, R turns them), narrow roofs, short roofs and narrow ridges for all five roof materials (`building_kit_shapes.py`: `clip()` cuts a wall to a gable). Pictures `docs/building/half_grid_*.jpg`, showcase parts `half_kit` (models) and `build_grid` (built with the hammer).
- Fibre and dry tussocks: two new plants to pick by hand, `fiber_bush` (a fountain of green blades with blue flax flowers, gives 2-4 plant fibre) and `dry_bush` (a straw-pale clump with seed plumes and grey twigs, gives 2-4 dry grass), 3 variants each, 0.9-2.2k triangles (`resources3d.py` `gen_fiber_bush`, `gen_dry_bush`; tone "straw" in the kit). About 2,700 of each over the woods and some 50 round the homestead, placed from streams of their own (`HarvestableDefinition.own_stream`, `ForestScatter._own_streams`) so the rest of the forest keeps its places. Sheet `docs/wildwood/bushes_proposal.jpg`, showcase part `bush_looks`.
- Levels came too fast (level 7 without leaving the camp): a steeper curve, `Progression.needed_at(lv)` = 100 × lv^1.5 rounded to 5 (100, 285, 520, 800, 1120 … instead of 40, 65, 90, 115 …); the Prologue's quests bring a new hero to about level 4. What gives experience is unchanged for now.
- Showcase parts `prologue_start` (`docs/story/prologue_start.jpg`) and `loose_looks`; tests 398 passed. Two of the Guardian's fight tests fail now and then (which moves it happens to use, when it calls for help) and pass on the next run.

## 2026-12-20 – Enemies' levels: the forest grows stronger away from home

- `WorldLevels` (`scripts/world/world_levels.gd`, `world.levels`): the level of any point of the Wildwood. Bands by distance from the Old Homestead (`RINGS`: home 1–3, near woods 3–7, deep wood 7–12, the wild 12+), a little easier on paths and in the south, harder in the north;
  great places have their own level (`WorldPlaces` `"level"`: the first ones 5–11, their mirrored copies 12–17, Thorngate 14, the glades of the Corrupted Forest 16–20, the Guardian 22), held over the place and its outskirts and blended into the band; the encampment 7; the Corrupted Forest never below 14.
- `EnemyDefinition.base_level` (what its numbers are made for, 1 hare … 22 Guardian). `Enemy3D.level`: from where a band lives (`EnemyBands3D`), never below the base; elites +2. Every level above what it is made for: +12 % health, +8 % to its blows (`hit_damage`), more experience;
  experience also by the level against the player's (`WorldLevels.experience_scale`: a tenth for a foe 5+ below, half again for one 5+ above).
- The level by the health bar (`EnemyMarks3D`, chosen of three proposals): a small dark coin left of the bar with the number coloured by `WorldLevels.tier` (grey, green, pale gold = yours, orange, red), a drawn skull when 8+ above; elites' coin has a gold rim.
- Loot by level: a foe leaves one more of each stackable thing it drops for every 5 levels above what it is made for (`Enemy3D.loot_roll`), and from level 7 sometimes a find of its level's tier (`LevelFinds`, `data/loot/level_finds.tres`:
  7–12 iron, leather, hardwood, a potion …; 13–18 ingots, mooncap, crystals, spirit essence …; 19+ forest bloom, primal essence, rarely an enchanting stone; 12 % a common foe, 50 % an elite, never the small game). Chests in stronger places hold a find of their tier too (70 %, not the grand ones; `TreasureChest3D.level_find`).
- The full map's tooltips say how strong a place is ("Level 12", coloured against the player's level, "– too strong for you" / "– far beyond you"; `MapView._hit(..., levels)`); "You" shows the level where you stand.
- Showcase part `enemy_levels` (`docs/levels/`); tests 393 passed.

## 2026-12-20 – The main story begins: the Prologue

- **A new journey starts the main story** (`Story`, `scripts/quests/story.gd`, `main.story`, saved as `"story"`): the hero arrives with nothing but a few berries, and none of the twelve crafting stations stands yet.
  A step of the main story that asks for one (`("station", id)`) shows a **blue outline** where it will stand (`WorldStations3D.show_as`: `"site"`, `assets/shaders/world/blueprint.gdshader`) with a small blue sign; E by it builds it from `StationDefinition.build_cost` (new, item id → count, from the Content Bible ch. 5; the Prologue's three are cheap and gathered by hand).
  A station not built is not there at all: no model, light, flame (`ForestFx.hearth_nodes`, the clearing's fire `clearing_fire`) or collision (`StationYard` records each station's obstacles).
  Off for journeys from before the story (no `"story"` entry: every station stands, as before), tests, the showcase, and `--unlock-all`.
- **The Prologue** (`quest_plan.py`, area "Prologue", `main=True`), Old Bram's nine quests: Wake Up (water from the well), Kindling (branches, stones, fibre, dry grass by hand; `keep=True` = kept for building), A Fire of Your Own (campfire), Bench and Blade (workbench, stone axe and pickaxe – new workbench recipes, with the building hammer),
  Something to Eat (two hares, roast the meat), Bram's Old Sword (an old chest in the yard → short sword), Wolves at the Fence (by night three wolves come out of the woods to the yard: `Story._raid`, a step "kill" at a site), A Roof for the Wanderer (hammer, Builder's Bench, a shelter, a bed), Smoke on the Hill (it sends the hero out into the world).
  Bram's old Kindling / Roof / Smoke became these; his Letter and Long Way Round follow after the Prologue.
- **Blue signs for the main story** (`QuestDefinition.main`): the sign over a head (`QuestMarker3D.main`, deep blue; a main sign goes before a side quest's waiting one), map signs and the goal zone, the number coin in the tracker (`MapView.quest_badge(..., story)`), the journal (its own blue "Main story" group first), a legend line.
- **Bram stands before his cottage's door** (`NpcDefinition.at_door`: offset out from the door and to the side, facing out), no longer hidden behind it.
- The tracker shortens a long step with "…" and always shows its count.
- Showcase part `prologue` (`docs/story/prologue_sheet.jpg`); tests 383 passed (Story: empty start, Bram's blue sign at his door, outline, building only with the cost, blue pins, saving, old journeys).

## 2026-12-20 – Quests on the map, tooltips, a shorter legend

- The quest signs over people's heads are about a third smaller (`QuestMarker3D.SIZE`, less growth from afar).
- A tracked quest's goal on the full map: a soft gold zone (40 m) with a fine bright rim and in its middle the quest's number on a gold coin; the quest tracker shows the same number by each quest (so the map is not filled with names; the name shows on hover). Off the map a pointer on the edge with the number (`MapView._goal`, `quest_badge`). The minimap keeps its ring. Chosen from a ring, dashed zone, banner, route, glow, halo and compass.
- Tooltips on the full map: pointing at a sign shows a dark card like the action bar's slots (gold name over a fine rule, what it is, danger / cleared, how far). Every drawn sign registers itself with `_hit()`; `QuestWorld3D.pins()` now gives names and the step's line.
- The legend went from 31 rows (it ran off the screen) to four small groups under gold headings, two to a row; the twelve dangerous places as a row of signs (their names on hover); the land's colours left out.
- Showcase part `map_quests`.

## 2026-12-20 – The Waystone: home from anywhere

- `tools/blender/waystone.py`: four proposals of the old people's stone with soft blue signs (material `glow_way`): menhir on a dais, standing ring, pillar with a floating crystal, three stones round a spiral. The menhir (`waystone_01`) was chosen; the others are built only with `proposals`.
- `StationYard._waystone()`: beside the cottage, in front of it by the well (`WAY_SPOT`, moved only as far as it needs room), a trodden path to the door, a blue lamp; `sites["waystone"]`.
- Full map: the stone's blue sign (always known), lit with a hint under the mouse, a legend row; a click closes the map and starts `WaystoneTravel`.
- `WaystoneTravel` (`scripts/world/waystone_travel.gd`): 1.6 s of rising blue light round the standing hero (a blow breaks it), blue light closes the screen, he stands by the stone (`reset_physics_interpolation`, camera snap), a ring, sparks and a flash of light, the light opens.
- The journey's screen: blue mist closes round the hero like an eye with a glowing rim and opens round him by the stone (`assets/shaders/fx/waystone_veil.gdshader`; chosen from light, dusk with the rune, swirl, mist and a pillar of light). Fixed: the camera did not jump with the hero (main makes it after the map, so the journey looks it up).
- The plateau by the village could not be climbed (cliff and rocks all round): two ramps (`ForestTerrain.RAMPS`, from the village's path in the south-west and the cave's path in the east), paths up them (`WorldPlaces.RAMP_PATHS`), no rim rocks on them.
- The well's roof was turned inside out (a V); now a gable over the top beam (`wildwood_build.py gen_well`).
- The building test now looks for a cell with room round it (the forest moved a little with the new paths).
- Showcase parts `waystone`, `waystone_travel` and `ramps`; tests 374 passed.

## The map's zoom and calm, the journal's button, the quest signs, talks without a close-up (2026-12-20)

- **Zoom on the full map** works again (MapView had turned the mouse off after WorldMap turned it on): wheel, **+ / −** keys, **+ / −** buttons in its corner, a scale bar (10 m … 500 m).
- **Less at once** (`MapLook`, `scripts/ui/map_look.gd`, the game uses `painted_tidy`: the same painted map): zoomed out only the great places, the encampment, quests and you; under 620 m across goblin camps, lairs, chests, farm and pond names; under 300 m the small finds and small names. Names no longer overlap (the bigger wins), quest pins on the map are small gold coins. The minimap shows everything as before. Six other looks stay in `MapLook.LOOKS` for trying (calm, parchment, watercolour, night slate, woodcut, survey; `--only=map_looks`), pictures `docs/maps/`.
- Fixed: the map drew only 6 of the 11 ponds (`pond_count` in `world_map.gdshader`).
- **Journal**: no key any more (J belongs to fighting and gathering), a button by the backpack, talents and map with its own icon (a leather journal with a strap and a quill, `treasure3d.py` `quest_journal`).
- **Quest signs** (`QuestMarker3D`, `assets/shaders/world/quest_mark.gdshader`): a plain bold "!" / "?" drawn from shapes (no font), rich gold from light yellow to deep amber, a thin amber rim, a soft glow and a little warm light on the head; higher, growing upwards so it never covers the head; pale grey "?" for a quest taken. Four rounder "?" wait in the shader (`QuestMarker3D.q_style` 1-4), the first one is used. `--only=quest_marks`, picture `docs/quests/game_marks.jpg`.
- **Talks** keep the game's camera (no close-up, the hero stays in the picture); the two turn to each other.
- **Sound**: the made-up "dove" (three clean tones) is gone from the birds of the day (`tools/audio/ambience.py`).
- Tests: 370 passed (new: the journal's button and no J).

## Side quests in the game, day and night (2026-12-20)

- **In the game now**: the 18 quest givers stand at their homes on free ground (`QuestWorld3D`, `scripts/quests/quest_world_3d.gd`, made in `main_3d.gd` `_add_quests()`), with their marks: gold ! = a quest to take, gold ? = to hand in (or someone a quest sends the player to), pale ? = taken.
- **E talks** (`Forager3D.extra_offer` / `extra_used`, prompt "Talk to …"): the game stops, the camera comes close (the hero steps out of the picture), `DialogueWindow` greets, offers, answers questions, waits, hands in (gathered things leave the backpack; XP, coins and items come, what does not fit falls at the feet), and Rook's choice. Banners "Quest Accepted" / "Quest Complete".
- **The game tells the log**: kills (counted only at the step's place if it has one), crafting, building (within 40 m of the giver), the backpack (gather steps), places reached (every half second), talking to someone a quest names, night. **Find / use** steps put their thing out at the place (a kit model with a soft gold light and a ◆; four quest props still stand in as camp pieces), E takes or uses it. **Walk with** steps: the person walks to the place, waiting when the player is more than 12 m behind.
- **Tracker** under the minimap, **journal on J** ("Show on map" opens the map close round the goal), the marks and goals on the minimap and the map (and in its legend). Saved as `quests` (old journeys load without).
- **Day and night** (`WorldClock`, `scripts/world/world_clock.gd`): a day of 32 minutes (about 22 day, 2 dusk, 5 night, 2 dawn); `BlightAir.night` turns the sun into cold moonlight, the fog blue-grey, the sky dark. "Night falls" banner; night quests show only at night, the Lantern Man too (moved to the edge of the Field of Crows, out of the skeletons). Saved as `clock`. `--night` = start at dusk.
- `DialogueWindow` is in the GameWindow group: another window closes the talk, Esc closes it before the pause menu. The controls hint lists J and "talk".
- Content Bible v3 (private, local only): every quest, person and what was added since v2 in its chapter.
- Pictures: `docs/quests/game_*.jpg` (showcase `--only=quests_live`: Aldous's beacon from the ! to the reward, the thing to light, the journal, the map, night). Tests: 369 passed (new: givers at home, the ghost only at night, E offers a talk, take, gather, use the thing, hand in, saving the quests and the time of day).
- **Not yet**: the four quest props unmodelled, Tansy is a scaled adult, rewards not balanced by play, no trade with Hobb, nights change no danger.

## Side quests: a proposal (2026-12-20, wired in the same day, see above)

- **Not in the game yet**: everything is built and photographed for approval (`docs/quests/README.md`, in Czech; `QUESTS.md`, `NPCS.md`); nothing in `main_3d.gd` uses it.
- **18 quest givers** (`tools/quests/quest_plan.py` → `tools/quests/build_quests.py` → `data/npcs/`), each with a home in the world, a look, a voice, a greeting and lines said in passing. **16 new models** (`tools/blender/npcs.py`): the hero's sculpt and skeleton with their own faces (beards, hair, age, women's features, Mother Elm's bark), clothes (tunics, gambesons, long dresses and robes, aprons, a tabard, cloaks, a shawl, a pack frame, ivy) and things in hand (stick, staff, lantern, basket, rod, book, hammer, sword, dagger, bow); clips idle, walk, talk, wave; 15-25 k triangles, one 1024 px texture. Grimble uses the goblin, the Lantern Man is Aldous as a ghost. Sheet `docs/quests/npc_sheet.jpg` (`model_sheet.gd -- --sheet=npcs`).
- **66 side quests** (`data/quests/`), levels 1-12 over the whole world: 36 in chains, night quests, one choice with three endings (Rook). Steps: kill, gather, go, talk, find, use, build, craft, night, follow; each with its line for the tracker.
- **Code** (`scripts/quests/`): `NpcDefinition`, `QuestDefinition` (step lines, place names, where a place lies), `QuestLog` (take, steps in order, counts from the game's events, ready, hand in with rewards and a choice, tracking up to 3, saving), `NpcActor3D` (model, turns to the player, waves, says lines, the ghost), `QuestMarker3D` (! / ? over the head).
- **UI** (`scripts/ui/`): `DialogueWindow` (film bars, the camera over the shoulder, the line typed out, answers 1-4, questions, the quest's card with steps and rewards, hand-in, a choice), `QuestRewards`, `QuestTracker` (under the minimap, no panel), `QuestJournal` (J: Active / Ready / Done, by place, Track, Show on map), quest pins on the minimap and the map (`MapView.quest_pins`, `quest_icon`), banners through the `Announcer`.
- Pictures: `docs/quests/` from the showcase `--only=quests` (`scripts/main/showcase_quests.gd`). Test `_test_quests`.
- **To wire in**: the givers into the world and E to talk, J, the tracker in the HUD, the game's events into `QuestLog`, saving; four quest props still to model (a small chest, a glowing bundle, the scarecrow's hat, a seed pouch: kit stand-ins for now); followers walking a path.

## Building of materials: 77 more pieces, building materials, half walls, hipped roofs and small roofs (2026-12-20)

- **Building by material** (as in Enshrouded): the Builder's Bench now makes **12 building materials**, ten at a time – Wood Block, Stone Block, Timber and Plaster, Thatch Bundle, Shingles, Wattle and Daub, Fieldstones, Boards, Blackstone Block, Living Willow, Slates, Turf (each a little pile as its model and icon, `build_block_NN`). Floors, walls, gables, pillars, roofs and fences are no longer made one by one: each costs so many of its material (a whole wall 12, with a window or a doorway 10, low 6, half 6, roof slope 10, ridge 12, corner 8, valley 10, small roof 5, pyramid 14, fence 3 ...). Taking one down gives its material back. Doors, gates, furniture, lights and decor are still made piece by piece.
- **The menu**: in Foundations, Walls, Roofs and Fences a row of materials with how many blocks are in the backpack; choose one and its shapes show, each tile says how many can be built of it; the card says what it costs and what the bench wants for ten blocks. By the cursor: "Needs 12 Wood Block" when there is too little.
- **77 new pieces in the hammer** (`tools/blender/building_kit_shapes.py`): half-wide walls (two on an edge, one may have a narrow window) and walls of half height (they stack) in logs, stone and timber; five new wall materials (wattle, fieldstone, boards, blackstone with arrow slits, living willow), each whole, with a window, a doorway, low, half-wide and half-high; roof corners and valleys (four corners make a hipped roof), small roofs half a cell deep against a wall (over a door, a porch) with their corners, ridge ends and pyramids, in thatch and shingles, and three new roof materials (slate, turf, boards). 158 pieces in all.
- **Snapping**: a half wall takes the half of the edge nearer the cursor; corners and valleys snap like roofs, ridge ends and pyramids like ridges (R turns them); a small roof takes the half (or quarter) of the cell under the cursor and hangs just under the top of the nearest wall.
- Fixed on the way: a fireball that hit the player after its caster had died raised an error.
- Pictures: `docs/building/game_*.jpg` (a cottage built with the hammer: slate hipped roof, half walls, a turf roof over the door, a willow fence), sheets `docs/wildwood/wildwood_shapes.png`, `wildwood_materials.png`, the hamlet of the new kit `docs/building/proposal/`. Tests: 349 passed.

## Building: the kit, the hammer, the Builder's Bench (2026-12-19)

- **The kit** (`tools/blender/building_kit.py`, `building_kit_furnish.py`): 81 new models in the Wildwood style, in the kit with the world's shaders – floors (planks, flagstones, cobbles on a stone footing), walls in three materials (logs, cut stone, oak and plaster) each plain, with a window, a doorway and low, oak and stone pillars, gables and peaks, thatched and shingled roofs and ridges, plank and iron-bound doors, steps, rail fences and palisades with gates; furniture (tables, chairs, benches, beds, shelves, a bookcase, dresser, chests, wardrobe, desk), lights (candles, candelabra, wall torch, lantern post, brazier, chandelier, fireplace, fire pit) and decor (rugs, banners, barrels, crates, sacks, woodpile, trophies, weapon rack, shields, pots, herb rack, cauldron, plants, statue, garden beds, scarecrow, trough, training dummy). Three new textures: shingles, plaster, rug. Sheets: `docs/wildwood/wildwood_build.png`, `wildwood_furnish.png`, `wildwood_decor.png`; icons `docs/building/build_icons.png`.
- **The Builder's Bench** (`data/stations/builder_bench.tres`, in the yard by the homestead): every piece is made there from wood, planks, stone, iron, hides, grass and the like (`tools/build/build_pieces.py` writes pieces, items and recipes; change them there).
- **Building mode** (`scripts/building/`): the **Building Hammer** sits on the action bar (new journeys have it on key 6, old ones get it in the backpack). In hand it opens the build menu (Foundations, Walls, Roofs, Fences, Furniture, Lights, Decor; how many of each are in the backpack; the card shows the recipe). The chosen piece follows the cursor as a see-through ghost on a grid of 3 m cells, turned 45° to the camera so that a house always shows its corner and two outer walls: green where it may stand, red with the reason. Floors level themselves to the slope and to the floors beside them, walls snap to the edges and on each other (storeys), roofs onto the walls, doors into doorways, torches and trophies onto walls, furniture anywhere with 15° turns. LMB places, R / Q turn, RMB puts it away, X takes down (with what leans on it; all back to the backpack), Esc goes back to the weapon.
- **What is built lives**: the player walks on the floors, walls and furniture block, doors open and close with E, fires and candles light and flicker, and inside a house the roof goes away so he can be seen. All of it is saved.
- **Not yet**: no repairs or damage (nothing attacks buildings), no upper floors to walk on (walls stack, but the floor of a second storey is not walkable), free pieces stand on the ground or a floor only.
- Pictures: `docs/building/` (`game_*` from the game). Showcase `--only=build`. Tests: 342 passed.

## A living Wildwood: brooks, woods of their own, landmarks, wildlife on the move, weather and happenings (2026-12-19)

- **Brooks** (`ForestStreams`, `stream.gdshader`): six brooks winding from the hills to the lakes or off the edge of the world (Tarn Beck, Willow Run, Alder Brook, Heron Beck, Frost Run, Otter Run). The ground is carved along them with the water always running downhill; their water is dark and clear, the bed shows through it, the sky and crowns lie on it, with glints and streaks of froth, and it flows. They can be waded, nothing grows in them; the banks have reeds, ferns, stones and mud, and where a road crosses one there is a **ford** of flat stones. Mist lies along them. On the map once the land is known. Nothing (places, finds, chests, plants) stands in one.
- **Woods of their own** (12 new `WorldPlaces.WOODS`, four kinds): **pinewood** (tall pines, light floor), **fernwood** (ferns to the knee under broad trees), **deadfall** (windthrow: fallen trunks, roots in the air, broken stumps; `ForestScatter._windfall`), **darkspruce** (dense black spruce, moss, glowing caps). Each with its own trees, undergrowth, leaves falling and sound.
- **Landmarks** (`ForestLandmarks`, `WorldPlaces.LANDMARKS`) on bare hill tops, seen from far over the crowns: **The Elder Oak** (a vast oak with a stone, a grave and a cairn), **Beacon Tower** (a ruined tower with its beacon fire always burning), **The Old Stones** (a ring of eleven tall stones, one with runes, round a dolmen). Their own marks and names on the map.
- **Wildlife on the move** (`SpawnGroup.roam`, `WildSpawns3D.drift`): herds of deer, boars, hunting wolf packs and lone bears no longer stand in one spot but wander 50-140 m at a time across the land (not into places, water or the blight). Enemies wake from 92 m (was 66) so more is seen moving.
- **Small life** (`AmbientLife`, `flapping.gdshader`): skeins of geese and flocks of small birds go over the forest, birds start up from the undergrowth before the player, crows circle over the battlefields, the hamlet, the witches and the Beacon Tower; butterflies over meadows and windfalls, leaves falling in the leafy woods (coloured by the wood), motes in the light.
- **Sounds** (`tools/audio/ambience.py`, procedural): birdsong by day (quieter in the pines, silent in the blight), wind in the high places, the nearest brook, rain, thunder, wing beats, crows.
- **Weather and happenings** (`WorldEvents`): now and then a **storm** (dark sky, thick fog, heavy rain, the trees bending hard, lightning with thunder after it); and every 4-8 minutes one of: **goblin raiders** marching along the nearest road, **a hunt** (a wolf pack chasing a herd of deer across the way in front of the player), **a robbed wagon** (a tipped wagon, its crates scattered, a fire, a chest and three bandits sharing the spoils). An announcement tells of each. Nothing of them is saved. `--events=fast` = one every 30 s, for trying out.
- Fixed on the way: trees no longer grow at the very edge of a place or find (the coarse cover grid leaked), the deadfall has no green-glowing brambles.
- **Not yet**: the sounds were made by script and not yet listened to by a person; the White Stag is still at its testing rate.
- Pictures: `docs/living_world2/`. Showcase `--only=lively` (brooks, woods, landmarks, herds, then `lively_life`: butterflies, birds, crows, storm, raiders, hunt, wagon, maps). Tests: 325 passed.

## Enchanting weapons with the White Stag's stone (2026-12-18)

- **How it is done**: drag an Enchanting Stone from the backpack onto a weapon – in the backpack, in the "In hand" slot or on the action bar. One stone, one level: from +1 up to **+9**. A weapon at +9 takes no more stones (the slot does not light up, the stone stays). Tools (axe, pickaxe) can't be enchanted; swords, daggers, clubs, spears, staves, wands and bows can. While a stone is dragged, the weapons it would go into light up green.
- **What shows it**: a white "+N" in the corner of the weapon's slot (backpack, action bar, hand) and a faint teal light in the slot; its card is titled "Iron Sword +5" with a line "Enchanted +5 / 9"; the stone's card says "Drag onto a weapon – enchant it". An announcement names the weapon and its new level. In the hero's hand the weapon shines with `EnchantGlow3D` at its level (+1 barely, +9 strong, sparks from +7), at once, even while held.
- **The glow fits every kind** (approved on all 36 weapons, `docs/proposals/enchant/all/`): swords and daggers – the edges of the blade and a soft veil round it; clubs, staves, wands – no paint on the wood, only a soft veil round the head (as wide as the head plus the glow); bows – a veil that follows the bent limb. The weapon's own light does not light the weapon itself (render layer 20), and small weapons have a weaker light.
- **Kept**: the level lives on the weapon's stack (`ItemStack.enchant`), so it moves, sorts and is saved with it (old saves load as before).
- **Not yet**: the enchantment changes only the look – no damage or other bonus yet (to be decided). Shields are not enchanted.
- **Pictures**: `docs/enchanting/` (backpack before and after, the card, the stone's card, the +6 sword in hand).
- Tests: 325 passed (new: the stone goes into a weapon; not into wood, a tool or another stone; up to +9; sorting and saving keep the level; the weapon in hand shines with its level; its name).

## The White Stag (2026-12-18)

- **A spirit of the wood** (`SpiritStag3D`, `data/enemies/white_stag.tres`): a pale, glowing stag with a light of its own and sparks round it (`EnemyDefinition.spirit` → `SpiritGlow3D`, on the deer's model ×1.25). Never more than one. It can come anywhere in the world, the Corrupted Forest too (the one exception to "only treants live there"), but never into a great place, the encampment or water.
- **For testing now about once in 5 minutes** (`SpiritStag3D`: FIRST 60, REST 180, CHANCE 0.5); the balanced values below are noted in the script and come back when testing is over.
- **How rare (balanced)**: the first comes no sooner than 4 minutes into a journey; then every minute there is a 1 in 8 chance, and after one has come and gone it stays away at least 6 minutes: about **one meeting in a quarter of an hour of play**. It steps out 45-80 m from the player, an announcement tells of it ("A White Stag walks the wood") and its mark (a pale light with antlers) shows on the minimap and the map while it is within 90 m, even in the mist. It stays 4 minutes, then melts away when nobody is close.
- **Hunting it**: timid, it runs as soon as someone comes within 9 m, a little slower than a running deer (5.8 m/s), 24 health. Brought down, it leaves the **Enchanting Stone** (always) and 1-2 Spirit Essence, and melts away instead of lying there.
- **Enchanting Stone** (`enchanting_stone`, legendary material, model in `items_gear.py`): a tiny teal pebble with cracks of light and three small crystals. `ItemDefinition.glow` makes it shine where it lies (a strong light of its colour, 4.5 m) and gives its icon a halo (`item_icons.gd` `_halo`). Nothing uses it yet: it is for enchanting weapons later.
- Only how long it stays away is saved (`stag`). Showcase `--only=stag`, pictures in `docs/white_stag/` (`game_*` from the game, the rest the first proposal). Tests: 318 passed.

## The world twice as big (2026-12-18)

- **Twice the land**: 1056 × 1152 m (was 672 × 912). The old square spreads to x ±528 (`ForestTerrain.WIDE`) and to z 576 in the south (`BOTTOM`); the Corrupted Forest covers the whole new width in the north. The great places, the encampment, the homestead and the Guardian stay where they were, but the forest itself is grown anew over the new bounds (trees, finds, camps and chests stand elsewhere than before). Old journeys load; their explored map starts again because its size changed.
- **Every great place twice and bigger**: radius about ×1.9 (20-27 m). Round its old heart a ring of thinner wood with four **outskirt clusters** (`PlaceOutskirts`: a second hut, a siege engine, a ring of stones...) and some 30 loose things of its kind. Ten new copies, mirrored and with their own names: Fallen Spires, Deepdelve Cave (under a second crag), Field of Crows, Ashford, Blackroot Shrine, Cutthroat Camp, Crone's Bog, Adder Stones, Grizzly Dell, Moonfang Den (`WorldPlaces` `"copy"`, `"flip"`). Each place has its own band in the middle and one more at every outskirt cluster, about five times as many folk as before; the elites (alpha wolf, giant bear, ancient guardian) live in both copies.
- **Small camps bigger**: finds of 6 m and more grow ×1.4 with their own pieces round them and twice the band (goblin camps of 6). There are 2× the big finds and 2.5× the small ones, 2.5× the wandering bands of animals and highwaymen, 36 more goblin camps.
- **Map**: camps and ruins held by somebody get a badge of who keeps them as soon as their land is known: dagger = bandits, skull = the dead, spider, drop = slimes, branch = treants, paw = beasts, goblin camps as before; grey once they are all dead (`MapView.keep_icon`, `keeper`). A row for them in the legend.
- **New models** (`tools/blender/forest_finds3.py`, `lost_`): ruined watchtower, fallen stone knight, aqueduct, burnt cottage, hunters' lookout, woodcutter's lean-to, sunken cistern, hill tomb, roadside shrine, two dry-stone walls (2.5-17k triangles). Ten new kinds of finds in `WildSiteLayouts2` (Old Tower, The Stone Knight, Old Aqueduct, Burnt Farmstead, Hunters' Lookout, Woodcutter's Lean-to, Sunken Cistern, Hill Tomb, Roadside Shrine, walls) and in the outskirts of the places. Sheet: `docs/wildwood/wildwood_lost.png`.
- Chests: 299 (was 110): the places' own in both copies, one in every other outskirt cluster, 60 in the open woods.
- Numbers: 1.22 million instances (was 0.6), 31,600 trees, 756 finds in the woods, 2,361 creatures in 867 bands (was 714 in 322), 43 goblin camps (was 31). Sleeping enemies keep the frame time where it was (GPU 23-34 ms at the same eight spots, the same as before). **Building the world takes ~37-38 s instead of 17**, behind the loading screen.
- Pictures: `docs/world2x/`. Showcase `--only=lands`: every great place from above and the grown camps. Tests: 310 passed.

## The Corrupted Forest before the Guardian (2026-12-17)

- **The world grew to the north**: 672 × 912 m (`ForestTerrain.NORTH`, `TOP`, `ROWS`). Nothing that stood before was moved; the old square stays -336..336, the new land is z -336..-576. Once more: raise `NORTH` (and `ROWS`, `SPLAT_ROWS`), add places and a pass with a random stream of its own.
- **Corrupted Forest**, the whole north (about a quarter of the world): `ForestBlight` grows it (black trees with green cracks, thorns, roots, sap, rocks; worse towards the Guardian), `BlightLayouts` holds its seven glades (Thorngate, Wardens' Rest, Weeping Pools, The Hollow Giant, Glade of Bones, Thornheart, Withered Circle), `WorldPlaces.BLIGHT_PATHS` its roads, `BlightAir` the dim green air and spores. `ForestTerrain.taint(p)` tells how far the blight has got.
- **Its edge** winds: tongues and bays of up to some 100 m, sharp here and fading there, with islets on both sides (`ForestTerrain._bake_taint()`, a 3 m field that the ground and map shaders read as a texture). Living and black trees mix by its value; finds inside it are kept by a treant.
- **Who lives there**: only treants with green light. 50 Blighted Treants in the woods and 12 in the glades (Ancient Bark always), six **Elder Treants** (elite, 110 health, Ancient Bark and Primal Essence always). They return after 5 and 8 minutes. Elder trees and most Forest Blooms grow there now, so all the rare things for epic sets come before the boss.
- The Guardian's Hollow and the Ancient Grove moved to the new northern edge, unchanged but for the treant he calls (green now).
- **Ancient Grove**: no enemies, nothing to gather; the **Wardens' Chest**, over five metres wide, opens once in a journey and always holds one random epic weapon (of six), coins and rare materials. New in `ChestDefinition`: `grand`, and `refill_time = 0` = never fills again.
- Map, minimap and mist cover the taller world; old journeys load, what they had explored stays explored.
- Building the world takes about 17-19 s here (more land); a picture in the Corrupted Forest costs 25 ms of GPU, less than at the homestead (35 ms).
- Pictures: `docs/blight/`. Tests: 310 passed. The elites and the boss are not balanced by play yet.

## The Corrupted Forest Guardian and the Ancient Grove (2026-12-17)

- **Guardian's Hollow** at the northern edge of the map (140, -276), with its own path, dark wood and a closed ring of rocks; the only way on is the gate in the north, shut by a seal of thorns. Behind it the **Ancient Grove** (140, -313).
- **The boss** (280 health, sleeps until somebody is within 13 m): claws, a stamp with both fists (wide ring), roots under the feet (one, three, then five places). At 66 % and 33 % of its health it roars, calls spiders and a treant, and gets faster. Who runs away or falls finds it whole. It falls once: Forest Heart, Guardian Seed, trophy, bark, essences, fragments; the seal withers and the grove stays open (saved).
- The camera steps back and leans towards it; it has lights of its own (visual layer 10) so that dark bark stands out.
- **Grove**: five elder trees (Ancient Bark), seven Forest Blooms, an Ancient Guardian and two treants (Primal Essence).
- **Real sources**: Mooncap and Forest Bloom are plants, Hardwood comes from 117 old ironwood trees, none nearer than 180 m to the start. The temporary sources from common trees and plants are gone (treants and chests keep theirs).
- **Arcane Station** stands by the homestead from the start and makes all epic gear, for testing. Later it is to be crafted (probably at the workbench) from Hardwood, Iron Ingot, Forest Bloom and the Forest Heart among others; until then the Forest Heart has no use. When each station comes to the yard is still to be decided.
- The shape of the forest moved a little (new places and trees), old journeys load.
- Not done: what the Guardian Seed is for, the Forgotten Portal. The fight is not balanced by play yet.
- Tests: 305 passed.

## Gear in four tiers in the game: stations, recipes, bow (2026-12-17)

- Three new stations by the homestead (11 in all): **Weapon Station** (weapons and shields, tiers 1-3), **Armor Station** (armour, tiers 1-3), **Arcane Station** (everything epic). Arrows are made at the workbench.
- 12 sets of five pieces, 28 weapons, 4 shields, 3 arrows and their recipes come from one file, `tools/gear/build_gear.py`. Each tier is made from the piece before it; a worn piece counts and is upgraded on him.
- Gloves have their own slot (Hands). He starts in the common Scout Armor; the old hunter, iron and druid sets are the rare tier under new ids (`ItemDefinition.RENAMED` keeps old saves working).
- The bow shoots: arrows from the backpack (the best first), drawn string, `shoot` movement, arrow count on the action bar. Nine talents and two skills of the Ranger woke up (Split Shot, Rain of Arrows): 17 of 18 skills work. Five talents still sleep, they need the wolf companion.
- Clubs can stun. Old recipes of the wooden, stone and iron swords, iron dagger, Forestblade and three old shields are gone; the things stay as finds. The anvil and the enchanting table have nothing to make until repairs and enchanting exist.
- New materials Hardwood, Mooncap, Forest Bloom, Primal Essence have temporary sources (trees, existing plants, elites, boss chests).
- Daggers and trousers are not in the bible: their recipes are our own.
- Known: forest_cave sometimes has no room for its wooden chest (a warning in the saves test). Numbers are not balanced by play yet.
- Tests: 289 passed.

## Gear in four tiers: heavy, light and weapons (2026-12-17, models approved)

- Heavy: Iron Armor, Reinforced Iron, Guardian Iron (today's Iron Guardian with gauntlets), Forest Guardian. Light: Scout Armor, Reinforced Scout, Shadow Scout (today's Forest Hunter with gloves), Forest Stalker.
  Five pieces each. Epics have light in their shoulders, a heart on the breast and their own crown (antlers / the wolf with a mask of bark).
- Twenty weapons: clubs, swords, daggers (not in the bible, our own names), bows, shields. Generators `war_sets.py`, `gear_arms.py`.
- `copper_sword` and `copper_dagger` are now the plain common models, already visible in the game; the old ones live on as `forged_copper_sword` and `forged_copper_dagger`. Their icons wait for the wiring.
- A bead thinner than its neighbours tears when a shield is made light: paint it (`lined()`), don't model it.
- Not in the game yet: items, recipes, the gloves slot, stations.

## Gear in four tiers, first line: the druid (2026-12-17, models approved)

- Four druid sets of **five pieces** (gloves are new): Druid Armor, Wildwood Druid, Ancient Druid (the forest druid with gloves and a new wreath on the breast), Forestheart Druid.
  Four staves and four wands in the same language: crook → ring with silk and runes → antlers and floating shards → ancient bark, a flower and the light of the forest.
- Generators: `gear_magic.py` (staves, wands, shared parts: mooncaps, petals, the heart), `druid_sets.py` (sets). In `armor3d.py` a part tagged `on` is only baked into
  another one: that is how light lies in the bark without costing triangles.
- Not in the game yet: no items, recipes or gloves slot. Only `wooden_staff` already looks new in the game, the plain common one.
- Pictures: `tools/render/gear_tiers.gd` → `docs/gear/`.

## Active skills (2026-12-17)

- Three skills at a time on **Q, right mouse button and R** (gamepad: LB, Y, RB); E stays for picking and opening. Six looks were proposed
  (`docs/ui/skill_bar/`), number 4 was chosen: three slots like those of the action bar, left of it, a clock and seconds while a skill rests, a flash when it is ready, its line running out while it lasts.
- 15 of the 18 skills work: Shield Slam, Bear's Challenge, Stone Wall, Whirlwind, Lunge, War Cry, Shadowstep, Fan of Knives, Smoke, Chain Lightning,
  Ball Lightning, Storm Nova, Entangling Roots, Healing Spring, Falling Star. Lingering Spell works too. The Ranger's three wait for the bow and the wolf.
- A newly learned skill takes the first free key; in the skill tree, "Your three skills" takes others by dragging. The choice is saved.
- Magic skills work with anything in hand (a better wand or staff makes them stronger), Whirlwind and Lunge need a blade, Shield Slam and Stone Wall a shield.
- Light motes right before the camera fade instead of filling the screen.
- Pictures: `docs/skills/`. Tests: 280 passed. Not balanced by play yet.

## The great circle: a new skill tree (2026-12-17)

- Four looks were proposed (`docs/ui/talent_tree/`), the **Oath Ring** was chosen. One web of 202 nodes instead of 27 talents: six paths
  (Guardian, Berserker, Assassin, Ranger, Stormcaller, Grovekeeper), three bridges (Reaver, Spellbow, Runeguard), the common circle in the middle.
- New attributes: Strength, Dexterity, Intelligence, Vitality (90 small +1 nodes). Two points a level; older journeys get the missing points and
  everything spent in the old tree back.
- 81 passives and great talents work in fights (`Prowess`): blocking, thorns, bleeding and poison on enemies, backstabs, hiding after a kill, stuns, slowing, leaping and
  double bolts, a storm that strikes by itself ... Staves burst and hurt those beside the target.
- 30 nodes sleep (shown, can't be learned, the way leads through): 18 active skills, 8 Ranger talents for the bow, allies, spells on the ground.
- Mining and gathering talents are gone with the old tree.
- Window over the whole screen: zoom, drag, trackpad gestures, the way to a talent lights up, right click takes a point back. The world is not drawn behind it.
- Not balanced by play yet.

## Mist over the unexplored map (2026-12-17)

- The map (M) lies in slow drifting mist until the player has walked there; the land shows through a little. About 48 m round him
  becomes known for good and is saved with the journey. Marks, names and the minimap's pointer to the goblin encampment wait until he comes near.
- The minimap shows only 35 m round the player, so it stays clear.
- Older saves start with the mist lifted from the start and from the places, finds and chests already found.
- Cost: about 0.6 ms a frame with the map open, 0.2 ms for every 2 m walked. The seven proposals and three strengths: `docs/ui/map_fog/`.
- Tests: 236 passed.

## Saved games (2026-12-16)

- The game saves itself: every minute, shortly after a level, kill, chest, talent, new place or something made, and when it is closed.
  A small oath ring with "Saved" glimmers under the portrait. New Game always starts a journey of its own and never touches another.
- **Continue** takes up the last journey and is the one that shines once anything is saved. **Load Game** opens a table: picture of the place,
  its name, level, time played, date; the cross (or Delete) asks and deletes.
- Nothing is held up: collecting the state 2-3 ms, writing on another thread, frame times with and without saving are the same (32 ms median).
  A journey with 300 felled things and 40 opened chests has 58 kB.
- Enemy bands count their return in `EnemyBands3D._wait` instead of timers, so it can be saved.
- Checked by playing, closing and loading in a separate run: every part came back the same.
- **Pause menu** on Esc (gamepad Start), when no window is open: Resume, Main Menu, Quit Game in the title's steel buttons. Both ways out save first;
  the title is back in about 2 s.
- Tests: 229 passed.

## The name, the loading screen, the title screen (2026-12-16)

- **Logo**: own lettering drawn by `tools/blender/title_logo.py` (the O is a broken oath ring, the T a sword) and an
  emblem, in six materials. The loading screen uses the gold one (`assets/title/`).
- **Loading screen** (`LoadingScreen`): emblem, name, a line that shows real progress and what is being made. The world is
  therefore built in steps; checked that the forest is identical to one built in one go, about 0.4 s slower of 13.
  The line still stands still for 1–2 s in places (passes that run on the main thread). Godot's own splash is off.
- **Title screen**: the game now starts here. The giant bear breathes, looks after the pointer (or about by itself) and its breath
  smokes; fireflies wander and light up the grass and its fur; the camera drifts. Steel logo and buttons straight on the picture
  (no frame), mouse, arrows or W/S, Enter, gamepad. New Game: the bear strikes, dark, loading screen, the world.
- About 49 FPS in the 1600 x 900 window (M1), usable 1.5 s after the start. The proposals that lost are in `docs/title/`.
- Tests: 209 passed.

## Crafting: eight stations, 44 recipes, the window (2026-12-16)

- **The yard** (`StationYard`): all eight stations stand west of the Old Homestead, for now from the start and for free; the
  campfire is the one in the Clearing. Ground trodden round them, fires in the furnace and the stove, two lamps. Runs last and
  draws no random numbers, so nothing else in the world moved.
- **Crafting**: E at a station opens `CraftingWindow` – recipes with the number that can be made, filters, what the item does,
  have / need, amount, the station's own verb. Rules in `Crafting` (checks materials and room, then takes and gives at once).
- **Recipes** (`data/recipes/`): furnace 2, tanning rack 7, workbench 9, anvil 10, alchemy table 5, enchanting table 7,
  campfire 2, cooking station 4. Crafting gives experience.
- **New items**: 11 models from `tools/blender/provisions3d.py` (potions, bandage, meals, water, spirit essence, bear claw), five
  weapons that had a model but no item, ingots, planks, glue. Water is drawn from the wells with E. Some meals and the bandage
  heal over time (`heal_time`). Bears drop claws, the treant and the shaman spirit essence.
- A weapon used up as material leaves the hotbar and the next one is taken in hand.
- Tests: `_test_crafting` (18 checks), 197 together. The yard costs 4 ms of GPU time (29 FPS with it, 33 without; 29-30 in the open forest). Pictures: `docs/crafting/`, `--only=craft`.
- Known: no potions, dishes and gear whose systems are missing (mana, frost, poison, bows, backpacks, torches); planks and glue
  wait for building; enchanting existing items is not possible; finished gear still drops from enemies and chests as before.

## A world twice as large, 71 more models, 279 finds (2026-12-16)

- **World**: 672 × 672 m (was 480, 1.96× the area). The inner forest keeps its layout; round it a new ring with three lakes
  (Frost Mere, Mirror Tarn, Heron Water), eight named woods, a second heath hill, two homesteads, 12 meadows and eight paths.
- **Four new places**: Old Battlefield (skeletons), Witches' Hollow (corrupted trees, spiders), Forsaken Hamlet (bandits),
  Serpent Stones (skeletons, slimes), each with its layout, inhabitants, chests and map icon.
- **Models**: `tools/blender/forest_finds2.py` → the wildwood kit, 321 k triangles together, at most ~13 k each: `lore_*` 17,
  `folk_*` 19, `war_*` 14, `hex_*` 10, `dell_*` 11. Sheets: `docs/wildwood/wildwood_{lore,folk,war,hex,dell}.png`.
- **Finds**: `WildSiteLayouts2` = 58 new kinds next to the first 37; 279 in all. Fires can burn at a height (the beacon).
- **Density as before**, everything in proportion to the area: trees 6770 → 13666, finds 140 → 279 (nearest ~11 m away, 2 % of
  spots farther than 25 m, both as before), bands 142 → 280, creatures 330 → 650, goblin camps 19 → 31, chests 57 → 109.
- **Speed** against the last commit on the same machine: the same frame rate (33-34 against 34-35 FPS); building the world takes
  13.4 s instead of 7.1 s.
- Pictures: `docs/finds/new_places.jpg`, `second_set_1..5.jpg`, `world_map.jpg`. Tests: 179 checks, numbers raised to the new size.
- Known: the longer loading; visited finds are still not saved.

## Finds in the woods: 71 models, 140 small places (2026-12-16)

- **Models**: `tools/blender/forest_finds.py` → the wildwood kit, 212 k triangles together, at most 14 k each:
  `rune_*` (15: standing stones, markers, dial, gates, stone heads, cairns, carved oak), `old_*` (22: ruined cottages,
  chimney, shed, carts, boats, broken tower, graves, shrines, idols, scarecrow, gibbet, boardwalks, high seat),
  `camp_*` (24: tents, bedrolls, fires, seats, gear, racks, cage, barricades, woodcutters' and charcoal burners' things,
  lamp, hives), `giant_*` (10: fallen trunks, stumps, roots, mushrooms, bones). Sheets: `docs/wildwood/wildwood_{rune,old,camp,giant}.png`.
- **Places**: `WildSiteLayouts` = 37 kinds (objects, ground, lamps, fires, inhabitants, chest); `ForestWildSites` scatters
  about 140 of them with its own random stream, each with room of its own, turned and mirrored, open towards the camera.
  Nearest find from any spot: ~11 m on average. No enemies at finds within 62 m of the Clearing.
- **Life**: bands at finds (back after 7 minutes), 6 of the goblin camps are now real camps, 27 chests stand at finds
  (57 in the world). Finds have names (20 XP for the first of each name) and a small diamond on the maps once visited.
- Speed and loading measured against the last commit: the same within the noise of the machine.
- Pictures: `--only=finds` → `docs/finds/`. Tests: 3 new checks (finds, distances, names), the kit and chest checks widened.
- Known: what is visited is forgotten when the game ends (nothing is saved yet); cottages have no roofs to walk under
  by design; finds are scenery, nothing in them can be used except the chests and plants.

## Running, dodge roll, fighting on the move, better lightning (2026-12-16)

- **He runs** (5 m/s, was a 4.2 m/s walk). New clips from `tools/blender/hero_moves.py`: walk, run, running backwards, roll, two
  cuts, spell, picking. All enemies and animals chase 1.19× faster, so who can outrun whom stays as it was.
- **`HeroAnimator`** mixes them itself: the legs follow the ground covered, the upper body strikes or casts over running legs, the
  back twists to the target, he backs off facing it, leans into turns; changes melt into one another.
- **Stutter**: the camera followed the 60 Hz physics position while the hero was drawn between ticks. It now follows what is drawn
  (measured at ~30 FPS: the offset jumped up to 8 cm between frames, now 0.5 cm) and looks a little ahead.
- **Dodge roll** (Space / pad B): 4.3 m, nothing hits him on most of it, breaks off a swing, short rest after it.
- **Fighting**: slowed less while striking (wand 75 %, blades 65 %, tools 35 %), holding the button goes on, forehand and backhand
  alternate, a small step into the blow, a streak behind the blade, dust under running feet.
- **Lightning**: gathers at the wand's tip, forked bolt tied to the wand, flash, ground wave, sparks, current over the enemy.
- **Enemy missiles**: the goblin mage's fireball and the shaman's crystal burn (`assets/shaders/fx/flame.gdshader`): a head with a
  licking tail, a burst with a flash, a wave on the ground, embers and smoke. Venom and web are lit by the place. Looks only.
- Tests: `_test_moves`. Pictures: `docs/hero/hero_moves.png`, `docs/hero/moves_*.jpg`, `docs/hero/fireball*.jpg`.
- Known: fighting while moving is easier than it was; enemies' damage was not changed for it. No sounds yet.

## Treasure chests in the world (2026-12-16)

- Content Bible chapter 12 (a private PDF, not in the repository): 30 chests. 21 wooden (three homesteads, wolves, bears, the cave, 15 hidden in
  the woods), 5 bandit (hideout, goblin encampment, ring of stones), 3 ancient (Ancient Ruins, Plateau Ruins), 1 boss chest
  under the corrupted tree.
- `ChestDefinition` (`data/chests/`): loot lines, special finds drawn by weight, guards, experience, refill time.
  `TreasureChest3D` opens (lid, light, loot hops out, the modelled treasure disappears); `WorldChests3D` places them, seeded, on free
  ground in sight of the camera. E opens them through `Forager3D`, the prompt and the maps know them.
- Bandit, ancient and boss chests stay shut while aggressive creatures are within 7 / 8 / 10 m.
- They fill up again after 15-45 minutes once the player is 60 m away.
- A chest is drawn on the maps after the player has been within 16 m, until it is opened.
- Tests: 165 checks. Pictures: `--shots --only=chests`, `docs/ui/chest_*.jpg`.
- Known: no Corrupted Forest Guardian and no Guardian Core yet, so the boss chest gives epic gear and treant materials instead; no
  Bandit Key (the bible's 10 % drop), guards do that job; opened chests are not saved between runs.

## UI in the minimap's look, equipment, levels and talents (2026-12-16)

- **One look**: `UiStyle` holds the minimap's tones, rings and key badges; `WoodPanel` is the quiet dark panel with a hairline
  edge (the gold frame stays the minimap's own; the action bar has no panel), `GameWindow` the full-screen menu (own key, Esc, one at a time, the game pauses). The map uses it too.
- **Character and backpack** (I, B or Tab): the hero in 3D with eight places to wear things round him, the weapon in hand, his
  numbers; the backpack with filters, sorting, splitting; the action bar. Drag between all of them, right click does the obvious.
  Cards compare a thing with what it would replace and show set bonuses.
- **Action bar**: ten keys (1-9, 0), any weapon, tool or food; new finds take a free key. New icons for the sword, wand, axe,
  pickaxe and coins, rendered from their models.
- **Equipment**: 12 armour pieces in 3 sets, 3 shields, 6 rings and amulets, 8 more weapons; worn armour shows on the hero. They
  drop mostly from elites. The player starts with the Forest Hunter set, a shield and a pendant in the backpack.
- **Levels**: experience for kills, felling, mining, picking and discovering places; each level = 1 skill point, +1 health.
- **Talents** (K or N): Warrior, Ranger, Survivor, 9 talents each, ending in a great one (Oathless Fury, Forked Lightning, Second
  Wind). All 27 work in the game and can be taken back. Pictures composed from our models: `tools/render/talent_icons.gd`.
- **HUD**: portrait in a light ring with the level on a diamond, health in a translucent box, menu buttons as slots with
  pictures of their own models (`backpack`, `talent_book` in `treasure3d.py`), experience bar, loot feed, announcements, boss bar, damage numbers,
  controls on key badges (H). Berries and meat heal.
- Tests: 154 checks (dragging with a real mouse, every item, all talents, levels, windows). Pictures: `docs/ui/`.
- Known: nothing is saved between runs yet; no crafting, so gear comes only from drops; bows, staffs and the spear are not
  items yet (no shooting animation); things can't be thrown away; texts are in English only.

## A living world: places, creatures, gathering (2026-12-15)

- **World 480 × 480 m** (was 240): 13 meadows, 34 glades, three ponds, named woods, a third homestead, and the six places
  of `WorldPlaces` (Wolf Territory, Ancient Ruins, Forest Cave, Ancient Forest Shrine, Bear Territory, Bandit Hideout) on
  side paths. Danger grows outwards. Built from `LocationLayouts` by `ForestLocations`; objects block by their real
  outline (`tools/world/bake_footprints.gd`). All are on the map and minimap.
- **All 16 creatures move**: `tools/blender/creatures_rig.py` adds skeletons, weights and clips (idle, walk, run, attack,
  cast, hurt, die, graze, howl) to the finished models in ~10 s. Sheets: `tools/render/anim_sheet.gd`.
- **Enemies** (17 `EnemyDefinition`s, the Chieftain is a big Forest Goblin): four tempers (aggressive, neutral, skittish,
  timid), run and walk clips, second attacks (web, roots that hold, stomp, howl, crystal volley, thrown knife), poison and
  slowing (`StatusEffects`), loot tables from the Content Bible, elites with a name over a wide bar. The old goblin
  models are gone.
- **Who lives where**: `EnemyCamps3D` = 15 goblin camps + the encampment (Chieftain, Goblin Shaman); `WildSpawns3D` = 96
  bands, 229 creatures from `data/spawns/`. Those more than ~66 m away sleep (hidden, no processing).
- **Gathering**: 7 ores (pickaxe), 12 plants and loose things (branches, flint, feathers...) grow by region; E picks what
  the prompt offers. 60 inventory slots; plants and materials show as a grid of icons with counts.
- A faint light goes with the player so creatures read in the shade; the target outline draws only the silhouette; the red
  flash when hurt keeps to the screen's edges. Screenshots moved to `scripts/main/showcase.gd` → `docs/living_world/`.
- Tests: 115 checks (tempers, every enemy's clips and loot, second attacks, spawns, sleeping, picking).
- Known: felled trees, ores and plants don't grow back; the bible's drops without a model (Goblin Ear, Spirit Essence,
  Alpha Fang, Bear and Giant Claw, Shaman Staff) are left out; the shrine has no boss (no model); no path finding,
  creatures only side-step trunks; loading takes ~10 s.

## Goblin Mage, model only (2026-12-15)

- `creatures/goblin_mage.gltf`: the Forest Goblin (the warrior) with an ember staff and an autumn-red leaf mantle,
  12.7 k triangles. Made by `goblin(mage=True)` in `creatures.py`, so both goblins share one body.
- The pair is meant to replace the game's older `goblins/goblin_warrior.glb` and `goblin_shaman.glb`.
- Not done: no skeletons or animations, so the older pair stays in the game for now.

## Small locations, object sets (2026-12-15)

- Content Bible chapter 13: 64 models in 37 families in the wildwood kit, made by `tools/blender/locations.py` from the
  kit's own granite, cut stone, bark and foliage, at most 15 k triangles: Wolf Territory `wolf_*` (13), Ancient Ruins
  `anc_*` (16), Forest Cave `cave_*` (19), Ancient Forest Shrine `shrine_*` (16). The goblin camp keeps `gob_*`.
- `cave_entrance` and `wolf_den` are really hollow (the cave is 4 m wide and 8 m deep). Teal signs = the old people,
  crimson = the corruption.
- `tools/render/location_sheet.gd` puts each location together with its inhabitants -> `docs/locations/`; its layouts
  are a starting point for placing them in the world. Single models: `kit_sheet_3d.gd` (wolf, ancient, cave, shrine).
- Not done: not placed in the world (`ForestSettlement`), no collisions, spawns or lights in the game.

## Elite enemies, models only (2026-12-15)

- Content Bible chapter 9.3: `alpha_wolf`, `giant_bear`, `goblin_shaman`, `ancient_guardian` in
  `assets/source_models/creatures/`, 18-27 k triangles, front = +Z, real size (1.7-2.7 m tall).
- `tools/blender/elites.py` takes the finished parts of the wolf, bear, goblin and skeleton, reshapes and recolours
  them and adds their own gear, so a change in `creatures.py` carries over. Sheet: `docs/creatures/elites.png`.
- The game's current shaman (`goblins/goblin_shaman.glb`, rigged) is a different, older model and stays in use.
- Not done: no skeletons or animations, no `EnemyDefinition`s, drops or places in the world.

## Chests, unique finds and processed materials, models only (2026-12-15)

- Content Bible chapter 12: `chests/<id>.gltf` (`wooden_chest`, `bandit_chest`, `ancient_chest`, `boss_chest`), 9-17 k
  triangles, loot inside; nodes `Body` and `Lid` (origin = hinge, about -105 degrees round x opens it). 7 finds and the
  5 materials of chapter 5.1 in `items/<id>.gltf` with icons. Generator `tools/blender/treasure3d.py`, sheet
  `docs/wildwood/wildwood_treasure.png` (`model_sheet.gd -- --sheet=treasure`).
- Not done: no opening, loot tables, `ItemDefinition`s or effects; nothing placed in the world.

## Weapons and armour, models only (2026-12-15)

- 22 weapons, arrows and shields (`tools/blender/arms3d.py` -> `weapons/`), sheet `wildwood_weapons.png`.
- 3 armour sets of 4 pieces (`tools/blender/armor3d.py` -> `armor/<set>.gltf`), worn through `HeroOutfit`.
  Pieces are skinned meshes named by item id; they replace the hero's clothes of that part. Sheet `wildwood_armor.png`.
- Icons of all 34 from `tools/render/item_icons.gd`.
- Trap: DECIMATE gets stuck on thin or ragged shells and leaves them both heavy and crumpled. Plates are therefore
  thick inside, and mail is baked onto a smooth body (`mail_body`); the script warns when a part did not get lighter.
- Not done: no `ItemDefinition`s, equipping, armour values, shooting or recipes.

## Crafting stations, models only (2026-12-15)

- The 8 stations of the Content Bible's chapter 5 as `assets/source_models/stations/<id>.gltf`: `workbench`, `campfire`,
  `furnace`, `tanning_rack`, `alchemy_table`, `anvil`, `enchanting_table`, `cooking_station`. Life-sized, one mesh each,
  3–10 k triangles, front = +Z, feet at y = 0.
- `tools/blender/stations3d.py`: the kit's timber, granite and crystals, plus two new textures (`timber`, sawn wood;
  `suede`, scraped skin). Sheet with the hero: `docs/wildwood/wildwood_stations.png`.
- Fires are embers only; flames, smoke and light belong to the game (`ForestFx`).
- Not done: no crafting, recipes, building or collision; no station stands in the world yet.

## New hero (2026-12-15)

- `tools/blender/hero_sculpt.py` → `assets/source_models/hero/wanderer.gltf`: the hero sculpted and baked like the
  creatures (36 k triangles, one 2048 px texture set + fur). Same bones and animations as `hero.glb`; arms
  off the body, feet apart, and the feet meet the ground while walking.
- Clothes are separate meshes (`Head Torso Belt Arms Hands Legs Boots Cloak`) so armour can replace a piece.
- In the game since the user approved it: model path in `scenes/player/player_3d.tscn`, `Player3D.grip` moved to the
  new fist. The old `hero.glb` stays only for the comparison sheet and a test.
- Pictures: `docs/hero/hero_sheet.png` (`tools/render/hero_sheet.gd`), `docs/hero/hero_in_game.png`.

## Raw materials: ground models and icons (2026-12-15)

- The 30 items of the Content Bible's chapter 2 (`Forest_Biome_Content_Bible_v1.pdf`, the user's) as
  `assets/source_models/items/<id>.gltf` (0.1–6 k triangles) and `assets/icons/<id>.png` (128 px).
- `tools/blender/items3d.py` makes the models, `tools/render/item_icons.gd` photographs the icons from
  them. Sheets: `docs/wildwood/wildwood_items.png`, `docs/wildwood/item_icons.png`.
- The old `tools/drop_*` models moved here. Visible in the game: dropped wood is now split firewood, and the
  wood and stone icons left over from the 2D game are replaced.
- `slime_gel` uses the slime's jelly shader through its import settings (material `WW_slime`).
- Not done: no `ItemDefinition`s for the 28 new items, nothing drops them yet.

## Minerals and plants to gather, models only (2026-12-15)

- 7 minerals (`ore_stone|flint|coal|copper|iron|crystal|ancient`) and 12 plants (`greenleaf`, `bloodroot`,
  `moonflower`, `glowcap`, `sunpetal`, `thornweed`, `frost_fern`, `wild_berry`, `white_blossom`,
  `nightshade`, `spirit_bloom`, `ancient_flower`), 3 variants each, in the Wildwood kit and its
  catalog (categories `ore`, `herb`); lumps to pick up in `items/`. 0.3–7 k triangles.
- `tools/blender/resources3d.py`: the rocks are the kit's own broken granite with ore seated in it; the
  plants are bent cards from a new painted atlas (`textures/herbs.png`). Builds in seconds.
- `ForestScatter` keeps the original material of surfaces named `glow`, `metal` or `gloss`.
- `creature_sheet.gd` became `model_sheet.gd` (creatures, minerals, plants) → `docs/wildwood/wildwood_minerals.png`,
  `wildwood_plants.png`, with a group picture among the older kit.
- Trap: Godot doesn't re-import a glTF when only its `.bin` changed; `resources3d.py` drops the cached import.
- Not done: no items, icons or `HarvestableDefinition`s yet, nothing placed in the world.

## Creature kit, game-ready (2026-12-15)

- The 11 creatures as light models in `assets/source_models/creatures/<id>.gltf`: 12–26 k triangles
  (were 46–110 k; the hero has 19 k), 2–3 surfaces each, real size, feet on the origin, facing +Z.
- `tools/blender/creatures_game.py`: bodies and gear decimated, with colour, normals, roughness/metal and
  glow baked from the detailed models into one texture set per creature; every fur lock, leaf and
  moss blade keeps its place as 3 triangles, with the shading between locks painted on the roots.
- The slime's jelly has its own see-through shader (`assets/shaders/world/slime.gdshader`), assigned in
  the import settings of `forest_slime.gltf`. Textures import VRAM-compressed with mipmaps.
- `tools/render/model_sheet.gd` → `docs/creatures/godot_sheet.png`; new check in test_world3d (80).
- Not done: no skeletons or animations, no `EnemyDefinition`s, not placed in the world.

## Creature kit: 11 animals and enemies, models only (2026-12-15)

- Deer, Wild Boar, Wolf, Rabbit, Bear, Forest Goblin, Forest Skeleton, Giant Spider, Corrupted
  Treant, Forest Slime, Forest Bandit in `tools/blender/creatures.blend`; pictures in
  `docs/creatures/` (`lineup.png` at true relative sizes, `creatures.png` the labelled sheet).
- New technique, `tools/blender/sculpt.py`: bodies are signed distance fields (parts melt into each
  other, get carved and displaced), meshed, decimated and painted per vertex with occlusion; fur,
  leaves and moss are real layered locks that follow the surface. `creatures.py` holds the designs.
- Look: dark fantasy with heavy silhouettes and muted colours; only what is hostile has glowing eyes.

## Cleanup: Wildwood 3D is the only version (2026-12-15)

- Removed the 2D game: its scenes, scripts (2D player, camera, level, props, building,
  crafting, interaction, 2D enemies, HUD windows), data (props, recipes, building pieces,
  characters, stations, 2D harvestables, the hammer), sprites, the Kenney model packs it was
  rendered from, the sprite render tools, the level builder and the 2D tests.
- Brightwood is archived, not deleted: models, ground textures, generator and sheets in
  `archive/brightwood/` (Godot ignores `archive/`; its README says how to bring it back).
  The world no longer switches kits (`ForestWorld.MODELS_DIR` / `GROUND_DIR`); the
  encampment fallback and flagstones for kits without goblin pieces are gone.
- Shared definitions trimmed to what the 3D game uses: `WeaponDefinition` (no 2D reach,
  windup, hitstop, character sheets), `EnemyDefinition` (no sprite sheets or 2D movement),
  `HarvestableDefinition` (no prop links), `ItemDefinition` (no building pieces);
  `InputProvider` (no dodge, interact, building actions or pointer). Project input map and
  physics layer names to match; renderer pinned to Forward+.
- Folders without the "3d" suffix now: `scripts/{main,world,player,enemies,camera}`,
  `scenes/{main,player,enemies,world}`, `assets/shaders/world`,
  `assets/source_models/wildwood` (was `wildwood_3d`), `docs/wildwood`. Item icons in
  `assets/icons/`. `wildwood.py` builds only the 3D kit (`3d` arg no longer needed).
- Fresh kit contact sheets in `docs/wildwood/` (trees, undergrowth, rocks, wood, built,
  goblin). New README, CREDITS, CLAUDE.md, TECHNICAL_SPEC for the 3D game.
- Tests: test_world3d 79/79 (the Brightwood checks went with it); main scene, viewer and
  screenshot run without errors or warnings. Older entries below describe the 2D game
  and paths as they were.

## Bigger world: meadows, glades, a goblin encampment; minimap and full map (2026-12-15)

- The world is **240 × 240 m** (was 160): the old forest in the middle, a new ring of woods
  round it, the path runs on to both edges. Five **meadows** (golden grass in drifts,
  wildflowers, a few big lone oaks and birches, a log or boulder) and ten small **glades**.
- **Goblin encampment** in the east, up a side path from the farm: a palisade of
  sharpened logs with skulls, a gate hung with skulls, horns and red banners, spike
  barricades outside, two watchtowers, the chieftain's long hut, a big fire pit with real
  flames and smoke, totems, hide tents, drying racks, bone piles. All new models in Blender
  (`tools/blender/goblin_camp.py`, 20 models), in the Wildwood kit's realistic language –
  greyed logs, old thatch, granite – plus new hide, goblin-cloth and bone textures.
- 13 goblins live there in 4 bands (by the fire, under each tower, among the tents), led by
  the **Goblin Chieftain** – a big warrior (×1.4), 34 HP, hits for 6, barely staggers,
  drops 25–40 coins. Woodland camps: 10 (was 5) over the bigger world; 43 goblins in all.
- **Minimap** (top right): the world painted as an old map round you, north up, in a wood
  ring with gold edges and an N; the name of the place underneath (Meadow, Still Pond,
  Goblin Encampment...); the encampment is pointed at from the rim. The resource list moved
  under it.
- **Full map on M**: the whole world on a framed sheet over the paused game – contour
  lines, hill shading, painted woods, the pond, paths, buildings, the palisade ring; camps
  (red, grey once cleared), the encampment with its goblin count, places named in a map
  hand; legend; wheel zoom, drag, Space finds you, M / Esc closes.
- World build stays ~5–8 s although the world is 2.25× bigger: path distance and the
  meadow mask are baked to grids, ground cover reads density from a 1 m grid.
- Tests: test_world3d 86/86 (+26: world size, meadows open, encampment pieces, no trees
  inside, the gate open and the ring closed, the side path, level ground, 4 bands and 13
  goblins, the chieftain, map canopy, place names, minimap follow + caption, map view
  maths, M binding, map pause); harvest, inventory, combat, building green. The 2D smoke
  test fails 2 checks (player leaves the 2D world) only with the uncommitted local edits to
  `scenes/main/main.tscn` & co.; it passes on the committed tree.
- Known: no fog of war yet; the map's tree crowns are trees only (no bushes); camps are not
  named; Brightwood has no goblin pieces (its encampment is a fence ring with a hut).

## Storm wand with auto-targeted lightning, more goblin camps (2026-12-15)

- New weapon on hotbar slot 2 (sword 1, axe 3, pickaxe 4): the **storm wand** – dark ash,
  silver bands, a glowing pale-blue crystal (Blender, `combat3d.py`, + icon). The hero points
  it (new `zap` animation) and a lightning bolt streaks out: a white-blue spark with a
  crackling jagged trail and blue light, steering after its target, bursting in sparks.
  3 damage (warrior in 4 bolts, shaman in 3), range 15 m, 0.6 s per cast; trunks and rocks
  stop it.
- Auto-targeting while the wand is in hand: the nearest goblin within range gets a pulsing
  gold outline, a gold ring at its feet and its health bar; it sticks unless another is
  clearly closer; the next one is picked when it dies. Nothing is marked with the sword or
  tools.
- Goblin camps: 7 instead of 4 – a new one on the far shore of the pond, across from the
  starting homestead, and 4 random woodland camps instead of 2 (plus the ruins and the
  stone ring).
- Tests: test_world3d 60/60 (+8: wand selection, marking, bolt hit, kill, re-targeting,
  unmarking, the pond camp); all 2D suites green.
- Known: you can't pick a target yourself yet; the wand doesn't harvest; the outline also
  wraps the shaman's glowing staff stone.

## Combat in 3D – sword, health, goblin warriors and shamans, coins (2026-12-15)

The first fights of the 3D world, on the 2D game's combat contract (`HealthComponent`,
`HitInfo`, `receive_hit()`).

- Goblins built in Blender (`tools/blender/combat3d.py`, reusing the hero's builder), after
  the reference the user gave (a hand-painted goblin on Sketchfab) but in our realistic
  textured look: hunched, olive warty skin, huge leaf ears, a long hooked nose, tusks,
  rust-red tunic. Warrior: spiked leather pauldron, round plank shield, crude iron cleaver.
  Shaman: paler, moss-brown ragged hooded cape, bone necklace, gnarled staff with a glowing
  ember stone. Actions idle, walk, attack / cast, hurt, die.
- The hero: a steel short sword (new model) on hotbar slot 1 (axe 2, pickaxe 3), a new
  `slash` animation, `hurt` and `die`; 20 health with a HUD bar, a red flash when hit, slow
  regeneration out of combat; falls at 0 and gets up at the spawn ("You have fallen").
- Enemies: camps of 2 warriors + 1 shaman at the ruins, the stone ring and two more spots in
  the woods (4 camps). They wander round their camp, notice you at ~11–14 m, alert the camp;
  warriors charge and hack (3 dmg), shamans keep ~5.5 m away and throw dodgeable fireballs
  (4 dmg, need a clear line). Sword: 4 dmg, cleaves – warrior (10 hp) in 3 cuts, shaman
  (7 hp) in 2; axe / pickaxe 2. Hits flash, stagger and shove them; health bars over them.
  They give up past the leash or when you fall. A cleared camp returns after 2 minutes.
- Loot: a dead goblin spills 4–9 (warrior) / 6–12 (shaman) gold coins in piles; walking over
  them adds them to the inventory (new item `coin`, counter top right).
- `--shots` now also fights the nearest camp (12–17).
- Fixed on the way: a shove on the player kept adding to their walking speed.
- Tests: test_world3d 52/52 (+18 for combat: chase + hit, sword kills, coins drop and get
  collected, fireballs burn, the shaman keeps distance, falling and reviving, regeneration,
  camps away from the spawn and calm); smoke 94, harvest 28, inventory 24, combat 24,
  building 63.
- Known: the shield doesn't block yet; no dodge; goblins path straight (they slide along
  trunks but can get stuck behind big rocks); coins don't buy anything yet.

## Gathering in 3D – axe, pickaxe, felling, mining, pickup (2026-12-15)

The first gameplay of the 3D world, reusing the 2D game's gathering data and systems.

- Hotbar with a stone axe (1) and a stone pickaxe (2) – the 2D `Toolbar`, `ToolBelt`,
  `Inventory`; the tool is held in the hero's right hand (new Blender models,
  `tools/blender/tools3d.py`).
- Left click / J swings (new `chop` animation in `hero.py`): the hero turns to the nearest
  tree or rock in reach and the blow lands half way through. Axe: 3 damage to trees, 1 to
  rocks; pickaxe the other way round (the existing `harvest_damage`).
- Trees (all 9 families, 10 hp: 4 axe swings) shake and throw chips, then topple away from the
  player with dust, leave a stump and drop 3–5 wood; free-standing rocks (9 / 15 hp) crumble
  and drop 2–3 / 4–6 stone. Cliff rocks and settlement stones are not mineable.
- Drops hover and glint over the grass; walking within 2.4 m pulls them in; wood and stone
  counts top right (`ResourcePanel`). A full inventory leaves them on the ground.
- New data: `data/harvestables/forest_tree|rock|boulder.tres` (`families_3d`, drop model,
  stump family); `WeaponDefinition` 3D fields (reach_m, arc, swing time, hit moment, model).
- `--shots` now also fells the tree nearest the spawn and picks up its wood (06–11).
- Tests: test_world3d 34/34 (11 new: tools, facing, felling in 3–5 swings, stump collision,
  drops, pickup, pickaxe on rock, axe weak on rock); smoke 94, harvest 28, inventory 24,
  combat 24, building 63 – all pass.
- Known: no regrowth yet; felled trees don't remember across runs (no saving); the swing
  is one-handed; holding the button doesn't repeat (press again, one press is queued).

## Wildwood – realistic huts and ruins (2026-12-15)

Brightwood's buildings brought over to the main (Wildwood) world, remade in
Wildwood's realistic style so they fit its trees and rocks.

- `tools/blender/wildwood_build.py`: 13 built families (33 models, 48k tris) –
  log cabin, well, firewood stack, crates and barrel, hay rick, split-rail
  fence, signpost, ruined walls / arch / pillars, standing stones, reeds, lily
  pads. Reuses the kit's textures plus new `planks`, `thatch`, `stone_block`.
- The Wildwood world now runs `ForestSettlement` too (same sites as
  Brightwood); flagstones on the path and extra flowers stay Brightwood-only
  (they need `paving`). Trees 791 → 747, as in Brightwood.
- `ForestScatter.sites` names the built places; the forest viewer adds
  close-up shots of them (08_homestead … 11_stone_ring).
- `kit_sheet_3d.gd`: `built` group (own sheet), `--groups=`, Wildwood output
  to `docs/wildwood_3d/` so it doesn't overwrite the 2D kit sheets.
- Tests: test_world3d 20/20 (Wildwood now checked for homesteads and ruins),
  smoke test 94/94. Viewer: ~30 ms GPU per frame at the clearing, unchanged.
- Known: the farm sits deep in the forest and is hard to see from above; the
  plateau ruins are partly under the canopy.

## Brightwood – second look for the 3D world (2026-12-14)

A sunny, painterly, saturated variant of the 3D forest, inspired by the look of modern
fantasy survival games (style only, all art procedural and original). The Wildwood world
stays the main scene, unchanged; both can be compared side by side.

- **Kit** `tools/blender/brightwood.py` + `brightwood_tex.py` (215 models, 213k tris):
  reuses the Wildwood generator so every family and name matches, with new painted
  textures (smooth grey-olive bark, light chiselled stone, planks, thatch, cut stone blocks),
  a pale foliage atlas tinted by a saturated palette, a new broadleaf tree (slender trunk
  forking into puffy leaf clumps lit as balls), chiselled pale rocks with bright moss caps,
  and new families: fence, ruin wall/arch/pillar, hut, well, signpost, log pile, crates,
  standing stone, paving, reeds, haystack, lily pads. Ground: lush lawn, golden dry grass,
  warm tan dirt, pale pebble gravel.
- **Contact sheets** `tools/render/kit_sheet_3d.gd` (renders the glTF models with the world
  shaders) → `docs/brightwood/brightwood_*.png`; world shots `docs/brightwood/world_*.jpg`
  next to `compare_wildwood_*.jpg`.
- **World**: `ForestWorld.kit` + `KITS`; `scenes/main3d/main_3d_bright.tscn`; viewer takes
  `-- --kit=brightwood`. Bright sky with procedural clouds, higher sun, light haze, no
  volumetric fog, blue-teal pond, softer grade. `ForestSettlement` adds homesteads, ruins,
  a stone ring, path flagstones, reeds and lily pads on its own random stream.
- Tests: `test_world3d` 18/18 (6 new Brightwood checks), smoke test 94/94.
- Performance: same as Wildwood on the same run (62.4 vs 63.2 ms GPU; the machine was
  slower than in earlier sessions, where Wildwood measured ~40 ms).
- Known: the 2 homesteads take forest room, so 747 trees instead of 791; fences are
  sparse where the yard meets trees or slopes; puffy crowns are alpha cards (overdraw).

## Hero 01 – new player model + loading screen (2026-12-14)

- `tools/blender/hero.py` builds the hero procedurally in Blender: a ~1.8 m bearded man in a hooded
  oxblood wool cloak, worn linen tunic, dark sleeves and trousers, tall leather boots with straps,
  belt with buckle and pouch, chest strap. Painted numpy textures with normal maps (linen weave and
  dirt, wool nap, leather creases, skin, hair). 19-bone rig, skinned by distance to the bones;
  idle (breathing, 3 s) and walk (0.72 s stride) actions. → `assets/source_models/hero/hero.glb`
  (19k tris), check renders in `docs/hero/`.
- `Player3D` uses it instead of the Kenney archer; walk animation speed follows ground speed.
- Main 3D scene shows a loading screen ("Growing the forest…") while the forest builds and the first
  frames compile shaders, then fades it out.
- Known: the face is simple (lofted, no sculpt) – fine at game distance, not for close-ups; the
  cloak is skinned, not simulated; no run/attack animations yet.
- Tests: world 3D 12/12, smoke 94/94.

## World 3D – the 3D forest is the main world, walking player (2026-12-14)

- **Main scene is now 3D**: `scenes/main3d/main_3d.tscn` – the forest world + `Player3D` (Kenney
  archer, idle/walk, 4.2 m/s, keyboard/gamepad through the usual `InputRouter`) + `FollowCamera3D`
  (55°, wheel zoom). The player follows the terrain, stops at cliffs, the pond and the map edge,
  and walks round trunks, rocks, stumps and logs (1,115 cylinder colliders).
- Prototype code moved into the game: `scripts/world3d/` (`ForestWorld`, `ForestTerrain`,
  `ForestScatter`, `ForestFx`, viewer), `assets/shaders/world3d/`; `prototypes/` removed. The
  forest viewer is `scenes/world3d/forest_viewer.tscn`.
- Renderer: Forward+ on desktop (Mobile override for mobile). The 2D game (`scenes/main/main.tscn`)
  is unchanged and still has all mechanics; `-- --autotest` from the main scene forwards there.
- **See-through crowns**: foliage and rocks between the camera and the player are dithered away
  above head height; their shadows stay (`occlusion_fade.gdshaderinc`, global `player_world`).
- **Rocks**: 3D build has more, deeper cuts, stepped ledges and crisp facets (sharp-edge normals).
- **Pond**: screen-space reflections of the banks/trees plus a cloudy sky reflection, Fresnel,
  sun glint (the ReflectionProbe was tried and dropped: no visible gain at this camera angle).
- **Wind** gentler (trunk sway ×0.35, flutter ×0.4, grass ×0.5); low plants (clover, ivy, flowers,
  dock, mushrooms, stones, twigs) use a static shader. Measured: wind is not a real cost (static
  grass 37.7 vs 38.0 ms GPU) – shadows and SSAO are. ~23–27 FPS on an M1.
- Tests: new `tools/tests/test_world3d.gd` 12/12; smoke 94/94, combat 24/24, harvest 28/28,
  inventory 24/24, building 63/63.
- Known: combat, harvesting, building, inventory and HUD are not in 3D yet; the character is the
  low-poly Kenney archer (placeholder); no sprint/dodge in 3D yet.

## Proto 3D – 3D forest prototype (2026-12-14)

- Question: does a real 3D world get us closer to V Rising than 2D sprites? Look only, no mechanics.
- `prototypes/forest_3d/` (Forward+ only, run with `--rendering-method forward_plus`): 160 × 160 m
  terrain with height (granite plateau with a cliff ringed by big rocks, a hill, a pond hollow,
  a clearing with a campfire, a dirt path), splat-mapped with the 7 Wildwood ground textures plus
  triplanar mossy granite on steep ground. ~800 trees in stands by region, undergrowth round
  trunks, rocks with moss/stones/ferns at their feet, deadwood, ~25,000 grass/plant instances
  (chunked MultiMeshes).
- Look: low sun with long soft shadows, SSAO, volumetric fog + low ground mist, glow, AgX tonemap,
  teal/warm grade with vignette; wind sway + leaf flutter, light through leaves, fireflies, falling
  leaves, dust, campfire with flickering light and smoke, glowing teal mushrooms, a dark pond.
- `wildwood.py -- 3d`: 3D build of the kit → `assets/source_models/wildwood_3d` (cards face up and
  out instead of the sprite camera; spruce/fir lighter).
- Screenshots: `docs/forest_3d/`. ~25–30 FPS on an M1 (shadows and SSAO are the big costs).
- Game untouched; smoke test 94/94.

## Art 02 + World 02 – Wildwood kit (realistic forest, V Rising-like mood) and the big map (2026-12-14)

- The old procedural kits (classic `forest_kit` from Art 01 and its lush restyle) are **deleted**
  (sources, models, sprites, prop defs, sheets, `tree_fk` harvestable). Replaced by **Wildwood**.
- `tools/blender/wildwood_tex.py`: procedural, tileable numpy textures. Bark (pine, oak, birch,
  dead), wood end grain, granite with lichen, a detail sheet, a 2048 px foliage atlas
  (16 cells: broadleaf, birch, spruce/fir/pine/cedar needles, ferns, grasses, twigs, clover,
  plant leaves, ivy), and 7 ground textures: grass, dry grass, forest floor, moss, dirt, mud, gravel.
- `tools/blender/wildwood.py`: 178 original procedural models in 29 families (spruce, fir, pine,
  oak, beech, autumn, birch, snag, twisted; saplings, bushes, berry/dead bushes, juniper, ferns,
  grasses, dock, clover, ivy, flowers; boulders, large boulders, tall rocks, rock clusters, slabs,
  stones, mossy stones; logs, stumps, broken stumps, roots, branches; mushrooms). Textured
  meshes + alpha-tested foliage cards with outward custom normals and baked AO; one glTF per asset
  (shared textures) + `catalog.json` → `assets/source_models/wildwood`. Kit ids: `tree_ww_*`,
  `rock_ww_*`, `ww_*` (356 sprites with yaw variants). Contact sheets: `docs/wildwood/`
  (`tools/render/kit_sheet.gd`).
- Render tool: `_ww_catalog()`, `--only=` partial renders merged into the manifest, foliage gets
  alpha-to-coverage, own-kit pivot = model origin.
- Ground: `ground.gdshader` now blends the 7 textures (height-blend, two scales against tiling) by
  two splat maps the builder bakes from what it placed (`scenes/levels/forest_clearing_splat_*.res`):
  forest floor and shade under every crown, moss round rocks and logs, dirt on paths and the camp,
  gravel + dry grass on the outcrop, mud on the lake shore. The ground now follows the objects.
- `build_world.gd`: map 12800×9600, lake, 11 clearings, winding paths, regions (conifer north,
  autumn grove, wetland, granite outcrop, meadow, mixed woods in stands). Things come in natural
  groups: undergrowth round trunks, roots and mushrooms at tree feet, moss/stones/grass/ferns round
  rocks, mushrooms and grass round logs, roots and stones across paths. ~1,430 trees, ~4,100
  entities, ~11,500 grass/flower instances. Kit trees: `data/harvestables/tree_ww.tres` (leaves
  kit stumps); kit rocks bigger than a small boulder give stone like a boulder.
- Smoke test: the build plot search wants one free cell round the plot. Archery targets moved.
- `tools/render/map_overview.gd` → `docs/map_overview.png`.
- Tests: smoke 94/94, combat 24/24, harvest 28/28, inventory 24/24, building 63/63.
- Known: the kit still has room to grow (more broadleaf crown shapes, ivy on rocks, a fog/mood pass).

## Art 01 – Own procedural forest kit (2026-12-14)

- New `tools/blender/forest_kit.py` (Blender 5.x, folder hidden from Godot by `.gdignore`)
  generates 105 stylized low-poly props in the look of the user's reference: 4 tree types with
  variants (pine/spruce 8, broadleaf 6, willow 5, birch 6) + dead trees 3, boulders, pillars, flat
  stones, pebbles, logs, branches, stumps, bushes (plain and flowering), flower patches, grass, ferns,
  mushrooms and sprouts. Seeded by asset name, so reruns are stable.
- Export: one `.glb` per asset in `assets/source_models/forest_kit/` (origin at the ground contact
  point, vertex colours, no textures). Contact sheets and an asset list are in `docs/forest_kit/`.
- Checked: all 105 load in Godot 4.8 with vertex colour as albedo; smoke test 94/94.
- Not wired into the game yet: the props still have to go through the render tool (`CATALOG`)
  to become sprites.

## Sprint 05.2 – Building works when the level is moved (2026-12-14)

- **Bug (user's game from the editor):** no ghost visible, placed pieces nowhere to be found. The
  `Level` node in `main.tscn` had been moved in the editor (`position = (-366, -1532)`); the
  building grid mixed world coordinates (mouse, player) with the level's local ones, so the ghost
  and every piece landed 366 / 1532 px off – off screen. Tests didn't catch it (level at origin).
- Fix: `BuildingGrid` works in its own local space; `snap()`, `validate()` and `piece_at()` take
  global positions and convert; physics queries and decor clearing convert back. The overlay text
  is drawn above the ghost.
- Tests: building 63/63 (+4: level offset by (-366, -1532)); smoke 94/94 run on the moved level.

## Sprint 05.1 – Building mode visibility + pick up (2026-12-14)

- **Problem (user):** couldn't see where a piece would go nor where it went. Causes: the ghost was
  only a tinted, see-through sprite (green planks on green grass), and placed floors (z −3) lay
  *under* walk-through plants (ferns, flowers, z 0) that covered them; the dense camp next to the
  spawn made most nearby cells red without saying why at the cursor.
- **Ghost / pre-placer:** piece in its own colours above everything + a pulsing footprint drawn on
  the ground (cell rectangle or edge line with end dots) in green / red with a dark outline, and the
  reason written above the target when invalid ("Something is in the way", "Too far away" …).
  Grid lines brighter.
- **Placed feedback:** the new piece flashes, bounces and puffs dust. Floors and stairs hide the
  walk-through decor on their cell (brought back when the floor is picked up). Floor obstacle check
  uses 80 % of the cell (was 90 %).
- **Pick up (RMB):** the piece under the cursor (pixel-accurate on its sprite, topmost first) is
  highlighted; RMB returns it to the inventory as its item. Refused, with a message, if something
  rests on it (roof on a floor, wall on a floor edge, stairs leading onto it, door in a wall, the
  roof a wall/roof holds up), if it's too far, or if the inventory is full.
- Tests: building 59/59 (+14: pick-up order, rules, decor, full inventory), smoke 94/94 (+4: hover,
  RMB pick-up, refusal, rebuild); verified with the real mouse (warped cursor + real clicks).

## Sprint 05 – Crafting, building mode, base construction (2026-12-14)

- **Crafting table** (`scenes/crafting/crafting_table.tscn`) at the camp and in the combat arena.
  Walk up → "[E] Crafting Table" → crafting window: recipe list left, preview / materials (owned vs
  needed, missing) / result / Craft right. Craft only with materials and inventory room.
  Closes on E, Esc, ✕ or walking away.
- **Recipes** are data (`data/recipes/*.tres`, `RecipeDefinition` + `ItemAmount`): floor 10 wood,
  walls (plain / door opening / window) 10, door 8, roof 12, stairs 12. Results are real stackable
  inventory items (max 20, category `building`) – the Inventory stays the only item store.
- **Hammer** = 4th toolbar tool (key 4 / click, archer re-rendered holding it). Holding it is
  building mode: attacks off, build panel above the toolbar with your pieces (icon + count; click or
  Q), selected piece, controls and feedback messages.
- **Placement:** ghost of the real piece follows the mouse, snapped to a 182×135 px grid (cells +
  edges), green/red; R rotates 90°; LMB validates, builds, removes one item, stays in the mode.
  Invalid placement uses nothing and says why. Esc deselects, Esc again leaves to the previous tool.
- **Rules:** floors on free ground; walls on floor edges; doors only into door-opening walls; roofs
  over floors next to walls/roofs; stairs leading onto a floor; range 560 px; world bounds;
  trees/rocks/player/enemies block. Doors open/close with E. Walls and roofs fade when you're
  behind/under them.
- **Art:** Kenney Fantasy Town wood pieces + Survival workbench/hammer rendered in 4 rotations
  (`render_assets.gd -- --building`, manifest with pivots/offsets) and as icons.
- Top-right resource panel now shows only resources (category `resource`).
- Tests: new `tools/tests/test_building.gd` 45/45; smoke 90/90 (+32: the whole craft → build →
  door → exit flow through the real input stack); combat 24/24; harvest 28/28; inventory 24/24.
- Known limits: one storey (stairs are a walkable step, no upper floors), no demolition / pick-up,
  buildings not saved (no save system yet), roofs fade per piece, no snapping preference beyond the
  nearest grid line, only wood tier.

## Sprint 04 – Inventory, toolbar, tools (2026-12-14)

- `ResourceStorage` became the player's slot **Inventory** (24 slots, stacks up to
  `ItemDefinition.max_stack`: wood/stone 50, tools 1). Pickups only fly in when there's room;
  otherwise drops stay on the ground. Same signals as before, plus `slot_changed`.
- **Inventory window** (I / Tab, Esc closes): centered 6×4 grid of reusable `ItemSlot`s with icons,
  counts, tooltips. World keeps running; clicks don't reach the game while open.
- **Toolbar** bottom centre: sword, pickaxe, axe on keys 1–3 or by click; gold highlight.
  `ToolBelt` (on the player) references items in the Inventory – only owned tools are selectable.
- **Tools change gameplay:** each is an `ItemDefinition` → `WeaponDefinition` with its own timing
  and `harvest_damage` per harvestable `kind`. Axe fells a tree in 2 hits (sword 5), pickaxe breaks
  a rock in 3 (sword 8); sword is fastest with widest arc for combat. `HitInfo.weapon` carries it.
- **Tool in hand:** archer re-rendered holding the axe / pickaxe (`character_archer_axe|pickaxe`
  sheets, `CharacterSheets` data); `PlayerCombat.equip()` → `weapon_changed` → `PlayerVisual.set_sheets()`.
  Swapping mid-swing finishes the swing first. Tool icons rendered by `render_assets.gd -- --icons`.
- Hint line moved above the toolbar.
- Tests: new `tools/tests/test_inventory.gd` 24/24; smoke 58/58 (+13: real key/click/I-Tab input,
  axe & pickaxe harvesting, window contents, wiring); combat 24/24; harvest 28/28.
- Bug found by the smoke test and fixed: node exports in `player.tscn` need `node_paths` or the
  reference silently stays null.
- Known limits: no drag & drop / moving items yet, no equipment slots or item descriptions panel
  (tooltip only), hotbar is fixed to the three tools, tools still hit goblins (1 damage, slower).

## Sprint 03 – Resource gathering (2026-12-14)

- Every tree (474) and rock (79) on the map can be chopped / mined with the existing sword attack.
  Trees: 5 hits → 2–4 wood, leave a stump. Rocks: 8 hits → 2–3 stone; boulders and slabs 12 hits →
  4–6 stone; rocks disappear. All values in `data/harvestables/*.tres`.
- Architecture: harvestable object (Prop + `HarvestableDefinition`, logic in `Harvestable`) →
  drops (`DropSpawner`, `ResourceDrop`) → central `ResourceStorage` (in Main) → `ResourcePanel` in
  the HUD via signals. Items are `ItemDefinition`s with stable ids (`wood`, `stone`).
- Shared damage interface `receive_hit(HitInfo)`: `MeleeQuery` now also returns harvestable prop
  bodies (layer 6) in front of the swing; each target once per swing. Enemy combat unchanged.
- Feedback: flash, shake, wood/stone chips on hit; tree topples / rock crumbles on break; drops
  pop out, bob, fly to the player (pickup radius 96) and the HUD number pulses.
- Combat arena has an oak, a pine, a rock and a boulder to test on.
- Tests: new `tools/tests/test_harvest.gd` 28/28; smoke test 45/45 (+12: every tree/rock
  harvestable, chop a real tree, mine a real rock, collect, HUD); combat 24/24.
- Known limits: no respawn of trees/rocks yet (`respawn_time` field reserved), no tools (sword
  chops trees), harvested state is not saved (no save system yet), drops never despawn.

## Sprint 02.1 – Combat fixes (2026-12-14)

- **Bug:** after the first landed hit the game stayed at 5 % speed for good (movement and
  attacks looked frozen / extremely slow). `HitStop` restored `Engine.time_scale` only if the
  wall clock had passed its end time, but the real-time timer can fire a few ms earlier, so it
  never restored. Now the latest request always restores, plus a watchdog (max 0.25 s).
- **Faster, freer swing:** whole attack 0.39 → 0.25 s (windup 0.07, active 0.06, recovery 0.12),
  80 % movement speed while swinging (was 30 %), smaller lunge, hitstop 0.045 s.
- Tests: 4 new hitstop checks in `tools/tests/test_combat.gd` (verified they fail on the old code),
  3 new smoke checks (game speed restored, moving during and after an attack). Smoke 33/33, combat 24/24.

## Sprint 02 – Basic combat, bigger world (2026-12-14)

### What changed
- **World 4800×3600 → 6400×4800.** New goblin meadow (NW) with a path branch from the camp; existing
  zones moved inward, forest extended (470 trees).
- **Less clutter, faster.** Small flowers are now rare clusters at clearing edges; ~40 % less grass.
  Grass/flowers/debris are no longer nodes: `GroundCoverLayer` draws each sprite as one MultiMesh.
  The 7 big "sun patch" lights were removed (2D lights redraw everything they touch).
  Measured on the dev Mac, same view: frame 10.6 → 7.6 ms, draw calls 441 → 163,
  nodes 13 660 → 6 541 (incl. 12 goblins).
- **Combat (GDD §4 first version).** Sword attack (windup/active/recovery, 130° arc, knockback,
  input buffering), dodge (dash with i-frames, passes through enemies, cancels recovery), player HP
  in the HUD. Feedback: freeze-frame, camera shake, white flash + squash, damage numbers, enemy health bar,
  slash swoosh.
- **Goblin minions.** Non-aggressive: idle/wander around their spawner, stagger and flee when hit,
  die after 3 hits (death animation, fade), respawn after 18 s. 12 in the world (3 spawners).
- **Art.** Archer re-rendered with a sword in hand (bone attachment) plus an 8-direction attack sheet;
  goblin (Kenney mini-dungeon orc) idle/walk/die sheets. Character renderer is now data-driven (`CHARACTERS`).
- Data: `WeaponDefinition` (`data/weapons/short_sword.tres`), `EnemyDefinition` (`data/enemies/goblin_minion.tres`).
- Input: new `attack` / `dodge` actions via `InputProvider.consume_action()`.
- `docs/GDD.md` added (design source of truth); CLAUDE.md links it.

### Verified
- Smoke test 30/30 (11 new combat checks: hit in front, miss behind, knockback, kill in 3 hits, corpse removed,
  dodge i-frames and distance, goblins non-aggressive).
- `tools/tests/test_combat.gd` 20/20 (health, melee arc geometry and layers, enemy hurt/flee/death/respawn).
- Screenshots of the swing, a downed goblin, the meadow and the overview checked by eye.

### Known limitations / notes
- Goblins never fight back yet (by design for this sprint); player HP can't drop in normal play.
- No XP/loot yet – hook is `Enemy.died` + `EnemyDefinition.xp_reward`.
- The dodge reuses the sprint animation (no roll animation in the source model).
- Ground cover is drawn below all characters (not y-sorted); fine for short tufts.
- Node count is still ~6.5k (each prop scene has ~8 nodes); next optimisation step would be
  lighter prop scenes for decorative props.
- Base resolution is still 1920×1080 (GDD suggests 1280×720) – to be decided separately.

## Sprint 01.5 – Visual upgrade (2026-12-14)

### What changed
- **Art pipeline 3D → 2D**: `tools/render/` is an offscreen "photo studio" in Godot. It renders the
  Kenney CC0 models (copied subset in `assets/source_models/`) with one fixed camera (orthographic,
  48° pitch, 140 px/unit) and light rig into sprites plus `assets/sprites/env/manifest.json`
  (ground-contact pivot, footprint, height). 119 sprites from 6 kits.
- **Player**: the Mini Forest archer, pre-rendered in **8 directions** with idle (8 frames) and
  walk (10 frames); sprint sheet is rendered too, not used yet. Walk frames advance with distance
  travelled (no foot sliding). Old procedural doll removed.
- **2D cast shadows** for props and the player (`CastShadow` + flat-colour shader): silhouette flipped
  and slanted down-right, always under characters.
- **World doubled** to 4800×3600: central clearing with pond and a camp (tents, campfire with flickering
  light and flame particles, workbench, crates, archery targets), graveyard ruins with brazier and lantern
  (NE), autumn grove (SW), pine woods (N), rocky outcrop (SE), joined by a winding dirt path.
  ~1700 objects: 330+ trees of 16 types, ~120 bushes, rocks, stumps, logs, ~1100 grass/flowers/mushrooms.
- Ground shader supports several sunlit clearings and a polyline path; recoloured to match the models.
- `PropDefinition` gained `pivot` and `cast_shadow`. Prop data is generated from the manifest.
- Smoke test: with `--shots` it also tours `Level/PointsOfInterest` and saves an overview.

### Verified
Smoke test 19/19 after every change; screenshots of spawn, camp, pond, ruins, outcrop, grove and
overview checked by eye. 8 walk directions checked on the sheet.

### Known limitations / notes
- Style is now clean **low-poly** (Kenney), not the hand-painted target. Fine for a work-in-progress;
  final art direction is still open.
- The 3D shadow-catcher approach did not produce shadows in the Mobile renderer, hence 2D shadows.
- Rendering needs a visible window; macOS throttles background windows, use `--always-on-top`.
- Rebuilding the level overwrites manual edits to `forest_clearing.tscn`.
- No performance budget measured yet with ~1700 props (smooth on an M1 in testing).

## Sprint 01 – World Foundation (2026-12-14)

### Implemented
- Godot 4.8 project, folder structure (`assets scenes scripts data systems docs tools`), launchable main scene.
- **Player**: top-down 8-directional movement, acceleration/deceleration, normalised diagonals, collision (circle at the feet), 8-way facing, procedural idle↔walk animation with down/up/side views.
- **Input abstraction**: `InputProvider` → `KeyboardInputProvider` / `ScriptedInputProvider`, merged by `InputRouter`. Gamepad left stick works through the same actions.
- **Camera**: `CameraRig` – smooth frame-rate independent follow, look-ahead, max-lag cap, world limits, wheel / +/- zoom (0.6–1.6), API ready for pinch.
- **Test environment**: forest clearing with procedural painted ground, dirt path, pond (shader water, ripples, muddy shore, lily pads, reeds), trees, bushes, rocks, log, grass, flowers, pebbles.
- **Rendering**: y-sorted entities, soft contact shadows, wind sway on foliage, trees fade when the player walks behind them, ambient + warm sun-patch lights, vignette, physics interpolation.
- **Data-driven props**: one `prop.tscn` + `PropDefinition` resources in `data/props/`.
- **Tooling**: deterministic placeholder-art generator and level builder (`tools/`), automated smoke test (`-- --autotest`), F3 debug overlay.

### Verified (actually run)
Smoke test, headless and windowed, **19/19 passed**:
gradual acceleration, max speed, normalised 45° diagonal (280 px/s, not 396), facing,
gradual deceleration and full stop, zoom in/out through the input abstraction,
pond collision (player walks to the water's edge and stops), tree fade behind / opaque in front,
y-sort order, world boundary, camera lag ≤ 160 px, player never off-screen.
Screenshots were checked by eye: painted look, correct draw order, water, lighting.
No parse or runtime errors in the output.

### Known limitations
- All art is generated placeholder art (blobby, simple character). Final art is a separate task.
- Animation is procedural (no frame animation, no AnimationTree yet).
- Camera smoothness was verified numerically at 60 FPS only; please eyeball it on a 120 Hz display.
- Tree collision is a small trunk capsule; the canopy has no collision (by design).
- The level `.tscn` is generated: re-running `tools/build_world.gd` overwrites manual edits.
- Ground shader is procedural fBm per pixel – fine on desktop; may need baking for low-end iOS.
- Textures have no mipmaps; strong zoom-out (< 0.6) could shimmer.
- No audio, UI framework, save system or gameplay systems (out of scope).

### Recommended next sprint (02 – Interaction & Gathering foundation)
1. Interaction system (interactable component, prompt UI, interact action in InputProvider).
2. Resource nodes: choppable trees, mineable rocks, pickable bushes (health, drops, respawn).
3. Item & inventory data model (`ItemDefinition` resources, inventory container, simple HUD bar).
4. Basic hit/feedback juice (shake, particles, hit flash) to define the game feel.
5. Optional in parallel: replace placeholder art for the player (frame animation via AnimationTree), virtual joystick provider for iOS.
