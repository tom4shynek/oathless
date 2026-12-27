class_name TalentPlan
extends RefCounted
## Plan of the great skill tree: three callings of two paths each, the
## Wanderer's circle in the middle that belongs to everybody, and three bridges
## between neighbouring callings. Small nodes give +1 to an attribute.

const CALLINGS: Dictionary = {
	"warrior": ["Warrior", "Strength", Color("#e8693a"), ["guardian", "berserker"]],
	"hunter": ["Hunter", "Dexterity", Color("#93c24a"), ["assassin", "ranger"]],
	"mage": ["Mage", "Intelligence", Color("#5aa8ee"), ["stormcaller", "grovekeeper"]],
	"core": ["Wanderer", "Vitality", Color("#e3c37a"), ["wanderer"]],
}
const BRIDGES: Dictionary = {"reaver": ["warrior", "hunter"], "spellbow": ["hunter", "mage"], "runeguard": ["mage", "warrior"]}
const ATTRIBUTES: Dictionary = {
	"STR": ["Strength", "warrior", "+2 % damage with swords and other heavy weapons, +1 % knockback"], "DEX": ["Dexterity", "hunter", "+2 % damage with daggers and bows, +0.5 % critical chance"],
	"INT": ["Intelligence", "mage", "+2 % magic damage, +1 % casting speed, +3 mana"], "VIT": ["Vitality", "core", "+2 health, +3 stamina"],
}
## path -> "kind|name|ranks|what it does|effect of the picture|model,size,turn,x,y,mirrored;...|stat=amount per rank,..."  (p passive, s skill, k great talent)
## "skill" instead of the stats: an active skill, its numbers are in data/skills/<id>.tres.
## "sleeps": the game cannot do it yet (bow, allies).
const PATHS: Dictionary = {
	"guardian": [
		"p|Thick Skin|3|+3 health|none|bear_hide,1.05,0,0,.02,0|health=3",
		"p|Wall of Oak|3|+6 defense|none|iron_shield,.72,-16,-.2,.03,0;iron_shield,.72,16,.2,.03,1;iron_shield,.92,0,0,.02,0|defense=6",
		"p|Shield Arm|3|+5 % chance that your shield stops a blow|sparks|wooden_shield,1,0,0,0,0|block=0.05",
		"p|Ram|2|+20 % knockback|rings|reinforced_shield,.86,-14,0,0,0|knockback=0.2",
		"p|Thorn Hide|3|A tenth of every blow returns to whoever struck it|leaves|thornweed,1,0,0,0,0|thorns=0.1",
		"p|Stand Fast|2|+10 defense while you stand still|rings|stone,.95,0,0,.02,0|stand_defense=10",
		"p|Grudge|2|+15 % damage for 4 s after your shield stops a blow|fire|iron_shield,.95,0,0,0,0|grudge=0.15",
		"p|Iron Discipline|2|Armour protects 10 % better|sparks|guardian_iron_chestplate,1,0,0,0,0|armor_power=0.1",
		"p|Last Line|2|+3 defense for every enemy close to you|none|guardian_iron_helm,.8,0,0,0,0|near_defense=3",
		"p|Blood Price|2|+1 health for every kill|drops|guardians_heart,.95,0,0,0,0|life_on_kill=1",
		"p|Stone Blood|2|You heal half as fast again while below half health|drops|ancient_stone,.95,0,0,0,0|hurt_regen=0.5",
		"s|Shield Slam|1|Stuns everything in front of you for 2 s|impact|reinforced_shield,1,0,-.04,.04,0|skill",
		"s|Bear's Challenge|1|Everyone near comes for you; you take 30 % less for 6 s|fire|bear_hide,1,0,0,0,0|skill",
		"s|Stone Wall|1|For 4 s nothing gets through your shield|rings|iron_shield,1.05,0,0,0,0|skill",
		"k|Unbroken|1|The blow that should kill you does not. Once in three minutes|sparks|iron_shield,1.1,0,0,0,0|unbroken=1",
		"k|The Mountain|1|You take a fifth less damage and nothing can push you|rings|ancient_stone,1.1,0,0,0,0|damage_taken=-0.2,immovable=1"],
	"berserker": [
		"p|Heavy Hand|3|+8 % melee damage|impact|iron_sword,1.15,0,0.02,0,0|melee_damage=0.08",
		"p|Battle Rhythm|3|+6 % swing speed|sparks|copper_sword,.98,0,0,0,0;copper_sword,.98,0,0,0,1|melee_speed=0.06",
		"p|Wide Swing|2|Your swing reaches 20° wider|arc|axe,.95,12,.04,.04,0|swing_arc=20",
		"p|Open Wounds|3|Cuts leave a wound that bleeds for 2 more damage|drops|bear_claw_dagger,1.05,0,0,0,0|bleed=2",
		"p|Riposte|2|For 3 s after a dodge, +50 % chance that your next cut is critical|slash|iron_sword,1.1,0,0,0,1|riposte=0.5",
		"p|Blood Scent|2|+10 % swing speed for 5 s after a kill|speed|bear_claw,1,0,0,0,0|kill_haste=0.1",
		"p|Third Cut|1|Every third swing hits twice as hard|slash|stone_sword,1.1,0,0,0,0|third_cut=1",
		"p|Clean Cut|2|+10 % damage to chiefs, guardians and other great enemies|impact|iron_dagger,1.1,0,0,0,0|giant_slayer=0.1",
		"p|No Retreat|1|Nothing pushes you back in the middle of a swing|rings|guardian_iron_boots,.95,0,0,0,0|no_retreat=1",
		"p|Finisher|2|+25 % damage to enemies below a third of health|slash|forestblade,1.15,-45,0,0,0|execute=0.25",
		"p|Red Mist|3|The fewer your hearts, the harder you hit: up to +10 % damage|fire|guardians_heart,.9,0,0,0,0|red_mist=0.1",
		"s|Whirlwind|1|Spin three times through everything around you|arc|iron_sword,1,40,0,0,0;iron_sword,1,220,0,0,0|skill",
		"s|Lunge|1|Cross six metres in a blink, blade first|speed|iron_sword,1.2,0,0,0,0|skill",
		"s|War Cry|1|+25 % damage for 8 s, the weak turn and run|rings|guardian_iron_helm,.95,0,0,0,0|skill",
		"k|Dance of Blades|1|Every hit without a pause adds 5 % swing speed, up to half|sparks|forestblade,1,-45,0,0,0;iron_sword,1,0,0,0,1|blade_dance=0.05",
		"k|Oathless Fury|1|Below 40 % health every blow hits half as hard again and gives 1 health back|fire|forestblade,1.2,-45,0,-.04,0|fury=0.5,life_on_hit=1"],
	"assassin": [
		"p|Quick Knives|3|+7 % dagger speed|speed|iron_dagger,1.05,0,0,0,0|dagger_speed=0.07",
		"p|Silent Step|3|Enemies notice you from a tenth nearer|none|shadow_scout_boots,.95,0,0,0,0|noticed=-0.1",
		"p|Backstab|3|+20 % damage from behind|slash|bone_dagger,1.1,0,0,0,0|backstab=0.2",
		"p|Slip Away|2|+5 % chance to slip a blow|speed|feather,1,20,0,0,0|dodge=0.05",
		"p|Poisoned Edge|3|Daggers leave poison for 2 damage|drops|venom_sac,.7,0,-.2,.1,0;iron_dagger,1,0,0,0,0|dagger_poison=2",
		"p|Soft Leather|2|+4 % chance to slip a blow in a leather tunic|none|shadow_scout_tunic,1,0,0,0,0|leather_dodge=0.04",
		"p|Vital Points|2|+30 % critical damage with daggers|drops|copper_dagger,1.1,0,0,0,0|dagger_crit_power=0.3",
		"p|Cut and Run|2|+12 % speed for 4 s after a kill|speed|shadow_scout_pants,.95,0,0,0,0|hunt_speed=0.12",
		"p|Opportunist|2|+15 % damage to the stunned, slowed, bleeding and poisoned|sight|copper_dagger,1.1,0,0,0,1|exploit=0.15",
		"p|Night Walker|2|+10 % critical chance against whoever has not noticed you|rings|nightshade,1,0,0,0,0|unseen_crit=0.1",
		"p|Cold Blood|1|The first blow within 3 s after a roll hits 40 % harder|sparks|bone_dagger,1,0,0,0,1|cold_blood=0.4",
		"s|Shadowstep|1|Vanish and stand behind your target; your next cut is critical|rings|shadow_scout_hood,1.05,0,0,.04,0|skill",
		"s|Fan of Knives|1|Seven knives, all at once|slash|iron_dagger,.9,-40,-.15,0,0;iron_dagger,.95,0,0,-.05,0;iron_dagger,.9,40,.15,0,0|skill",
		"s|Smoke|1|A cloud of smoke: nobody sees you for 5 s. A blow gives you away, but it hits three times as hard|rings|slime_gel,.95,0,0,0,0|skill",
		"k|Unseen|1|A kill hides you for 4 s: nobody sees you. The first blow out of hiding is tripled|sight|bear_claw_dagger,1.1,0,0,0,0|unseen=1",
		"k|Death by Inches|1|Every stab into poison makes what is left of it half as strong again|drops|bone_dagger,1.1,0,0,0,0|festering=0.5"],
	"ranger": [
		"p|Steady Draw|3|+8 % bow damage|none|hunter_bow,1.1,0,0,0,0|bow_damage=0.08",
		"p|Keen Eye|3|+4 % critical chance|sight|shadow_scout_hood,1,0,0,.05,0|crit_chance=0.04",
		"p|Fleet Foot|3|+4 % movement speed|speed|shadow_scout_boots,.92,-8,.04,0,0|move_speed=0.04",
		"p|Long Flight|2|Arrows fly a quarter further|speed|iron_arrow,1.15,0,0,0,0|arrow_range=0.25",
		"p|Barbed Heads|2|Arrows leave a wound that bleeds for 4 s|drops|stone_arrow,1.15,0,0,0,0|arrow_bleed=2",
		"p|Fletcher|2|A third of your arrows can be picked up again|leaves|feather,1,20,0,0,0|fletcher=0.333",
		"p|Piercing Point|1|Arrows go through the first enemy|impact|iron_arrow,1.2,0,0,0,1|pierce=1",
		"p|Wolf's Run|2|+10 % speed for 4 s after a kill|speed|wolf_pelt,1.05,10,0,0,0|hunt_speed=0.1",
		"p|Pack Instinct|3|+6 % damage to whatever your wolf has bitten|slash|raw_meat,.95,-10,0,0,0|sleeps",
		"p|Cruel Aim|2|+25 % critical damage|slash|poison_arrow,1.1,0,0,0,1;iron_arrow,1.1,0,0,0,0|crit_power=0.25",
		"p|Far Mark|3|+1 % damage of bolts and arrows for every metre to the target|sight|wooden_arrow,1.1,0,0,0,0|far_mark=0.01",
		"s|Split Shot|1|Three arrows from one string, each at whoever stands before it|speed|iron_arrow,1,-18,0,-.1,0;iron_arrow,1,0,0,0,0;iron_arrow,1,18,0,.1,0|skill",
		"s|Rain of Arrows|1|Arrows fall round your target for 4 s|sparks|stone_arrow,1,90,-.2,0,0;stone_arrow,1,90,.2,0,0;iron_arrow,1,90,0,.05,0|skill",
		"s|Call the Wolf|1|A wolf fights at your side for 30 s|rings|hunters_pendant,1,0,0,0,0|sleeps",
		"k|One Arrow, One Life|1|The first arrow at an unhurt enemy hits three times as hard|sight|hunter_bow,1.05,0,0,0,0;iron_arrow,.9,0,0,0,0|first_arrow=2",
		"k|Alpha|1|The wolf never leaves you again and grows as you do|fire|wolf_pelt,1.1,0,0,0,0|sleeps"],
	"stormcaller": [
		"p|Storm-Touched|3|+8 % magic damage|bolt|wand,1.1,0,0,0,1|ranged_damage=0.08",
		"p|Quick Hands|3|+7 % casting speed|sparks|wand,1,0,0,0,0;shaman_wand,1,0,0,0,1|ranged_speed=0.07",
		"p|Far Reach|2|+2 m range of wands and staves|speed|wand,1.15,0,0,0,0|wand_range=2",
		"p|Static|2|Whoever your magic struck takes 8 % more from your next bolt within 4 s|sparks|crystal_shard,.9,0,0,0,0|static=0.08",
		"p|Spark Step|2|Casting slows you down half as much|speed|ancient_druid_boots,.95,0,0,0,0|cast_move=0.5",
		"p|Glass Storm|3|+4 % critical chance of bolts|sight|crystal_shard,.8,0,0,0,0|bolt_crit=0.04",
		"p|Thunderclap|2|Critical bolts stun for half a second|impact|crystal_shard,.95,0,0,.05,0|crit_stun=0.5",
		"p|Leaping Spark|2|A tenth chance that a bolt leaps on to another enemy|fork|copper_ore,.9,0,0,0,0|leap_chance=0.1",
		"p|Blood Ink|2|+10 % magic damage while you are badly hurt|drops|bloodroot,1,0,0,0,0|hurt_magic=0.1",
		"p|Copper Nerves|1|A blow quickens your casting by 20 % for 4 s|bolt|copper_ingot,.95,0,0,0,0|hurt_haste=0.2",
		"p|Overcharge|1|Every fifth bolt is twice as strong|fork|shaman_wand,1.1,0,0,0,0|overcharge=1",
		"s|Chain Lightning|1|A bolt that leaps between four enemies|fork|crystal_shard,.86,0,0,.1,0|skill",
		"s|Ball Lightning|1|A slow globe that strikes all it passes|bolt|moonflower,.95,0,0,0,0|skill",
		"s|Storm Nova|1|Lightning bursts out of you and throws everyone back|fork|moonflower,1,0,0,0,0|skill",
		"k|Eye of the Storm|1|A storm walks with you and strikes an enemy near you every 2.5 s|fork|ancient_fragment,1,0,0,0,0|storm_eye=1",
		"k|Twin Storm|1|Every bolt is followed by a second one at 40 % of its strength|bolt|wand,1.05,0,0,0,0;shaman_wand,1.05,0,0,0,1|twin_storm=0.4"],
	"grovekeeper": [
		"p|Old Growth|2|+10 % damage with staves|leaves|forest_staff,1.15,0,0,0,0|staff_damage=0.1",
		"p|Barkskin|3|+4 defense while you wear no metal|none|ancient_bark,1,0,0,0,0|bark_defense=4",
		"p|Wide Circle|3|The burst of your staff reaches 12 % further|rings|wooden_staff,1.1,0,0,0,0|spell_area=0.12",
		"p|Deep Breath|3|+20 % regeneration|leaves|spirit_bloom,1,0,0,0,0|regeneration=0.2",
		"p|Frost Fern|2|Your magic slows by a fifth for 2 s|sparks|frost_fern,1,0,0,0,0|magic_slow=0.2",
		"p|Moonlight|2|5 % of magic damage comes back as health|rings|moonflower,1.05,0,0,0,0|magic_leech=0.05",
		"p|Lingering Spell|2|What you leave on the ground stays 2 s longer|leaves|glowcap,1,0,0,0,0|spell_time=2",
		"p|Evil Eye|3|Whoever your magic struck takes 5 % more damage from you for 4 s|sight|crystal_shard,.9,0,0,0,0|evil_eye=0.05",
		"p|Green Thumb|2|Potions, herbs and meals heal a quarter more|leaves|greenleaf,1,0,0,0,0|food_healing=0.25",
		"p|Heavy Words|2|+12 % magic damage to whoever is slowed|impact|forest_staff,1.15,0,0,0,0|heavy_words=0.12",
		"p|Sun Keeper|1|Staves reach 3 m further|fire|sunpetal,1,0,0,0,0|staff_range=3",
		"s|Entangling Roots|1|Roots hold everyone in a circle for 3 s|leaves|thornweed,1.1,0,0,0,0|skill",
		"s|Healing Spring|1|Water wells up under you for 8 s and heals you while you stand in it|drops|water,1,0,0,0,0|skill",
		"s|Falling Star|1|A burning stone falls on your target and bursts|fire|sunpetal,1.05,0,0,0,0|skill",
		"k|Heart of the Forest|1|A young treant rises beside you when you are in need|leaves|treant_core,1.1,0,0,0,0|sleeps",
		"k|World Root|1|The burst of your staff roots everyone in it for 1 s and gives you 1 health for each|leaves|ancient_bark,1.1,0,0,0,0|world_root=1"],
	"wanderer": [
		"p|Hardy|3|+3 health|none|forest_amulet,1,0,0,0,0|health=3",
		"p|Sure Foot|3|+3 % movement speed|speed|leather,1,0,0,0,0|move_speed=0.03",
		"p|Hearty Meals|2|+35 % healing from food|leaves|herb_stew,1,0,0,0,0|food_healing=0.35",
		"p|Campfire Tales|2|You heal twice as fast by a fire|fire|campfire,.95,0,0,.05,0|fire_regen=1",
		"p|Quick Learner|2|+8 % experience|rings|talent_book,1,0,0,0,0|experience=0.08",
		"p|Second Wind|1|Once in two minutes, a blow that should kill you puts you at half health instead|rings|health_potion,1,0,0,0,0|second_wind=0.5"],
	"reaver": [
		"p|Dirty Fighting|2|+15 % damage to the stunned, slowed, bleeding and poisoned|slash|axe,1,0,0,0,0;iron_dagger,.95,0,0,0,1|exploit=0.15",
		"p|Light Iron|2|Heavy armour slows you down half as much|speed|guardian_iron_pants,.95,0,0,0,0|light_iron=0.5",
		"k|Storm of Steel|1|Strength counts for daggers and Dexterity for swords|sparks|iron_sword,1.05,0,0,0,0;bone_dagger,1,0,0,0,1|storm_of_steel=1"],
	"spellbow": [
		"p|Charged Arrows|2|Arrows carry a spark of lightning: a tenth more damage, and whoever they hit counts as struck by magic|bolt|iron_arrow,1.15,0,0,0,0|charged_arrows=0.1",
		"p|Fey Step|2|A roll leaves a trail: everyone near it is 25 % slower for 2 s|leaves|ancient_druid_boots,.95,0,0,0,0|fey_step=0.25",
		"k|The Wild Hunt|1|Ghostly hounds chase whatever your arrow hits|fork|hunter_bow,1.1,0,0,0,0|sleeps"],
	"runeguard": [
		"p|Runed Blade|2|Half of your bonus to magic damage counts for your blade too|bolt|forestblade,1.1,-45,0,0,0|runed_blade=0.5",
		"p|Stone Ward|2|Spells give you 8 defense for 4 s|rings|ancient_stone,1,0,0,0,0|ward=8",
		"k|Living Rune|1|Every fifth swing that hits sends a bolt of lightning along|fork|guardian_core,1,0,0,0,0|living_rune=1"],
}
## One path: how far from the start, how far aside (-1..1), kind. It parts into two ways, each with its own great talent.
const PLAN: Array = [[0, 0.0, "a"], [1, -0.45, "a"], [1, 0.45, "a"], [2, -0.75, "p"], [2, 0.0, "p"], [2, 0.75, "p"], [3, -0.4, "a"], [3, 0.4, "a"],
	[4, -0.8, "p"], [4, 0.0, "s"], [4, 0.8, "p"], [5, -0.97, "a"], [5, -0.36, "p"], [5, 0.36, "p"], [5, 0.97, "a"], [6, -0.66, "s"], [6, 0.0, "a"], [6, 0.66, "s"],
	[7, -0.95, "p"], [7, -0.36, "a"], [7, 0.36, "a"], [7, 0.95, "p"], [8, -0.62, "p"], [8, 0.0, "a"], [8, 0.62, "p"], [9, -0.42, "k"], [9, 0.42, "k"]]
