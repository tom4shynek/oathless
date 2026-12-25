# Seznam zvuků a hlasů pro Wildwood

Vytváří ho `tools/audio/sound_plan.py`; změny patří tam. Anglické zadání je přesně to, co dostane ElevenLabs.

## Přehled a spotřeba kreditů

Odhad: efekt stojí 40 kreditů za sekundu a počítám 1,5 pokusu na každý použitý zvuk; hlas stojí 1 kredit za znak a počítám 2 pokusy na větu. Starter má 30 000 kreditů měsíčně.

| Část | Počet | Kredity (odhad) |
|---|---|---|
| Zvukové efekty, 1. vlna | 140 zvuků, 308 souborů | 23 988 |
| Zvukové efekty, 2. vlna | 23 zvuků, 36 souborů | 5 928 |
| Hlasy A: klíčové scény příběhu a vize | 90 vět, 6 956 znaků | 13 912 |
| Hlasy B: pozdravy a hlášky v okolí | 76 vět, 2 623 znaků | 5 246 |
| Hlasy C: zbytek hlavního příběhu | 181 vět, 12 740 znaků | 25 480 |
| Hlasy D: vedlejší úkoly | 382 vět, 19 123 znaků | 38 246 |
| Menu a hlášky (náš skript) | 14 zvuků, 18 souborů | 0 |

**První vlna efektů + hlasy A = asi 37 900 kreditů. Celý seznam = asi 112 800 kreditů.**

## Co už ve hře je

ptáci přes den (`forest_day`), vítr v korunách (`wind_high`), potok (`brook`), déšť (`rain`).

## Zvuky

Vlna 1 = bez toho hra působí němě, vlna 2 = později.

### Boj: zbraně hráče

| Soubor | K čemu | Zadání | Délka | Variant | Vlna |
|---|---|---|---|---|---|
| `sword_swing` | švih mečem | fast sword swing through air, clean sharp whoosh, no impact, dry | 0,5 s | 4 | 1 |
| `dagger_swing` | švih dýkou | very quick light dagger swish through air, no impact, dry | 0,5 s | 3 | 1 |
| `heavy_swing` | švih palice, sekery, kladiva | heavy wooden club swung hard, deep slow whoosh, no impact, dry | 0,7 s | 3 | 1 |
| `blade_flesh` | čepel zasáhne tělo | sword blade cutting into flesh and leather, short meaty slice, dry, no voice | 0,6 s | 4 | 1 |
| `blunt_flesh` | palice zasáhne tělo | heavy blunt weapon thud on a body, short deep punch, dry, no voice | 0,6 s | 3 | 1 |
| `blade_wood` | zásah treanta | blade biting into hard living wood, chunky crack with splinters, dry | 0,6 s | 3 | 1 |
| `blade_bone` | zásah kostlivce | sword striking dry bones, brittle clatter and crack, short | 0,6 s | 3 | 1 |
| `crit_hit` | kritický zásah | powerful finishing sword hit, crunchy impact with a low boom, short cinematic | 0,8 s | 2 | 1 |
| `bow_draw` | natažení luku | wooden bow being drawn, string tension creak, close, dry | 0,8 s | 2 | 1 |
| `bow_shot` | výstřel z luku | bow string release and arrow whoosh, snappy, dry | 0,6 s | 3 | 1 |
| `arrow_hit` | šíp zasáhne tělo | arrow thudding into flesh, short, dry | 0,5 s | 3 | 1 |
| `arrow_stuck` | šíp ve dřevě nebo zemi | arrow sticking into wood, thunk with short shaft vibration | 0,6 s | 2 | 1 |
| `no_arrows` | luk bez šípů | empty bowstring plucked softly, dull twang | 0,5 s | 1 | 2 |
| `wand_shot` | střela z hůlky | small magic lightning bolt cast from a wand, crisp electric zap with airy whoosh | 0,7 s | 3 | 1 |
| `staff_shot` | střela z hole | heavy magic lightning bolt cast from a wooden staff, deep electric discharge | 0,9 s | 3 | 1 |
| `bolt_hit` | dopad blesku | electric bolt impact, crackling burst with short sizzle | 0,7 s | 3 | 1 |
| `shield_block` | rána do štítu | weapon blocked by a wooden shield with iron rim, solid knock | 0,6 s | 3 | 1 |

### Hráč (mužské citoslovce, beze slov)

| Soubor | K čemu | Zadání | Délka | Variant | Vlna |
|---|---|---|---|---|---|
| `hero_effort` | úder | young man short effort grunt while swinging a sword, no words, dry close recording | 0,5 s | 4 | 1 |
| `hero_hurt` | zásah do hráče | young man short pained grunt after being hit, no words, dry close recording | 0,6 s | 4 | 1 |
| `hero_death` | pád hráče | young man final groan and heavy fall on forest ground, no words | 1,8 s | 2 | 1 |
| `hero_roll` | kotoul | cloth and leather body roll on forest ground, quick rustle, no voice | 0,7 s | 3 | 1 |
| `hero_low_health` | málo zdraví (smyčka) | muffled slow heartbeat, low and soft, no music *(smyčka)* | 4 s | 1 | 2 |
| `hero_eat` | jídlo | man taking two bites of bread and swallowing, close, short | 1,2 s | 2 | 1 |
| `hero_drink` | lektvar | uncorking a small glass bottle and drinking two gulps | 1,4 s | 2 | 1 |
| `hero_rise` | návrat do hry, Second Wind | deep breath in with a warm rising magical shimmer, hopeful | 1,8 s | 1 | 2 |

### Kroky

| Soubor | K čemu | Zadání | Délka | Variant | Vlna |
|---|---|---|---|---|---|
| `step_grass` | tráva | one single footstep on grass, soft leather boot, close, dry | 0,4 s | 8 | 1 |
| `step_leaves` | listí a jehličí | one single footstep on dry forest leaves and needles, close, dry | 0,4 s | 8 | 1 |
| `step_dirt` | cesta, hlína | one single footstep of a leather boot on packed dirt, close, dry | 0,4 s | 8 | 1 |
| `step_stone` | kámen, ruiny, jeskyně | one single footstep of a leather boot on stone, close, dry, no echo | 0,4 s | 6 | 1 |
| `step_wood` | podlaha domu | one single footstep of a leather boot on a wooden plank floor, close, dry | 0,4 s | 6 | 1 |
| `step_mud` | bláto, mokro, nákaza | one single footstep in wet mud, close, dry | 0,4 s | 6 | 2 |

### Dovednosti

| Soubor | K čemu | Zadání | Délka | Variant | Vlna |
|---|---|---|---|---|---|
| `skill_whirlwind` | Whirlwind | sword spinning in full circles, three fast heavy whooshes in a row | 1,2 s | 1 | 1 |
| `skill_lunge` | Lunge | sudden forward dash with a sword thrust, fast whoosh and steel ring | 0,8 s | 1 | 1 |
| `skill_shield_slam` | Shield Slam | heavy wooden shield slammed into a body, massive thud with iron rattle | 0,9 s | 1 | 1 |
| `skill_war_cry` | War Cry | young warrior roaring a battle cry, no words, powerful, outdoors | 1,6 s | 2 | 1 |
| `skill_bears_challenge` | Bear's Challenge | deep ghostly bear roar with magical resonance | 1,8 s | 1 | 1 |
| `skill_fist` | Fist | giant fist punch striking the ground, deep earth impact with debris | 1,2 s | 1 | 1 |
| `skill_fan_of_knives` | Fan of Knives | several throwing knives released at once, rapid metallic swishes | 0,8 s | 1 | 1 |
| `skill_shadowstep` | Shadowstep | vanishing into shadow, dark reversed whoosh with soft suction | 0,8 s | 1 | 1 |
| `skill_smoke` | Smoke | smoke bomb pop and hissing cloud spreading | 1,5 s | 1 | 1 |
| `skill_split_shot` | Split Shot | bow release with several arrows whistling away at once | 0,9 s | 1 | 1 |
| `skill_rain_of_arrows` | Rain of Arrows | volley of many arrows falling and thudding into the ground | 2,5 s | 1 | 1 |
| `skill_ball_lightning` | Ball Lightning | hovering ball of lightning, buzzing electric hum with crackles | 2,5 s | 1 | 1 |
| `skill_chain_lightning` | Chain Lightning | lightning jumping between targets, three quick electric cracks | 1,2 s | 1 | 1 |
| `skill_storm_nova` | Storm Nova | circular burst of electricity, strong discharge and thunder tail | 1,6 s | 1 | 1 |
| `skill_falling_star` | Falling Star | meteor falling with a fiery whistle, then a heavy explosion with debris | 2,5 s | 1 | 1 |
| `skill_stone_wall` | Stone Wall | stone wall rising out of the ground, grinding rock and rumble | 1,6 s | 1 | 1 |
| `skill_entangling_roots` | Entangling Roots | thick roots bursting out of soil and creaking tight | 1,6 s | 1 | 1 |
| `skill_healing_spring` | Healing Spring | magical water spring bubbling up with a warm soft shimmer | 2,5 s | 1 | 1 |

### Těžba a sběr

| Soubor | K čemu | Zadání | Délka | Variant | Vlna |
|---|---|---|---|---|---|
| `axe_tree` | sekera do stromu | axe chopping into a pine trunk, single solid chop, dry, forest | 0,6 s | 5 | 1 |
| `axe_ironwood` | sekera do ironwoodu | axe striking extremely hard wood, single chop with a metallic ring | 0,7 s | 3 | 2 |
| `tree_fall` | pád stromu | large tree cracking, falling through branches and hitting the ground | 3,5 s | 2 | 1 |
| `pick_rock` | krumpáč do skály | pickaxe striking rock, single hit with small stone chips, dry | 0,6 s | 5 | 1 |
| `pick_ore` | krumpáč do rudy | pickaxe striking metal ore, single hit with a bright ring | 0,6 s | 3 | 1 |
| `rock_break` | skála se rozpadne | boulder breaking apart into rubble | 1,4 s | 2 | 1 |
| `pick_crystal` | těžba krystalu | pickaxe striking crystal, glassy chime and small shards | 0,8 s | 2 | 2 |
| `plant_pick` | utržení rostliny | hand plucking a leafy plant from soil, soft snap and rustle | 0,6 s | 4 | 1 |
| `plant_magic` | vzácná svítící květina | plucking a magical flower, soft snap with a tiny sparkling chime | 0,9 s | 2 | 2 |
| `bush_shake` | keř, lesní plody | hand rustling through a berry bush, short | 0,7 s | 3 | 1 |
| `well_water` | nabrání vody ze studny | wooden bucket pulled from a stone well, rope creak and water splash | 2,2 s | 1 | 1 |

### Předměty a truhly

| Soubor | K čemu | Zadání | Délka | Variant | Vlna |
|---|---|---|---|---|---|
| `drop_land` | věc dopadne na zem | small leather pouch dropped on grass, soft thud | 0,5 s | 3 | 1 |
| `coins` | mince | small handful of old coins clinking into a pouch | 0,7 s | 3 | 1 |
| `chest_wood` | dřevěná truhla | old wooden chest opening, iron latch and creaking lid | 1,5 s | 2 | 1 |
| `chest_great` | velká a pradávná truhla | huge ancient chest opening, heavy stone and wood creak with a magical glow swelling | 2,8 s | 1 | 1 |
| `chest_store` | truhla na ukládání | small wooden storage box opened, short soft creak | 0,8 s | 1 | 1 |
| `equip_leather` | oblečení koženého | putting on leather armour, creak and buckle | 0,7 s | 2 | 1 |
| `equip_metal` | oblečení kovového | putting on plate and chain armour, short metal clink | 0,7 s | 2 | 1 |
| `equip_weapon` | vzetí zbraně | sword drawn from a leather scabbard, short | 0,7 s | 2 | 1 |
| `rare_find` | vzácný kousek | magical treasure reveal, short warm shimmering swell, no melody | 1,5 s | 1 | 1 |

### Výroba a stanice

