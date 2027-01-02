extends "res://tools/render/item_icons.gd"
## The journal's pictures, transparent: every creature, plant and treasure of the Collections big
## (assets/journal/portraits, 640 px), creatures, the quest givers' faces and the things quests ask to find or use small
## (assets/journal/small, 160 px). Needs a window; then re-import:
##   Godot --path . --always-on-top --script res://tools/render/journal_art.gd [-- --only=bear,npc_bram,quest_box_01]
## The photographs of places are the showcase's part "journal_photos".

const OUT: String = "res://assets/journal/"
## [label, yaw, pitch]
const CREATURE_VIEWS: Dictionary = {
	"rabbit": ["", 34.0, 8.0], "deer": ["", 38.0, 6.0], "wild_boar": ["", 38.0, 8.0], "wolf": ["", 38.0, 8.0], "bear": ["", 38.0, 8.0],
	"forest_goblin": ["", 26.0, 6.0], "goblin_mage": ["", 26.0, 6.0], "goblin_shaman": ["", 25.0, 6.0], "goblin_chief": ["", 10.0, -4.0],
	"giant_spider": ["", 28.0, 20.0], "forest_slime": ["", 14.0, 12.0], "forest_skeleton": ["", 22.0, 6.0], "forest_bandit": ["", 26.0, 6.0],
	"corrupted_treant": ["", 18.0, 5.0], "blighted_treant": ["", 22.0, 6.0], "elder_treant": ["", 22.0, 6.0], "corrupted_guardian": ["", 20.0, 6.0],
	"alpha_wolf": ["", 38.0, 8.0], "giant_bear": ["", 38.0, 8.0], "ancient_guardian": ["", 22.0, 6.0], "white_stag": ["", -34.0, 4.0], "bandit_captain": ["", 26.0, 6.0],
}
const BIG: int = 640
const SMALL: int = 160
## A person's face in the upper half of their figure (left, top, side as shares of it), without what they hold.
const FACE: Rect2 = Rect2(0.22, 0.0, 0.56, 0.56)
const FACES: Dictionary = {"npc_grimble": Rect2(0.1, 0.1, 0.8, 0.8)}


func _run() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			only = a.trim_prefix("--only=").split(",")
	for dir: String in ["portraits", "small"]:
		DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT + dir))
	sheet_name = "icons"
	var known: Dictionary = {}
	for kit: Dictionary in [ITEMS, MATERIALS, PROVISIONS, MINERALS, FINDS, PLANTS]:
		known.merge(kit)
	for kit: Dictionary in [STATIONS, WEAPONS]:
		known.merge(kit)
	var quest_things: Dictionary = {}
	models = CREATURE_VIEWS.duplicate()
	for s: CollectionSet in CollectionSet.load_all():
		for e: Dictionary in s.entries:
			if s.category in ["herbs", "treasures"]:
				models[e["id"]] = known[e["id"]]
	for id: String in NpcDefinition.load_all():
		models["npc_" + id] = ["", 20.0, 3.0]
	models["waystone_01"] = ["", 24.0, 8.0]
	models["wardens_chest"] = ["", 24.0, 14.0]
	for id: String in QuestDefinition.load_all():
		for o: Dictionary in QuestDefinition.by_id(id).objectives:
			var model: String = QuestWorld3D.STAND_IN.get(o.get("model", ""), o.get("model", ""))
			if model not in ["", "-"] and ResourceLoader.exists(QuestWorld3D.THINGS_DIR % model):
				models[model] = ["", 24.0, 14.0]
				quest_things[model] = true
			elif known.has(o.get("target", "")):  # what is gathered and made
				models[o["target"]] = known[o["target"]]
	for id: String in models:
		if not only.is_empty() and not only.has(id):
			continue
		cell = Vector2i.ONE * (1600 if id.begins_with("npc_") else 1024)
		if id.begins_with("npc_"):
			var whole: Image = await _icon(id, 1400)
			var used: Rect2i = whole.get_used_rect()
			var side: int = used.size.y / 2
			var bust: Image = Image.create(side, side, false, Image.FORMAT_RGBA8)
			bust.blit_rect(whole, Rect2i(_head_x(whole, used) - side / 2, used.position.y - int(side * 0.05), side, side), Vector2i.ZERO)
			var face: Rect2 = FACES.get(id, FACE)
			_keep(bust.get_region(Rect2i(face.position * side, face.size * side)), "small", id, SMALL)
			continue
		var picture: Image = await _icon(id, BIG)
		if CREATURE_VIEWS.has(id) or known.has(id) or quest_things.has(id) or id == "waystone_01":
			_keep(picture, "portraits", id, BIG)
		if not known.has(id):
			_keep(picture, "small", id, SMALL)
	print("Journal art done")
	quit()


func _keep(image: Image, dir: String, id: String, size: int) -> void:
	var im: Image = image.duplicate()
	im.resize(size, size, Image.INTERPOLATE_LANCZOS)
	im.save_webp(ProjectSettings.globalize_path("%s%s/%s.webp" % [OUT, dir, id]), true, 0.93)


## The middle of the topmost part: where the head is.
func _head_x(image: Image, used: Rect2i) -> int:
	var top: Rect2i = image.get_region(Rect2i(used.position.x, used.position.y, used.size.x, int(used.size.y * 0.1))).get_used_rect()
	return used.position.x + top.position.x + top.size.x / 2


func _model(id: String) -> Node3D:
	if CREATURE_VIEWS.has(id):
		var def: EnemyDefinition = load("res://data/enemies/%s.tres" % id)
		var model: Node3D = (load(def.model_3d) as PackedScene).instantiate()
		if def.spirit:
			var light: SpiritGlow3D = SpiritGlow3D.new()
			model.ready.connect(func() -> void:
				model.add_child(light)
				light.dress(model, def.height_3d)
				for spark: Node3D in light._sparks:  # closer, so that the stag fills the picture
					spark.position *= Vector3(0.45, 0.72, 0.45), CONNECT_ONE_SHOT)
		return model
	if id.begins_with("npc_"):
		var npc: NpcDefinition = NpcDefinition.by_id(id.trim_prefix("npc_"))
		var person: Node3D = (load(npc.model_path()) as PackedScene).instantiate()
		var held: Node = person.find_child("Prop", true, false)  # a rod or a staff would be taller than the head
		if held != null:
			held.free()
		if npc.ghost:
			NpcActor3D.make_ghostly(person)
		var moves: AnimationPlayer = person.find_child("AnimationPlayer", true, false)
		if moves != null and moves.has_animation("idle"):
			moves.ready.connect(func() -> void:
				moves.play("idle")
				moves.seek(0.4, true), CONNECT_ONE_SHOT)
		return person
	if ResourceLoader.exists(QuestWorld3D.THINGS_DIR % id):
		return (load(QuestWorld3D.THINGS_DIR % id) as PackedScene).instantiate()
	return super(id)
