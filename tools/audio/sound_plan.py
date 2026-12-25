"""Every sound and voice line Wildwood needs, with the English prompts for ElevenLabs.
Writes docs/audio/SOUND_LIST.md (to read) and docs/audio/sound_plan.json (for the generator).
Voice lines are taken from data/npcs and data/quests, so they always match the game.
Run: python3 tools/audio/sound_plan.py"""
import glob, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SFX_RATE = 40      # credits per second of a sound effect when its length is set (ElevenLabs docs, 2026-12)
SFX_TAKES = 1.5    # tries per sound we keep
VOICE_TAKES = 2.0  # tries per line we keep (1 credit per character)
MONTH = 30000      # Starter

# id | what for (Czech) | prompt | seconds | variants | wave (1 = first, 2 = later)
# "loop" in front of the prompt = must loop. Source of a group: E = ElevenLabs, S = our own script (tools/audio/signs.py).
SFX = [
("Boj: zbraně hráče", "E", """
sword_swing | švih mečem | fast sword swing through air, clean sharp whoosh, no impact, dry | 0.5 | 4 | 1
dagger_swing | švih dýkou | very quick light dagger swish through air, no impact, dry | 0.5 | 3 | 1
heavy_swing | švih palice, sekery, kladiva | heavy wooden club swung hard, deep slow whoosh, no impact, dry | 0.7 | 3 | 1
blade_flesh | čepel zasáhne tělo | sword blade cutting into flesh and leather, short meaty slice, dry, no voice | 0.6 | 4 | 1
blunt_flesh | palice zasáhne tělo | heavy blunt weapon thud on a body, short deep punch, dry, no voice | 0.6 | 3 | 1
blade_wood | zásah treanta | blade biting into hard living wood, chunky crack with splinters, dry | 0.6 | 3 | 1
blade_bone | zásah kostlivce | sword striking dry bones, brittle clatter and crack, short | 0.6 | 3 | 1
crit_hit | kritický zásah | powerful finishing sword hit, crunchy impact with a low boom, short cinematic | 0.8 | 2 | 1
bow_draw | natažení luku | wooden bow being drawn, string tension creak, close, dry | 0.8 | 2 | 1
bow_shot | výstřel z luku | bow string release and arrow whoosh, snappy, dry | 0.6 | 3 | 1
arrow_hit | šíp zasáhne tělo | arrow thudding into flesh, short, dry | 0.5 | 3 | 1
arrow_stuck | šíp ve dřevě nebo zemi | arrow sticking into wood, thunk with short shaft vibration | 0.6 | 2 | 1
no_arrows | luk bez šípů | empty bowstring plucked softly, dull twang | 0.5 | 1 | 2
wand_shot | střela z hůlky | small magic lightning bolt cast from a wand, crisp electric zap with airy whoosh | 0.7 | 3 | 1
staff_shot | střela z hole | heavy magic lightning bolt cast from a wooden staff, deep electric discharge | 0.9 | 3 | 1
bolt_hit | dopad blesku | electric bolt impact, crackling burst with short sizzle | 0.7 | 3 | 1
shield_block | rána do štítu | weapon blocked by a wooden shield with iron rim, solid knock | 0.6 | 3 | 1
"""),
("Hráč (mužské citoslovce, beze slov)", "E", """
hero_effort | úder | young man short effort grunt while swinging a sword, no words, dry close recording | 0.5 | 4 | 1
hero_hurt | zásah do hráče | young man short pained grunt after being hit, no words, dry close recording | 0.6 | 4 | 1
hero_death | pád hráče | young man final groan and heavy fall on forest ground, no words | 1.8 | 2 | 1
hero_roll | kotoul | cloth and leather body roll on forest ground, quick rustle, no voice | 0.7 | 3 | 1
hero_low_health | málo zdraví (smyčka) | loop muffled slow heartbeat, low and soft, no music | 4 | 1 | 2
hero_eat | jídlo | man taking two bites of bread and swallowing, close, short | 1.2 | 2 | 1
hero_drink | lektvar | uncorking a small glass bottle and drinking two gulps | 1.4 | 2 | 1
hero_rise | návrat do hry, Second Wind | deep breath in with a warm rising magical shimmer, hopeful | 1.8 | 1 | 2
"""),
("Kroky", "E", """
step_grass | tráva | one single footstep on grass, soft leather boot, close, dry | 0.4 | 8 | 1
step_leaves | listí a jehličí | one single footstep on dry forest leaves and needles, close, dry | 0.4 | 8 | 1
step_dirt | cesta, hlína | one single footstep of a leather boot on packed dirt, close, dry | 0.4 | 8 | 1
step_stone | kámen, ruiny, jeskyně | one single footstep of a leather boot on stone, close, dry, no echo | 0.4 | 6 | 1
step_wood | podlaha domu | one single footstep of a leather boot on a wooden plank floor, close, dry | 0.4 | 6 | 1
step_mud | bláto, mokro, nákaza | one single footstep in wet mud, close, dry | 0.4 | 6 | 2
"""),
("Dovednosti", "E", """
skill_whirlwind | Whirlwind | sword spinning in full circles, three fast heavy whooshes in a row | 1.2 | 1 | 1
skill_lunge | Lunge | sudden forward dash with a sword thrust, fast whoosh and steel ring | 0.8 | 1 | 1
skill_shield_slam | Shield Slam | heavy wooden shield slammed into a body, massive thud with iron rattle | 0.9 | 1 | 1
skill_war_cry | War Cry | young warrior roaring a battle cry, no words, powerful, outdoors | 1.6 | 2 | 1
skill_bears_challenge | Bear's Challenge | deep ghostly bear roar with magical resonance | 1.8 | 1 | 1
skill_fist | Fist | giant fist punch striking the ground, deep earth impact with debris | 1.2 | 1 | 1
skill_fan_of_knives | Fan of Knives | several throwing knives released at once, rapid metallic swishes | 0.8 | 1 | 1
skill_shadowstep | Shadowstep | vanishing into shadow, dark reversed whoosh with soft suction | 0.8 | 1 | 1
skill_smoke | Smoke | smoke bomb pop and hissing cloud spreading | 1.5 | 1 | 1
skill_split_shot | Split Shot | bow release with several arrows whistling away at once | 0.9 | 1 | 1
skill_rain_of_arrows | Rain of Arrows | volley of many arrows falling and thudding into the ground | 2.5 | 1 | 1
skill_ball_lightning | Ball Lightning | hovering ball of lightning, buzzing electric hum with crackles | 2.5 | 1 | 1
skill_chain_lightning | Chain Lightning | lightning jumping between targets, three quick electric cracks | 1.2 | 1 | 1
skill_storm_nova | Storm Nova | circular burst of electricity, strong discharge and thunder tail | 1.6 | 1 | 1
skill_falling_star | Falling Star | meteor falling with a fiery whistle, then a heavy explosion with debris | 2.5 | 1 | 1
skill_stone_wall | Stone Wall | stone wall rising out of the ground, grinding rock and rumble | 1.6 | 1 | 1
skill_entangling_roots | Entangling Roots | thick roots bursting out of soil and creaking tight | 1.6 | 1 | 1
skill_healing_spring | Healing Spring | magical water spring bubbling up with a warm soft shimmer | 2.5 | 1 | 1
"""),
("Těžba a sběr", "E", """
axe_tree | sekera do stromu | axe chopping into a pine trunk, single solid chop, dry, forest | 0.6 | 5 | 1
axe_ironwood | sekera do ironwoodu | axe striking extremely hard wood, single chop with a metallic ring | 0.7 | 3 | 2
tree_fall | pád stromu | large tree cracking, falling through branches and hitting the ground | 3.5 | 2 | 1
pick_rock | krumpáč do skály | pickaxe striking rock, single hit with small stone chips, dry | 0.6 | 5 | 1
pick_ore | krumpáč do rudy | pickaxe striking metal ore, single hit with a bright ring | 0.6 | 3 | 1
rock_break | skála se rozpadne | boulder breaking apart into rubble | 1.4 | 2 | 1
pick_crystal | těžba krystalu | pickaxe striking crystal, glassy chime and small shards | 0.8 | 2 | 2
plant_pick | utržení rostliny | hand plucking a leafy plant from soil, soft snap and rustle | 0.6 | 4 | 1
plant_magic | vzácná svítící květina | plucking a magical flower, soft snap with a tiny sparkling chime | 0.9 | 2 | 2
bush_shake | keř, lesní plody | hand rustling through a berry bush, short | 0.7 | 3 | 1
well_water | nabrání vody ze studny | wooden bucket pulled from a stone well, rope creak and water splash | 2.2 | 1 | 1
"""),
("Předměty a truhly", "E", """
drop_land | věc dopadne na zem | small leather pouch dropped on grass, soft thud | 0.5 | 3 | 1
coins | mince | small handful of old coins clinking into a pouch | 0.7 | 3 | 1
chest_wood | dřevěná truhla | old wooden chest opening, iron latch and creaking lid | 1.5 | 2 | 1
chest_great | velká a pradávná truhla | huge ancient chest opening, heavy stone and wood creak with a magical glow swelling | 2.8 | 1 | 1
chest_store | truhla na ukládání | small wooden storage box opened, short soft creak | 0.8 | 1 | 1
equip_leather | oblečení koženého | putting on leather armour, creak and buckle | 0.7 | 2 | 1
equip_metal | oblečení kovového | putting on plate and chain armour, short metal clink | 0.7 | 2 | 1
equip_weapon | vzetí zbraně | sword drawn from a leather scabbard, short | 0.7 | 2 | 1
rare_find | vzácný kousek | magical treasure reveal, short warm shimmering swell, no melody | 1.5 | 1 | 1
"""),
("Výroba a stanice", "E", """
craft_wood | pracovní stůl | hand saw and two hammer knocks on wood, short workshop sound | 1.4 | 2 | 1
craft_metal | zbrojířská a zbrojní stanice | blacksmith hammer striking hot iron on an anvil, two hits | 1.3 | 3 | 1
craft_furnace | tavení | molten metal poured with hiss and fire roar | 2 | 1 | 1
craft_cook | vaření | stew bubbling in an iron pot with a wooden spoon stir | 2 | 1 | 1
craft_alchemy | alchymie | glass vials clinking, liquid poured and fizzing | 1.8 | 1 | 1
craft_leather | sušák na kůže | leather hide stretched and scraped on a wooden rack | 1.6 | 1 | 1
craft_arcane | arkánová stanice | deep arcane machine hum swelling into a magical strike | 2.2 | 1 | 2
enchant_ok | očarování | weapon enchanted, rising crystalline magic ending in a bright strike | 2 | 1 | 1
enchant_high | očarování +7 a výš | powerful weapon enchantment, deep magical surge with thunderous crystalline finish | 2.8 | 1 | 2
fire_loop | ohniště, pochodně (smyčka) | loop small campfire crackling, close, calm, no wind | 10 | 1 | 1
furnace_loop | hořící pec (smyčka) | loop stone furnace burning, low steady fire roar with bellows air | 8 | 1 | 1
cauldron_loop | kotlík (smyčka) | loop cauldron gently simmering over a fire | 6 | 1 | 2
arcane_loop | arkánová stanice (smyčka) | loop soft arcane energy hum with faint crystal tones | 8 | 1 | 2
"""),
("Stavění domu", "E", """
build_wood | položení dřevěného dílu | heavy timber beam set in place with a hammer knock | 0.9 | 3 | 1
build_stone | položení kamenného dílu | stone block set onto stone, heavy grind and thud | 0.9 | 2 | 1
build_small | nábytek | wooden furniture put down on a plank floor | 0.7 | 2 | 1
build_remove | rozebrání | wooden structure taken apart, planks knocked loose | 1.1 | 2 | 1
door_open | dveře otevřít | old wooden cottage door opening, latch and soft creak | 1 | 2 | 1
door_close | dveře zavřít | wooden cottage door closing, solid thud and latch | 0.8 | 2 | 1
gate_open | brána | large wooden palisade gate opening, heavy creak | 1.8 | 1 | 2
whisper_bells | zvonky ze sbírky | small ghostly wind bells whispering in a breeze | 4 | 1 | 2
"""),
("Zvířata", "E", """
wolf_growl | vlk si všimne | wolf growling low and threatening, close | 1.4 | 3 | 1
wolf_bite | vlk útočí | wolf snarling and snapping its jaws, short attack | 0.8 | 3 | 1
wolf_hurt | vlk zasažen | wolf yelping in pain, short | 0.6 | 3 | 1
wolf_death | vlk padne | wolf last whimper and body falling on leaves | 1.4 | 2 | 1
wolf_howl | vytí | lone wolf howling in a forest at night, distant echo | 4 | 2 | 1
bear_notice | medvěd si všimne | large brown bear huffing and growling, close | 1.6 | 2 | 1
bear_attack | medvěd útočí | bear roaring while striking with its paw | 1.2 | 3 | 1
bear_hurt | medvěd zasažen | bear grunting in pain, short | 0.8 | 2 | 1
bear_death | medvěd padne | huge bear last groan and heavy fall | 2 | 1 | 1
boar_attack | kanec útočí | wild boar squealing and charging, hooves on dirt | 1.2 | 2 | 1
boar_hurt | kanec zasažen | wild boar short pained squeal | 0.6 | 2 | 1
boar_death | kanec padne | wild boar final squeal and fall | 1.2 | 1 | 1
deer_alarm | jelen se lekne | deer short alarm bark and hooves running away on grass | 1.5 | 2 | 1
deer_death | jelen padne | deer soft last breath and body falling on grass | 1.2 | 1 | 1
rabbit_hurt | zajíc | small hare squeak, very short | 0.5 | 2 | 1
spider_notice | pavouk si všimne | giant spider hissing with clicking legs | 1.3 | 2 | 1
spider_attack | pavouk útočí, plive | giant spider spitting a web, wet hiss and snap | 0.9 | 2 | 1
spider_death | pavouk padne | giant spider screech and legs curling, wet crunch | 1.4 | 1 | 1
stag_appear | bílý jelen se zjeví | ethereal white stag appearing, soft magical shimmer with a distant noble call | 3 | 1 | 1
stag_vanish | bílý jelen zmizí | spirit dissolving into light, airy sparkling fade | 2 | 1 | 1
"""),
("Příšery a lidé", "E", """
goblin_notice | goblin si všimne | goblin shrieking an alarm, raspy gibberish, no real words | 1.1 | 4 | 1
goblin_attack | goblin útočí | goblin raspy attack snarl, short, no words | 0.6 | 4 | 1
goblin_hurt | goblin zasažen | goblin squealing in pain, short | 0.5 | 4 | 1
goblin_death | goblin padne | goblin dying croak and small body falling | 1.1 | 3 | 1
goblin_cast | šaman a mág čarují | goblin shaman chanting harsh gibberish, then a fire spell igniting | 1.6 | 2 | 1
chief_roar | goblin chief | huge goblin chief bellowing a war roar, deep and brutal, no words | 2.2 | 2 | 1
chief_death | goblin chief padne | huge goblin chief dying roar and massive fall | 2.5 | 1 | 1
bandit_notice | bandita si všimne | rough man short aggressive shout, no clear words | 0.7 | 3 | 1
bandit_attack | bandita útočí | rough man combat grunt while striking | 0.5 | 3 | 1
bandit_hurt | bandita zasažen | rough man pained grunt | 0.5 | 3 | 1
bandit_death | bandita padne | rough man dying groan and body falling in armour | 1.4 | 2 | 1
skeleton_notice | kostlivec vstane | skeleton rising from the ground, bones rattling with a hollow breath | 1.6 | 2 | 1
skeleton_attack | kostlivec útočí | skeleton lunging, dry bone rattle and hollow hiss | 0.7 | 3 | 1
skeleton_death | kostlivec se rozpadne | skeleton collapsing into a pile of bones | 1.4 | 2 | 1
slime_move | sliz skáče | wet slime blob hopping, squelch | 0.6 | 3 | 1
slime_attack | sliz útočí | slime blob lunging, thick wet splat | 0.7 | 2 | 1
slime_death | sliz pukne | slime blob bursting, big wet splash | 1 | 1 | 1
treant_wake | treant se probudí | ancient tree monster waking, deep wood creaking and a low groan | 2.5 | 2 | 1
treant_attack | treant útočí | tree monster swinging a huge branch arm, creak, whoosh and slam | 1.4 | 3 | 1
treant_hurt | treant zasažen | tree monster deep wooden groan with cracking bark | 0.9 | 2 | 1
treant_death | treant padne | giant tree monster dying, long wooden groan, splitting trunk and crash | 3 | 1 | 1
roots_burst | kořeny ze země | thick roots breaking out of the ground, soil burst and snap | 1.2 | 2 | 1
ground_shock | úder do země | giant fists slamming the ground, deep shockwave with debris | 1.4 | 2 | 1
fireball | letící ohnivá koule | fireball whooshing past | 1 | 2 | 1
fireball_hit | výbuch ohnivé koule | fireball exploding, short fiery burst | 1.2 | 2 | 1
"""),
("Strážce (boss)", "E", """
guardian_wake | probuzení | colossal corrupted forest guardian waking, earth trembling, ancient wood and stone groaning into a roar | 5 | 1 | 1
guardian_roar | řev při změně fáze | colossal forest guardian roaring in rage and grief, deep, layered with cracking wood | 4 | 2 | 1
guardian_step | krok | colossal creature footstep, ground shaking thud | 0.9 | 3 | 1
guardian_claw | úder drápy | colossal wooden claws sweeping through air and tearing the ground | 1.5 | 2 | 1
guardian_hurt | zásah | colossal forest guardian short deep groan with cracking bark | 1.2 | 2 | 1
guardian_death | smrt | colossal forest guardian falling to its knees, long sorrowful groan, crashing down, earth settling to silence | 8 | 1 | 1
"""),
("Kouzlo, příběh, svět", "E", """
waystone_gather | Waystone: nabíjení | ancient standing stone awakening, low hum rising with blue magical energy | 3 | 1 | 1
waystone_arrive | Waystone: přílet | magical teleport arrival, airy burst and glittering sparks settling | 2 | 1 | 1
oath_stone | dotyk Kamene přísahy | old rune stone answering a touch, deep stone resonance with whispering breath, no words | 3.5 | 1 | 1
vision_begin | začne vize minulosti | entering a ghostly memory, reversed airy swell, cold and distant | 2.5 | 1 | 1
vision_end | vize zmizí | ghostly memory fading away like breath | 1.8 | 1 | 1
seal_lit | rozsvícení pečeti, kapitola III | ancient seal lighting up, dark tension released into warm choir-like glow | 4 | 1 | 2
totem_fall | pád goblinského totemu | wooden skull totem toppling, bones and fire spilling on the ground | 2 | 1 | 1
beacon_lit | zapálení Beacon Tower | huge signal beacon igniting, great whoosh of flame | 2.5 | 1 | 1
banner_raise | vztyčení vlajky | large cloth banner raised on a pole, rope and flapping in wind | 2 | 1 | 1
page_read | stránka, svitek | old parchment page unrolled | 0.9 | 2 | 1
big_bell | zvon z jezera a věže | large old bronze bell struck once, long decay | 5 | 1 | 2
trap_snap | past | iron bear trap snapping shut | 0.6 | 1 | 2
friend_chirp | duchovní společník | small friendly spirit creature, tiny warm glowing chirp | 0.8 | 3 | 2
sheep | ovce u Maud | single sheep bleating on a farm | 1.2 | 2 | 2
dog_bark | pes Biscuit | small happy dog barking twice | 0.8 | 2 | 2
merchant_bell | obchodník poblíž | small travelling merchant handbell ringing twice | 1.2 | 1 | 2
"""),
("Prostředí (smyčky)", "E", """
amb_night | noc v lese | loop quiet forest night, crickets, soft air, no birds, no owl, no music | 20 | 1 | 1
amb_blight | nakažený les | loop sick corrupted forest, low droning wind, creaking dead wood, faint whispers, no music | 20 | 1 | 1
amb_cave | jeskyně a doly | loop deep cave ambience, slow water drips, low air, no music | 15 | 1 | 1
amb_goblin_camp | goblinský tábor | loop distant goblin camp, crackling fires, muffled drums and raspy chatter | 15 | 1 | 2
amb_lake | jezera a rybníky | loop calm lake shore, small gentle waves and reeds | 12 | 1 | 2
amb_hollow | doupě Strážce | loop vast hollow, slow giant breathing under the earth, dread, no music | 15 | 1 | 2
"""),
("Les: vrány, hrom a noc (vlna 3; ve hře jsou jen varianty vybrané v CHOSEN v prepare.py)", "E", """
crow_call | vrány krouží | two real crows cawing outdoors high above a forest, natural field recording, slightly distant, no music | 3 | 4 | 3
wing_burst | vyplašení ptáci | small flock of real birds suddenly taking off from the grass, fast fluttering feathered wings flying away, natural field recording, no bird calls | 1.5 | 4 | 3
thunder_roll | hrom | real thunder, one clap a few kilometres away followed by a long low rolling rumble fading out, natural field recording, no rain, no music | 5 | 3 | 3
night_wolves | vzdálená smečka | pack of wolves howling together far away in a forest at night, long echo, natural field recording, no music | 6 | 3 | 3
night_owl | puštík | tawny owl hooting in a dark forest at night, soft long hollow hoots, slightly distant, natural field recording | 3 | 3 | 3
night_owl_call | sýček | little owl single short plaintive call at night, distant, natural field recording | 2 | 2 | 3
night_fox | liška | red fox barking hoarsely three times far away in the forest at night, natural field recording | 2 | 2 | 3
night_stag | jelen | red deer stag bellowing deep and long far away in a misty forest at night, natural field recording | 3.5 | 2 | 3
night_twig | něco v křoví | small animal rustling through dry leaves at night and a twig snapping, close, quiet, no voice | 1.5 | 2 | 3
night_creak | starý strom | old tree trunk creaking slowly in the night wind, deep wooden groan, no music | 3 | 2 | 3
"""),
("Menu a hlášky na obrazovce (náš skript, zdarma)", "S", """
ui_open | otevření okna | leather book opening | 0.4 | 1 | 1
ui_close | zavření okna | leather book closing | 0.3 | 1 | 1
ui_refused | nejde to | dull double knock | 0.3 | 1 | 1
pickup | sebrání předmětu | soft rustle of a cloth bag, no note | 0.2 | 5 | 1
heal | uzdravení | two warm tones | 0.6 | 1 | 1
skill_ready | dovednost připravena | tiny chime | 0.3 | 1 | 1
level_up | nová úroveň | rising harp chord | 2 | 1 | 1
talent | nový talent | short chord | 0.9 | 1 | 1
quest_new | nový úkol | two notes up | 1 | 1 | 1
quest_step | splněný krok | one note | 0.5 | 1 | 1
quest_done | hotový úkol | short fanfare on harp | 1.8 | 1 | 1
discover | objevené místo | soft open chord | 1.8 | 1 | 1
collection_done | hotová sbírka | bell arpeggio | 2 | 1 | 1
recipe_new | nový recept | quill and one note | 0.8 | 1 | 1
"""),
]