| Soubor | K čemu | Zadání | Délka | Variant | Vlna |
|---|---|---|---|---|---|
| `craft_wood` | pracovní stůl | hand saw and two hammer knocks on wood, short workshop sound | 1,4 s | 2 | 1 |
| `craft_metal` | zbrojířská a zbrojní stanice | blacksmith hammer striking hot iron on an anvil, two hits | 1,3 s | 3 | 1 |
| `craft_furnace` | tavení | molten metal poured with hiss and fire roar | 2 s | 1 | 1 |
| `craft_cook` | vaření | stew bubbling in an iron pot with a wooden spoon stir | 2 s | 1 | 1 |
| `craft_alchemy` | alchymie | glass vials clinking, liquid poured and fizzing | 1,8 s | 1 | 1 |
| `craft_leather` | sušák na kůže | leather hide stretched and scraped on a wooden rack | 1,6 s | 1 | 1 |
| `craft_arcane` | arkánová stanice | deep arcane machine hum swelling into a magical strike | 2,2 s | 1 | 2 |
| `enchant_ok` | očarování | weapon enchanted, rising crystalline magic ending in a bright strike | 2 s | 1 | 1 |
| `enchant_high` | očarování +7 a výš | powerful weapon enchantment, deep magical surge with thunderous crystalline finish | 2,8 s | 1 | 2 |
| `fire_loop` | ohniště, pochodně (smyčka) | small campfire crackling, close, calm, no wind *(smyčka)* | 10 s | 1 | 1 |
| `furnace_loop` | hořící pec (smyčka) | stone furnace burning, low steady fire roar with bellows air *(smyčka)* | 8 s | 1 | 1 |
| `cauldron_loop` | kotlík (smyčka) | cauldron gently simmering over a fire *(smyčka)* | 6 s | 1 | 2 |
| `arcane_loop` | arkánová stanice (smyčka) | soft arcane energy hum with faint crystal tones *(smyčka)* | 8 s | 1 | 2 |

### Stavění domu

| Soubor | K čemu | Zadání | Délka | Variant | Vlna |
|---|---|---|---|---|---|
| `build_wood` | položení dřevěného dílu | heavy timber beam set in place with a hammer knock | 0,9 s | 3 | 1 |
| `build_stone` | položení kamenného dílu | stone block set onto stone, heavy grind and thud | 0,9 s | 2 | 1 |
| `build_small` | nábytek | wooden furniture put down on a plank floor | 0,7 s | 2 | 1 |
| `build_remove` | rozebrání | wooden structure taken apart, planks knocked loose | 1,1 s | 2 | 1 |
| `door_open` | dveře otevřít | old wooden cottage door opening, latch and soft creak | 1 s | 2 | 1 |
| `door_close` | dveře zavřít | wooden cottage door closing, solid thud and latch | 0,8 s | 2 | 1 |
| `gate_open` | brána | large wooden palisade gate opening, heavy creak | 1,8 s | 1 | 2 |
| `whisper_bells` | zvonky ze sbírky | small ghostly wind bells whispering in a breeze | 4 s | 1 | 2 |

### Zvířata

| Soubor | K čemu | Zadání | Délka | Variant | Vlna |
|---|---|---|---|---|---|
| `wolf_growl` | vlk si všimne | wolf growling low and threatening, close | 1,4 s | 3 | 1 |
| `wolf_bite` | vlk útočí | wolf snarling and snapping its jaws, short attack | 0,8 s | 3 | 1 |
| `wolf_hurt` | vlk zasažen | wolf yelping in pain, short | 0,6 s | 3 | 1 |
| `wolf_death` | vlk padne | wolf last whimper and body falling on leaves | 1,4 s | 2 | 1 |
| `wolf_howl` | vytí | lone wolf howling in a forest at night, distant echo | 4 s | 2 | 1 |
| `bear_notice` | medvěd si všimne | large brown bear huffing and growling, close | 1,6 s | 2 | 1 |
| `bear_attack` | medvěd útočí | bear roaring while striking with its paw | 1,2 s | 3 | 1 |
| `bear_hurt` | medvěd zasažen | bear grunting in pain, short | 0,8 s | 2 | 1 |
| `bear_death` | medvěd padne | huge bear last groan and heavy fall | 2 s | 1 | 1 |
| `boar_attack` | kanec útočí | wild boar squealing and charging, hooves on dirt | 1,2 s | 2 | 1 |
| `boar_hurt` | kanec zasažen | wild boar short pained squeal | 0,6 s | 2 | 1 |
| `boar_death` | kanec padne | wild boar final squeal and fall | 1,2 s | 1 | 1 |
| `deer_alarm` | jelen se lekne | deer short alarm bark and hooves running away on grass | 1,5 s | 2 | 1 |
| `deer_death` | jelen padne | deer soft last breath and body falling on grass | 1,2 s | 1 | 1 |
| `rabbit_hurt` | zajíc | small hare squeak, very short | 0,5 s | 2 | 1 |
| `spider_notice` | pavouk si všimne | giant spider hissing with clicking legs | 1,3 s | 2 | 1 |
| `spider_attack` | pavouk útočí, plive | giant spider spitting a web, wet hiss and snap | 0,9 s | 2 | 1 |
| `spider_death` | pavouk padne | giant spider screech and legs curling, wet crunch | 1,4 s | 1 | 1 |
| `stag_appear` | bílý jelen se zjeví | ethereal white stag appearing, soft magical shimmer with a distant noble call | 3 s | 1 | 1 |
| `stag_vanish` | bílý jelen zmizí | spirit dissolving into light, airy sparkling fade | 2 s | 1 | 1 |

### Příšery a lidé

| Soubor | K čemu | Zadání | Délka | Variant | Vlna |
|---|---|---|---|---|---|
| `goblin_notice` | goblin si všimne | goblin shrieking an alarm, raspy gibberish, no real words | 1,1 s | 4 | 1 |
| `goblin_attack` | goblin útočí | goblin raspy attack snarl, short, no words | 0,6 s | 4 | 1 |
| `goblin_hurt` | goblin zasažen | goblin squealing in pain, short | 0,5 s | 4 | 1 |
| `goblin_death` | goblin padne | goblin dying croak and small body falling | 1,1 s | 3 | 1 |
| `goblin_cast` | šaman a mág čarují | goblin shaman chanting harsh gibberish, then a fire spell igniting | 1,6 s | 2 | 1 |
| `chief_roar` | goblin chief | huge goblin chief bellowing a war roar, deep and brutal, no words | 2,2 s | 2 | 1 |
| `chief_death` | goblin chief padne | huge goblin chief dying roar and massive fall | 2,5 s | 1 | 1 |
| `bandit_notice` | bandita si všimne | rough man short aggressive shout, no clear words | 0,7 s | 3 | 1 |
| `bandit_attack` | bandita útočí | rough man combat grunt while striking | 0,5 s | 3 | 1 |
| `bandit_hurt` | bandita zasažen | rough man pained grunt | 0,5 s | 3 | 1 |
| `bandit_death` | bandita padne | rough man dying groan and body falling in armour | 1,4 s | 2 | 1 |
| `skeleton_notice` | kostlivec vstane | skeleton rising from the ground, bones rattling with a hollow breath | 1,6 s | 2 | 1 |
| `skeleton_attack` | kostlivec útočí | skeleton lunging, dry bone rattle and hollow hiss | 0,7 s | 3 | 1 |
| `skeleton_death` | kostlivec se rozpadne | skeleton collapsing into a pile of bones | 1,4 s | 2 | 1 |
| `slime_move` | sliz skáče | wet slime blob hopping, squelch | 0,6 s | 3 | 1 |
| `slime_attack` | sliz útočí | slime blob lunging, thick wet splat | 0,7 s | 2 | 1 |
| `slime_death` | sliz pukne | slime blob bursting, big wet splash | 1 s | 1 | 1 |
| `treant_wake` | treant se probudí | ancient tree monster waking, deep wood creaking and a low groan | 2,5 s | 2 | 1 |
| `treant_attack` | treant útočí | tree monster swinging a huge branch arm, creak, whoosh and slam | 1,4 s | 3 | 1 |
| `treant_hurt` | treant zasažen | tree monster deep wooden groan with cracking bark | 0,9 s | 2 | 1 |
| `treant_death` | treant padne | giant tree monster dying, long wooden groan, splitting trunk and crash | 3 s | 1 | 1 |
| `roots_burst` | kořeny ze země | thick roots breaking out of the ground, soil burst and snap | 1,2 s | 2 | 1 |
| `ground_shock` | úder do země | giant fists slamming the ground, deep shockwave with debris | 1,4 s | 2 | 1 |
| `fireball` | letící ohnivá koule | fireball whooshing past | 1 s | 2 | 1 |
| `fireball_hit` | výbuch ohnivé koule | fireball exploding, short fiery burst | 1,2 s | 2 | 1 |

### Strážce (boss)

| Soubor | K čemu | Zadání | Délka | Variant | Vlna |
|---|---|---|---|---|---|
| `guardian_wake` | probuzení | colossal corrupted forest guardian waking, earth trembling, ancient wood and stone groaning into a roar | 5 s | 1 | 1 |
| `guardian_roar` | řev při změně fáze | colossal forest guardian roaring in rage and grief, deep, layered with cracking wood | 4 s | 2 | 1 |
| `guardian_step` | krok | colossal creature footstep, ground shaking thud | 0,9 s | 3 | 1 |
| `guardian_claw` | úder drápy | colossal wooden claws sweeping through air and tearing the ground | 1,5 s | 2 | 1 |
| `guardian_hurt` | zásah | colossal forest guardian short deep groan with cracking bark | 1,2 s | 2 | 1 |
| `guardian_death` | smrt | colossal forest guardian falling to its knees, long sorrowful groan, crashing down, earth settling to silence | 8 s | 1 | 1 |

### Kouzlo, příběh, svět

| Soubor | K čemu | Zadání | Délka | Variant | Vlna |
|---|---|---|---|---|---|
| `waystone_gather` | Waystone: nabíjení | ancient standing stone awakening, low hum rising with blue magical energy | 3 s | 1 | 1 |
| `waystone_arrive` | Waystone: přílet | magical teleport arrival, airy burst and glittering sparks settling | 2 s | 1 | 1 |
| `oath_stone` | dotyk Kamene přísahy | old rune stone answering a touch, deep stone resonance with whispering breath, no words | 3,5 s | 1 | 1 |
| `vision_begin` | začne vize minulosti | entering a ghostly memory, reversed airy swell, cold and distant | 2,5 s | 1 | 1 |
| `vision_end` | vize zmizí | ghostly memory fading away like breath | 1,8 s | 1 | 1 |
| `seal_lit` | rozsvícení pečeti, kapitola III | ancient seal lighting up, dark tension released into warm choir-like glow | 4 s | 1 | 2 |
| `totem_fall` | pád goblinského totemu | wooden skull totem toppling, bones and fire spilling on the ground | 2 s | 1 | 1 |
| `beacon_lit` | zapálení Beacon Tower | huge signal beacon igniting, great whoosh of flame | 2,5 s | 1 | 1 |
| `banner_raise` | vztyčení vlajky | large cloth banner raised on a pole, rope and flapping in wind | 2 s | 1 | 1 |
| `page_read` | stránka, svitek | old parchment page unrolled | 0,9 s | 2 | 1 |
| `big_bell` | zvon z jezera a věže | large old bronze bell struck once, long decay | 5 s | 1 | 2 |
| `trap_snap` | past | iron bear trap snapping shut | 0,6 s | 1 | 2 |
| `friend_chirp` | duchovní společník | small friendly spirit creature, tiny warm glowing chirp | 0,8 s | 3 | 2 |
| `sheep` | ovce u Maud | single sheep bleating on a farm | 1,2 s | 2 | 2 |
| `dog_bark` | pes Biscuit | small happy dog barking twice | 0,8 s | 2 | 2 |
| `merchant_bell` | obchodník poblíž | small travelling merchant handbell ringing twice | 1,2 s | 1 | 2 |

