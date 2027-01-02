extends Node3D
## Composition root of the 3D game (the main scene): the forest world, the
## player with keyboard/gamepad input, tools and inventory, the follow camera
## and the UI: the HUD (portrait and health, action bar with experience,
## minimap, picking prompt, loot, announcements, boss bar) and the windows
## (character and backpack on I, talents on K, the map on M, crafting at a station,
## the pause menu on Esc).
## `-- --shots=/abs/dir` hands the player over to Showcase for screenshots.

const PLAYER_SCENE: PackedScene = preload("res://scenes/player/player_3d.tscn")

@onready var _input: InputRouter = $PlayerInput
@onready var _loading: LoadingScreen = $Loading/Screen
@onready var _fallen: Label = $HUD/Fallen
@onready var enemies: EnemyCamps3D = $Enemies
@onready var wild: WildSpawns3D = $Wildlife

## Seconds lying fallen before getting up at the spawn.
@export var revive_delay: float = 3.5
## The camera steps back this much when the Guardian fights.
const BOSS_VIEW: float = 9.0


var world: ForestWorld
var hollow: GuardianHollow3D
## The boss of the Gloamfields and his mill.
var threshing: ReeveFloor3D
var stag: SpiritStag3D
var stand_out: StandOut3D
var life: AmbientLife
var events: WorldEvents
var chests: WorldChests3D
var stations: WorldStations3D
var crafting: Crafting
## What the player has built, and building with the hammer.
var base: BaseBuilder
var build_mode: BuildMode
var house_view: HouseView
var build_menu: BuildMenu
## The action bar, the menu buttons and the hint of the keys (hidden together, `_settle_hud()`).
var _low_parts: Array[Control] = []
var player: Player3D
var camera: FollowCamera3D
var explored: ExploredMap
var minimap: Minimap
var world_map: WorldMap
var toolbar: Toolbar
var skill_bar: SkillBar
var character_window: CharacterWindow
var talent_window: TalentWindow
var crafting_window: CraftingWindow
var pause_menu: PauseMenu
var settings_window: SettingsWindow
var announcer: Announcer
var loot_feed: LootFeed
var collection_toast: CollectionToast
var boss_bar: BossBar
var hint: ControlsHint
var rewards: ExperienceRewards
## Null when nothing is saved (screenshots, the scene run alone).
var saver: GameSaver
var clock: WorldClock
var quests: QuestWorld3D
var quest_tracker: QuestTracker
var journal: QuestJournal
var collections: Collections
## The looks of the wardrobe (player.wardrobe): who gives them, the wandering merchant and his wares, the spirit at his heel.
var finds: CosmeticFinds
var stall: MerchantStall
var rounds: MerchantRounds
var shop_window: ShopWindow
var companion: Companion3D
## Home from anywhere: the Waystone's sign on the full map.
var waystone: WaystoneTravel
var story: Story
var storage_window: StorageWindow
var sounds: GameSounds
## The cards that tell how a thing works (asleep in the tours of screenshots).
var tips: Tips


