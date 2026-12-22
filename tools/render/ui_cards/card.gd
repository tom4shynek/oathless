extends RefCounted
## What all the proposals of ui_cards/ share: the panel, the live 3D pictures, slots and small signs.

const GOLD: Color = UiStyle.SELECTED_BORDER
const BLUE: Color = MapView.STORY_BLUE
const INK: Color = BookPage.INK_DARK
const DIM: Color = UiStyle.TEXT_DIM
const KIND_OF: Dictionary = {"weapon": "Gear", "tool": "Gear", "equipment": "Gear", "ammo": "Gear", "food": "Food & potions", "potion": "Food & potions"}
const PAGES: PackedStringArray = ["Character", "Skills", "Crafting", "Journal", "Map"]

var s: Showcase
var layer: CanvasLayer
var book: BookPage
var W: float = 1640.0
var H: float = 940.0


## name -> function that draws it.
func variants() -> Dictionary:
	return {}


func shoot(id: String, paint: Callable) -> void:
	layer = CanvasLayer.new()
	layer.layer = 80
	s.main.add_child(layer)
	await paint.call()
	await ShowcaseJournal._wait(s, 0.9)
	await s._save(id)
	layer.queue_free()
	hud(true)
	await ShowcaseJournal._wait(s, 0.1)


## The dark panel in the middle of the screen, `book` on it.
func open(w: float = 1640.0, h: float = 940.0, dim: float = 0.62) -> void:
	W = w
	H = h
	var d: ColorRect = ColorRect.new()
	d.color = Color(0, 0, 0, dim)
	d.size = Vector2(1920, 1080)
	layer.add_child(d)
	var panel: WoodPanel = WoodPanel.make(0)
	panel.custom_minimum_size = Vector2(W, H)
	panel.position = (Vector2(1920, 1080) - Vector2(W, H)) * 0.5
	layer.add_child(panel)
	book = BookPage.new()
	book.custom_minimum_size = Vector2(W, H)
	panel.add_child(book)


## The whole screen without a panel.
func open_whole(ground: Color = Color(0, 0, 0, 0)) -> void:
	W = 1920.0
	H = 1080.0
	book = BookPage.new()
	book.size = Vector2(W, H)
	layer.add_child(book)
	if ground.a > 0.0:
		var c: ColorRect = ColorRect.new()
		c.color = ground
		c.size = book.size
		c.show_behind_parent = true
		book.add_child(c)


## A part above everything painted so far (also above the 3D pictures).
func over(rect: Rect2, brush: Callable, clipped: bool = true) -> BookPage:
	return book.leaf(rect, brush, clipped)


# ---------------------------------------------------------------- 3D pictures

## A little world of its own in `rect` with `what` in it; look(from, to), fov.
func stage(rect: Rect2, what: Node3D, from: Vector3, to: Vector3, fov: float = 24.0, light: Color = Color("#ffdcae")) -> SubViewportContainer:
	var box: SubViewportContainer = SubViewportContainer.new()
	box.stretch = true
	box.position = rect.position
	box.size = rect.size
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	book.add_child(box)
	var view: SubViewport = SubViewport.new()
	view.own_world_3d = true
	view.transparent_bg = true
	view.msaa_3d = Viewport.MSAA_4X
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	box.add_child(view)
	var env: Environment = Environment.new()
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.62, 0.66, 0.74)
	env.ambient_light_energy = 0.6
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	var we: WorldEnvironment = WorldEnvironment.new()
	we.environment = env
	view.add_child(we)
	for l: Array in [[Vector3(-32, 34, 0), light, 2.5], [Vector3(-18, -150, 0), Color("#ffb766"), 2.0], [Vector3(-10, -60, 0), Color("#8fb6ff"), 0.6]]:
		var sun: DirectionalLight3D = DirectionalLight3D.new()
		sun.rotation_degrees = l[0]
		sun.light_color = l[1]
		sun.light_energy = l[2]
		sun.shadow_enabled = l[2] > 2.2
		sun.directional_shadow_max_distance = 14.0
		view.add_child(sun)
	view.add_child(what)
	var cam: Camera3D = Camera3D.new()
	cam.fov = fov
	view.add_child(cam)
	cam.look_at_from_position(from, to)
	return box


## A thing that fills `rect`, turned by yaw, pitch, roll (degrees).
func model(rect: Rect2, path: String, turn: Vector3 = Vector3(20, 12, 0), fill: float = 0.9, change: Callable = Callable()) -> void:
	var it: Node3D = (load(path) as PackedScene).instantiate()
	if change.is_valid():
		change.call(it)
	var pivot: Node3D = Node3D.new()
	pivot.add_child(it)
	pivot.basis = Basis(Vector3.RIGHT, deg_to_rad(turn.y)) * Basis(Vector3.BACK, deg_to_rad(turn.z)) * Basis(Vector3.UP, deg_to_rad(turn.x))
	var lo: Vector3 = Vector3.INF
	var hi: Vector3 = -Vector3.INF
	for m: MeshInstance3D in it.find_children("*", "MeshInstance3D", true, false):
		var t: Transform3D = m.transform
		var up: Node = m.get_parent()
		while up is Node3D and up != pivot:
			t = (up as Node3D).transform * t
			up = up.get_parent()
		var box: AABB = m.mesh.get_aabb()
		for k: int in 8:
			var c: Vector3 = pivot.basis * (t * box.get_endpoint(k))
			lo = lo.min(c)
			hi = hi.max(c)
	pivot.position = -(lo + hi) * 0.5
	var need: float = maxf(hi.y - lo.y, (hi.x - lo.x) * rect.size.y / rect.size.x) / fill
	var fov: float = 14.0
	var away: float = need * 0.5 / tan(deg_to_rad(fov * 0.5)) + (hi.z - lo.z) * 0.5
	stage(rect, pivot, Vector3(0, 0, away), Vector3.ZERO, fov)