### Prostředí (smyčky)

| Soubor | K čemu | Zadání | Délka | Variant | Vlna |
|---|---|---|---|---|---|
| `amb_night` | noc v lese | quiet forest night, crickets, soft air, no birds, no owl, no music *(smyčka)* | 20 s | 1 | 1 |
| `amb_blight` | nakažený les | sick corrupted forest, low droning wind, creaking dead wood, faint whispers, no music *(smyčka)* | 20 s | 1 | 1 |
| `amb_cave` | jeskyně a doly | deep cave ambience, slow water drips, low air, no music *(smyčka)* | 15 s | 1 | 1 |
| `amb_goblin_camp` | goblinský tábor | distant goblin camp, crackling fires, muffled drums and raspy chatter *(smyčka)* | 15 s | 1 | 2 |
| `amb_lake` | jezera a rybníky | calm lake shore, small gentle waves and reeds *(smyčka)* | 12 s | 1 | 2 |
| `amb_hollow` | doupě Strážce | vast hollow, slow giant breathing under the earth, dread, no music *(smyčka)* | 15 s | 1 | 2 |

### Les: vrány, hrom a noc (vlna 3; ve hře jsou jen varianty vybrané v CHOSEN v prepare.py)

| Soubor | K čemu | Zadání | Délka | Variant | Vlna |
|---|---|---|---|---|---|
| `crow_call` | vrány krouží | two real crows cawing outdoors high above a forest, natural field recording, slightly distant, no music | 3 s | 4 | 3 |
| `wing_burst` | vyplašení ptáci | small flock of real birds suddenly taking off from the grass, fast fluttering feathered wings flying away, natural field recording, no bird calls | 1,5 s | 4 | 3 |
| `thunder_roll` | hrom | real thunder, one clap a few kilometres away followed by a long low rolling rumble fading out, natural field recording, no rain, no music | 5 s | 3 | 3 |
| `night_wolves` | vzdálená smečka | pack of wolves howling together far away in a forest at night, long echo, natural field recording, no music | 6 s | 3 | 3 |
| `night_owl` | puštík | tawny owl hooting in a dark forest at night, soft long hollow hoots, slightly distant, natural field recording | 3 s | 3 | 3 |
| `night_owl_call` | sýček | little owl single short plaintive call at night, distant, natural field recording | 2 s | 2 | 3 |
| `night_fox` | liška | red fox barking hoarsely three times far away in the forest at night, natural field recording | 2 s | 2 | 3 |
| `night_stag` | jelen | red deer stag bellowing deep and long far away in a misty forest at night, natural field recording | 3,5 s | 2 | 3 |
| `night_twig` | něco v křoví | small animal rustling through dry leaves at night and a twig snapping, close, quiet, no voice | 1,5 s | 2 | 3 |
| `night_creak` | starý strom | old tree trunk creaking slowly in the night wind, deep wooden groan, no music | 3 s | 2 | 3 |

### Menu a hlášky na obrazovce (náš skript, zdarma)

| Soubor | K čemu | Zadání | Délka | Variant | Vlna |
|---|---|---|---|---|---|
| `ui_open` | otevření okna | leather book opening | 0,4 s | 1 | 1 |
| `ui_close` | zavření okna | leather book closing | 0,3 s | 1 | 1 |
| `ui_refused` | nejde to | dull double knock | 0,3 s | 1 | 1 |
| `pickup` | sebrání předmětu | soft rustle of a cloth bag, no note | 0,2 s | 5 | 1 |
| `heal` | uzdravení | two warm tones | 0,6 s | 1 | 1 |
| `skill_ready` | dovednost připravena | tiny chime | 0,3 s | 1 | 1 |
| `level_up` | nová úroveň | rising harp chord | 2 s | 1 | 1 |
| `talent` | nový talent | short chord | 0,9 s | 1 | 1 |
| `quest_new` | nový úkol | two notes up | 1 s | 1 | 1 |
| `quest_step` | splněný krok | one note | 0,5 s | 1 | 1 |
| `quest_done` | hotový úkol | short fanfare on harp | 1,8 s | 1 | 1 |
| `discover` | objevené místo | soft open chord | 1,8 s | 1 | 1 |
| `collection_done` | hotová sbírka | bell arpeggio | 2 s | 1 | 1 |
| `recipe_new` | nový recept | quill and one note | 0,8 s | 1 | 1 |

Silnější příbuzní použijí stejné zvuky s hlubším tónem: alfa vlk, obří medvěd, elder treant, kapitán banditů.

## Hudba (samostatné rozhodnutí)

Ve hře zatím žádná není. Do odhadu kreditů ji nepočítám, Starter má pro hudbu vlastní měsíční limity minut.

| Skladba | Kde hraje | Zadání | Délka |
|---|---|---|---|
| `music_title` | titulní obrazovka | solo cello and harp over a soft choir, melancholic folk fantasy, slow, hopeful at the end | 90 s |
| `music_day` | putování ve dne | sparse acoustic folk ambient, wooden flute, harp and warm strings, calm forest | 120 s |
| `music_night` | tábor v noci | Instrumental night music for a lonely campfire deep in an ancient cursed forest, fantasy game. Very mysterious, faintly ominous, deeply nocturnal: something old is watching from between the trees, but it does not come closer. Dark ambient folk, very slow, about 58 BPM, D minor with phrygian colour. The heart of the piece is a wordless female voice, distant, soft and ghostly, humming and singing open vowels, with a second lower voice in close dark harmony. The voices enter within the first ten seconds and stay through almost the whole piece. They carry a clear, haunting, memorable melody; a breathy low wooden flute and a solo cello answer them and weave counter-melodies around them. The harp plays slow, slightly detuned broken chords from the very beginning, a glassy bowed psaltery shimmers above. Rich, layered arrangement with several lines moving at once, yet quiet and intimate. The harmony keeps moving, a new dark chord every two bars. After one minute the voices divide into a strange, more secret second theme, then the first theme returns with all the instruments, fuller than before. Low cello and double bass stay soft underneath. Dark, warm analog recording, long natural reverb. The music flows without stopping, no long silent gaps, no static drone, no single repeated note, no beat, no drums, no synth pads, no epic build, no jump scares, no birds, no nature sounds, no words. Only the last fifteen seconds die away slowly. | 150 s |
| `music_battle` | boj | tense folk battle music, frame drums, low strings, fast ostinato, loopable | 75 s |
| `music_blight` | nakažený les | dread ambient, detuned strings, breath and creaking wood, no rhythm | 120 s |
| `music_boss` | Strážce | epic tragic boss music, heavy drums, low choir, grieving cello melody | 120 s |
| `music_ending` | konec příběhu | tender release, solo cello theme returning with full strings and harp | 90 s |

## Postavy a jejich hlas

Hráč mluví jen citoslovci, jeho otázky zůstávají psané. Edwin ve vizích má hlas Lantern Mana, protože je to tentýž člověk.

| Postava | Zadání hlasu | Znaků A | Znaků celkem |
|---|---|---|---|
| bram | man of 75, warm gravelly voice, slow and dry, English West Country accent, kind | 1 760 | 7 255 |
| aldous | man of 65, retired captain, clipped formal British voice, grief held under discipline | 2 428 | 4 324 |
| tor | man of 45, very deep quiet voice, northern English, almost no emotion | 70 | 3 351 |
| maud | woman of 45, brisk farmer, northern English, blunt but warm | 169 | 2 943 |
| grimble | small male goblin, squeaky, sly, nervous, raspy; not human | 662 | 2 126 |
| cuthbert | man of 55, round jolly monk, rambling, educated British | 415 | 2 718 |
| ingrith | woman of 50, sharp precise scholar, light Scandinavian accent, impatient | 386 | 2 179 |
| wren | woman of 22, fast, curious, bright, light Irish accent | 0 | 2 451 |
| edric | man of 50, quiet trapper, low dry Scottish voice | 0 | 1 611 |
| lantern_man | man of 35, distant hollow ghost voice, lost and gentle, soft echo; the brother of Aldous | 282 | 1 039 |
| rook | man of 25, quick, streetwise, joking out of fear, London accent | 0 | 1 670 |
| mother_elm | ancient female tree spirit, very low, slow, vast and tender | 0 | 1 279 |
| ysolde | woman of 40, soft slow nun, soothing | 0 | 1 296 |
| nan | woman of 80, bog witch, cackling, then suddenly wise | 0 | 1 337 |
| tansy | girl of 9, loud and brave (played by an adult voice actor style, stylised) | 0 | 1 073 |
| fenwick | man of 60, old fisherman, whispery and dreamy | 0 | 949 |
| gideon | man of 45, flat, tired, broken by loss | 0 | 1 045 |
| hobb | man of 40, cheerful pushy salesman | 0 | 1 445 |
| silas | man of 50, warm unhurried showman, smiling | 0 | 204 |
| pell | boy of 8, sulky and quick (stylised) | 0 | 25 |
| anselm | man of 50, monk who wrote the chronicle, calm at first, shaken at the end | 415 | 415 |
| narrator | low neutral storyteller's voice for things that are read | 0 | 338 |
| hale | man of 40, tired soldier | 85 | 85 |
| brennick | man of 35, gruff honest soldier | 74 | 74 |
| thomas_wyle | man of 22, young worried soldier | 104 | 104 |
| garrick_vane | man of 30, smooth cold soldier, greedy | 106 | 106 |

## Texty k namluvení

### Hlasy A: klíčové scény příběhu a vize

**story_wake_up_offer**

- *bram:* Ah. You're up. Thought the forest had kept you.
- *bram:* Found you by the brook three nights back. No pack, no boots worth the name, and a cut on your head like someone meant it.
- *bram:* You don't remember? No. They never do, the ones the wood spits out.
- *bram:* Well. First things first. Bring me a bucket from the well. Water, then talk.

**story_wake_up_done**

- *bram:* Good. Cold as a miser's heart, that well.
- *bram:* Eat these. And take this - my old sword. Carried it a long time ago, for people who didn't deserve it.
- *bram:* The wolves have been bold this year. Don't go into the trees with empty hands.

**story_wolves_offer**

- *bram:* Hear that? Not yet. You will.
- *bram:* Every night this month they come down to the fence. More each time, and the big grey one behind them.
- *bram:* Wait for dark. Stand by the yard. Don't let them past the well.

**story_wolves_done**

- *bram:* Whole pack, and the old grey leader with them. They won't be back.
- *bram:* You've a fighter's hands, lad. I wonder whose. Here, these were Wren's. Drink one if the next ones bite.

**story_iron_offer**

- *bram:* That mark on the banner. Antlers round a blade. I carried a blade under it once.
- *bram:* The Company. Captain Aldous Grey's men. They swore an oath to this wood, and they broke it, and the wood has not forgotten.
- *bram:* If goblins are carrying their colours now, something's stirring that I don't like. And a stone axe won't answer it.
- *bram:* Go and see Tor at the smithy, round the back of the yard. Big man. Says one word an hour. Make it count.

**story_iron_done**

- *tor:* Iron?
- *tor:* ...Bram sent you. Goblins. Hm.
- *tor:* You'll need a blade. I'll need ore.

**story_burnt_offer**

- *maud:* The haystacks. The cart. They've burnt the lower fields.
- *maud:* Goblins. In daylight. They've never come so close.
- *maud:* Go and look. If they're still about - well. You've a sword now.

**story_scared_rock_done**

- *grimble:* Grimble is not here. Grimble is a rock.
- *grimble:* A rock that knows the back way. A rock that HATES the new totems.

**story_chief_offer**

- *grimble:* Three totems. Skulls on poles, fire in the middle. By the watchtowers. Kick them over. Spill the fire. Then the goblins remember they are small.
- *grimble:* But the Chief stays loud. Biggest goblin, by the big fire. He has the old flag, the one with antlers. He says it makes him a king of men.
- *grimble:* The flag is in his long hut, at the back. Take it all in one go. Totems, Chief, flag. Grimble will wait here. Being a rock. A brave rock.

**story_chief_done**