func _ready() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	GameSettings.start(get_window())
	ForestWorld.apply_render_settings(get_viewport(), args.has("--hq"))
	# The forest takes a dozen seconds to grow: in steps, behind the loading screen.
	_loading.visible = true
	await _loading.step(0.0, "Shaping the hills")
	world = ForestWorld.new()
	world.name = "World"
	world.kept = not args.has("--new-world")
	world.streamed = true
	world.progress = func(part: float, words: String) -> void: await _loading.step(part * 0.8, words)
	add_child(world)
	if not world.is_built:
		await world.built
	await _loading.step(0.8, "Waking what lives there")
	player = PLAYER_SCENE.instantiate() as Player3D
	player.input_provider = _input
	player.world = world
	add_child(player)
	player.global_position = world.spawn_point()
	world.follow(player)
	($HUD/Resources as ResourcePanel).setup(player.inventory)
	($HUD/Health as PlayerFrame).setup(player, $HUD/Vignette)
	player.fell.connect(_on_player_fell)
	($HUD/Prompt as ForagePrompt).setup(player.get_node("Forager") as Forager3D)
	($HUD/Status as StatusIcons).setup(player.status)
	chests = WorldChests3D.new()
	chests.name = "Chests"
	add_child(chests)
	chests.setup(world, player)
	var tour_ahead: bool = Array(args).any(func(a: String) -> bool: return a.begins_with("--shots=")) and not args.has("--lazy")  # it moves everybody about
	enemies.lazy = not tour_ahead
	wild.lazy = not tour_ahead
	enemies.setup(world, player)
	wild.setup(world, player, enemies)
	hollow = GuardianHollow3D.new()
	hollow.name = "Hollow"
	add_child(hollow)
	hollow.setup(world, player)
	threshing = ReeveFloor3D.new()
	threshing.name = "Threshing"
	add_child(threshing)
	threshing.setup(world, player)
	stand_out = StandOut3D.new()
	stand_out.name = "StandOut"
	add_child(stand_out)
	stand_out.setup(world, player)
	stag = SpiritStag3D.new()
	stag.name = "WhiteStag"
	add_child(stag)
	stag.setup(world, player)
	base = BaseBuilder.new()
	base.name = "Base"
	add_child(base)
	base.setup(world, player)
	stations = WorldStations3D.new()
	stations.name = "Stations"
	add_child(stations)
	stations.setup(world, base)
	_add_maps()
	_add_progress()
	_add_windows()
	_add_quests()
	_add_saver()
	_add_hud()
	_begin_trade()
	_add_life()
	camera = FollowCamera3D.new()
	camera.name = "Camera"
	camera.fov = 34.0
	camera.far = 400.0
	camera.target = player
	camera.input_provider = _input
	add_child(camera)
	camera.make_current()
	camera.snap()
	quests.game_camera = camera
	_add_building()
	TipWatch.wire(tips, self)
	var wishes: WorldSettings = WorldSettings.new()
	wishes.name = "WorldSettings"
	add_child(wishes)
	wishes.setup(self)
	sounds = GameSounds.new()
	sounds.name = "GameSounds"
	add_child(sounds)
	sounds.setup(self)
	enemies.settle()  # where the journey goes on
	wild.settle()
	for den: GuardianHollow3D in [hollow, threshing]:
		den.fight_began.connect(func() -> void:
			camera.extra = BOSS_VIEW
			camera.also = den.guardian)
		den.fight_ended.connect(_on_boss_over.bind(den))
	# Let the first frames compile shaders behind the loading screen, then fade it out.
	for i: int in 3:
		await _loading.step([0.86, 0.96, 1.0][i], "Lighting the fires")
	hint.visible = true
	if tips.is_processing() and GameSettings.on(&"tips"):
		hint.rest()
	WorldAhead.release()
	_loading.fade_out()
	sounds.music.begin()
	if args.has("--all-cosmetics"):
		_give_all_cosmetics()
	for a: String in args:
		if a.begins_with("--give="):  # things for trying out: --give=forestheart_wand,iron_sword+9,enchanting_stone*20
			for entry: String in a.substr(7).split(",", false):
				var id: String = entry.get_slice("+", 0).get_slice("*", 0)
				var item: ItemDefinition = ItemDefinition.by_id(id)
				var level: int = entry.get_slice("+", 1).to_int() if entry.contains("+") else 0
				var many: int = entry.get_slice("*", 1).to_int() if entry.contains("*") else 1
				if item == null or (level == 0 and many == 1 and player.inventory.has(id)):
					continue
				player.inventory.add(item, many)
				if level > 0:  # the weapon just added is the last plain one of its kind
					for i: int in range(player.inventory.all_size() - 1, -1, -1):
						var stack: ItemStack = player.inventory.get_slot(i)
						if stack != null and stack.item == item and stack.enchant == 0:
							player.inventory.set_enchant(i, level)
							break
		if a.begins_with("--shots="):
			var tour: Showcase = Showcase.new()
			tour.setup(self, a.substr(8))
			add_child(tour)


