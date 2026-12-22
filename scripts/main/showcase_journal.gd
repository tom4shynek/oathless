class_name ShowcaseJournal
extends RefCounted
## The journal in pictures: `photos` = the photographs of places it shows (taken into assets/journal/places, then
## re-import), `pages` = the journal itself, its Collections and what the game says when something is found.

const OUT: String = "res://assets/journal/places/"
const SIZE: Vector2i = Vector2i(960, 576)
const HOMES: PackedStringArray = ["encampment", "homestead", "waystone", "farm", "lake_cabin", "trapper_cabin", "south_farm", "ruins", "stone_ring", "beacon_tower", "elder_oak", "old_stones",
	"road", "still_pond", "black_mire", "silver_lake", "frost_mere", "mirror_tarn", "heron_water"]
## place -> [from where: degrees round it (0 = south, 90 = east), how far (m), how high, the height looked at]
const VIEWS: Dictionary = {
	"adder_stones": [0.0, 18.3, 3.4, 2.0], "ancient_forest_shrine": [180.0, 18.3, 3.4, 4.0], "ancient_ruins": [0.0, 18.3, 3.4, 2.0],
	"ashford": [270.0, 20.3, 3.4, 2.0], "bandit_hideout": [270.0, 17.0, 3.4, 2.0], "bear_territory": [180.0, 15.7, 3.4, 2.0],
	"blackroot_shrine": [180.0, 18.3, 3.4, 4.0], "blight_gate": [0.0, 15.7, 3.4, 3.2], "bone_glade": [180.0, 12.4, 3.4, 2.0],
	"coal_mine": [0.0, 15.7, 3.4, 2.0], "copper_mine": [0.0, 15.7, 3.4, 2.0], "crones_bog": [90.0, 17.7, 3.4, 2.0],
	"cutthroat_camp": [270.0, 17.0, 3.4, 2.0], "deepdelve": [0.0, 17.0, 3.4, 2.0], "fallen_spires": [0.0, 18.3, 3.4, 2.0],
	"field_of_crows": [180.0, 20.3, 3.4, 2.0], "forest_cave": [0.0, 17.0, 3.4, 2.0], "forsaken_hamlet": [270.0, 20.3, 3.4, 2.0],
	"grizzly_dell": [180.0, 15.7, 3.4, 2.0], "hollow_giant": [0.0, 19.0, 3.4, 5.0], "iron_mine": [0.0, 15.7, 3.4, 2.0],
	"moonfang_den": [180.0, 17.0, 3.4, 2.0], "old_battlefield": [180.0, 20.3, 3.4, 2.0], "serpent_stones": [0.0, 18.3, 3.4, 2.0],
	"thornheart": [0.0, 13.7, 3.4, 2.0], "wardens_rest": [0.0, 12.4, 3.4, 2.0], "weeping_pools": [90.0, 13.1, 3.4, 2.0],
	"witch_hollow": [270.0, 17.7, 3.4, 2.0], "withered_circle": [0.0, 12.4, 3.4, 2.0], "wolf_territory": [180.0, 17.0, 3.4, 2.0],
	"ancient_grove": [180.0, 13.0, 2.6, 2.6], "guardian_hollow": [0.0, 17.0, 3.6, 4.0], "encampment": [180.0, 24.0, 4.5, 2.0],
	"homestead": [270.0, 15.0, 4.0, 1.8], "waystone": [270.0, 10.0, 3.0, 1.4], "farm": [90.0, 13.0, 3.2, 1.8],
	"lake_cabin": [270.0, 13.0, 3.2, 1.8], "trapper_cabin": [90.0, 12.0, 3.2, 1.8], "south_farm": [270.0, 13.0, 3.2, 1.8],
	"ruins": [90.0, 9.0, 3.6, 1.0], "stone_ring": [180.0, 13.0, 3.0, 1.6], "beacon_tower": [180.0, 24.0, 3.0, 6.0],
	"elder_oak": [270.0, 24.0, 2.8, 6.5], "old_stones": [180.0, 12.0, 2.8, 1.8], "road": [270.0, 13.0, 3.0, 1.4],
	"still_pond": [270.0, 17.0, 3.2, 0.8], "black_mire": [90.0, 17.0, 3.2, 0.8], "silver_lake": [270.0, 17.0, 3.2, 0.8],
	"frost_mere": [270.0, 17.0, 3.2, 0.8], "mirror_tarn": [270.0, 17.0, 3.2, 0.8], "heron_water": [270.0, 17.0, 3.2, 0.8],
}