func arm(rect: Rect2, id: String, turn: Vector3 = Vector3(12, 6, -52), fill: float = 0.94) -> void:
	model(rect, ItemDefinition.by_id(id).weapon.model_3d, turn, fill)


## The player as dressed now, standing.
func hero(rect: Rect2, from: Vector3 = Vector3(0.0, 1.25, 5.3), to: Vector3 = Vector3(0.0, 0.98, 0.0), turn: float = -0.3) -> void:
	var h: HeroPreview = HeroPreview.new()
	h.position = rect.position
	h.size = rect.size
	book.add_child(h)
	h.setup(s.player)
	h.set_live(true)
	h._pivot.rotation.y = turn
	h._camera.look_at_from_position(from, to)


## A figure on the hero's skeleton, breathing.
func person(path: String, clip: String = "idle") -> Node3D:
	var p: Node3D = (load(path) as PackedScene).instantiate()
	var moves: AnimationPlayer = p.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if moves != null and moves.has_animation(clip):
		moves.ready.connect(func() -> void:
			moves.play(clip)
			moves.seek(0.4, true), CONNECT_ONE_SHOT)
	return p


# ---------------------------------------------------------------- brushes

func ground(p: BookPage, rect: Rect2, place: String, tint: Color = Color(0.5, 0.47, 0.42), soft: bool = true) -> void:
	p.draw_rect(rect, INK)
	p.photo(BookPage.soft(place) if soft else BookPage.place(place), rect, tint)


func frame(p: BookPage, rect: Rect2, c: Color = Color(0.95, 0.84, 0.6, 0.22)) -> void:
	p.draw_rect(rect, c, false, 1.0)


func cap(p: BookPage, words: String, at: Vector2, color: Color = DIM, align: int = 0) -> void:
	p.say(words.to_upper(), at, 13, color, false, align)


## The book's own pages along its upper edge.
func ribbon(p: BookPage, on: String) -> void:
	var w: float = 128.0
	var x: float = W - 36 - PAGES.size() * w
	for i: int in PAGES.size():
		var r: Rect2 = Rect2(x + i * w, 22, w - 8, 34)
		var here: bool = PAGES[i] == on
		if here:
			p.plate(r, Color(0.36, 0.28, 0.16, 0.98), Color(GOLD, 0.55))
		p.say(PAGES[i], r.get_center() + Vector2(0, 6), 18, UiStyle.TITLE if here else DIM, true, 1)


func chips(p: BookPage, at: Vector2, words: PackedStringArray, on: int, h: float = 32.0, pad: float = 26.0) -> float:
	var x: float = at.x
	for i: int in words.size():
		var w: float = MapView.map_font().get_string_size(words[i], HORIZONTAL_ALIGNMENT_LEFT, -1, 17).x + pad
		var r: Rect2 = Rect2(x, at.y, w, h)
		p.plate(r, Color(0.36, 0.28, 0.16, 0.98) if i == on else Color(0.14, 0.115, 0.09, 0.88), Color(GOLD, 0.6) if i == on else Color(0.95, 0.84, 0.6, 0.18))
		p.say(words[i], r.get_center() + Vector2(0, 6), 17, UiStyle.TITLE if i == on else UiStyle.TEXT, true, 1)
		x += w + pad * 0.3
	return x


func edge(item: ItemDefinition, a: float = 0.7) -> Color:
	return Color(UiStyle.RARITY[clampi(item.rarity, 0, 3)], a if item.rarity > 0 else 0.26)


## An item in its slot, in the colour of its rarity.
func cell(p: BookPage, r: Rect2, item: ItemDefinition, count: int = 1, on: bool = false) -> void:
	if item == null:
		p.plate(r, Color(0.05, 0.042, 0.033, 0.55), Color(1, 1, 1, 0.06))
		return
	if on:
		p.glow(r.get_center(), r.size.x * 0.95, Color(GOLD, 0.4))
	var rare: Color = UiStyle.RARITY[clampi(item.rarity, 0, 3)]
	p.plate(r, UiStyle.SLOT_FULL_BG, GOLD if on else edge(item))
	p.glow(r.get_center(), r.size.x * 0.5, Color(rare, 0.42 if item.rarity > 0 else 0.22))
	p.thing(BookPage.icon(item.id), r.get_center(), r.size.x - 10.0)
	if count > 1:
		p.say(str(count), r.end - Vector2(6, 7), 15, UiStyle.TEXT, false, 2)