- *grimble:* No more fire! No more Chief! And you have it! The antler flag!
- *grimble:* Take it to the old man. Old men know old flags.
- *grimble:* And - thank you. From the rock.

**story_waystone_offer**

- *bram:* So it is the Company's. Antlers round a blade. I'd hoped never to see it again.
- *bram:* There's one who'd know how it came to goblin hands. Aldous Grey, the old captain. He keeps the Beacon Tower, far to the east, and his own counsel.
- *bram:* It's a long road. You'll want a short way back. The old stone by the yard - the Waystone. Put your hand on it with me, and it'll know you.
- *bram:* After that, any time you're lost, look for it on your map. It'll bring you home.

**story_colours_done**

- *aldous:* Halt. State your - ...
- *aldous:* Where did you get that? No. Don't tell me. Give it here.
- *aldous:* Antlers round a blade. Thirty years. I thought it burned with the rest.

**story_roll_call_offer**

- *aldous:* Forty-one of us went north. I have thirty-seven names on the wall. Four are missing.
- *aldous:* They lie on the Old Battlefield, up the valley. I have not been back. I... the stairs, you understand. My knees.
- *aldous:* Read me their names. And if the dead there still walk, see that they lie down. That's an order. ...That's a request.

**story_roll_call_done**

- *aldous:* Hale. Brennick. Thomas Wyle.
- *aldous:* ...Grey. Edwin Grey. My brother.
- *aldous:* An empty grave? Then he... no. No. Take this helm, it was made for a man with a future.
- *aldous:* Forty-one. The roll call is done. Forty-one, and not one of them knows why. I do.

**story_pages_done**

- *cuthbert:* Oh. Oh dear. I had always supposed the ending was missing because it was dull.
- *cuthbert:* They swore an Oath with the forest. And then they burned it. The forest, I mean. And so also the Oath.
- *cuthbert:* That is what is wrong in the north! It isn't a sickness. It's grief. The Guardian is grieving.
- *cuthbert:* Take these, they were in the cover. There is one who knows the oath stones better than I. Ingrith. She'll be rude. It means she's interested.

**story_stones_done**

- *ingrith:* You touched them. All three. With your hand. On the SIGN?
- *ingrith:* And they spoke. They haven't spoken to me in nine years, and they speak to the first person who walks in with mud on their boots.
- *ingrith:* ...Of course. They can't speak to anyone who is bound to something. Bound to a lord, a house, a book. You swore nothing to nobody. You're oathless.
- *ingrith:* Do you understand what that means? No. Nor do I. Yet.

**story_lantern_offer**

- *aldous:* An empty grave, you said. Edwin's.
- *aldous:* In the far west there's a field where the crows never leave. Our last stand. People say a lantern walks there at night. Up and down, like a sentry.
- *aldous:* I have told everyone I don't believe in ghosts. I've told them for thirty years, and I've never once gone to look.
- *aldous:* There is an old watch fire at the edge of the field. Light it, wait for the dark. If someone comes... be kind.

**story_lantern_done**

- *lantern_man:* Is it morning yet? ...yet?
- *lantern_man:* You lit the fire. Nobody lights the fire. ...the fire.
- *lantern_man:* Did Aldous send you? Is he angry? I held the line. ...the line.

**story_scroll_done**

- *aldous:* ...That is my signature. That one, there. The ink ran, because it rained, and we all laughed.
- *aldous:* 'We will take what we need, and no more.' I could recite it in my sleep. I do.
- *aldous:* And Vane? ...I see. Forty-one, then. All of them.

**story_shame_offer**

- *aldous:* The page is torn, isn't it? In the monk's book. Where it says who gave the order.
- *aldous:* I tore it out. It was me. I stood in front of forty men and told them to burn what they had sworn to keep.
- *aldous:* Edwin said no. He took his lantern and went to stand between the fire and the trees. I called it desertion. I have been waiting thirty years for someone to come and say it to my face.
- *aldous:* No? Then do one thing for me. Raise the colours, out there where everyone can see them. And light the beacon. Not for the war. For them.

**story_shame_done**

- *aldous:* There. Edwin always said it looked like a small sun.
- *aldous:* Listen. The Guardian of the wood isn't dead. It's mad with grief, up there in the north, and the blight is its weeping. The Oath can be sworn again, but not by a soldier.
- *aldous:* There's one who was there before all of us. Mother Elm, at the Elder Oak. If the wood can still forgive, she'll know how to ask.
- *aldous:* Go when you're strong enough. And, wanderer. Thank you for not saying anything kind.

**vision_fire**

- *hale:* Three weeks without rain. One spark and it all goes.
- *thomas_wyle:* That's what the captain said. Only he didn't say it like a warning.
- *brennick:* We took our helmets off to those trees, Tom. I'm not setting fire to them.
- *thomas_wyle:* He'll ask us at dawn. What do we say?
- *hale:* What we always say. Yes, Captain.

**vision_tent**

- *lantern_man:* You gave your word, Aldous. At the stones. I was standing next to you.
- *aldous:* I gave forty-one men my word first. That I'd bring them home.
- *lantern_man:* Then bring them home. Tonight. Leave the wood be.
- *aldous:* It's one wood, Edwin. It will grow back.
- *lantern_man:* Not to us, it won't.

**vision_table**

- *aldous:* Put the Oath on the fire, Vane. There's no Oath any more.
- *garrick_vane:* Burn it? With the wood's own seal on it?
- *aldous:* That's an order.
- *garrick_vane:* ...Yes, Captain.
- *garrick_vane:* A thing like that will be worth something one day.

**read_chronicle_page**

- *anselm:* They swore it at three stones: take no more than you need, and the wood will keep your borders.
- *anselm:* The Guardian came to hear it. The men took off their helmets. So did the horses, nearly.
- *anselm:* The enemy hides among the trees. There is talk in the camp that trees burn.
- *anselm:* It burned three days. On the fourth something in the north began to scream, and has not stopped.
- *anselm:* The order was given at dawn, by - and there the page is torn.

### Hlasy B: pozdravy a hlášky v okolí

**aldous**

- *aldous:* Halt. State your business. ... Oh, sit down, I'm only practising.
- *aldous:* The beacon burns. Always.
- *aldous:* Forty-one of us went north.
- *aldous:* Stand straight. Habit.

**bram**

- *bram:* Ah. You're up. Kettle's cold, but the fire's not.
- *bram:* Wood won't split itself.
- *bram:* Smells like rain. My knee says so too.
- *bram:* Mind the wolves past the brook.

**cuthbert**

- *cuthbert:* A guest! Mind the floor. And the ceiling. And the walls, frankly.
- *cuthbert:* As the Third Chronicle says - or was it the fourth?
- *cuthbert:* Every stone here had a name.
- *cuthbert:* Bread and silence. Mostly silence.

**edric**

- *edric:* You walk loud. Wolves hear that.
- *edric:* Snow's early this year.
- *edric:* Hides don't tan themselves.
- *edric:* Something big walks the north ridge.

**fenwick**

- *fenwick:* Shh. They're listening.
- *fenwick:* The big one's still down there.
- *fenwick:* Never trust a still pond.
- *fenwick:* Heron's been at my lines again.

**gideon**

- *gideon:* Nothing left here. Go on.
- *gideon:* They came at night.
- *gideon:* Lissa would be twelve now.
- *gideon:* Ash gets everywhere.

**grimble**

- *grimble:* Grimble is not here. Grimble is a rock. ...Grimble is a very scared rock.
- *grimble:* Chief threw Grimble out. For eating. One goat. ONE.
- *grimble:* Shiny? You have shiny?
- *grimble:* Grimble knows the back way.

**hobb**

- *hobb:* Friend! You look like someone who needs a ladle.
- *hobb:* Pots! Rope! Wisdom, cheap!
- *hobb:* The road's been unkind this year.
- *hobb:* Everything has a price. Mine are fair-ish.

**ingrith**

- *ingrith:* Don't touch the stones. Well. Touch them gently. Gently!
- *ingrith:* Eleven stones. There should be twelve.
- *ingrith:* The runes aren't words. They're directions.
- *ingrith:* Ink, ink, I need more ink.

**lantern_man**

- *lantern_man:* Is it morning yet? ...yet?
- *lantern_man:* Hold the line. ...the line.
- *lantern_man:* Who has my banner? ...banner?
- *lantern_man:* So cold. ...cold.

**maud**

- *maud:* If you've come to eat, you've come to work. Both, ideally.
- *maud:* Seven sheep. Were nine.
- *maud:* That fence won't mend itself.
- *maud:* Bread's tomorrow.

**mother_elm**

- *mother_elm:* Little warm one. You smell of smoke and iron.
- *mother_elm:* Roots hear what leaves forget.
- *mother_elm:* The heart of the wood is sick.
- *mother_elm:* Sit. Be still. Longer.

**nan**

- *nan:* Ooh, a visitor who knocks. Rare as a toad's teeth.
- *nan:* Bogs remember everything.
- *nan:* My sisters went sour. I went sideways.
- *nan:* Don't drink the green water. Or do. Ha.

**rook**

- *rook:* Easy. I'm not with them. Not any more.
- *rook:* They'll hang me if they find me.
- *rook:* I only held the horses. Mostly.
- *rook:* Don't look at me like that.

**silas**

- *silas:* Light for sale! Masks, wings, a moon or two. Come closer, it does not burn. Mostly.
- *silas:* New wares every morning. Old jokes every evening.
- *silas:* I walk by day, I sell by lantern.
- *silas:* A coin is only metal until you meet me.

**tansy**

- *tansy:* Are you a knight? You look like a knight. A muddy one.
- *tansy:* Biscuit! BISCUIT!
- *tansy:* I'm not scared of goblins. Much.
- *tansy:* Pell says the stones talk at night.

**tor**

- *tor:* Iron?
- *tor:* Good iron sings.
- *tor:* Copper's soft. So are most people.
- *tor:* Hm.

**wren**

- *wren:* Don't step on the - oh. Never mind, it'll grow back.
- *wren:* Moonflower only opens for the dark.
- *wren:* My brother says I talk to plants. They're better listeners.
- *wren:* Smell this. No - really.

**ysolde**

- *ysolde:* Peace on your road. The trees noticed you before I did.
- *ysolde:* Listen. The wood breathes in.
- *ysolde:* Every shrine is a promise someone kept.
- *ysolde:* The blight is a fever, not a death.

### Hlasy C: zbytek hlavního příběhu

**read_company_grave**

- *narrator:* He carried the water. He gave most of it away.
- *narrator:* He sang on the march. Badly, and always.
- *narrator:* The youngest of us. Seventeen.
- *narrator:* The stone is there. The grave is empty.

**read_oath_stone**

- *narrator:* We will take what we need, and no more.
- *narrator:* And the wood will keep our borders, as if they were its own.
- *narrator:* It is split from top to bottom. You hear only wind, and far away, something weeping.

**story_back_way_offer**

- *grimble:* The shamans put up war totems. Big ones. Skulls and fire. Since then - so many goblins. All angry. All the time.
- *grimble:* The totems make them brave. Brave goblins are stupid goblins. Stupid goblins burn farms.
- *grimble:* Grimble knows a hole in the palisade. Behind the thorns. Come. Quiet. Quieter than that.

**story_back_way_questions**

- *grimble:* The Chief threw Grimble out. For one goat. ONE. Grimble remembers.

**story_back_way_waiting**

- *grimble:* Quiet!

**story_back_way_done**

- *grimble:* Here. Through here. Grimble goes no further.
- *grimble:* Take the wand. Grimble stole it. From a shaman. He was mean.
- *grimble:* Grimble will be a rock again now. Out here. Far away.

**story_bench_offer**

- *bram:* Bare hands won't fell a tree. You need tools.
- *bram:* Put up a workbench. A plank on two stumps, nothing grand. Your own hands will do, same as the fire. Set it wherever you mean to work.
- *bram:* Then a stone axe and a stone pick. Flint-knapping's in your fingers somewhere, you'll see.

**story_bench_questions**