HAVE = [("forest_day", "ptáci přes den"), ("wind_high", "vítr v korunách"), ("brook", "potok"), ("rain", "déšť")]

MUSIC = [
("title", "titulní obrazovka", "solo cello and harp over a soft choir, melancholic folk fantasy, slow, hopeful at the end", 90),
("day", "putování ve dne", "sparse acoustic folk ambient, wooden flute, harp and warm strings, calm forest", 120),
("night", "tábor v noci", "Instrumental night music for a lonely campfire deep in an ancient cursed forest, fantasy game. Very mysterious, faintly ominous, "
 "deeply nocturnal: something old is watching from between the trees, but it does not come closer. Dark ambient folk, very slow, about 58 BPM, D minor "
 "with phrygian colour. The heart of the piece is a wordless female voice, distant, soft and ghostly, humming and singing open vowels, with a second lower voice in close "
 "dark harmony. The voices enter within the first ten seconds and stay through almost the whole piece. They carry a clear, haunting, memorable melody; a "
 "breathy low wooden flute and a solo cello answer them and weave counter-melodies around them. The harp plays slow, slightly detuned broken chords from the very "
 "beginning, a glassy bowed psaltery shimmers above. Rich, layered arrangement with several lines moving at once, yet quiet and intimate. The harmony keeps "
 "moving, a new dark chord every two bars. After one minute the voices divide into a strange, more secret second theme, then the first theme returns with all the "
 "instruments, fuller than before. Low cello and double bass stay soft underneath. Dark, warm analog recording, long natural reverb. The music flows without "
 "stopping, no long silent gaps, no static drone, no single repeated note, no beat, no drums, no synth pads, no epic build, no jump scares, no birds, no nature "
 "sounds, no words. Only the last fifteen seconds die away slowly.", 150),
("battle", "boj", "tense folk battle music, frame drums, low strings, fast ostinato, loopable", 75),
("blight", "nakažený les", "dread ambient, detuned strings, breath and creaking wood, no rhythm", 120),
("boss", "Strážce", "epic tragic boss music, heavy drums, low choir, grieving cello melody", 120),
("ending", "konec příběhu", "tender release, solo cello theme returning with full strings and harp", 90)]