## For trying out: every look and companion in the wardrobe, and each glowing thing of the Collections in the backpack
## (unless it is there or stands somewhere already).
func _give_all_cosmetics() -> void:
	player.wardrobe.quiet = true
	for id: String in CosmeticDefinition.load_all():
		player.wardrobe.give(id)
	player.wardrobe.quiet = false
	for def: BuildPieceDefinition in BuildPieceDefinition.load_all().values():
		var stands: bool = base.pieces.any(func(rec: Dictionary) -> bool: return rec["def"] == def)
		if def.collection != "" and not stands and not player.inventory.has(def.item.id):
			player.inventory.add(def.item, 1)


## Minimap in the top-right corner (resources list below it) and the full map on M.
func _add_maps() -> void:
	explored = ExploredMap.new()
	explored.name = "Explored"
	add_child(explored)
	explored.setup(player)
	minimap = Minimap.new()
	minimap.name = "Minimap"
	$HUD.add_child(minimap)
	minimap.anchor_left = 1.0
	minimap.anchor_right = 1.0
	minimap.offset_left = -minimap.size.x - 30.0
	minimap.offset_right = -30.0
	minimap.offset_top = 18.0
	minimap.offset_bottom = 18.0 + minimap.size.y
	minimap.setup(world, player, enemies, explored)
	minimap.view.wild = wild
	minimap.view.stag = stag
	world_map = WorldMap.new()
	world_map.name = "WorldMap"
	add_child(world_map)
	world_map.setup(world, player, enemies, explored)
	world_map.view.wild = wild
	world_map.view.stag = stag
	waystone = WaystoneTravel.new()
	waystone.name = "WaystoneTravel"
	add_child(waystone)
	waystone.setup(player, world, camera)
	world_map.travel_home.connect(waystone.travel)


## Experience for what happens in the world; kills and talents that reach into it.
func _add_progress() -> void:
	var bands: Array[EnemyBands3D] = [enemies, wild, hollow, threshing, stag]
	rewards = ExperienceRewards.new()
	rewards.name = "Rewards"
	add_child(rewards)
	rewards.setup(world, player, bands)
	chests.chest_opened.connect(rewards.on_chest_opened)
	for b: EnemyBands3D in bands:
		b.enemy_died.connect(player.on_kill)
	player.stats.changed.connect(func() -> void:
		var more: float = player.stats.total(Stats.HARVEST_YIELD)
		world.harvest.bonus_yield = {"tree": more, "rock": more, "plant": player.stats.total(Stats.FORAGE_YIELD)})


func _add_windows() -> void:
	character_window = CharacterWindow.new()
	character_window.name = "CharacterWindow"
	add_child(character_window)
	character_window.setup(player)
	talent_window = TalentWindow.new()
	talent_window.name = "TalentWindow"
	add_child(talent_window)
	talent_window.setup(player)
	crafting = Crafting.new()
	crafting.name = "Crafting"
	add_child(crafting)
	crafting.setup(player.inventory, player.equipment)
	crafting.crafted.connect(rewards.on_crafted)
	crafting.crafted.connect(func(r: RecipeDefinition, times: int) -> void: loot_feed.add(r.result, r.amount * times))
	crafting_window = CraftingWindow.new()
	crafting_window.name = "CraftingWindow"
	add_child(crafting_window)
	crafting_window.setup(crafting, player)
	(player.get_node("Forager") as Forager3D).station_used.connect(func(s: CraftingStation3D) -> void: crafting_window.open_at(s.definition))
	storage_window = StorageWindow.new()
	storage_window.name = "StorageWindow"
	add_child(storage_window)
	storage_window.setup(player)
	(player.get_node("Forager") as Forager3D).store_used.connect(func(rec: Dictionary) -> void: storage_window.open_at(rec["def"], rec["store"], rec))