- *bram:* Branches for the haft, a good stone for the head, fibre to lash it. Same as every tool since the first one.

**story_bench_waiting**

- *bram:* Bench first, then the axe, then the pick.

**story_bench_done**

- *bram:* Now you can take wood from a living tree. Thank it, if you're the kind.
- *bram:* And the pick's for stone and ore. The hills have plenty. Some of it bites back.

**story_burnt_questions**

- *maud:* The sheep ran. The hands ran. I'd have run, if I'd been quicker.

**story_burnt_waiting**

- *maud:* Mind the embers. And the goblins in them.

**story_burnt_done**

- *maud:* Tracks? Small feet, going north.
- *maud:* ...There's a goblin who hides by the old palisade. Grimble. Eats my turnips and thinks I don't know.
- *maud:* If anyone knows why they've grown so bold, it's him. Go and frighten him. Gently.

**story_camp_offer**

- *lantern_man:* I remember where we slept. Before. ...before.
- *lantern_man:* The fires are cold, but they still talk, if you put your hand in the ashes. ...the ashes.
- *lantern_man:* Come. I'll show you the way. I have the lantern. ...the lantern.

**story_camp_waiting**

- *lantern_man:* Stay by the light. ...the light.

**story_camp_done**

- *rook:* Whoa. Easy. You smell like a graveyard. Where have you BEEN?
- *rook:* Vane? Garrick Vane? Keep your voice down!
- *rook:* He runs Cutthroat Camp. Has done since before I was born. Wears half a dead captain's armour and a red cloak, and there's a tube on his belt nobody's allowed to touch.

**story_chief_waiting**

- *grimble:* Grimble smells fire. Grimble hears shouting. Is it done? All of it?

**story_chronicle_offer**

- *aldous:* You want to know what we did up there. Everyone wants to know, and then they wish they hadn't.
- *aldous:* I won't say it. But it was written down. A monk marched with us and wrote everything, the weather too.
- *aldous:* His order sat in the Ancient Ruins. One of them is still there, I'm told. Round fellow. Talks. Ask him for the chronicle of the Company.

**story_chronicle_waiting**

- *aldous:* The ruins, west of here. Follow the talking.

**story_chronicle_done**

- *cuthbert:* The Company? The Company's chronicle! Nobody has asked me for that in - well, nobody has asked me.
- *cuthbert:* I have the cover. A splendid cover. The inside is, how shall I put it, distributed.

**story_colours_offer**

- *bram:* Now then. The banner.
- *bram:* Aldous Grey, at the Beacon Tower. East, past the brook, till you see the fire on the hill. He was captain of the Company that carried it.
- *bram:* Be gentle with him. He came back from the north with nobody behind him, and he has been counting them ever since.

**story_colours_questions**

- *bram:* They swore something, at the old stones. Then they broke it. More than that he never told me, and I never asked twice.

**story_colours_waiting**

- *bram:* East. The tower with the fire on it. You can't miss it, that's what it's for.

**story_fire_offer**

- *bram:* My father built his first fire out in the clearing there. Good place. But it's your fire - put it where you like.
- *bram:* Stones in a ring, branches in a cone, grass in the heart. You need no bench for that, only hands.
- *bram:* Make it on your Crafting page. Then find it in your pack, say "Build", and set it down.

**story_fire_questions**

- *bram:* Fire's warmth, fire's food, fire's company. A man with a fire isn't lost. Just far from home.

**story_fire_waiting**

- *bram:* Stones, branches, dry grass. Then set it down where you'd like to sit.

**story_fire_done**

- *bram:* Now that's a proper fire.
- *bram:* Here - a bit of meat. Hold it over the flames, not in them. People get that wrong.

**story_furnace_offer**

- *tor:* Furnace.
- *tor:* Stone, and coal to wake it. Your workbench will do for the making. Set it where you like. Not by the straw.
- *tor:* Then ingots. Iron and copper. Watch the colour, not the clock.

**story_furnace_questions**

- *tor:* Hot enough that the iron forgets it was a rock.

**story_furnace_waiting**

- *tor:* It's not hot yet.

**story_furnace_done**

- *tor:* Good ingots. Mostly.
- *tor:* A blade needs a grip. Grip needs leather. Edric, the trapper. Tell him Tor sent you. He'll ignore that.

**story_hardwood_offer**

- *tor:* Company steel. Learned it from the man who made theirs. Haven't made it since.
- *tor:* Needs hardwood. For the frames, the hafts. Pine cracks.
- *tor:* Old ironwoods. Black bark, thick as a cart. Not here. Crooked Wood, far to the west. Some in other far woods. Eight pieces.

**story_hardwood_questions**

- *tor:* Hit it. If it hits back, that's one.

**story_hardwood_waiting**

- *tor:* Black bark. Far woods. Take the good axe.

**story_hardwood_done**

- *tor:* Hm. Hear that? Rings like iron.
- *tor:* Keep it. You'll do the work. I'll do the grumbling.

**story_herbs_offer**

- *wren:* Bloodroot, greenleaf, water. That's all a Health Potion is! People pay silver for it. Silver!
- *wren:* But you need a proper Alchemy Table, not a cookpot. My brother ruined three cookpots. And one eyebrow.
- *wren:* Build the table, brew two. And when you have them, go and see Tor. He was asking for you. Well, he said 'hm' in your direction.

**story_herbs_waiting**

- *wren:* Table first, then two potions. Stir to the left. It doesn't matter, but it feels nicer.

**story_herbs_done**

- *tor:* Smells like Wren.
- *tor:* Good. Means you'll live. Then it's worth making you proper steel.

**story_hides_offer**

- *edric:* Tor sent you? Tor doesn't send. Tor points.
- *edric:* Leather, then. Hides from what you hunt, stretched on a rack and left to the smoke and the patience.
- *edric:* I'll show you the knots for a rack. Make it at your bench, put it up at your place - I won't have you dripping on my floor.
- *edric:* No need to walk back up here after. The leather's for Tor. Bring it to him.

**story_hides_questions**

- *edric:* Deer, boar, wolves. Anything with a coat. Skin it clean or don't bother.

**story_hides_waiting**

- *edric:* Hides don't tan themselves. Neither do hunters.

**story_hides_done**

- *tor:* Leather. Supple. Edric's knots.
- *tor:* He sent two more hides down for you. That's Edric being friendly.
- *tor:* Now. A blade.

**story_iron_questions**

- *bram:* Another night, lad. It's a long story and I'm a short-winded man. Iron first.
- *bram:* Smith. Came here after the war with a hammer and no past. Like you, near enough.

**story_iron_waiting**

- *bram:* The smithy. Follow the sound of nothing much.

**story_lantern_waiting**

- *aldous:* The far west. At night. Light the watch fire.

**story_ore_offer**

- *tor:* Ore.
- *tor:* Copper, green rock. Iron, red rock. Coal, black. Three old mines round here, one for each. They're on your map.
- *tor:* A lot. Keep it. You'll smelt it yourself.

**story_ore_questions**

- *tor:* Copper mine south, iron west, coal north. Somebody sits in each. Rocks glint when you're close. Bring a pick.
- *tor:* A sword is mostly mistakes.

**story_ore_waiting**

- *tor:* Hm. More.

**story_ore_done**

- *tor:* Good ore. Heavy.
- *tor:* Keep it. Now you build a fire hot enough to eat it.

**story_pages_offer**

- *cuthbert:* The wind took the pages, you see. And then the skeletons took the wind's side.
- *cuthbert:* Five of them, somewhere between these walls. They read them, I think. Or they sit on them. It's hard to tell with skeletons.
- *cuthbert:* Bring me the five and I'll put them in order. Ordering things is most of what a monk does.

**story_pages_questions**

- *cuthbert:* Brother Anselm. He joined the Company for the walking. A great walker. Not, in the end, a great runner.

**story_pages_waiting**

- *cuthbert:* Paper, about so big, writing on it. The writing is the important part.

**story_pantry_offer**

- *maud:* There you are. Tor says you've a sword now. Tor says six words a year, so I'm impressed.
- *maud:* A sword won't feed you. Put up a proper hearth at your place - a pot, a hook, a bit of iron.
- *maud:* Then make me three stews. Greens, meat, water. The farm hands are eating bark.

**story_pantry_questions**

- *maud:* You can burn things at your fire. Cooking's different.

**story_pantry_waiting**

- *maud:* Greens, meat, water. And salt if you love me.

**story_pantry_done**

- *maud:* Now that's a stew.
- *maud:* ...Smoke. Do you smell it? That's not my chimney. That's the fields.

**story_rare_offer**

- *tor:* Now the real thing. Rare steel. You don't make it new. You take a good piece and make it better.
- *tor:* Those gloves, say. Iron and hardwood on top, at the Armor Station. Or your blade, at the Weapon Station.
- *tor:* One piece. Then show it to Aldous. He'll know what he's looking at. Might even talk.

**story_rare_questions**

- *tor:* The gloves are easiest, you have all it takes. But any rare weapon or armour will do. Blue name, not green.

**story_rare_waiting**

- *tor:* Good piece, iron, hardwood. Blue name. Then Aldous.

**story_rare_done**

- *aldous:* That's Company work. I'd know that edge in the dark.
- *aldous:* Tor made it? You made it? ...Then you've read the chronicle. I can see it on you.
- *aldous:* Sit down. There's something I should have asked somebody to do thirty years ago.

**story_roll_call_questions**

- *aldous:* Because I know what I would find. Next question.
- *aldous:* Antlers for the forest, a blade for us. It used to be a leaf. Somebody thought a blade looked better.

**story_roll_call_waiting**

- *aldous:* Four names, soldier. I'll wait. I'm good at it.

**story_scared_rock_offer**

- *maud:* Behind the goblin camp, where the palisade turns its back on the woods.
- *maud:* There's a rock there that isn't a rock. It has ears. One and a half.
- *maud:* His name's Grimble. Be kind. He's more frightened of them than we are.

**story_scared_rock_waiting**

- *maud:* Look for the rock that shivers.

**story_scroll_offer**

- *rook:* So that's what he keeps in his chest. An oath. I had a bet on teeth.
- *rook:* Vane's down there, in the middle of the camp, with everybody who'd like to be Vane one day. He throws three knives at once and he hits like a falling barn.
- *rook:* Put him down and the rest won't know what to do. The scroll's in the old field chest with the red cloth. The tube on his belt is just for show. I looked. Once.

**story_scroll_questions**

- *rook:* I'll come with you in spirit. My spirit's very brave.
- *rook:* He throws when you're far off. So don't be far off. And drink something first.

**story_scroll_waiting**

- *rook:* Still breathing? Him, I mean. And you.

**story_shame_questions**

- *aldous:* Because you never swore anything. You're the only one I've met who can't be disappointed in me.
- *aldous:* Not by me. An oath can't be mended by the one who broke it. But perhaps by someone who has none.

**story_shame_waiting**

- *aldous:* The colours. And the fire. Take your time, they've waited longer.

**story_stag_offer**

- *ingrith:* The stones answered you. Let's see whether the wood does too.
- *ingrith:* There's a white stag. Not a deer. What the wood sends when it wants to be asked a question. He walks in Green Hollow, just north of here.
- *ingrith:* Catch him, if he lets you, and he leaves a stone with light in it. Then make an Enchanting Table, here's how, and lay the stone's light into your weapon.
- *ingrith:* It's the old way. From before the Company. It only works for someone the wood doesn't hate.

**story_stag_questions**

- *ingrith:* You can't hurt him. He's an idea with legs. He'll be back before you've washed your hands.
- *ingrith:* The stag brings one stone. With the table you can make more yourself, out of crystal, spirit essence and patience.

**story_stag_waiting**

- *ingrith:* Green Hollow. Walk slowly until you see him. Then don't.

**story_stag_done**

- *wren:* Oh! Your - it glows. Your weapon GLOWS. Did you know it does that?
- *wren:* Ingrith wrote that you'd come. She writes with a lot of exclamation marks. She says you'll need potions where you're going, and that you'll never think of it yourself.
- *wren:* So I've picked you bloodroot. Rubra amara. I made that name up.

