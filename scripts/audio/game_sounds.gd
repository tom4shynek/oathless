class_name GameSounds
extends Node
## Gives the running game its sounds: listens to what happens (the signals of the player, the enemies, gathering, making,
## building, quests, windows) and tells the SoundPlayer. What flies and bursts (bolts, arrows, balls of fire, blows
## through the ground) says so itself with SoundPlayer.at(). Main3D adds it once everything stands.

## Of a band only one is heard to notice him in this time (s), and voices do not tread on each other.
const NOTICE_GAP: float = 0.5
const VOICE_GAP: float = 0.14
## How often he can be heard to strain with a blow, and a foe to cry out when hit.
const EFFORT: float = 0.35
const CRY: float = 0.6
## Metres between two steps of the Guardian.
const BIG_STRIDE: float = 2.6
## Families of plants that rustle instead of snapping off.
const BUSHES: PackedStringArray = ["wild_berry", "fiber_bush", "dry_bush"]
## Places with stone underfoot (WorldPlaces icon).
const STONY: PackedStringArray = ["ruin", "cave", "mine", "shrine", "serpent"]

var main: Node
var sounds: SoundPlayer
var ambience: WorldAmbience
var night: NightVoices
var music: CampMusic
var _hand: String = ""
var _worn: Dictionary[String, String] = {}
var _stag_at: Vector3
var _guardian_at: Vector3 = Vector3.INF
var _walked: float = 0.0


func setup(p_main: Node) -> void:
	main = p_main
	process_mode = Node.PROCESS_MODE_ALWAYS
	sounds = SoundPlayer.new()
	sounds.name = "SoundPlayer"
	add_child(sounds)
	sounds.setup(main.player)
	ambience = WorldAmbience.new()
	ambience.name = "Ambience"
	add_child(ambience)
	ambience.setup(sounds, main.world, main.player, main.clock, main.life)
	night = NightVoices.new()
	night.name = "NightVoices"
	add_child(night)
	night.setup(sounds, ambience, main.world, main.player, main.clock)
	music = CampMusic.new()
	music.name = "CampMusic"
	add_child(music)
	music.talking = func() -> bool: return main.quests.talk != null and main.quests.talk.is_open
	music.setup(main.player, main.clock)
	_hear_player(main.player)
	_hear_gathering(main.player, main.world.harvest)
	for band: EnemyBands3D in [main.enemies, main.wild, main.hollow, main.threshing, main.stag]:
		band.enemy_spawned.connect(watch)
		for e: Enemy3D in band.present():
			watch(e)
	for den: GuardianHollow3D in [main.hollow, main.threshing]:
		if den.guardian != null:
			watch(den.guardian)
	_hear_making()
	_hear_story()
	_hear_windows()


# ---------------------------------------------------------------- the player

