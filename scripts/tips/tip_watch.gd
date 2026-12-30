class_name TipWatch
extends RefCounted
## Tells the Tips what happens in the game: when each card is called for, what puts it away, and when none may show.

## Metres from the homestead at which he is on a journey.
const FAR: float = 140.0


static func wire(tips: Tips, main: Node) -> void:
	var player: Player3D = main.player
	var bag: Inventory = player.inventory
	var story: Story = main.story
	var qw: QuestWorld3D = main.quests
	var log: QuestLog = qw.log
	var build: BuildMode = main.build_mode
	var base: BaseBuilder = main.base
	var sets: Collections = main.collections
	var stone: QuestDefinition = QuestDefinition.by_id("tale_stone")
	var begins: Callable = func(from: int, to: int) -> bool:
		return story.enabled and log.state("tale_stone") == "active" and log.current_step(stone) >= from and log.current_step(stone) <= to
	var level: Callable = func(n: int) -> bool: return player.progression.level >= n
	var walls: Callable = func() -> bool: return base.pieces.any(func(r: Dictionary) -> bool: return (r["def"] as BuildPieceDefinition).material != null)
	var windows: Array = [main.character_window, main.talent_window, main.world_map, main.crafting_window, main.storage_window, main.pause_menu, main.settings_window, main.journal, main.shop_window]

	tips.busy = func() -> bool:
		return main.announcer.is_speaking() or qw.talk.is_open or player.is_dead() or main.waystone.busy or windows.any(func(w: CanvasLayer) -> bool: return w.is_open)
	tips.fighting = func() -> bool:
		return tips.get_tree().get_nodes_in_group(Enemy3D.AWAKE).any(func(e: Node) -> bool: return e is Enemy3D and ((e as Enemy3D).is_hostile() or (e as Enemy3D).state == Enemy3D.State.BESET) \
			and (e as Enemy3D).global_position.distance_to(player.global_position) < 40.0)

	tips.calls = {
		"move": begins.bind(0, 0),
		"fight": func() -> bool: return begins.call(1, 2) and tips.fighting.call(),  # the wolves are in sight
		"crafting": func() -> bool: return log.state("tale_bench") == "active" and not bag.has("workbench"),
		"place": func() -> bool: return StationDefinition.load_all().keys().any(func(id: String) -> bool: return bag.has(id)),
		"talents": func() -> bool: return player.progression.points > 0 and player.progression.level > 1,
		"food": func() -> bool: return player.health.current * 2 < player.health.max_health and _has(bag, func(i: ItemDefinition) -> bool: return i.heals > 0),
		"oath": func() -> bool: return story.sworn.keys().any(func(n: String) -> bool: return bag.has("oath_" + n)),
		"camp": func() -> bool: return story.enabled and QuestDefinition.in_camp.keys().any(func(n: String) -> bool: return n != "bram"),
		"hammer": func() -> bool: return build.active and not build.single,
		"take_down": walls,
		"chest": func() -> bool: return base.pieces.any(func(r: Dictionary) -> bool: return r.has("store")),
		"gear": func() -> bool: return _has(bag, func(i: ItemDefinition) -> bool: return i.equipment != null),
		"skill": func() -> bool: return Array(player.skills.slots).any(func(id: String) -> bool: return id != ""),
		"map": func() -> bool: return Vector2(player.global_position.x, player.global_position.z).distance_to(ForestTerrain.CLEARING_C) > FAR,
		"waystone": func() -> bool: return story.enabled and log.state("tale_chief") == "done",
		"enchant": func() -> bool: return bag.has("enchanting_stone"),
		"collection": func() -> bool: return not sets.waiting().is_empty()}

	# What a journey shows that it knows, however old it is.
	tips.knows = {
		"move": func() -> bool: return not begins.call(0, 0),
		"fight": func() -> bool: return not begins.call(0, 2),
		"crafting": func() -> bool: return not story.enabled or story.is_built("workbench"),
		"place": func() -> bool: return not story.enabled or not story.built.is_empty(),
		"talents": func() -> bool: return player.talents.spent() > 0,
		"food": level.bind(5),
		"oath": func() -> bool: return story.sworn.keys().any(func(n: String) -> bool: return n != "bram" and not story.place_of(n).is_empty()),
		"camp": func() -> bool: return story.built.keys().any(func(id: String) -> bool: return not Story.BY_HAND.has(id)),
		"chest": level.bind(7),
		"gear": func() -> bool: return not player.equipment.total_bonus().is_empty(),
		"skill": level.bind(7),
		"map": level.bind(5),
		"enchant": qw._has_enchanted,
		"collection": func() -> bool: return not sets.taken.is_empty()}

	var hands: Dictionary[String, bool] = {}
	var fought: Callable = func(what: String) -> void:
		if tips.now != null and tips.now.id == "fight":
			hands[what] = true
			if hands.size() == 2:
				tips.know("fight")
	player.gatherer.swung.connect(func(_i: ItemDefinition) -> void: fought.call("strike"))
	player.rolled.connect(func(_d: Vector2) -> void: fought.call("roll"))
	player.ate.connect(func(_i: ItemDefinition, _n: int) -> void: tips.know("food"))
	player.skills.used.connect(func(_id: String) -> void: tips.know("skill"))
	bag.enchanted.connect(func(_i: int, _d: ItemDefinition, _l: int) -> void: tips.know("enchant"))
	sets.claimed.connect(func(_s: CollectionSet) -> void: tips.know("collection"))
	main.waystone.arrived.connect(func() -> void: tips.know("waystone"))
	qw.craft_wanted.connect(func(_n: NpcDefinition) -> void: tips.know("camp"))
	build.placed.connect(func(_r: Dictionary) -> void:
		if not build.single:
			tips.know("hammer"))
	build.taken_down.connect(func(_d: BuildPieceDefinition) -> void: tips.know("take_down"))
	for pair: Array in [["crafting", main.crafting_window], ["talents", main.talent_window], ["map", main.world_map], ["chest", main.storage_window]]:
		pair[1].connect("toggled", func(open: bool) -> void:
			if open:
				tips.know(pair[0]))


static func _has(bag: Inventory, such: Callable) -> bool:
	for i: int in bag.all_size():
		var s: ItemStack = bag.get_slot(i)
		if s != null and such.call(s.item):
			return true
	return false