const LINKS: Array = [[0, 1], [0, 2], [1, 3], [1, 4], [2, 4], [2, 5], [3, 6], [4, 6], [4, 7], [5, 7], [3, 8], [6, 8], [6, 9], [7, 9], [7, 10], [5, 10], [8, 11], [8, 12],
	[9, 12], [9, 13], [10, 13], [10, 14], [11, 15], [12, 15], [12, 16], [13, 16], [13, 17], [14, 17], [15, 18], [15, 19], [16, 19], [16, 20], [17, 20], [17, 21],
	[18, 22], [19, 22], [19, 23], [20, 23], [20, 24], [21, 24], [22, 25], [23, 25], [23, 26], [24, 26]]
## Links left out, so that no two paths are the same.
const CUT: Array = [[6, 10, 24, 33, 41], [9, 15, 21, 28, 36], [7, 11, 22, 30, 42], [8, 14, 25, 32, 38], [6, 15, 23, 31, 37], [9, 10, 27, 29, 43]]
const BRIDGE_PLAN: Array = [[2.4, -0.75, "a"], [2.4, 0.75, "a"], [3.6, 0.0, "p"], [4.9, -0.6, "a"], [4.9, 0.6, "a"], [6.2, 0.0, "p"], [7.8, 0.0, "k"]]
const BRIDGE_LINKS: Array = [[0, 2], [1, 2], [2, 3], [2, 4], [3, 5], [4, 5], [5, 6]]
## Half of the angle each takes (degrees).
const HALF_PATH: float = 23.5
const HALF_BRIDGE: float = 13.0
## Round the circle.
const RING: PackedStringArray = ["guardian", "berserker", "reaver", "assassin", "ranger", "spellbow", "stormcaller", "grovekeeper", "runeguard"]
const ABOUT: Dictionary = {
	"guardian": ["Guardian", "Shield and plate"], "berserker": ["Berserker", "Steel and fury"], "assassin": ["Assassin", "Daggers and leather"],
	"ranger": ["Ranger", "Bow and leather"], "stormcaller": ["Stormcaller", "Wand and lightning"], "grovekeeper": ["Grovekeeper", "Staff and old magic"],
	"reaver": ["Reaver", ""], "spellbow": ["Spellbow", ""], "runeguard": ["Runeguard", ""],
}