**story_steel_offer**

- *tor:* Weapon Station you have. Now the other half.
- *tor:* Armor Station. Stone, wood, fibre. Then two pieces of armour. Any two. Leather, cloth, iron, I don't judge.
- *tor:* I do judge. Make them good.

**story_steel_waiting**

- *tor:* Station. Two pieces. Then talk.

**story_steel_done**

- *tor:* Turn round. ...Straps are crooked.
- *tor:* First ones always are. Here. Company gloves. Look how they did it.

**story_stones_offer**

- *cuthbert:* Three stones, it says. The Oath was sworn at three stones, so that no single storm could forget it.
- *cuthbert:* One is right here! I've been hanging my washing on it. The second is in the ring on the plateau above your village. The third stands with the Old Stones, in the east.
- *cuthbert:* Put your hand on each, in that order, and listen. Then tell Ingrith, she lives among the last ones. Don't mention the washing.

**story_stones_waiting**

- *cuthbert:* Here, then the ring on the plateau, then the Old Stones. Hand flat. Listen.

**story_supper_offer**

- *bram:* Berries fill the mouth, not the belly.
- *bram:* Hares in the meadows - quick, but stupid as turnips. Two of them.
- *bram:* Then roast the meat at your fire. You'll want food in you before the night.

**story_supper_questions**

- *bram:* Swing it, lad. The hare won't complain. Well. Not for long.

**story_supper_waiting**

- *bram:* The meadows. Look for the ears.

**story_supper_done**

- *bram:* Smells like supper. Smells like living.
- *bram:* Here, a couple of bandages. For the night. You'll see.

**story_sword_offer**

- *bram:* There's an old chest about the yard. Hasn't been opened since before you were born.
- *bram:* My old leathers are in it. Went with the sword, once.
- *bram:* Put them on. A sword's no use to a man who bleeds from every bramble.

**story_sword_questions**

- *bram:* I was a lot of things. Most of them I'd rather not be again. Go on, fetch it.

**story_sword_waiting**

- *bram:* Somewhere about the yard. The lid sticks.

**story_sword_done**

- *bram:* Still fits you, near enough. Some things keep.
- *bram:* Now you look like someone the wood should worry about.

**story_wake_up_questions**

- *bram:* The Old Homestead. Mine. Edge of the Wildwood. Nearest neighbour's Maud, up the path, and she'd tell you I'm the nearest nuisance.
- *bram:* Bram. Kept this place forty years. Kept bees, kept goats, kept my mouth shut. The bees are gone. The goats too.

**story_wake_up_waiting**

- *bram:* The well's right there, lad. Rope, bucket, pull.

**story_waystone_questions**

- *bram:* Older than the Company, older than me. It remembers the ones who belong here. Now it'll remember you.

**story_waystone_waiting**

- *bram:* The stone, lad. Hand on it. It won't bite.

**story_waystone_done**

- *bram:* There. Feel that? It knows you now.
- *bram:* Rest a while. Then take that banner east, to the Beacon Tower. Aldous will want to see it. Or he'll want to burn it. Either way.

**story_weapons_offer**

- *tor:* Bench.
- *tor:* Iron in the vice, timber under it. Make it at your workbench. Put it where there's room to swing.
- *tor:* A copper sword first. Then fold it. Fold it again. That's the one you keep.

**story_weapons_questions**

- *tor:* So it bends and doesn't break. Like people should.

**story_weapons_waiting**

- *tor:* I don't hear the hammer.

**story_weapons_done**

- *tor:* Hm.
- *tor:* ...Good blade.
- *tor:* Maud's been asking for you. Something about bread. Go.

**story_wolves_questions**

- *bram:* Old meat. And I've a lamp they don't like. But lamps go out.

**story_wolves_waiting**

- *bram:* Dark's when they come. Keep the sword in your hand.

### Hlasy D: vedlejší úkoly

**aldous_banners_offer**

- *aldous:* Our colours fell on two fields. The Old Battlefield, and the Field of Crows.
- *aldous:* A company without its colours is just men waiting to die.
- *aldous:* Bring them home, soldier.

**aldous_banners_waiting**

- *aldous:* Two banners. Red, with the antlers.

**aldous_banners_done**

- *aldous:* ...The Grey Company stands.
- *aldous:* Hang one where you sleep. Hang one where you fight.

**aldous_oil_offer**

- *aldous:* The beacon must burn. That was the order.
- *aldous:* Resin, wood, coal. I'm sixty and the stairs are eighty.
- *aldous:* Bring it up. Feed the fire. Then we'll talk like soldiers.

**aldous_oil_questions**

- *aldous:* My commander. Thirty years ago. He never took it back.

**aldous_oil_waiting**

- *aldous:* The fire's low, soldier.

**aldous_oil_done**

- *aldous:* There. See it? You can see it from three valleys.
- *aldous:* A shield. Mine. I don't need one any more.

**bram_firewood_offer**

- *bram:* You can't stay by my fire forever. A body needs its own.
- *bram:* Bare hands, then. Fallen branches, stones off the ground, fibre from the tall grass, a fistful of dry grass for tinder.
- *bram:* Pick them up with E. The wood gives to anyone who bends down. Keep it all - you'll need every scrap.

**bram_firewood_questions**

- *bram:* Meadows, sunny side. Pull it, don't cut it. Grows back quicker.
- *bram:* Because I've one axe and one back, and both are old. You'll make your own soon enough.

**bram_firewood_waiting**

- *bram:* Branches, stones, fibre, grass. The wood's full of them.

**bram_firewood_done**

- *bram:* Ha. That's a start of a woodpile.
- *bram:* Keep hold of it. Now we make you a fire.

**bram_last_walk_offer**

- *bram:* I'd like to see the pond once more. Where Elsa and I used to sit.
- *bram:* My legs are worse than my memory. Walk with me?
- *bram:* Slowly. Wolves don't usually bother old men. Usually.

**bram_last_walk_waiting**

- *bram:* The pond's not going anywhere. Neither am I. Yet.

**bram_last_walk_done**

- *bram:* Forty years we sat here.
- *bram:* This was hers. She'd want it worn, not kept in a box.

**bram_letter_offer**

- *bram:* Do an old man a favour.
- *bram:* Take this to Maud at Hollow Farm. No, you may not read it.
- *bram:* ...It's about turnips. Mostly.

**bram_letter_waiting**

- *bram:* Go on, she won't bite. Hard.

**bram_letter_done**

- *maud:* Turnips? Ha. The old goat.
- *maud:* ...Tell him yes. And tell him he still owes me a dance.

**bram_roof_offer**

- *bram:* You can't sleep on my floor forever. My dog wants it back.
- *bram:* Make yourself a hammer at the workbench. A Builder's Bench too, you know how now. Then wood blocks at that one.
- *bram:* Two floors, six walls, a roof. Doesn't need to be pretty. Mine wasn't, first time.
- *bram:* Build it near here. I'll come and laugh at it.

**bram_roof_questions**

- *bram:* Hammer in hand, pick a piece, click where the ground's green. R turns it. X takes it down if you mess up.
- *bram:* Logs cut square. The bench makes ten at a go. Walls eat them like goats eat washing.

**bram_roof_waiting**

- *bram:* Hammer, bench, blocks. Walls first, then the roof. Unless you're a bird.

**bram_roof_done**

- *bram:* Well now. It leans a bit.
- *bram:* ...They all lean a bit. Here, a bed. And thatch, for when the rain finds the holes.

**bram_smoke_offer**

- *bram:* See that smoke? Up on the plateau, by the old ruins.
- *bram:* Nobody lives there. Nobody good.
- *bram:* Have a look. Don't be a hero about it. Well. Be a small hero.

**bram_smoke_waiting**

- *bram:* Smoke's still there. Mind the goblins: a whole pack of them, by the look of it.

**bram_smoke_done**

- *bram:* Goblins. On my hill.
- *bram:* And they've a banner with them, you say? Torn, old, with a mark on it...
- *bram:* ...I know that mark. Sit down, lad. There's a story you'd best hear, and a smith you'd best meet.

**cuthbert_bell_tower_offer**

- *cuthbert:* There was a bell here once. The tower fell. The bell, remarkably, did not.
- *cuthbert:* Build me four walls and two pillars to hang it on.
- *cuthbert:* Every hermit needs a bell. Otherwise who calls him to supper?

**cuthbert_bell_tower_waiting**

- *cuthbert:* Four walls, two pillars. Stone, if you love me.

**cuthbert_bell_tower_done**

- *cuthbert:* Ah. Supper.
- *cuthbert:* Candelabra. It was the abbot's. He won't mind. He's been dead two hundred years.

**cuthbert_chronicle_offer**

- *cuthbert:* The last page is in the Fallen Spires. The sister ruin. I'm sure of it. Fairly sure.
- *cuthbert:* Ten fragments should do it.
- *cuthbert:* Then I'll know how it ends. Every story should be allowed to end.

**cuthbert_chronicle_waiting**

- *cuthbert:* West. The spires.

**cuthbert_chronicle_done**

- *cuthbert:* '...and when the Grove sleeps, a wanderer will wake it.'
- *cuthbert:* ...Huh. Well, that's either you or a coincidence. Take the ring either way.

**cuthbert_fragments_offer**

- *cuthbert:* Fragments! Of tablets! Carved by people far cleverer than I.
- *cuthbert:* They lie all over the ruins. And the skeletons sit on them, rudely.
- *cuthbert:* Five, and I'll read you the first page of the world.

**cuthbert_fragments_waiting**

- *cuthbert:* Fragments are flat, carved, and usually under something heavy.

**cuthbert_fragments_done**

- *cuthbert:* 'In the beginning was the Grove, and the Grove was green.' Ha! I KNEW it.
- *cuthbert:* Have a bookcase. I have nothing to put in it either.

**edric_bear_widow_offer**

- *edric:* I killed a she-bear in Grizzly Dell. She had a cub.
- *edric:* I didn't know. I swear I didn't know.
- *edric:* Find it. I'll raise it till it can fend. Don't laugh.

**edric_bear_widow_questions**

- *edric:* I've had worse housemates. My brother, for one.

**edric_bear_widow_waiting**

- *edric:* Small. Brown. Probably hiding. Probably hungry.

**edric_bear_widow_done**

- *edric:* Look at him. Angry little thing.
- *edric:* I'll call him Penance. Take the dagger - his mother's claw. Seems right.

**edric_moonfang_offer**

- *edric:* East. Moonfang Den. The pack that took my brother's hand.
- *edric:* Three alphas lead it. Old ones.
- *edric:* I'm not asking for revenge. I'm asking for quiet.

**edric_moonfang_waiting**

- *edric:* East. Follow the howling.

**edric_moonfang_done**

- *edric:* Quiet. Thank you. Hang that on your wall. I can't have it on mine.

**edric_pelts_offer**

- *edric:* Snow's coming. Hides fetch double in snow.
- *edric:* Rabbit, deer. Clean kills.
- *edric:* Six small, three big. I'll split the coin.

**edric_pelts_waiting**

- *edric:* Snow's not waiting.

**edric_pelts_done**

- *edric:* Clean. Good. You've done this before.
- *edric:* Leather. Tanned it myself.

**edric_traps_offer**

- *edric:* Someone's been springing my traps. Empty. Every one.
- *edric:* Check the three by the cabin, the wolf woods, and Frost Mere.
- *edric:* If it's a man, bring him. If it's a wolf, bring the wolf.

**edric_traps_waiting**

- *edric:* Three traps.

**edric_traps_done**

- *edric:* An alpha. Clever one. Learned to set them off with a stick.
- *edric:* Here. You've earned a proper bow.

**elm_acorns_offer**

- *mother_elm:* My acorns fall and the deer eat them. Every autumn. Every one.
- *mother_elm:* Plant two beds. One here, and one at the Withered Circle, where the blight took my sisters.
- *mother_elm:* In two hundred years you will thank me. Or your children's children will.

**elm_acorns_waiting**