# Who speaks and how: the words for Voice Design / choosing from the library.
VOICES = {
"bram": "man of 75, warm gravelly voice, slow and dry, English West Country accent, kind",
"aldous": "man of 65, retired captain, clipped formal British voice, grief held under discipline",
"tor": "man of 45, very deep quiet voice, northern English, almost no emotion",
"maud": "woman of 45, brisk farmer, northern English, blunt but warm",
"grimble": "small male goblin, squeaky, sly, nervous, raspy; not human",
"cuthbert": "man of 55, round jolly monk, rambling, educated British",
"ingrith": "woman of 50, sharp precise scholar, light Scandinavian accent, impatient",
"wren": "woman of 22, fast, curious, bright, light Irish accent",
"edric": "man of 50, quiet trapper, low dry Scottish voice",
"lantern_man": "man of 35, distant hollow ghost voice, lost and gentle, soft echo; the brother of Aldous",
"rook": "man of 25, quick, streetwise, joking out of fear, London accent",
"mother_elm": "ancient female tree spirit, very low, slow, vast and tender",
"ysolde": "woman of 40, soft slow nun, soothing",
"nan": "woman of 80, bog witch, cackling, then suddenly wise",
"tansy": "girl of 9, loud and brave (played by an adult voice actor style, stylised)",
"fenwick": "man of 60, old fisherman, whispery and dreamy",
"gideon": "man of 45, flat, tired, broken by loss",
"hobb": "man of 40, cheerful pushy salesman",
"silas": "man of 50, warm unhurried showman, smiling",
"pell": "boy of 8, sulky and quick (stylised)",
"anselm": "man of 50, monk who wrote the chronicle, calm at first, shaken at the end",
"narrator": "low neutral storyteller's voice for things that are read",
"hale": "man of 40, tired soldier", "brennick": "man of 35, gruff honest soldier",
"thomas_wyle": "man of 22, young worried soldier", "garrick_vane": "man of 30, smooth cold soldier, greedy"}