class Talent extends RefCounted:
	var id: String
	var name: String
	var bonus: Dictionary = {}
	var sleeps: bool = false
	var kind: String  # a attribute, p passive, s skill, k great talent, o the start
	var path: String
	var calling: String
	var text: String
	var attribute: String = ""
	var max_rank: int = 1
	var depth: float
	var lane: float
	var at: Vector2
	var links: Array[Talent] = []


var talents: Array[Talent] = []
var paths: Dictionary = {}  # path -> Array of Talent
var start: Talent


static func pictures() -> Dictionary:
	var out: Dictionary = {}
	for path: String in PATHS:
		for line: String in PATHS[path]:
			var f: PackedStringArray = line.split("|")
			var spec: Array = [calling_of(path), f[4]]
			for part: String in f[5].split(";"):
				var v: PackedStringArray = part.split(",")
				spec.append([v[0], float(v[1]), float(v[2]), float(v[3]), float(v[4]), v[5] == "1"])
			out[f[1].to_snake_case().replace("'", "").replace(",", "").replace(" ", "_")] = spec
	return out


static func calling_of(path: String) -> String:
	for id: String in CALLINGS:
		if path in CALLINGS[id][3]:
			return id
	return BRIDGES[path][0]


func _init() -> void:
	start = Talent.new()
	start.kind = "o"
	start.name = "Oathless"
	start.path = "wanderer"
	start.calling = "core"
	start.id = "oathless"
	talents.append(start)
	var heart: Array = []
	for k: int in 18:  # two rings: six talents inside, twelve attributes outside
		heart.append(_talent("wanderer", "p" if k < 6 else "a", 0))
	for k: int in 18:
		if k < 6:
			_fill(heart[k], PATHS["wanderer"][k])
			_link(start, heart[k])
			_link(heart[k], heart[6 + k * 2])
			_link(heart[k], heart[6 + (k * 2 + 11) % 12])
		else:
			_attribute(heart[k], ["VIT", "STR", "STR", "VIT", "DEX", "DEX", "VIT", "INT", "INT", "VIT", "STR", "INT"][k - 6])
			_link(heart[k], heart[6 + (k - 5) % 12])
	paths["wanderer"] = heart
	for calling: String in ["warrior", "hunter", "mage"]:
		for i: int in 2:
			var path: String = CALLINGS[calling][3][i]
			var main: String = {"warrior": "STR", "hunter": "DEX", "mage": "INT"}[calling]
			var second: String = "VIT" if path in ["guardian", "grovekeeper", "berserker"] else "DEX" if path == "stormcaller" else "STR" if path == "ranger" else "VIT"
			_grow(path, PLAN, LINKS, CUT[paths.size() - 1], [main, main, second, main, main, second, main, main, second, main, main], i == 1)
	for path: String in BRIDGES:
		var own: Array = BRIDGES[path].map(func(c: String) -> String: return {"warrior": "STR", "hunter": "DEX", "mage": "INT"}[c])
		_grow(path, BRIDGE_PLAN, BRIDGE_LINKS, [], [own[0], own[1], own[0], own[1]], false)