func _hear_player(player: Player3D) -> void:
	player.gatherer.swung.connect(_on_swung)
	player.gatherer.bolt_fired.connect(func(_b: LightningBolt3D) -> void:
		var item: ItemDefinition = player.tools.selected_item()
		var staff: bool = item != null and item.weapon != null and item.weapon.kind == "staff"
		SoundPlayer.at("staff_shot" if staff else "wand_shot", player.global_position))
	player.gatherer.arrow_shot.connect(func(_a: Arrow3D) -> void: SoundPlayer.at("bow_shot", player.global_position))
	player.gatherer.no_arrows.connect(func() -> void: SoundPlayer.tell("ui_refused"))
	player.hurt.connect(func(_h: HitInfo) -> void:
		if not player.is_dead():
			SoundPlayer.at("hero_hurt", player.global_position, 1.0, 0.0, 0.35))
	player.fell.connect(func() -> void: SoundPlayer.at("hero_death", player.global_position))
	player.rolled.connect(func(_d: Vector2) -> void: SoundPlayer.at("hero_roll", player.global_position))
	player.blocked.connect(func() -> void: SoundPlayer.at("shield_block", player.global_position))
	player.second_wind.connect(func() -> void: SoundPlayer.tell("heal"))
	player.held_on.connect(func() -> void: SoundPlayer.tell("heal"))
	player.ate.connect(func(item: ItemDefinition, _n: int) -> void:
		SoundPlayer.at("hero_drink" if item.category == "potion" else "hero_eat", player.global_position)
		if item.category == "potion":
			SoundPlayer.tell("heal"))
	player.animator.stepped.connect(func(_left: bool) -> void:
		if not player.is_rolling():
			SoundPlayer.at("step_" + ground_at(player.global_position), player.global_position))
	player.skills.used.connect(func(id: String) -> void: SoundPlayer.at("skill_" + id, player.global_position))
	player.skills.refused.connect(func(_slot: int, _why: String) -> void: SoundPlayer.tell("ui_refused"))
	player.skills.ready_again.connect(func(_id: String) -> void: SoundPlayer.tell("skill_ready"))
	player.progression.level_up.connect(func(_l: int) -> void: SoundPlayer.tell("level_up"))
	player.talents.changed.connect(func() -> void: SoundPlayer.tell("talent"))
	player.inventory.enchanted.connect(func(_i: int, _item: ItemDefinition, _l: int) -> void: SoundPlayer.tell("enchant_ok"))
	player.pickup.picked_up.connect(func(item: ItemDefinition, _n: int) -> void:
		SoundPlayer.tell("coins" if item.id == "coin" else "rare_find" if item.rarity >= 2 else "pickup"))
	var held: ItemDefinition = player.tools.selected_item()
	_hand = held.id if held != null else ""
	player.tools.tool_changed.connect(func(_i: int, item: ItemDefinition) -> void:
		var id: String = item.id if item != null else ""
		if id != _hand and item != null and item.weapon != null:
			SoundPlayer.at("equip_weapon", player.global_position)
		_hand = id)
	_worn = _wearing(player.equipment)
	player.equipment.changed.connect(_on_dressed.bind(player.equipment))


func _on_swung(item: ItemDefinition) -> void:
	var w: WeaponDefinition = item.weapon
	var player: Player3D = main.player
	if w.is_magic():
		return
	if w.is_bow():
		SoundPlayer.at("bow_draw", player.global_position)
		return
	if randf() < EFFORT:
		SoundPlayer.at("hero_effort", player.global_position, 1.0, 0.0, 0.8)
	var id: String = "dagger_swing" if w.kind == "dagger" else "sword_swing" if w.kind in ["sword", "spear"] else "heavy_swing"
	await get_tree().create_timer(w.swing_time_3d / player.prowess.pace(w) * maxf(w.hit_at_3d - 0.2, 0.0), false).timeout
	if is_instance_valid(player) and player.gatherer.is_swinging():  # not rolled out of
		SoundPlayer.at(id, player.global_position)


static func _wearing(equipment: Equipment) -> Dictionary[String, String]:
	var out: Dictionary[String, String] = {}
	for slot: String in ["head", "chest", "hands", "legs", "feet", "shield", "amulet", "ring"]:
		var item: ItemDefinition = equipment.get_item(slot)
		if item != null:
			out[slot] = item.id
	return out


func _on_dressed(equipment: Equipment) -> void:
	var now: Dictionary[String, String] = _wearing(equipment)
	for slot: String in now:
		if _worn.get(slot, "") != now[slot]:
			var metal: bool = equipment.get_item(slot).equipment.material == "metal"
			SoundPlayer.tell("equip_metal" if metal else "equip_leather")
			break
	if now.size() < _worn.size():
		SoundPlayer.tell("equip_leather")
	_worn = now


## What is underfoot: wood in a house, stone, a trodden path, grass, else the leaves of the wood.
func ground_at(at: Vector3) -> String:
	var world: ForestWorld = main.world
	var p: Vector2 = Vector2(at.x, at.z)
	if main.base != null and main.base.floor_at(p.x, p.y) > at.y - 1.0:
		return "wood"
	var place: String = WorldPlaces.at(p, 0.0, true)
	if place != "" and STONY.has(WorldPlaces.PLACES[place]["icon"]) and p.distance_to(WorldPlaces.centre(place)) < float(WorldPlaces.PLACES[place]["radius"]) * 0.6:
		return "stone"
	if world.terrain.path_dist(p) < 1.3:
		return "dirt"
	match world.scatter.region(p.x, p.y):
		"meadow", "plateau", "gloam_pasture", "gloam_copse", "gloam_orchard", "gloam_thorn":
			return "grass"
		"wet", "gloam_wet", "gloam_field":
			return "dirt"
	return "leaves"