## Day and night, and the side quests: their people in the world, the talks, the journal (its button by the backpack) and the tracker under the minimap.
func _add_quests() -> void:
	clock = WorldClock.new()
	clock.name = "Clock"
	add_child(clock)
	clock.setup(world)
	world.harvest.today = func() -> float: return clock.day + clock.time
	world.harvest.watcher = player
	story = Story.new()
	story.name = "Story"
	add_child(story)
	story.setup(world, player, wild)
	story.base = base
	crafting.offers = story.offers
	quests = QuestWorld3D.new()
	quests.name = "Quests"
	quests.story = story
	add_child(quests)
	quests.setup(world, player, clock, null)
	quests.stag = stag
	for b: EnemyBands3D in [enemies, wild, hollow, threshing, stag]:
		b.enemy_died.connect(quests.on_enemy_died)
	crafting.crafted.connect(quests.on_crafted)
	collections = Collections.new()
	collections.name = "Collections"
	add_child(collections)
	var bands: Array[EnemyBands3D] = [enemies, wild, hollow, threshing, stag]
	collections.setup(player, world, rewards, bands)
	collections.rewarded.connect(quests._give)
	journal = QuestJournal.new()
	journal.name = "Journal"
	add_child(journal)
	journal.setup(quests.log, collections, player.wardrobe)
	journal.looks.grip = player.grip
	tips = Tips.new()
	tips.name = "Tips"
	tips.set_process(not Array(OS.get_cmdline_user_args()).any(func(a: String) -> bool: return a.begins_with("--shots=")))  # the tours of pictures without them
	add_child(tips)
	journal.hints.setup(tips)
	finds = CosmeticFinds.new()
	finds.name = "CosmeticFinds"
	add_child(finds)
	finds.setup(player.wardrobe, bands, collections)
	stall = MerchantStall.new()
	stall.name = "MerchantStall"
	add_child(stall)
	stall.setup(player.wardrobe, player.inventory)
	rounds = MerchantRounds.new()
	rounds.name = "MerchantRounds"
	add_child(rounds)
	rounds.setup(quests, player, NpcDefinition.by_id("silas"))
	shop_window = ShopWindow.new()
	shop_window.name = "ShopWindow"
	add_child(shop_window)
	shop_window.setup(stall)
	quests.trade_wanted.connect(shop_window.open_at)
	quests.craft_wanted.connect(func(n: NpcDefinition) -> void: crafting_window.open_at(n.craft()))
	companion = Companion3D.new()
	companion.name = "Companion"
	add_child(companion)
	companion.setup(player, world)
	journal.show_on_map.connect(func(q: QuestDefinition) -> void:
		var at: Vector2 = quests.where(q)
		journal.set_open(false)
		world_map.show_at(at))
	var pins: Callable = quests.pins
	minimap.view.quest_pins = pins
	world_map.view.quest_pins = pins


## Puts the saved journey back and keeps saving it.
## The small life round the player (birds, butterflies, sounds) and what happens by itself (storms, raiders, hunts, robbers).
func _add_life() -> void:
	var glints: LooseGlints = LooseGlints.new()
	glints.name = "LooseGlints"
	add_child(glints)
	glints.setup(world.harvest, player)
	life = AmbientLife.new()
	life.name = "AmbientLife"
	add_child(life)
	life.player = player
	life.setup(world)
	events = WorldEvents.new()
	events.name = "Events"
	add_child(events)
	events.setup(world, player, wild, chests, life)
	events.tell = func(title: String, words: String) -> void: announcer.announce(title, words)
	story.tell = func(title: String, words: String) -> void: announcer.announce(title, words, true)
	waystone.allowed = func() -> bool: return not story.enabled or quests.log.state("tale_chief") == "done"
	waystone.refused.connect(func() -> void: events.tell.call("The Waystone", "The old stone does not know you yet."))