func _grow(path: String, plan: Array, links: Array, cut: Array, attributes: Array, mirrored: bool) -> void:
	var lines: Dictionary = {"p": [], "s": [], "k": []}
	for line: String in PATHS[path]:
		lines[line[0]].append(line)
	var row: Array = []
	for spec: Array in plan:
		var t: Talent = _talent(path, spec[2], spec[0])
		t.lane = -spec[1] if mirrored else spec[1]
		if t.kind == "a":
			_attribute(t, attributes.pop_front())
		else:
			_fill(t, lines[t.kind].pop_front())
		row.append(t)
	for k: int in links.size():
		if k not in cut:
			_link(row[links[k][0]], row[links[k][1]])
	paths[path] = row


func _talent(path: String, kind: String, depth: float) -> Talent:
	var t: Talent = Talent.new()
	t.path = path
	t.kind = kind
	t.depth = depth
	t.calling = calling_of(path)
	talents.append(t)
	return t


func _fill(t: Talent, line: String) -> void:
	var f: PackedStringArray = line.split("|")
	t.name = f[1]
	t.id = f[1].to_snake_case().replace("'", "").replace(",", "").replace(" ", "_")
	t.max_rank = int(f[2])
	t.text = f[3]
	t.sleeps = f[6] == "sleeps"
	if not t.sleeps and f[6] != "skill":
		for part: String in f[6].split(","):
			t.bonus[part.get_slice("=", 0)] = float(part.get_slice("=", 1))