# ---------------------------------------------------------------- gathering

func _hear_gathering(player: Player3D, harvest: ForestHarvest) -> void:
	harvest.hit_landed.connect(_on_harvest)
	(player.get_node("Forager") as Forager3D).picked.connect(func(target: Dictionary) -> void:
		if target.has("well"):
			SoundPlayer.at("well_water", player.global_position))


func _on_harvest(target: Dictionary, _damage: int) -> void:
	var def: HarvestableDefinition = target["def"]
	var p: Vector2 = target["pos"]
	var at: Vector3 = Vector3(p.x, main.world.height_at(p.x, p.y) + 0.8, p.y)
	var last: bool = int(target["health"]) <= 0
	match def.kind:
		"tree":
			SoundPlayer.at("axe_tree", at)
			if last:
				SoundPlayer.at("tree_fall", at)
		"stump":
			SoundPlayer.at("axe_tree", at)
			if last:
				SoundPlayer.at("blade_wood", at)
		"rock":
			var ore: bool = def.id.begins_with("ore_") and def.id != "ore_stone"
			SoundPlayer.at("pick_ore" if ore else "pick_rock", at)
			if last:
				SoundPlayer.at("rock_break", at)
		"loose":
			SoundPlayer.at("drop_land", at)
		_:
			SoundPlayer.at("bush_shake" if BUSHES.has(def.id) else "plant_pick", at)


# ---------------------------------------------------------------- creatures

func watch(e: Enemy3D) -> void:
	if e.has_meta(&"heard") or e.definition == null:
		return
	e.set_meta(&"heard", true)
	var says: Dictionary = sounds.bank.creatures.get(e.definition.id, {})
	e.health.damaged.connect(_on_struck.bind(e, says))
	e.died.connect(func(_e: Enemy3D) -> void: _voice(e, says, "death", 0.0))
	if e is Guardian3D:
		(e as Guardian3D).woke.connect(func() -> void: SoundPlayer.at("guardian_wake", e.global_position))
		e.attacked.connect(func(_e: Enemy3D) -> void:
			var g: Guardian3D = e as Guardian3D
			if g.move_now() == &"claws":
				SoundPlayer.at("guardian_claw", e.global_position)
			elif g.move_now() == &"roar" and g.phase > 0:
				SoundPlayer.at("guardian_roar", e.global_position))
		return
	e.noticed.connect(func(_e: Enemy3D) -> void: _voice(e, says, "notice", NOTICE_GAP))
	e.pastime_began.connect(func(what: StringName) -> void:
		if what == &"howl":
			_voice(e, says, "howl", 14.0))
	e.attacked.connect(func(_e: Enemy3D) -> void:
		var howls: bool = e.is_special() and e.definition.special == "howl"
		_voice(e, says, "howl" if howls else "attack", VOICE_GAP))


func _voice(e: Enemy3D, says: Dictionary, what: String, gap: float) -> void:
	var id: String = says.get(what, "")
	if id != "":
		var own: bool = (says.get("own", []) as Array).has(id)
		SoundPlayer.at(id, e.global_position + Vector3.UP, 1.0 if own else float(says.get("pitch", 1.0)), 0.0, gap)


func _on_struck(hit: HitInfo, e: Enemy3D, says: Dictionary) -> void:
	if hit.lingering:
		return
	var at: Vector3 = e.global_position + Vector3.UP * 0.9
	var kind: String = hit.weapon.kind if hit.weapon != null else "club"
	var body: String = says.get("body", "flesh")
	if kind == "bow":
		SoundPlayer.at("arrow_hit", at)
	elif kind not in ["wand", "staff"]:  # lightning is heard where it bursts
		SoundPlayer.at("blade_" + body if body != "flesh" else "blunt_flesh" if kind == "club" else "blade_flesh", at)
	if hit.critical:
		SoundPlayer.at("crit_hit", at)
	if not e.is_dead() and e.health.current > 0 and randf() < CRY:
		_voice(e, says, "hurt", VOICE_GAP)