# The key moments of the story: (quest, field, lines or None = all).
KEY = [("story_wake_up", "offer", None), ("story_wake_up", "done", None), ("story_wolves", "offer", None), ("story_wolves", "done", None),
("story_iron", "offer", None), ("story_iron", "done", None), ("story_burnt", "offer", None), ("story_scared_rock", "done", None),
("story_chief", "offer", None), ("story_chief", "done", None), ("story_waystone", "offer", None),
("story_colours", "done", None), ("story_roll_call", "offer", None), ("story_roll_call", "done", None), ("story_pages", "done", None),
("story_stones", "done", None), ("story_lantern", "offer", None), ("story_lantern", "done", None), ("story_scroll", "done", None),
("story_shame", "offer", None), ("story_shame", "done", None)]


def field(text, key):
    m = re.search(r"^%s = (.*?)(?=^\w+ = |\Z)" % key, text, re.M | re.S)
    return m.group(1).strip() if m else ""


def words(value):
    return [json.loads('"%s"' % s.replace("\n", "\\n")) for s in re.findall(r'"((?:[^"\\]|\\.)*)"', value, re.S)]


def read(folder):
    out = {}
    for p in sorted(glob.glob(os.path.join(ROOT, "data", folder, "*.tres"))):
        out[os.path.basename(p)[:-5]] = open(p, encoding="utf-8").read()
    return out