## `-- --look` takes three small pictures of each from different sides into the shots' folder instead, to choose from;
## `--photo=forest_cave,ashford` = only these.
static func photos(s: Showcase) -> void:
	var world: ForestWorld = s.world
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var only: PackedStringArray = []
	for a: String in args:
		if a.begins_with("--photo="):
			only = a.substr(8).split(",")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	for part: String in ["HUD"]:
		s.main.get_node(part).visible = false
	s.player.visible = false
	s.main.events.process_mode = Node.PROCESS_MODE_DISABLED
	s.main.quests.visible = false
	var eye: Camera3D = Camera3D.new()
	eye.fov = 42.0
	eye.far = 400.0
	s.add_child(eye)
	for id: String in Array(WorldPlaces.PLACES.keys()) + Array(HOMES):
		if not only.is_empty() and not only.has(id):
			continue
		var at: Vector2 = ForestTerrain.ENCAMP_C if id == "encampment" else QuestDefinition.spot(world, id)
		var radius: float = ForestTerrain.ENCAMP_R if id == "encampment" else float(WorldPlaces.PLACES[id]["radius"]) if WorldPlaces.PLACES.has(id) else 14.0
		var views: Array = [VIEWS.get(id, [0.0, radius * 0.8 + 3.0, 4.5, 1.5])]
		if args.has("--look"):
			views = [[0.0, radius * 0.8 + 3.0, 4.5, 1.5], [90.0, radius * 0.8 + 3.0, 4.5, 1.5], [180.0, radius * 0.8 + 3.0, 4.5, 1.5], [270.0, radius * 0.8 + 3.0, 4.5, 1.5]]
		s.player.health.heal(1000)
		await s._go(at, 20.0)
		for i: int in views.size():
			var v: Array = views[i]
			var from: Vector2 = at + Vector2(0, v[1]).rotated(-deg_to_rad(v[0]))
			eye.look_at_from_position(s._ground3(from, v[2]), s._ground3(at, v[3]))
			eye.make_current()
			await s._frames(6)
			await RenderingServer.frame_post_draw
			var im: Image = s.get_viewport().get_texture().get_image()
			var wide: int = mini(im.get_width(), int(im.get_height() * float(SIZE.x) / SIZE.y))
			im = im.get_region(Rect2i((im.get_width() - wide) / 2, 0, wide, int(wide * float(SIZE.y) / SIZE.x)))
			if args.has("--look"):
				im.resize(SIZE.x / 2, SIZE.y / 2, Image.INTERPOLATE_LANCZOS)
				im.save_jpg(s.dir.path_join("%s_%d.jpg" % [id, i]), 0.85)
			else:
				im.resize(SIZE.x, SIZE.y, Image.INTERPOLATE_LANCZOS)
				im.adjust_bcs(1.3, 1.08, 1.14)  # small on dark paper they would look dimmer than the wood does
				im.save_webp(ProjectSettings.globalize_path(OUT + id + ".webp"), true, 0.86)
		s._saved += 1
	eye.queue_free()