## The merchant has other wares every day and comes along the roads now and then; an old journey hears once what it was given.
func _begin_trade() -> void:
	stall.open_day(clock.day)
	clock.new_day.connect(stall.open_day)
	rounds.goblins = enemies
	rounds.allowed = func() -> bool: return not story.enabled or quests.log.state("tale_stone") == "done"
	rounds.appeared.connect(func() -> void: announcer.announce("Silas Wick is on the road", "His lantern sways between the trees, not far from here"))
	if finds.caught > 0:
		announcer.announce("Your deeds have a look now", "%d looks wait in your Cosmetics (I)" % finds.caught)


func _add_saver() -> void:
	if SaveGames.slot == "":
		stations.stand_in_yard()
		return
	saver = GameSaver.new()
	saver.name = "Saver"
	add_child(saver)
	var parts: Dictionary[String, Object] = {"inventory": player.inventory, "tools": player.tools, "equipment": player.equipment,
		"progression": player.progression, "talents": player.talents, "skills": player.skills, "rewards": rewards, "chests": chests,
		"harvest": world.harvest, "goblins": enemies, "wild": wild, "hollow": hollow, "threshing": threshing, "stag": stag, "explored": explored, "building": base,
		"collections": collections, "wardrobe": player.wardrobe, "merchant": stall, "rounds": rounds, "player": player,  # (what a set gives for good comes before the player's health)
		"quests": quests, "clock": clock, "story": story, "map": world_map, "tips": tips}
	saver.setup(world, player, parts)
	var fresh: bool = SaveGames.state.is_empty()
	saver.restore(SaveGames.header, SaveGames.state)
	if story.from_before_oaths:
		quests.adopt()
	if fresh:
		world_map.kept_size = WorldMap.FIRST
	collections.catch_up(quests.log)
	finds.catch_up()
	if fresh and not OS.get_cmdline_user_args().has("--unlock-all"):
		story.begin()  # a new journey: the main story from the start
		_wake_up()
	elif fresh:
		stations.stand_in_yard()
	elif not base.knows_stations or not SaveGames.state.has("building"):  # saved when stations had their places: they stand there still, his to carry off now
		stations.stand_in_yard(story.built.keys() if story.enabled else StationDefinition.load_all().keys())
	base.knows_stations = true
	if not SaveGames.state.is_empty() and not SaveGames.state.has("explored"):
		_recall()
	SaveGames.state = {}
	var want: Callable = saver.want.unbind(1)
	player.progression.level_up.connect(want)
	player.talents.changed.connect(saver.want)
	player.skills.changed.connect(saver.want)
	player.equipment.changed.connect(saver.want)
	rewards.discovered.connect(want)
	chests.chest_opened.connect(want)
	base.changed.connect(saver.want)
	quests.changed.connect(saver.want)
	story.changed.connect(saver.want)
	collections.changed.connect(saver.want)
	player.wardrobe.changed.connect(saver.want)
	stall.changed.connect(saver.want)
	tips.changed.connect(saver.want)
	crafting.crafted.connect(want.unbind(1))
	for b: EnemyBands3D in [enemies, wild, hollow, threshing, stag]:
		b.enemy_died.connect(want)


## Night, and a broken stone in the trees: there the story begins.
func _wake_up() -> void:
	clock.time = WorldClock.DEEP
	clock.load_state(clock.save_state())
	var at: Vector2 = quests.free_spot(QuestDefinition.spot(world, "waking_stone") + Vector2(0.4, 0.8), 0.6)
	player.global_position = Vector3(at.x, world.height_at(at.x, at.y) + 0.1, at.y)
	explored.see(at)