def voice_lines():
    """[{set, who, id, text}]: A = key moments, B = greetings and words in passing, C = the rest of the story, D = side quests."""
    npcs, quests, out, taken = read("npcs"), read("quests"), [], set()

    def add(part, quest, key, chosen=None):
        t = quests[quest]
        giver = words(field(t, "giver"))[0]
        to = (words(field(t, "receiver")) or [""])[0] or giver
        for i, line in enumerate(words(field(t, key))):
            if (quest, key, i) in taken or (chosen is not None and i not in chosen) or (key == "questions" and i % 2 == 0):
                continue  # even ones of "questions" are what the player asks: he stays silent
            taken.add((quest, key, i))
            who = to if key == "done" else giver
            m = re.match(r"\((?:The )?(\w[\w ]*)\) ", line)
            if m and m.group(1).lower().replace(" ", "_") in VOICES:
                who, line = m.group(1).lower().replace(" ", "_"), line[m.end():]
            line = re.sub(r"\([^)]*\) ?", "", line)  # what is only described, not said
            if re.search(r"\w", line):
                out.append({"set": part, "who": who, "id": "%s_%s_%d" % (quest, key, i), "text": line})

    for quest, key, chosen in KEY:
        add("A", quest, key, chosen)
    for quest, t in quests.items():
        v = field(t, "visions")
        if v:
            for name, scene in json.loads(v).items():
                people = [w[3].lower().replace(" ", "_") for w in scene["who"]]
                for i, (n, line) in enumerate(scene["says"]):
                    who = {"aldous_grey": "aldous", "edwin_grey": "lantern_man"}.get(people[n], people[n])
                    out.append({"set": "A", "who": who, "id": "%s_%d" % (name, i), "text": line.strip("()")})
        v = field(t, "reads")
        if v:
            for name, (_, line) in json.loads(v).items():
                pages = name.startswith("chronicle")
                out.append({"set": "A" if pages else "C" if quest.startswith("story_") else "D", "who": "anselm" if pages else "narrator",
                            "id": "read_" + name, "text": re.sub("[“”]", "", line)})
    for who, t in npcs.items():
        for i, line in enumerate(words(field(t, "greeting")) + words(field(t, "idle_lines"))):
            out.append({"set": "B", "who": who, "id": "%s_%s" % (who, "greeting" if i == 0 else "idle_%d" % i), "text": line})
    for part, story in (("C", True), ("D", False)):
        for quest in quests:
            if quest.startswith("story_") == story:
                for key in ("offer", "questions", "waiting", "done"):
                    add(part, quest, key)
    return out