## A journey some way in, then every page.
static func pages(s: Showcase) -> void:
	var main: Node3D = s.main
	var all: Collections = main.collections
	var log: QuestLog = main.quests.log
	var book: QuestJournal = main.journal
	# what is told on the screen
	main.collection_toast._queue.clear()
	main.loot_feed.add(ItemDefinition.by_id("bloodroot"), 2)
	all._count("herbs", "bloodroot", 2)
	await _wait(s, 1.0)
	await s._save("journal_toast_herb")
	all._count("places", "forest_cave", 1)
	await _wait(s, 4.6)
	await s._save("journal_toast_place")
	_under_way(log)
	book.set_open(true)
	await _wait(s, 0.8)
	for id: String in ["story_furnace", "story_hides", "maud_sheep", "edric_moonfang", "ingrith_rubbings", "story_chief"]:
		book.quests.open_quest(QuestDefinition.by_id(id))
		await _wait(s, 0.4)
		await s._save("journal_quest_" + id)
	for step: Array in [["story_furnace", 0], ["story_chief", 3]]:
		book.quests.open_quest(QuestDefinition.by_id(step[0]))
		book.quests.open_step(step[1])
		await _wait(s, 0.4)
		await s._save("journal_step_%s_%d" % step)
	for t: int in [1, 2]:
		book.quests._open_tab(t)
		await _wait(s, 0.4)
		await s._save("journal_quests_" + ["", "ready", "done"][t])
	# the Collections: empty, then under way
	all.counts.clear()
	book.open_half(1)
	await _wait(s, 0.4)
	await s._save("journal_sets_empty")
	var random: RandomNumberGenerator = RandomNumberGenerator.new()
	random.seed = 4
	for c: CollectionSet in CollectionSet.load_all():
		for i: int in c.entries.size():
			if i < c.entries.size() - 1 - c.order % 3 or c.order == 1 and i < c.entries.size() - 1:
				all.counts[c.entries[i]["id"]] = c.entries[i]["need"]
			elif random.randf() < 0.5:
				all.counts[c.entries[i]["id"]] = maxi(1, int(c.entries[i]["need"]) / 3)
	var ready: Array[CollectionSet] = []
	for kind: String in CollectionSet.CATEGORIES:
		ready.append(CollectionSet.of(kind)[0])
	for e: Dictionary in ready[0].entries:
		all.counts[e["id"]] = e["need"]
	all.changed.emit()
	await _wait(s, 0.3)
	await s._save("journal_sets_overview")
	for c: CollectionSet in CollectionSet.load_all():
		book.sets.open_set(c)
		await _wait(s, 0.35)
		await s._save("journal_set_" + c.id)
	for c: CollectionSet in ready:
		for e: Dictionary in c.entries:
			all.counts[e["id"]] = e["need"]
		book.sets.open_set(c)
		if c == ready[0]:
			await _wait(s, 0.35)
			await s._save("journal_set_ready")
		book._claim(c)
		await _wait(s, 0.9)
		await s._save("journal_feast_" + c.id)
		book.feast.close()
	book.sets.open_overview()
	await _wait(s, 0.35)
	await s._save("journal_sets_claimed")
	book.set_open(false)


## Three proposals of the quest page (tools/render/journal_variants.gd).
static func variants(s: Showcase) -> void:
	_under_way(s.main.quests.log)
	await load("res://tools/render/journal_variants.gd").new().run(s)


## Quests of all three kinds.
static func _under_way(log: QuestLog) -> void:
	for q: QuestDefinition in QuestDefinition.load_all().values():
		if q.main and (q.area == "Prologue" or q.id in ["story_iron", "story_ore"]) or q.id in ["bram_letter", "bram_firewood", "rook_choice"]:
			var full: Array = q.objectives.map(func(o: Dictionary) -> int: return int(o.get("count", 1)))
			log.quests[q.id] = {"state": "done", "steps": full, "choice": q.choice["options"][0][1] if not q.choice.is_empty() else ""}
	log.quests["story_furnace"] = {"state": "active", "steps": [1, 3, 0], "choice": ""}
	log.quests["story_hides"] = {"state": "active", "steps": [0, 0], "choice": ""}
	log.quests["maud_sheep"] = {"state": "active", "steps": _steps("maud_sheep", 1), "choice": ""}
	log.quests["edric_moonfang"] = {"state": "active", "steps": _steps("edric_moonfang", 0), "choice": ""}
	log.quests["ingrith_rubbings"] = {"state": "active", "steps": _steps("ingrith_rubbings", 1), "choice": ""}
	log.quests["wren_bloodroot"] = {"state": "ready", "steps": _steps("wren_bloodroot", 9), "choice": ""}
	log.quests["story_chief"] = {"state": "active", "steps": [1, 1, 0, 0, 0], "choice": ""}
	log.tracked.assign(["story_furnace", "maud_sheep"])
	log.tracking_changed.emit()


static func _steps(id: String, some: int) -> Array:
	return QuestDefinition.by_id(id).objectives.map(func(o: Dictionary) -> int: return mini(some, int(o.get("count", 1))) if id != "wren_bloodroot" else int(o.get("count", 1)))


## The game may stand still meanwhile (a window is open).
static func _wait(s: Showcase, seconds: float) -> void:
	await s.get_tree().create_timer(seconds, true).timeout
