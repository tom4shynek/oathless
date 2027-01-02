class_name ShowcaseCosmetics
extends RefCounted
## The showcase's part "cosmetics": the merchant and his shop, the wardrobe, looks and a companion in the wood by day and night,
## and what the journal says of them.

const WEARS: Array[Array] = [["stag_mask", "stag_shoulders", "stag_cloak", "stag_staff", "friend_stag", "stag_suit"], ["wolf_mask", "wolf_shoulders", "wolf_cloak", "wolf_axe", "friend_wolf", "wolf_suit"], ["raven_mask", "raven_shoulders", "raven_cloak", "raven_scythe", "friend_crow", "raven_suit"], ["verdant_mask", "verdant_shoulders", "verdant_cloak", "verdant_glaive", "friend_bear", "verdant_suit"], ["blight_helm", "blight_shoulders", "blight_back", "blight_sword", "friend_piglet", "blight_suit"], ["widow_mask", "widow_suit", "friend_spider", "widow_fang"]]


static func _shot(s: Showcase, name: String, seconds: float = 0.7) -> void:
	await ShowcaseJournal._wait(s, seconds)
	await s._save(name)


static func run(s: Showcase) -> void:
	var w: Wardrobe = s.player.wardrobe
	var silas: NpcActor3D = s.main.rounds.actor
	var road: PackedVector2Array = s.world.terrain.paths[0]
	for k: int in range(road.size() / 3, road.size()):  # he comes along the road
		s.player.global_position = s.main.quests._ground(road[k])
		if s.main.rounds.appear_now():
			break
	var at: Vector2 = Vector2(silas.global_position.x, silas.global_position.z)
	await s._go(at + Vector2(1.2, 2.0), 11.0)
	await _shot(s, "merchant", 2.0)
	s.player.inventory.add(ItemDefinition.by_id("coin"), 700)
	s.main.quests.begin_talk(silas)
	s.main.quests.talk.finish_line(true)
	await _shot(s, "merchant_talk")
	s.main.quests._on_answered("trade")
	await _shot(s, "shop")
	s.main.stall.buy(s.main.stall.offers[0])
	await _shot(s, "shop_bought")
	s.main.shop_window.set_open(false)
	w.quiet = true
	for set_of: Array in WEARS:
		for id: String in set_of:
			w.give(id)
	w.quiet = false
	w.give("owl_mask")
	await _shot(s, "toast", 1.2)
	var window: CharacterWindow = s.main.character_window
	window.set_open(true)
	await _shot(s, "backpack")
	window.open_tab(1)
	await _shot(s, "wardrobe_empty")
	for id: String in WEARS[0]:
		window.wardrobe_page.pick(CosmeticDefinition.by_id(id))
	await _shot(s, "wardrobe", 1.0)
	window.wardrobe_page.chosen = CosmeticDefinition.by_id("stag_cloak")
	window.wardrobe_page._face()
	window.wardrobe_page.show_tab("back")
	await _shot(s, "wardrobe_back", 1.0)
	window.open_tab(0)
	window.set_open(false)
	for id: String in ["alpha_wolf", "white_stag", "corrupted_guardian", "elder_treant"]:
		for c: CollectionSet in CollectionSet.load_all():
			for i: int in c.entries.size():
				if c.entries[i]["id"] == id:
					s.main.collections.counts[id] = 1
					s.main.journal.set_open(true)
					s.main.journal.open_half(1)
					s.main.journal.sets.open_set(c, i)
					await _shot(s, "journal_" + id, 0.6)
	s.main.journal.sets.open_overview()
	await _shot(s, "journal_overview")
	s.main.journal.set_open(false)
	s.main.world_map.set_open(true)
	await _shot(s, "map")
	s.main.world_map.set_open(false)