## Building with the hammer: added last, so its clicks and keys come before the player's and the windows'.
## A journey from before the hammer gets one.
func _add_building() -> void:
	var hammer: ItemDefinition = ItemDefinition.by_id(BuildMode.HAMMER)
	if hammer != null and not player.inventory.has(hammer.id) and not story.enabled:  # in the story it is made at the Workbench
		player.inventory.add(hammer, 1)
	build_mode = BuildMode.new()
	build_mode.name = "BuildMode"
	add_child(build_mode)
	build_mode.setup(base, player, camera)
	house_view = HouseView.new()
	house_view.name = "HouseView"
	add_child(house_view)
	house_view.setup(world, player, base, build_mode)
	stand_out.houses = house_view
	build_mode.placed.connect(story.on_placed)
	build_mode.placed.connect(quests.on_built)
	build_mode.taken_down.connect(quests.on_taken_down)
	build_mode.shows = func(d: BuildPieceDefinition) -> bool: return d.station == "" or story.is_known(d.station) or build_mode.owned(d) > 0
	character_window.build_wanted.connect(build_mode.start)
	player.gatherer.build_wanted.connect(build_mode.start)
	build_menu = BuildMenu.new()
	build_menu.name = "BuildMenu"
	_place(build_menu, Control.PRESET_FULL_RECT, Rect2())
	build_menu.setup(build_mode, player)
	build_mode.toggled.connect(func(_on: bool) -> void: _settle_hud())
	_settle_hud()


## A journey from before there was mist on the map: he knows the land round all he has found.
func _recall() -> void:
	var start: Vector3 = world.spawn_point()
	explored.see(Vector2(start.x, start.z))
	for pond: Dictionary in GloamPlaces.all_ponds():
		if rewards.seen.has(pond["name"]):
			explored.see(pond["at"])
	for site: Dictionary in world.scatter.wild_sites:
		if site["found"]:
			explored.see(site["at"])
	for chest: TreasureChest3D in chests.chests:
		if chest.found:
			explored.see(chest.ground())
	for id: String in WorldPlaces.PLACES:
		if rewards.seen.has(WorldPlaces.PLACES[id]["name"]):
			explored.see(WorldPlaces.PLACES[id]["at"])