func bag() -> Array[ItemStack]:
	var out: Array[ItemStack] = []
	for i: int in s.player.inventory.size():
		var stack: ItemStack = s.player.inventory.get_slot(i)
		if stack != null:
			out.append(stack)
	return out


## What is in the backpack by kind, in the order Gear, Food & potions, Materials.
func by_kind() -> Dictionary:
	var out: Dictionary = {"Gear": [], "Food & potions": [], "Materials": []}
	for stack: ItemStack in bag():
		out[KIND_OF.get(stack.item.category, "Materials")].append(stack)
	for k: String in out:
		out[k].sort_custom(func(a: ItemStack, b: ItemStack) -> bool: return a.item.rarity > b.item.rarity)
	return out


func xp(p: BookPage, r: Rect2) -> void:
	var g: Progression = s.player.progression
	p.bar(r, float(g.experience) / maxf(g.needed(), 1.0), UiStyle.ENCHANT)


## [name, value, how full its bar is]
func numbers() -> Array:
	var pl: Player3D = s.player
	var w: WeaponDefinition = pl.tools.selected_item().weapon
	return [["Health", str(pl.health.max_health), 0.62], ["Damage", "%.1f" % (w.damage_3d * pl.stats.weapon_power(w)), 0.74],
		["Defense", "-%d%%" % roundi(pl.stats.damage_reduction() * 100.0), pl.stats.damage_reduction()], ["Blows / s", "%.1f" % (pl.prowess.pace(w) / w.swing_time_3d), 0.5],
		["Critical", "%d%%" % roundi(pl.stats.total(Stats.CRIT) * 100.0), 0.2 + pl.stats.total(Stats.CRIT)], ["Movement", "%.1f m/s" % pl.speed(), 0.55]]


func worn(place: String) -> ItemDefinition:
	return s.player.equipment.get_item(place)


## The best line about a thing: "+8 defense".
func fact(item: ItemDefinition) -> String:
	var all: Array[Array] = ItemFacts.of(item)
	return String(all[0][0]).strip_edges() if not all.is_empty() else ""


func toolbar(p: BookPage, at: Vector2, side: float = 60.0, gap: float = 8.0) -> void:
	var slots: Array = s.player.tools.slots
	for i: int in 10:
		var item: ItemDefinition = slots[i] if i < slots.size() else null
		var r: Rect2 = Rect2(at + Vector2(i * (side + gap), 0), Vector2(side, side))
		cell(p, r, item, 1, item != null and item == s.player.tools.selected_item())
		UiStyle.draw_key(p, r.position + Vector2(9, 9), str((i + 1) % 10), 9.0)


## The hero dressed in a whole set with a weapon in hand, for pictures of what one could become.
func figure(set_id: String, weapon: String) -> Node3D:
	var h: Node3D = person(HeroPreview.MODEL)
	h.ready.connect(func() -> void:
		var ids: PackedStringArray = []
		for piece: String in HeroOutfit.SETS[set_id]:
			ids.append("%s_%s" % [set_id, piece])
		HeroOutfit.dress(h, ids)
		var w: WeaponDefinition = ItemDefinition.by_id(weapon).weapon
		HeroOutfit.take_bow(h, w.is_bow())
		var bone: BoneAttachment3D = BoneAttachment3D.new()
		h.find_child("Skeleton3D", true, false).add_child(bone)
		bone.bone_name = Player3D.BOW_BONE if w.is_bow() else Player3D.HAND_BONE
		var it: Node3D = (load(w.model_3d) as PackedScene).instantiate()
		it.transform = HeroOutfit.bow_grip(h) if w.is_bow() else s.player.grip
		bone.add_child(it), CONNECT_ONE_SHOT)
	return h


## The painted map in `rect` (of the book), `wide` metres across, round `at`.
func chart(rect: Rect2, at: Vector2, wide: float, tint: Color = Color(0.86, 0.83, 0.78)) -> MapView:
	var view: MapView = MapView.new()
	view.follow = false
	view.show_labels = true
	view.icon_scale = 1.2
	view.position = rect.position
	view.size = rect.size
	view.clip_contents = true
	book.add_child(view)
	view.setup(s.world, s.player, s.main.enemies, s.main.explored)
	MapLook.apply(view, MapLook.DEFAULT)
	view.look = view.look.duplicate()
	view.look["minor_at"] = 0.0
	view.modulate = tint
	view.quest_pins = s.main.world_map.view.quest_pins
	view.view_size = wide
	var half: Vector2 = rect.size / minf(rect.size.x, rect.size.y) * wide * 0.5  # never past the edge of the world
	view.view_center = Vector2(clampf(at.x, minf(-ForestTerrain.WIDE + half.x, 0.0), maxf(ForestTerrain.WIDE - half.x, 0.0)), clampf(at.y, -ForestTerrain.TOP + half.y, ForestTerrain.BOTTOM - half.y))
	return view


## Only the world behind the window: no health, minimap or action bar.
func hud(on: bool) -> void:
	(s.main.get_node("HUD") as CanvasLayer).visible = on