func _attribute(t: Talent, which: String) -> void:
	t.attribute = which
	t.bonus = {(ATTRIBUTES[which][0] as String).to_lower(): 1.0}
	t.id = "%s_%02d" % [t.path, paths_made(t)]
	t.name = "+1 " + ATTRIBUTES[which][0]
	t.text = ATTRIBUTES[which][2]
	t.calling = ATTRIBUTES[which][1]


static func _link(a: Talent, b: Talent) -> void:
	if not a.links.has(b):
		a.links.append(b)
		b.links.append(a)


func paths_made(t: Talent) -> int:
	return talents.filter(func(o: Talent) -> bool: return o.path == t.path and talents.find(o) <= talents.find(t)).size()


## The places on the great circle: hunters on top, warriors left below, mages right below. Joins the paths. Path -> its middle (radians).
func place() -> Dictionary:
	var mid: Dictionary = {}
	var a: float = -90.0 - 47.0 - 26.0 - 47.0 * 2.0
	for path: String in RING:
		var half: float = HALF_BRIDGE if BRIDGES.has(path) else HALF_PATH
		mid[path] = deg_to_rad(a + half)
		a += half * 2.0
		for t: Talent in paths[path]:
			t.at = Vector2.from_angle(mid[path] + asin(t.lane * sin(deg_to_rad(half * 0.86)))) * (330.0 + t.depth * 98.0)
	for k: int in 18:
		paths["wanderer"][k].at = Vector2.from_angle(TAU * (k / 6.0 if k < 6 else (k - 6.5) / 12.0) - PI * 0.5) * (112.0 if k < 6 else 212.0)
	for path: String in RING:
		var row: Array = paths[path]
		if BRIDGES.has(path):
			for i: int in 2:
				var best: Talent = null
				for side: String in [RING[(RING.find(path) + 8) % 9], RING[(RING.find(path) + 1) % 9]]:
					for t: Talent in paths[side]:
						if t.at.distance_to(row[i].at) < (best.at.distance_to(row[i].at) if best != null else INF):
							best = t
				_link(row[i], best)
		else:
			var near: Array = paths["wanderer"].slice(6)
			near.sort_custom(func(x: Talent, y: Talent) -> bool: return x.at.distance_to(row[0].at) < y.at.distance_to(row[0].at))
			_link(row[0], near[0])
			_link(row[0], near[1])
	return mid