func _add_hud() -> void:
	var numbers: DamageNumbers = DamageNumbers.new()
	_place(numbers, Control.PRESET_FULL_RECT, Rect2())
	$HUD.move_child(numbers, 0)
	var bands: Array[EnemyBands3D] = [enemies, wild, hollow, threshing, stag]
	numbers.setup(player, bands)
	var bar: HBoxContainer = HBoxContainer.new()  # no panel: the skills, the slots and the experience over them
	bar.name = "Bar"
	bar.add_theme_constant_override("separation", 22)
	bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	$HUD.add_child(bar)
	skill_bar = SkillBar.new()
	bar.add_child(skill_bar)
	skill_bar.setup(player)
	var things: VBoxContainer = VBoxContainer.new()
	things.add_theme_constant_override("separation", 7)
	things.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bar.add_child(things)
	var experience: ExperienceBar = ExperienceBar.new()
	things.add_child(experience)
	experience.setup(player.progression)
	toolbar = Toolbar.new()
	things.add_child(toolbar)
	toolbar.setup(player.tools, player.inventory)
	toolbar.slot_used.connect(player.gatherer.use_slot)
	bar.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM, Control.PRESET_MODE_MINSIZE, 22)
	bar.grow_horizontal = Control.GROW_DIRECTION_BOTH
	bar.grow_vertical = Control.GROW_DIRECTION_BEGIN
	var buttons: MenuButtons = MenuButtons.new()
	_place(buttons, Control.PRESET_BOTTOM_RIGHT, Rect2(-398, -92, 374, 70))
	buttons.setup(player.progression, character_window, talent_window, world_map, journal, crafting_window)
	buttons.mark_journal(collections)
	buttons.mark_backpack(player.wardrobe)
	loot_feed = LootFeed.new()
	_place(loot_feed, Control.PRESET_BOTTOM_RIGHT, Rect2(-430, -420, 400, 300))
	loot_feed.setup(player.pickup)
	collection_toast = CollectionToast.new()
	$HUD.add_child(collection_toast)
	collection_toast.setup(collections, loot_feed)
	player.wardrobe.gained.connect(func(piece: CosmeticDefinition) -> void:
		if not shop_window.is_open:
			collection_toast.look_came(piece))
	announcer = Announcer.new()
	_place(announcer, Control.PRESET_CENTER_TOP, Rect2(-500, 150, 1000, 110))
	announcer.setup(player, rewards)
	player.inventory.enchanted.connect(func(_i: int, item: ItemDefinition, level: int) -> void:
		announcer.announce(item.named(level), "The stone's light went into it" if level < ItemDefinition.MAX_ENCHANT else "It can hold no more light"))
	stag.appeared.connect(func(_s: Enemy3D) -> void: announcer.announce("A White Stag walks the wood", "Pale light between the trees, not far from here"))
	quest_tracker = QuestTracker.new()
	$HUD.add_child(quest_tracker)
	quest_tracker.anchor_left = 1.0
	quest_tracker.anchor_right = 1.0
	quest_tracker.offset_left = -QuestTracker.WIDTH - 34.0
	quest_tracker.offset_right = -34.0
	quest_tracker.offset_top = minimap.offset_bottom + 64.0
	quest_tracker.setup(quests.log)
	quests.told.connect(func(what: String, q: QuestDefinition) -> void:
		if what == "accepted":
			announcer.announce("Quest Accepted", q.display_name)
			return
		var by_talk: String = quests.talk.npc.id if quests.talk.is_open and quests.talk.npc != null else ""
		if by_talk == "":  # handed over in a talk, the reward was seen there
			announcer.announce("Quest Complete", q.display_name, false, true)
		for next: QuestDefinition in quests.log.leads():  # the story leads on at once
			if next.befores().has(q.id):
				if next.giver != by_talk:  # (who asks for more himself says so in the same talk)
					announcer.announce("The story goes on", "%s  ·  %s" % [next.lead_line(), next.giver_place()], false, true)
				break)
	announcer.no_places = func() -> bool: return story.enabled and quests.log.state("tale_stone") != "done"  # till the first talk with Bram
	quests.log.completed.connect(func(q: QuestDefinition, _choice: String) -> void:
		if q.id == "tale_stone" and story.enabled:  # the night he woke up in is over with the wolves
			clock.break_day())
	quests.talk.opened.connect(announcer.hush.bind(true))
	quests.talk.closed.connect(announcer.hush.bind(false))
	story.taught.connect(func(ids: PackedStringArray) -> void:
		if Story.BY_HAND.has(ids[0]):  # (the quest and the tip card say it)
			return
		var names: String = ", ".join(Array(ids).map(func(id: String) -> String: return StationDefinition.load_all()[id].display_name))
		announcer.announce.call_deferred("New recipe%s: %s" % ["s" if ids.size() > 1 else "", names], Story.made_with(ids[0], ids.size() > 1)))  # after who it is from
	quests.read.connect(func(title: String, words: String) -> void: announcer.announce(title, words, true))
	clock.nightfall.connect(func() -> void: announcer.announce("Night falls", "The wood grows quiet and cold"))
	story.swore.connect(func(n: String) -> void:
		var who: NpcDefinition = NpcDefinition.by_id(n)
		(func() -> void:  # (their token is in the backpack, or they stay where they are, a moment later)
			if story.place_of(n).is_empty():  # not who stays where he stands all the time (Bram)
				announcer.announce("%s stands by you" % who.display_name, "%s has sworn to keep your camp" % who.display_name.get_slice(" ", 0))).call_deferred())
	var card: TipCard = TipCard.new()
	card.name = "TipCard"
	$HUD.add_child(card)
	card.setup(tips)
	boss_bar = BossBar.new()
	_place(boss_bar, Control.PRESET_CENTER_TOP, Rect2(-280, 34, 560, 62))
	boss_bar.setup(player)
	if saver != null:
		var mark: SaveMark = SaveMark.new()
		_place(mark, Control.PRESET_TOP_LEFT, Rect2(30, 138, 160, 40))
		saver.saved.connect(mark.glimmer)
	pause_menu = PauseMenu.new()
	pause_menu.name = "PauseMenu"
	pause_menu.saves = saver != null
	add_child(pause_menu)
	pause_menu.chosen.connect(_on_pause_chosen)
	if saver != null:
		pause_menu.toggled.connect(func(open: bool) -> void:
			if open and not pause_menu.coming_back:
				saver.take_picture())
	settings_window = SettingsWindow.new()
	settings_window.name = "Settings"
	add_child(settings_window)
	settings_window.toggled.connect(func(open: bool) -> void:
		if not open:
			pause_menu.come_back())
	hint = ControlsHint.new()
	_place(hint, Control.PRESET_BOTTOM_LEFT, Rect2(24, -380, 300, 354))
	hint.visible = false
	for window: CanvasLayer in [character_window, talent_window, world_map, crafting_window, storage_window, pause_menu, settings_window, journal, shop_window]:  # a window has the screen for itself
		window.connect("toggled", func(_open: bool) -> void: _settle_hud())
	_low_parts = [bar, buttons, hint]
	quests.talk.opened.connect(func() -> void: ($HUD as CanvasLayer).visible = false)  # only the two who talk
	quests.talk.closed.connect(func() -> void: ($HUD as CanvasLayer).visible = true)