## The journal's Cosmetics: a theme begun, whole, not begun, the single things, a list scrolled down; the ways out of it.
static func journal(s: Showcase) -> void:
	var w: Wardrobe = s.player.wardrobe
	w.quiet = true
	for id: String in ["stag_mask", "stag_shoulders", "stag_cloak", "stag_staff", "stag_bow", "wolf_mask", "wolf_shoulders", "wolf_axe", "blight_helm", "blight_sword", "raven_mask", "raven_shoulders", "raven_cloak", "raven_scythe",
			"verdant_mask", "verdant_shoulders", "verdant_glaive", "wyrd_halo", "wyrd_shoulders", "owl_mask", "firefly_halo", "widow_mask"]:
		w.give(id)
	w.quiet = false
	var book: QuestJournal = s.main.journal
	book.set_open(true)
	book.open_half(2)
	await _shot(s, "journal_cosmetics", 1.0)
	for t: CosmeticTheme in CosmeticTheme.load_all():
		var from: int = Time.get_ticks_msec()
		book.looks.open_theme(t)
		print("%s opened in %d ms" % [t.id, Time.get_ticks_msec() - from])
		book.looks._scroll.ensure_control_visible(book.looks._list)
		book.looks._scroll.scroll_vertical = t.order * 96 - 260
		await _shot(s, "journal_" + t.id.to_lower().replace(" ", "_"), 1.6)
	book.looks.open_theme(CosmeticTheme.by_id("Ghost Stag"), CosmeticDefinition.by_id("stag_bow"))
	book.looks.wear_theme(book.looks.shown)
	await _shot(s, "journal_worn", 0.6)
	book.set_open(false)


## The looks on him in the clearing: a day, two nights, standing and walking.
static func worn(s: Showcase) -> void:
	var w: Wardrobe = s.player.wardrobe
	w.quiet = true
	for set_of: Array in WEARS:
		for id: String in set_of:
			w.give(id)
	w.quiet = false
	await s._go(ForestTerrain.CLEARING_C + Vector2(-2.0, 4.0), 6.5)
	var plain: Vector2 = await _cost(s)
	for id: String in WEARS[0]:
		w.wear(id)
	var shining: Vector2 = await _cost(s)
	print("Frame, CPU and GPU ms: plain %.2f %.2f, five looks %.2f %.2f" % [plain.x, plain.y, shining.x, shining.y])
	for k: int in WEARS.size():
		for id: String in w.worn.values():
			w.take_off(id)
		for id: String in WEARS[k]:
			w.wear(id)
		var kind: String = CosmeticDefinition.by_id(WEARS[k][3]).kinds[0]
		for item: ItemDefinition in _weapons(kind):
			s.player.inventory.add(item, 1)
			s.player.tools.bind(1, item)
			s.player.tools.select(1)
			break
		s.main.clock.running = false
		s.main.clock.time = 0.3 if k == 0 else 0.8
		s.main.clock._apply()
		await s._go(ForestTerrain.CLEARING_C + Vector2(-2.0 + k * 2.0, 4.0), 6.5)
		await _shot(s, "worn_%d" % k, 1.5)
		s.scripted.set_move_vector(Vector2(0.7, 0.7))
		await s._physics(70)
		await s._save("worn_%d_walks" % k)
		s.scripted.set_move_vector(Vector2.ZERO)
	s.main.clock.time = 0.3
	s.main.clock._apply()


static func _cost(s: Showcase) -> Vector2:
	var view: RID = s.get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(view, true)
	await s._frames(60)
	var sum: Vector2 = Vector2.ZERO
	for i: int in 150:
		await s.get_tree().process_frame
		sum += Vector2(RenderingServer.viewport_get_measured_render_time_cpu(view), RenderingServer.viewport_get_measured_render_time_gpu(view))
	return sum / 150.0


static func _weapons(kind: String) -> Array[ItemDefinition]:
	var out: Array[ItemDefinition] = []
	for f: String in ResourceLoader.list_directory("res://data/items"):
		var it: ItemDefinition = load("res://data/items/" + f) as ItemDefinition
		if it != null and it.weapon != null and it.weapon.kind == kind:
			out.append(it)
	return out