- *mother_elm:* Slowly is fine. Slowly is how we do it.

**elm_acorns_done**

- *mother_elm:* Good. They are sleeping now. Sleep is how it starts.
- *mother_elm:* Hardwood. From a branch I no longer need. Do not thank me, I am a tree.

**elm_heartwood_offer**

- *mother_elm:* The Guardian was my child. The first acorn of the Grove.
- *mother_elm:* The blight has him now. There is nothing of him left but anger.
- *mother_elm:* Set him free. Bring me his heart. I will grow him again. I have time.

**elm_heartwood_waiting**

- *mother_elm:* He is waiting too. He does not know it.

**elm_heartwood_done**

- *mother_elm:* Thank you, little warm one. The Grove will be green again. Take this - you will know what to do with it.

**elm_poison_offer**

- *mother_elm:* My roots drink from far away. From the Weeping Pools.
- *mother_elm:* The water tastes of iron and grief. The blight is drinking first.
- *mother_elm:* Lay your hand on the old stone there. I will reach you through it.

**elm_poison_waiting**

- *mother_elm:* I still taste it.

**elm_poison_done**

- *mother_elm:* Sweet. The water is sweet again.
- *mother_elm:* A core of one of the lost. Give it to your smith. It wants to be useful again.

**fenwick_bell_offer**

- *fenwick:* You ever hear a bell under water?
- *fenwick:* Silver Lake. At night. There was a chapel there before the water came up.
- *fenwick:* Find what rings it. I want to sleep.

**fenwick_bell_waiting**

- *fenwick:* Night. Listen for it.

**fenwick_bell_done**

- *fenwick:* Bones? Ringing a bell?
- *fenwick:* ...Well. I'll sleep tonight. Or never again. One of those.

**fenwick_heron_offer**

- *fenwick:* A heron's been stealing my lines. Hooks, floats, the lot.
- *fenwick:* It nests on the far bank. I'm too old for wading.
- *fenwick:* Bring my lines back. Leave the bird. It's only doing what I'm doing.

**fenwick_heron_waiting**

- *fenwick:* Far bank. Mind the deep bit.

**fenwick_heron_done**

- *fenwick:* My lucky float! Thirty years I've had this float.
- *fenwick:* Fish. Cooked. I'm not a monster.

**fenwick_old_king_offer**

- *fenwick:* The big one. The Old King. A pike as long as you.
- *fenwick:* Raw meat for bait, spider silk for a line he can't bite through.
- *fenwick:* ...And you'll have to deal with whatever else comes for the bait.

**fenwick_old_king_waiting**

- *fenwick:* He's down there. Laughing at me.

**fenwick_old_king_done**

- *fenwick:* A BEAR took the bait? And you took the bear?
- *fenwick:* ...Pike's still down there. Fine. Next year. Have the hide.

**gideon_bury_offer**

- *gideon:* Nobody buried them. Nine people. Ashford had nine people.
- *gideon:* I can't lift the stones. My arm.
- *gideon:* Help me mark the graves. That's all. Just mark them.

**gideon_bury_waiting**

- *gideon:* Nine names. I remember all nine.

**gideon_bury_done**

- *gideon:* There. They have names again.
- *gideon:* The statue was in the square. She watched over us. Let her watch over you.

**gideon_heirloom_offer**

- *gideon:* My house was the one with the blue door. There's no door now.
- *gideon:* Under the hearth. A small box. Whoever lives in Ashford now won't let me near.
- *gideon:* I don't care about the box. I care what's in it.

**gideon_heirloom_waiting**

- *gideon:* Blue door. Under the hearth.

**gideon_heirloom_done**

- *gideon:* Her drawings. Lissa's drawings.
- *gideon:* ...Take the pendant. I can't wear it. It was her mother's.

**gideon_lissa_offer**

- *gideon:* Her body wasn't among them. I looked. I looked at every one.
- *gideon:* The ones who burned Ashford took people. To sell.
- *gideon:* Someone in the bandit camps knows. Please.

**gideon_lissa_waiting**

- *gideon:* Please.

**gideon_lissa_done**

- *gideon:* A ribbon. Hers. She tied it - she left it for me.
- *gideon:* She's alive. She's ALIVE. Rook says they took the children south. I'm going south.

**grimble_revenge_offer**

- *grimble:* Goblins cannot be without a chief. When the big one falls, somebody has to be chief.
- *grimble:* Always the biggest one. The meanest one. Why not the cleverest one?
- *grimble:* Grimble has a hat ready. A nice hat.

**grimble_revenge_questions**

- *grimble:* Grimble will make a rule: no eating goats. And no throwing out. And more shiny.

**grimble_revenge_waiting**

- *grimble:* Grimble is practising his speech.

**grimble_revenge_done**

- *grimble:* CHIEF GRIMBLE! Grimble is CHIEF!
- *grimble:* First rule: the wanderer is a friend. No stabbing the wanderer. Second rule: shiny for everybody.

**grimble_shiny_offer**

- *grimble:* You have shiny. Grimble smells shiny.
- *grimble:* Give Grimble shiny and Grimble tells you secrets. Good secrets!
- *grimble:* Two copper bars, one crystal, ten coins. ...Please.

**grimble_shiny_waiting**

- *grimble:* Shiny. Shiny shiny.

**grimble_shiny_done**

- *grimble:* SHINY. Grimble is rich. Richest goblin.
- *grimble:* Secret: the Chief's tent has a back door. Behind the drying rack. Shh!

**hobb_delivery_offer**

- *hobb:* Friend, my feet are tired and my pots are many.
- *hobb:* A pot for Maud, a kettle for Wren, a pan for Edric. All paid for. Mostly.
- *hobb:* Deliver them and I'll give you a cut. A small cut. Fair-ish.

**hobb_delivery_waiting**

- *hobb:* Pot, kettle, pan. Don't mix them up, Edric hates kettles.

**hobb_delivery_done**

- *hobb:* Delivered! You're a natural peddler, friend.
- *hobb:* Here - a cut. And pots. You can never have too many pots.

**hobb_lucky_coin_offer**

- *hobb:* They say the goblin chief carries a lucky coin.
- *hobb:* Luck, friend! The one thing I can't sell.
- *hobb:* Bring it and I'll trade you something that glows.

**hobb_lucky_coin_waiting**

- *hobb:* The chief. The big one. With the hat.

**hobb_lucky_coin_done**

- *hobb:* It's warm. Is it supposed to be warm?
- *hobb:* ...Take this stone. A white stag left it, they say. Luck for luck.

**hobb_rare_goods_offer**

- *hobb:* There's a lord in the south who pays silly money for silly things.
- *hobb:* Crystal shards, monster essence, spider silk.
- *hobb:* You get them, I sell them, we both get silly money. Well. You get sensible money.

**hobb_rare_goods_waiting**

- *hobb:* Silly things, friend. Silly money.

**hobb_rare_goods_done**

- *hobb:* Beautiful! Look at that shard. Look at it!
- *hobb:* Ninety coins. That's very nearly fair.

**hobb_wagon_offer**

- *hobb:* Friend! Robbed! Me! On the north road, under my own nose - which is large.
- *hobb:* My wagon's in the ditch and four ruffians are sharing my strongbox.
- *hobb:* Bring it back and you'll have a fair price on anything. A FAIR price.

**hobb_wagon_waiting**

- *hobb:* North road. Look for the smoke and the swearing.

**hobb_wagon_done**

- *hobb:* My box! My lovely box! Not even opened!
- *hobb:* Here - sixty coins and a lantern. Lights up your whole house. Your whole life.

**ingrith_old_road_offer**

- *ingrith:* All the runes point to one place. Wardens' Rest. Past Thorngate.
- *ingrith:* Something was sealed there. Something the wardens kept from the blight.
- *ingrith:* Open it. Tell me what's inside. I'm too old to be brave.

**ingrith_old_road_waiting**

- *ingrith:* Past Thorngate. Be careful. Be QUICK.

**ingrith_old_road_done**

- *ingrith:* A seed? The wardens kept... a seed? A good one?
- *ingrith:* Then the Grove can grow again. Oh. Oh, take this, take anything.

**ingrith_serpent_offer**

- *ingrith:* The Serpent Stones are laid out in a coil. A map, maybe.
- *ingrith:* Touch the head stone, then the tail. In that order!
- *ingrith:* And there are spiders. Big ones. I'll wait here.

**ingrith_serpent_waiting**

- *ingrith:* Head first. It matters.

**ingrith_serpent_done**

- *ingrith:* A map of the brooks! The serpent is the water!
- *ingrith:* Fragments. Pieces of the old map. I'll need more someday.

**ingrith_twelfth_stone_offer**

- *ingrith:* Eleven stones in the ring. The runes speak of twelve.
- *ingrith:* One was carried off. To the Fallen Spires, if the directions are right.
- *ingrith:* Find it. And then we'll need to set it upright - bring the hammer.

**ingrith_twelfth_stone_waiting**

- *ingrith:* West. The spires. Look for a stone that doesn't belong.

**ingrith_twelfth_stone_done**

- *ingrith:* Twelve. TWELVE.
- *ingrith:* Listen... do you hear that? The ring is humming.

**lantern_banner_offer**

- *lantern_man:* They're coming again. ...again.
- *lantern_man:* Hold the line with me. Raise the standard.
- *lantern_man:* Just till dawn. ...dawn.

**lantern_banner_waiting**

- *lantern_man:* Hold. ...hold.

**lantern_banner_done**

- *lantern_man:* They've stopped. Have they stopped? ...stopped.
- *lantern_man:* Is it morning? I can almost see it. ...see it.

**lantern_rest_offer**

- *lantern_man:* Aldous? Is Aldous here? ...here?
- *lantern_man:* Tell him I held. Tell him the line held. ...held.
- *lantern_man:* Bring him. I want to see my brother before morning.

**lantern_rest_waiting**

- *lantern_man:* Before morning. ...morning.

**lantern_rest_done**

- *aldous:* Edwin. You can stand down.
- *lantern_man:* ...Stand down. Yes. It's morning, isn't it. It's finally morning.
- *aldous:* He'd want you to have his shield. Go on. He's gone.

**maud_fence_offer**

- *maud:* The fence. Look at it. My husband built it the year we wed.
- *maud:* Built it badly, rest him.
- *maud:* Six rails, a gateway and a gate, round the sheepfold here by the farm. You've a hammer, haven't you?

**maud_fence_waiting**

- *maud:* Sheep can count gaps, you know.

**maud_fence_done**

- *maud:* Straight! Straighter than his ever was.
- *maud:* Take the leftover wood. I'll only burn it.

**maud_scarecrow_offer**

- *maud:* Don't laugh.
- *maud:* The scarecrow moves at night. I've seen it. Arms up, walking the rows.
- *maud:* Sit up with me tonight. Watch the field from the crates.

**maud_scarecrow_questions**

- *maud:* Then you'll have a dull night and I'll owe you supper.

**maud_scarecrow_waiting**

- *maud:* Night. It only walks at night.

**maud_scarecrow_done**

- *maud:* Goblins. In a scarecrow's coat. Stealing my turnips.
- *maud:* ...I'm telling Bram it was a ghost. Have the scarecrow. The real one.

**maud_seed_offer**

- *maud:* Rain rotted half my seed.
- *maud:* Bring me berries, greenleaf, and three sunpetals if you can find the yellow beggars.
- *maud:* I'll plant what's in them. Old trick.

**maud_seed_waiting**

- *maud:* Sunpetals like the high meadows. Sunny side.

**maud_seed_done**

- *maud:* That'll do. That'll more than do.
- *maud:* Here - two beds. Grow something. Grow anything.

**maud_sheep_offer**

- *maud:* Nine sheep I had on midsummer. Seven now.
- *maud:* Wolves. Grey, bold, coming right up to the fence at dusk.
- *maud:* Five of them, and bring two pelts. I'll make the wolves keep the sheep warm for once.

**maud_sheep_questions**

- *maud:* The ones that come from the north, over the brook. You'll smell them.