## What of the HUD shows now: nothing low while a window is open or the shelf of the build menu stands there.
func _settle_hud() -> void:
	var free: bool = not (character_window.is_open or talent_window.is_open or world_map.is_open or crafting_window.is_open or storage_window.is_open or pause_menu.is_open or settings_window.is_open or journal.is_open or shop_window.is_open)
	var shelf: bool = build_mode != null and build_mode.active and not build_mode.single
	for part: Control in _low_parts:
		part.modulate.a = 1.0 if free and not shelf else 0.0
	if build_mode != null and build_mode.active:
		hint.modulate.a = 0.0
	quest_tracker.modulate.a = 1.0 if free else 0.0
	loot_feed.offset_top = -420.0 - (270.0 if shelf else 0.0)
	loot_feed.offset_bottom = -120.0 - (270.0 if shelf else 0.0)
	collection_toast.foot = BuildMenu.TALL if shelf else 0.0
	if build_menu != null:
		build_menu.modulate.a = 1.0 if free else 0.0


## Adds to the HUD, `at` measured from the preset's anchor.
func _place(node: Control, preset: Control.LayoutPreset, at: Rect2) -> void:
	$HUD.add_child(node)
	node.set_anchors_and_offsets_preset(preset)
	if at.size != Vector2.ZERO:
		node.offset_left = at.position.x
		node.offset_top = at.position.y
		node.offset_right = at.end.x
		node.offset_bottom = at.end.y


func _on_pause_chosen(id: StringName) -> void:
	if id == &"resume":
		return
	if id == &"settings":
		settings_window.set_open(true)
		return
	await pause_menu.darken()
	if saver != null:
		saver.save(true)
	if id == &"quit":
		get_tree().quit()
		return
	get_tree().paused = false
	get_tree().change_scene_to_file(TitleScreen.SCENE)


func _on_boss_over(won: bool, den: GuardianHollow3D) -> void:
	camera.extra = 0.0
	camera.also = null
	if won:
		if den == threshing:
			announcer.announce("The Hollow Reeve has fallen", "The Gloamfields may rest")
		else:
			announcer.announce("The Guardian has fallen", "The Ancient Grove lies open")


func _on_player_fell() -> void:
	_fallen.visible = true
	_fallen.modulate.a = 0.0
	var tw: Tween = create_tween()
	tw.tween_property(_fallen, "modulate:a", 1.0, 0.8)
	await get_tree().create_timer(revive_delay).timeout
	_fallen.visible = false
	player.revive(world.spawn_point())
	if saver != null:
		saver.want()
	camera.snap()