def num(n):
    return format(int(round(n)), ",").replace(",", " ")


def main():
    sounds = []
    for group, source, rows in SFX:
        for row in rows.strip().splitlines():
            sid, what, prompt, secs, count, wave = [c.strip() for c in row.split(" | ")]
            loop = prompt.startswith("loop ")
            sounds.append({"group": group, "source": source, "id": sid, "what": what, "prompt": prompt[5:] if loop else prompt,
                           "loop": loop, "seconds": float(secs), "variants": int(count), "wave": int(wave)})
    ids = [s["id"] for s in sounds]
    assert len(ids) == len(set(ids)), "two sounds with one id"
    voices = voice_lines()
    assert not {v["who"] for v in voices} - set(VOICES), {v["who"] for v in voices} - set(VOICES)
    vids = [v["id"] for v in voices]
    assert len(vids) == len(set(vids)), "two lines with one id"

    sfx_cost = {w: sum(max(s["seconds"], 0.5) * s["variants"] for s in sounds if s["source"] == "E" and s["wave"] == w) * SFX_RATE * SFX_TAKES for w in (1, 2)}
    chars = {p: sum(len(v["text"]) for v in voices if v["set"] == p) for p in "ABCD"}
    cost = {p: chars[p] * VOICE_TAKES for p in chars}
    n = lambda src, w: (sum(1 for s in sounds if s["source"] == src and s["wave"] == w), sum(s["variants"] for s in sounds if s["source"] == src and s["wave"] == w))
    o = ["# Seznam zvuků a hlasů pro Wildwood", "",
         "Vytváří ho `tools/audio/sound_plan.py`; změny patří tam. Anglické zadání je přesně to, co dostane ElevenLabs.", "",
         "## Přehled a spotřeba kreditů", "",
         "Odhad: efekt stojí %d kreditů za sekundu a počítám %s pokusu na každý použitý zvuk; hlas stojí 1 kredit za znak a počítám %d pokusy na větu. Starter má %s kreditů měsíčně." % (SFX_RATE, str(SFX_TAKES).replace(".", ","), VOICE_TAKES, num(MONTH)), "",
         "| Část | Počet | Kredity (odhad) |", "|---|---|---|"]
    for w, name in ((1, "Zvukové efekty, 1. vlna"), (2, "Zvukové efekty, 2. vlna")):
        o.append("| %s | %d zvuků, %d souborů | %s |" % ((name,) + n("E", w) + (num(sfx_cost[w]),)))
    names = {"A": "Hlasy A: klíčové scény příběhu a vize", "B": "Hlasy B: pozdravy a hlášky v okolí", "C": "Hlasy C: zbytek hlavního příběhu", "D": "Hlasy D: vedlejší úkoly"}
    for p in "ABCD":
        o.append("| %s | %d vět, %s znaků | %s |" % (names[p], sum(1 for v in voices if v["set"] == p), num(chars[p]), num(cost[p])))
    first = sfx_cost[1] + cost["A"]
    o += ["| Menu a hlášky (náš skript) | %d zvuků, %d souborů | 0 |" % n("S", 1), "",
          "**První vlna efektů + hlasy A = asi %s kreditů. Celý seznam = asi %s kreditů.**" % (num(first), num(sum(sfx_cost.values()) + sum(cost.values()))), "",
          "## Co už ve hře je", "", ", ".join("%s (`%s`)" % (b, a) for a, b in HAVE) + ".", "",
          "## Zvuky", "", "Vlna 1 = bez toho hra působí němě, vlna 2 = později."]
    for group, source, _ in SFX:
        o += ["", "### " + group, "", "| Soubor | K čemu | Zadání | Délka | Variant | Vlna |", "|---|---|---|---|---|---|"]
        o += ["| `%s` | %s | %s | %s s | %d | %d |" % (s["id"], s["what"], s["prompt"] + (" *(smyčka)*" if s["loop"] else ""), ("%g" % s["seconds"]).replace(".", ","), s["variants"], s["wave"]) for s in sounds if s["group"] == group]
    o += ["", "Silnější příbuzní použijí stejné zvuky s hlubším tónem: alfa vlk, obří medvěd, elder treant, kapitán banditů.", "",
          "## Hudba (samostatné rozhodnutí)", "", "Ve hře zatím žádná není. Do odhadu kreditů ji nepočítám, Starter má pro hudbu vlastní měsíční limity minut.", "",
          "| Skladba | Kde hraje | Zadání | Délka |", "|---|---|---|---|"]
    o += ["| `music_%s` | %s | %s | %d s |" % m for m in MUSIC]
    o += ["", "## Postavy a jejich hlas", "", "Hráč mluví jen citoslovci, jeho otázky zůstávají psané. Edwin ve vizích má hlas Lantern Mana, protože je to tentýž člověk.", "",
          "| Postava | Zadání hlasu | Znaků A | Znaků celkem |", "|---|---|---|---|"]
    o += ["| %s | %s | %s | %s |" % (w, d, num(sum(len(v["text"]) for v in voices if v["who"] == w and v["set"] == "A")), num(sum(len(v["text"]) for v in voices if v["who"] == w))) for w, d in VOICES.items()]
    o += ["", "## Texty k namluvení"]
    for p in "ABCD":
        o += ["", "### " + names[p]]
        last = None
        for v in voices:
            if v["set"] != p:
                continue
            head = v["id"].rsplit("_", 1)[0] if p != "B" else v["who"]
            if head != last:
                o += ["", "**%s**" % head, ""]
                last = head
            o.append("- *%s:* %s" % (v["who"], v["text"]))
    os.makedirs(os.path.join(ROOT, "docs/audio"), exist_ok=True)
    open(os.path.join(ROOT, "docs/audio/SOUND_LIST.md"), "w", encoding="utf-8").write("\n".join(o) + "\n")
    json.dump({"sounds": sounds, "music": [dict(zip(("id", "what", "prompt", "seconds"), m)) for m in MUSIC], "voices": VOICES, "lines": voices},
              open(os.path.join(ROOT, "docs/audio/sound_plan.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n".join(o[6:24]))


if __name__ == "__main__":
    main()