**maud_sheep_waiting**

- *maud:* Six sheep. Don't make it five.

**maud_sheep_done**

- *maud:* Good. Good riddance.
- *maud:* Stew. It's got actual meat in it this time. Don't ask whose.

**maud_wedding_ring_offer**

- *maud:* I threw my ring in the Black Mire. The day of the funeral.
- *maud:* Stupid. I want it back now.
- *maud:* There's a little box on the island where I tossed it. Slimes everywhere.

**maud_wedding_ring_waiting**

- *maud:* Don't drown. I've enough to bury.

**maud_wedding_ring_done**

- *maud:* ...Thank you.
- *maud:* Not this one - keep it, it's not mine. Someone else lost that in the mire. This one's mine.

**nan_hex_stones_offer**

- *nan:* The Adder Stones are whispering. Goblin shamans have been carving them.
- *nan:* Touch the old stone and unsay what they said.
- *nan:* It'll bite. Bite back.

**nan_hex_stones_waiting**

- *nan:* Whisper, whisper. Make them stop.

**nan_hex_stones_done**

- *nan:* Quiet. Lovely quiet.
- *nan:* Shiny things for my favourite visitor. My only visitor.

**nan_recipe_offer**

- *nan:* My secret stew. It's not a secret, nobody asks.
- *nan:* Meat, glowcaps, berries. Cook it. Bring me a bowl.
- *nan:* If it glows, you did it right.

**nan_recipe_waiting**

- *nan:* Hungry, dearie. Old and hungry.

**nan_recipe_done**

- *nan:* It glows! Ooh. Ooh, that's a good glow.
- *nan:* A real elixir. Proper one. Don't tell my sisters.

**nan_sour_sisters_offer**

- *nan:* My sisters. In Witches' Hollow. We were three, then we were five, then I left.
- *nan:* They hang dolls in the trees. Each doll is a curse on a farm.
- *nan:* Burn three. Don't look at the faces.

**nan_sour_sisters_questions**

- *nan:* Maud's. Bram's. Little Tansy's. Don't look.

**nan_sour_sisters_waiting**

- *nan:* Three dolls, dearie. Fire cleans.

**nan_sour_sisters_done**

- *nan:* I felt them break. So did my sisters. They'll be cross. Hee.
- *nan:* Take the wand. It was mine when I was sour too.

**nan_toads_offer**

- *nan:* Everyone wants eye of newt. Nobody asks the newt.
- *nan:* I use slime. Five gels, three nightshade, two mooncaps.
- *nan:* Don't eat the mooncaps. Or do and tell me what you see. Hee.

**nan_toads_waiting**

- *nan:* Slime's in the bog. Nightshade's in the shade. Clue's in the name, dearie.

**nan_toads_done**

- *nan:* Ooh, lovely and squishy.
- *nan:* Three potions. And glue. Glue fixes everything but a broken heart. Tried.

**rook_choice_offer**

- *rook:* There's a soldier at the Beacon. He hangs bandits.
- *rook:* Ask him if there's a price on me. Please. I need to know.
- *rook:* ...I was at Ashford. I held the horses. I didn't - I held the horses.

**rook_choice_waiting**

- *rook:* Well? What did he say?

**rook_new_name_offer**

- *rook:* If I'm going to help him, I need to look him in the eye.
- *rook:* Walk with me to Ashford. If he swings at me, let him.
- *rook:* ...If he swings twice, maybe stop him.

**rook_new_name_waiting**

- *rook:* I'm going. I'm going. Give me a moment.

**rook_new_name_done**

- *gideon:* You held the horses.
- *rook:* I held the horses.
- *gideon:* ...Then you'll hold them again. We ride south at dawn. Both of us.

**rook_stash_offer**

- *rook:* I buried a stash. In the camp. Under the cookpot.
- *rook:* I can't go back - they'd skin me.
- *rook:* Fetch it and we split it. You get the coin, I get to leave this forest.

**rook_stash_waiting**

- *rook:* Under the cookpot. Don't let them see.

**rook_stash_done**

- *rook:* All there. You didn't even take a coin. Who ARE you?
- *rook:* Here. The dagger was my first. I hope it's your last, if you know what I mean.

**tansy_biscuit_offer**

- *tansy:* Biscuit's gone! He's my dog. He's brown. And small. And stupid.
- *tansy:* He chased a squirrel all the way to Grizzly Dell YESTERDAY. Where the BEARS are.
- *tansy:* Please? I'll give you all my coins. I have three.

**tansy_biscuit_waiting**

- *tansy:* He likes cheese. Say cheese. Loudly.

**tansy_biscuit_done**

- *tansy:* BISCUIT! You STUPID DOG! I love you!
- *tansy:* Here's my three coins. And my berries. Not the good ones. Okay, the good ones.

**tansy_hide_seek_offer**

- *tansy:* Pell's hiding. He's my brother. He's rubbish at hiding.
- *tansy:* Find him three times and you win.
- *tansy:* He hides in boxes. Always boxes. Don't tell him I told you.

**tansy_hide_seek_waiting**

- *tansy:* He's in a box. Or a barrel. Or the hay. Boxes, mostly.

**tansy_hide_seek_done**

- *pell:* Not FAIR. Tansy told you.
- *tansy:* Did NOT. Here, Pell says you can have his shield. He says it's lucky.

**tansy_knight_offer**

- *tansy:* Goblins. In the barley. At night. I SAW them.
- *tansy:* Mam says it's foxes. Foxes don't carry spears.
- *tansy:* Make me a real sword and I'll help! ...Or you can do it and I'll watch. Mam said.

**tansy_knight_waiting**

- *tansy:* I'm guarding the gate. With my eyes.

**tansy_knight_done**

- *tansy:* You did it! You're a REAL knight!
- *tansy:* I made you a banner. It's a goblin with a sword through it. That's you, the sword.

**tor_bellows_offer**

- *tor:* Bellows split.
- *tor:* Leather, resin, planks. Four, three, four.
- *tor:* Forge breathes, I work. Forge coughs, I don't.

**tor_bellows_waiting**

- *tor:* Still coughing.

**tor_bellows_done**

- *tor:* Breathes like a bull.
- *tor:* Ingots. From the first heat.

**tor_masterwork_offer**

- *tor:* One more.
- *tor:* The best thing I'll ever make. Needs a treant's heart and old hardwood.
- *tor:* You bring. I teach you. You forge.

**tor_masterwork_waiting**

- *tor:* Hardwood grows far. Cores grow in the blight.

**tor_masterwork_done**

- *tor:* That's a masterwork. Yours. And two stones for it. Make it sing.

**tor_old_blade_offer**

- *tor:* My father's sword. Broke at the old battle.
- *tor:* It's still up there. With him.
- *tor:* Bring me the blade. I'll make it whole.

**tor_old_blade_questions**

- *tor:* No one's buried there. That's the trouble.

**tor_old_blade_waiting**

- *tor:* Up north-east. Where the crows are.

**tor_old_blade_done**

- *tor:* Hm. Good steel. Here. Not his - yours. His stays on my wall.

**tor_ore_offer**

- *tor:* Ore.
- *tor:* Copper, iron, coal. The hills have it. I have a hammer and no ore.
- *tor:* Bring it. I'll make you something sharp.

**tor_ore_waiting**

- *tor:* Hm. Not enough.

**tor_ore_done**

- *tor:* Good ore.
- *tor:* Copper sword. Hold it like you mean it.

**wren_bloodroot_offer**

- *wren:* Bloodroot grows wild in Heron Fen. The boars dig it up first.
- *wren:* Six roots before the pigs eat them.
- *wren:* And maybe three fewer pigs.

**wren_bloodroot_waiting**

- *wren:* They root at dawn. Like me.

**wren_bloodroot_done**

- *wren:* Six! And they're not even chewed!
- *wren:* Bandages. I soak them in bloodroot.

**wren_brother_fever_offer**

- *wren:* It's Pip. My brother. He's burning up.
- *wren:* I know what to make, I just - I can't leave him.
- *wren:* Bloodroot and two spider venom sacs. And brew it at the alchemy table. Please.

**wren_brother_fever_questions**

- *wren:* A drop of poison teaches the blood to fight. A cup teaches it to stop. I'll measure.

**wren_brother_fever_waiting**

- *wren:* He's asleep. That's good. I think that's good.

**wren_brother_fever_done**

- *wren:* He's cool. He's COOL. He asked for porridge!
- *wren:* Take this. Our mother's. She'd want - just take it.

**wren_glowcaps_offer**

- *wren:* Glowcaps grow in the Forest Cave. They make a lamp oil that doesn't smoke.
- *wren:* Spiders guard them. Well, not guard. Eat things near them.
- *wren:* Six caps please!

**wren_glowcaps_waiting**

- *wren:* They glow blue. Like a cold candle.

**wren_glowcaps_done**

- *wren:* Look at that light! You could read by them!
- *wren:* Soup. Mushroom. Different mushroom. Don't worry.

**wren_herbarium_offer**

- *wren:* I'm writing a book. All the plants of the Wildwood. With drawings!
- *wren:* I'm missing the rare ones. Frost fern, spirit bloom, mooncap, nightshade - and forest bloom, from the old grove.
- *wren:* One of each. For science. And for my book.

**wren_herbarium_waiting**

- *wren:* Page forty-one is still blank. It's sad.

**wren_herbarium_done**

- *wren:* It's done. It's DONE.
- *wren:* I'm calling the next one after you. A small yellow one. Very hardy.

**wren_moonflower_offer**

- *wren:* Moonflower! Have you seen it? You haven't. Nobody has, it's always night when it's out.
- *wren:* Five. Only after dark, the petals go silver.
- *wren:* Mind the wolves. They like the dark too.

**wren_moonflower_waiting**

- *wren:* Silver petals. Night. You can't miss it. You can, actually, everyone does.

**wren_moonflower_done**

- *wren:* Oh they're perfect. Look at them - no, LOOK at them.
- *wren:* Two potions. I made them with the last ones I had.

**ysolde_blight_seed_offer**

- *ysolde:* The blight has a seed. A black seed, in the place called Thornheart.
- *ysolde:* I cannot touch it. You can. Do not hold it long.
- *ysolde:* Take it to Mother Elm at the old oak. She will know.

**ysolde_blight_seed_waiting**

- *ysolde:* Thornheart. North-west, where the thorns grow into a fist.

**ysolde_blight_seed_done**

- *mother_elm:* A seed. Of course it is a seed. Everything is.
- *mother_elm:* I will bury it in the oldest root. It will grow into something else. Slowly.

**ysolde_candles_offer**

- *ysolde:* The candles at this shrine went out the night the blight came.
- *ysolde:* Resin and fibre. I'll show you how to roll a wick.
- *ysolde:* Light them. It is a small thing. Small things are what is left.

**ysolde_candles_waiting**

- *ysolde:* A little resin. A little patience.

**ysolde_candles_done**

- *ysolde:* There. The wood breathes easier. Can you feel it?
- *ysolde:* Take two. For your own house. Every house is a little shrine.

**ysolde_shrines_offer**

- *ysolde:* There are other shrines. Blackroot, the Serpent Stones, the Elder Oak.
- *ysolde:* Each was a promise to the wood. Each has gone dark.
- *ysolde:* Light them all and the wood will remember us.

**ysolde_shrines_waiting**

- *ysolde:* Three lights.

**ysolde_shrines_done**

- *ysolde:* I felt each one. Like a heartbeat coming back.
- *ysolde:* The staff was my teacher's. It listens better than I do.

**ysolde_vigil_offer**

- *ysolde:* Tonight the blighted ones come to the shrine. They always do, the night after a new moon.
- *ysolde:* Keep vigil with me. Kneel at the stone. Stand when they come.
- *ysolde:* We will not let it go dark again.

**ysolde_vigil_waiting**

- *ysolde:* Nightfall. I will be at the stone.

**ysolde_vigil_done**

- *ysolde:* Dawn. We are still here. So is the shrine.
- *ysolde:* That is the whole of faith, really. Still being here.
