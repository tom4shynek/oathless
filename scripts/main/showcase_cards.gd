class_name ShowcaseCards
extends RefCounted
## The showcase's part "cards": talks with every quest giver and all their pages, the storage chest, the build menu's tabs.

const BAG: Dictionary = {"stone": 41, "resin": 10, "feather": 21, "coal": 17, "copper_ingot": 9, "iron_ore": 23, "mooncap": 9, "health_potion": 6, "wild_berries": 19, "hunter_stew": 3, "wolf_pelt": 6, "leather": 11,
	"block_wood": 60, "block_boards": 18, "block_timber": 40, "block_willow": 6, "furnace": 1, "iron_sword": 1, "hunter_bow": 1, "storage_chest": 1, "armchair": 1}
const STORED: Dictionary = {"iron_ore": 84, "copper_ore": 61, "coal": 47, "iron_ingot": 22, "copper_ingot": 18, "crystal_shard": 6, "stone": 96, "hardwood": 14, "resin": 18, "wolf_pelt": 9, "leather": 16}


static func run(s: Showcase) -> void:
	for id: String in BAG:
		var item: ItemDefinition = ItemDefinition.by_id(id)
		if item != null:
			s.player.inventory.add(item, BAG[id])
	await _talks(s)
	await _chest(s)
	await _building(s)


static func _shot(s: Showcase, name: String) -> void:
	await ShowcaseJournal._wait(s, 0.6)
	await s._save(name)


static func _talks(s: Showcase) -> void:
	var qw: QuestWorld3D = s.main.quests
	var talk: DialogueWindow = qw.talk
	var a: NpcActor3D = qw.actors["edric"]
	await s._go(Vector2(a.global_position.x, a.global_position.z) + Vector2(1.4, 2.2), 11.0)
	qw.begin_talk(a)
	await _shot(s, "talk_greeting")
	var q: QuestDefinition = QuestDefinition.by_id("edric_moonfang")
	talk.offer(a.npc, q)
	await ShowcaseJournal._wait(s, 0.5)
	await s._save("talk_speaking")
	talk.finish_line(true)
	await _shot(s, "talk_offer")
	talk.done(a.npc, q)
	talk.finish_line(true)
	await _shot(s, "talk_done")
	var six: QuestDefinition = null
	for o: QuestDefinition in QuestDefinition.load_all().values():
		if six == null or o.objectives.size() + o.questions.size() > six.objectives.size() + six.questions.size():
			six = o
	talk.offer(NpcDefinition.by_id(six.giver), six)
	talk.finish_line(true)
	await _shot(s, "talk_longest")
	var choice: QuestDefinition = QuestDefinition.by_id("rook_choice")
	talk.done(NpcDefinition.by_id("rook"), choice)
	talk.finish_line(true)
	await _shot(s, "talk_choice")
	for id: String in NpcDefinition.load_all():
		var who: NpcDefinition = NpcDefinition.by_id(id)
		talk.greet(who, Array(who.quests).slice(0, 2).map(func(k: String) -> Array: return [QuestDefinition.by_id(k), ""]))
		talk.finish_line()
		await ShowcaseJournal._wait(s, 0.35)
		await s._save("who_" + id)
	talk.close()


static func _chest(s: Showcase) -> void:
	var store: Inventory = Inventory.new()
	store.slot_count = 24
	s.main.add_child(store)
	for id: String in STORED:
		store.add(ItemDefinition.by_id(id), STORED[id])
	var rec: Dictionary = {}
	s.main.storage_window.open_at(BuildPieceDefinition.by_id("storage_chest"), store, rec)
	await _shot(s, "chest")
	s.main.storage_window.rename("Ores & hides")
	s.main.storage_window._store_same()
	await _shot(s, "chest_named")
	s.main.storage_window._start_naming()
	await _shot(s, "chest_naming")
	s.main.storage_window.set_open(false)
	store.queue_free()


static func _building(s: Showcase) -> void:
	var home: Vector2 = s.world.scatter.sites["homestead"]
	await s._go(home + Vector2(0, 12), 16.0)
	s.player.tools.select(s.player.tools.slots.find(ItemDefinition.by_id(BuildMode.HAMMER)))
	var menu: BuildMenu = s.main.build_menu
	for t: String in BuildPieceDefinition.TABS:
		menu.show_tab(t)
		if t == "Walls":
			menu.show_material(ItemDefinition.by_id("block_timber"))
			s.main.build_mode.choose(BuildPieceDefinition.by_id("wall_timber_window"))
			s.main.build_mode.aim = Vector3(home.x + 1.0, 0, home.y + 10.0)
		await _shot(s, "build_" + t.to_lower())
		if t == "Walls":
			var at: Vector2 = menu._page.position + Vector2(menu.LEFT + 330, 200)
			menu._page._point(at - menu._page.position)
			await _shot(s, "build_pointed")
			menu._page._point(-Vector2.ONE)
			s.main.build_mode.choose(null)
	s.main.build_mode.set_dismantling(true)
	await _shot(s, "build_take_down")
	s.main.build_mode.leave()
	s.main.build_mode.start(ItemDefinition.by_id("furnace"))
	await _shot(s, "build_single")
	s.main.build_mode.set_active(false)
	await _shot(s, "after")