func _process(_delta: float) -> void:
	if get_tree().paused:
		return
	var stag: Enemy3D = main.stag.stag()
	if stag != null:
		_stag_at = stag.global_position
	var g: Guardian3D = (main.threshing if main.player.global_position.x > ForestTerrain.WIDE else main.hollow).guardian
	if g == null or not is_instance_valid(g) or g.is_dead():
		return
	if _guardian_at != Vector3.INF and _guardian_at.distance_to(g.global_position) < 4.0:  # (not from one boss to the other)
		_walked += _guardian_at.distance_to(g.global_position)
	_guardian_at = g.global_position
	if _walked > BIG_STRIDE:
		_walked = 0.0
		SoundPlayer.at("guardian_step", g.global_position)


# ---------------------------------------------------------------- making and building

func _hear_making() -> void:
	main.crafting.crafted.connect(func(r: RecipeDefinition, _times: int) -> void:
		var here: String = main.crafting_window.station_id()
		var known: String = here if r.stations.has(here) else r.stations[0] if not r.stations.is_empty() else "hand"
		SoundPlayer.tell(sounds.bank.stations.get(known, "craft_wood")))
	main.build_mode.placed.connect(func(rec: Dictionary) -> void:
		var def: BuildPieceDefinition = rec["def"]
		var stone: bool = def.material != null and def.material.id.contains("stone")
		SoundPlayer.at("build_small" if def.material == null else "build_stone" if stone else "build_wood", rec["pos"]))
	main.build_mode.taken_down.connect(func(_d: BuildPieceDefinition) -> void: SoundPlayer.at("build_remove", main.player.global_position))
	main.base.door_moved.connect(func(rec: Dictionary) -> void: SoundPlayer.at("door_open" if rec["open"] else "door_close", rec["pos"]))
	main.chests.chest_opened.connect(func(chest: TreasureChest3D) -> void:
		SoundPlayer.at("chest_great" if chest.definition.grand else "chest_wood", chest.global_position))


# ---------------------------------------------------------------- quests, wonders, the way home

func _hear_story() -> void:
	main.quests.told.connect(func(what: String, _q: QuestDefinition) -> void: SoundPlayer.tell("quest_new" if what == "accepted" else "quest_done"))
	main.quests.log.step_done.connect(func(_q: QuestDefinition, _i: int) -> void: SoundPlayer.tell("quest_step"))
	main.quests.used.connect(func(target: String, reads: bool, at: Vector3) -> void:
		var id: String = sounds.bank.of_thing(target)
		SoundPlayer.at(id if id != "" else "page_read" if reads else "drop_land", at))
	main.story.taught.connect(func(_ids: PackedStringArray) -> void: SoundPlayer.tell("recipe_new"))
	main.rewards.discovered.connect(func(_p: String) -> void: SoundPlayer.tell("discover"))
	main.collections.set_done.connect(func(_s: CollectionSet) -> void: SoundPlayer.tell("collection_done"))
	main.waystone.started.connect(func() -> void: SoundPlayer.at("waystone_gather", main.player.global_position))
	main.waystone.refused.connect(func() -> void: SoundPlayer.tell("ui_refused"))
	main.stag.appeared.connect(func(s: Enemy3D) -> void: SoundPlayer.at("stag_appear", s.global_position))
	main.stag.left.connect(func() -> void: SoundPlayer.at("stag_vanish", _stag_at))


# ---------------------------------------------------------------- windows

func _hear_windows() -> void:
	for w: Node in [main.character_window, main.talent_window, main.world_map, main.crafting_window, main.pause_menu, main.settings_window, main.journal, main.shop_window]:
		w.connect("toggled", func(open: bool) -> void: SoundPlayer.tell("ui_open" if open else "ui_close"))
	main.storage_window.toggled.connect(func(open: bool) -> void: SoundPlayer.tell("chest_store" if open else "ui_close"))
	main.stall.sold.connect(func(_c: CosmeticDefinition) -> void: SoundPlayer.tell("coins"))
