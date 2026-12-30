class_name MapView
extends Control
## A window onto the painted world map (assets/shaders/ui/world_map.gdshader)
## with markers on top: the player's arrow, goblin camps (red, grey once
## cleared), the goblin encampment's banner, homesteads and ruins, chests found but not opened – and, with
## `show_labels`, their names in a map hand. Used round (the minimap) and
## square (the full map). What the player has not seen (ExploredMap) lies in mist,
## without marks. Reads the world; changes nothing.

## The White Stag is shown on the maps while this near the player.
const STAG_SENSED: float = 90.0
const SHADER: Shader = preload("res://assets/shaders/ui/world_map.gdshader")
const MIST: Shader = preload("res://assets/shaders/ui/map_mist.gdshader")
const INK: Color = Color(0.2, 0.14, 0.09)
const BONE: Color = Color(0.95, 0.9, 0.78)
const GOLD: Color = Color(1.0, 0.82, 0.38)
const BLOOD: Color = Color(0.62, 0.13, 0.08)
## Names of the small things show when the map is zoomed in to this many metres.
const CLOSE_UP: float = 288.0
const PLACES: Dictionary = {
	"homestead": ["Old Homestead", "house"],
	"farm": ["Hollow Farm", "house"],
	"lake_cabin": ["Lake Cabin", "house"],
	"trapper_cabin": ["Trapper's Cabin", "house"],
	"south_farm": ["Southern Farm", "house"],
	"ruins": ["Plateau Ruins", "ruin"],
	"stone_ring": ["Ring of Stones", "ring"],
}

## World point (x, z) in the middle of the view, and metres across its shorter side.
var view_center: Vector2 = Vector2.ZERO
var view_size: float = ForestTerrain.DEEP
## Round view (minimap): markers outside the circle are hidden, the encampment
## sticks to the rim as a pointer.
var circle: bool = false
var show_labels: bool = false
## Follow the player each frame.
var follow: bool = true
## Marker scale (the minimap's are smaller).
var icon_scale: float = 1.0

var world: ForestWorld
var player: Player3D
var camps: EnemyCamps3D
## The wild bands: who keeps the camps and ruins in the woods (their badges, grey once cleared).
var wild: WildSpawns3D
## The White Stag: shown while it is near (STAG_SENSED), even in the mist.
var stag: SpiritStag3D
## Null = everything is known.
var explored: ExploredMap
## The full map lights the Waystone's sign while the mouse is on it (a click there takes you home).
var way_hover: bool = false
## How far round a quest's goal its gold zone reaches (m).
const GOAL_ZONE: float = 40.0
## The full map tells what is under the mouse (tip_at): a dark card with a gold rule (name, what it is, state, how far).
var tips: bool = false
## Where the mouse is over the map (-1 = not over it).
var tip_at: Vector2 = Vector2(-1, -1)
## What can be hovered this frame: [local point, radius, title, what it is, more (state), world point].
var _hits: Array = []
## Quest marks (optional): func() -> Array of [world Vector2, kind, title, line] – kind offer (gold !), ready (gold ?), goal (a gold ring
## where a step is to be done), person (the quest's number on a pin: go to this one), waiting (pale ?). Drawn above the places, with a pointer on the minimap's rim for a goal outside it.
var quest_pins: Callable
## The main story's blue (the sign over a head is QuestMarker3D.BLUE_*).
const STORY_BLUE: Color = Color(0.4, 0.68, 1.0)

## The look (MapLook.LOOKS entry): when the small things show, label inks.
var look: Dictionary = {}
## How the icons are drawn (MapLook): seal, seal_small, glyph, pin, light, dot; and their inks.
static var icons: String = "seal"
static var ink: Color = INK
static var halo: Color = Color(0.93, 0.88, 0.74, 0.85)
static var danger: Color = BLOOD

## Where labels already stand this frame (the calmer looks skip a name that would overlap one).
var _taken: Array[Rect2] = []
## The labels of this frame, drawn last, bigger names first: [p, text, size, colour].
var _names: Array = []
var _paper: ColorRect
var _marks: Control
var _mat: ShaderMaterial
var _mist: ShaderMaterial
static var _font: SystemFont


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	clip_contents = not circle
	_mat = ShaderMaterial.new()
	_mat.shader = SHADER
	_paper = ColorRect.new()
	_paper.material = _mat
	_paper.set_anchors_preset(Control.PRESET_FULL_RECT)
	_paper.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_paper)
	_marks = Control.new()
	_marks.set_anchors_preset(Control.PRESET_FULL_RECT)
	_marks.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_marks.draw.connect(_draw_marks)
	add_child(_marks)


func setup(p_world: ForestWorld, p_player: Player3D, p_camps: EnemyCamps3D, p_explored: ExploredMap = null) -> void:
	world = p_world
	player = p_player
	camps = p_camps
	world.map_data().apply(_mat)
	_mat.set_shader_parameter("circle", circle)
	explored = p_explored
	if explored != null and _mist == null:
		_mist = ShaderMaterial.new()
		_mist.shader = MIST
		_mist.set_shader_parameter("near_tex", explored.texture)
		_mist.set_shader_parameter("world_from", Vector2(-ForestTerrain.WIDE, -ForestTerrain.TOP))
		_mist.set_shader_parameter("world_span", Vector2(ForestTerrain.EAST + ForestTerrain.WIDE, ForestTerrain.DEEP))
		_mist.set_shader_parameter("sees", ExploredMap.SEES)
		_mist.set_shader_parameter("circle", circle)
		var over: ColorRect = ColorRect.new()
		over.material = _mist
		over.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		over.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(over)
		move_child(over, _marks.get_index())


## The shader's own value of every look uniform, to go back to before another look is put on.
func reset_paint() -> void:
	for u: Dictionary in SHADER.get_shader_uniform_list():
		var n: String = u["name"]
		if n.begins_with("c_") or n.begins_with("sign_") or n in ["paper", "ink", "tree_mode", "tree_amt", "shade", "contour_amt", "grid_amt", "cliff_amt",
				"hatch_hills", "sepia", "saturation", "grain_amt", "vignette", "veins"]:
			_mat.set_shader_parameter(n, RenderingServer.shader_get_parameter_default(SHADER.get_rid(), n))


func paint(uniform: String, value: Variant) -> void:
	_mat.set_shader_parameter(uniform, value)


func mist_colours(pair: Array) -> void:
	if _mist != null:
		_mist.set_shader_parameter("mist_dark", pair[0])
		_mist.set_shader_parameter("mist_light", pair[1])


## Metres across the view below which small things (camps, lairs, chests) show, and the finds.
func _minor_shows() -> bool:
	return view_size < float(look.get("minor_at", 99999.0)) or circle


func _finds_show() -> bool:
	return view_size < float(look.get("finds_at", 99999.0)) or circle


## A serif face for place names (the OS's book fonts; Godot's default if none).
static func map_font() -> Font:
	if _font == null:
		_font = SystemFont.new()
		_font.font_names = PackedStringArray(["Palatino", "Book Antiqua", "Georgia", "Times New Roman", "serif"])
		_font.font_italic = true
		_font.font_weight = 600
	return _font


func world_to_local(w: Vector2) -> Vector2:
	var s: float = minf(size.x, size.y)
	return (w - view_center) / view_size * s + size * 0.5


func local_to_world(p: Vector2) -> Vector2:
	var s: float = minf(size.x, size.y)
	return (p - size * 0.5) / s * view_size + view_center


func _process(_delta: float) -> void:
	if world == null or not is_visible_in_tree():
		return
	if follow and player != null and is_instance_valid(player):
		view_center = Vector2(player.global_position.x, player.global_position.z)
	for mat: ShaderMaterial in [_mat, _mist]:
		if mat != null:
			mat.set_shader_parameter("view_center", view_center)
			mat.set_shader_parameter("view_size", view_size)
			mat.set_shader_parameter("rect_size", size)
	_mat.set_shader_parameter("grid", 20.0 if view_size > 90.0 else 10.0)
	_marks.queue_redraw()


# ---------------------------------------------------------------- markers

func _draw_marks() -> void:
	if world == null:
		return
	_taken.clear()
	_names.clear()
	_hits.clear()
	var k: float = icon_scale
	var sites: Dictionary = world.scatter.sites
	_draw_brooks()
	for mark: Dictionary in WorldPlaces.LANDMARKS:  # seen from far: known as soon as it has been seen
		var lp: Vector2 = world_to_local(mark["at"])
		if _known(mark["at"]) and _visible(lp, 10.0):
			landmark_icon(_marks, lp, k)
			_hit(lp, 12.0 * k, mark["name"], "Landmark – seen from far away", "", mark["at"])
			if show_labels:
				_label(lp + Vector2(0, 17 * k), mark["name"], 15, Color(0.22, 0.16, 0.09))
	for key: String in PLACES:
		if sites.has(key):
			var p: Vector2 = world_to_local(sites[key])
			if _visible(p, 10.0):
				var spec: Array = PLACES[key]
				_place_icon(p, spec[1], k)
				_hit(p, 12.0 * k, spec[0], "Homestead – your home" if key == "homestead" else ("Old ruins on the plateau" if spec[1] == "ruin" else ("Standing stones" if spec[1] == "ring" else "A farm, people live here")), "", sites[key])
				if show_labels and _minor_shows():
					_label(p + Vector2(0, 16 * k), spec[0], 15, Color(0.25, 0.18, 0.1))
	if sites.has("waystone"):  # home, always known
		var wp: Vector2 = world_to_local(sites["waystone"])
		if _visible(wp, 12.0):
			waystone_icon(_marks, wp, k, way_hover)
			_hit(wp, 16.0 * k, "Waystone", "Click to travel home", "", sites["waystone"])
			if way_hover and not tips:
				_label(wp + Vector2(0, 21 * k), "Waystone – click to travel home", 16, Color(0.1, 0.22, 0.4))
	for id: String in WorldPlaces.PLACES:
		var place: Dictionary = WorldPlaces.PLACES[id]
		var p: Vector2 = world_to_local(place["at"])
		if _visible(p, 12.0):
			place_icon(_marks, p, place["icon"], k)
			_hit(p, 15.0 * k, place["name"], PLACE_WORDS.get(place["icon"], "A place of note"), "", place["at"], float(place["radius"]) * 1.5)
			if show_labels:
				_label(p + Vector2(0, 22 * k), place["name"], 16, Color(0.36, 0.1, 0.05))
	if camps != null and _minor_shows():
		for i: int in camps.camps.size():
			if camps.stronghold_camps.has(i):
				continue
			var p: Vector2 = world_to_local(camps.camps[i])
			if _visible(p, 8.0):
				camp_icon(_marks, p, camps.alive_in(i) > 0, k)
				var left: int = camps.alive_in(i)
				_hit(p, 10.0 * k, "Goblin camp", "Goblins keep it", "%d goblins" % left if left > 0 else "Cleared", camps.camps[i], 8.0)
	if sites.has("encampment"):
		var c: Vector2 = sites["encampment"]
		var p: Vector2 = world_to_local(c)
		var alive: int = 0
		if camps != null:
			for i: int in camps.stronghold_camps:
				alive += camps.alive_in(i)
		if _visible(p, 14.0):
			encampment_icon(_marks, p, alive > 0, k * 1.15)
			_hit(p, 16.0 * k, "Goblin Encampment", "The goblins' stronghold – go strong", "%d goblins" % alive if alive > 0 else "Cleared", c, 30.0)
			if show_labels:
				_label(p + Vector2(0, 24 * k), "Goblin Encampment", 17, Color(0.45, 0.08, 0.04))
				_label(p + Vector2(0, 42 * k), "%d goblins" % alive if alive > 0 else "cleared", 13, Color(0.3, 0.2, 0.12))
		elif circle and _known(c):  # a pointer on the rim towards it, once he has been there
			var dir: Vector2 = (p - size * 0.5).normalized()
			var rim: Vector2 = size * 0.5 + dir * (minf(size.x, size.y) * 0.5 - 13.0)
			_pointer(rim, dir, BLOOD if alive > 0 else Color(0.4, 0.38, 0.34))
	for site: Dictionary in world.scatter.wild_sites:  # held camps and ruins: a badge of who keeps them, once that land is known
		var kind: String = keeper(site) if site.get("grown", false) else ""
		if kind == "" or not _minor_shows():
			continue
		var p: Vector2 = world_to_local(site["at"])
		if _visible(p, 8.0):
			var alive: bool = wild == null or wild.alive_in(site.get("band_index", -1)) > 0
			keep_icon(_marks, p, kind, alive, k * 0.9)
			_hit(p, 10.0 * k, site["name"] if site["name"] != "" else "A held place", KEEPER_WORDS.get(kind, "Something lives here"), "Danger" if alive else "Cleared", site["at"], 8.0)
			if show_labels and view_size < _small_names() and site["name"] != "":
				_label(p + Vector2(0, 15 * k), site["name"], 13, Color(0.36, 0.1, 0.05, 0.9))
	for site: Dictionary in world.scatter.wild_sites:  # other finds in the woods, once the player was there
		if not _finds_show() or not site["found"] or site["name"] == "" or site["band"] == WildSiteLayouts.GOBLINS or site.get("grown", false) and keeper(site) != "":
			continue
		var p: Vector2 = world_to_local(site["at"])
		if _visible(p, 6.0):
			find_icon(_marks, p, k)
			_hit(p, 8.0 * k, site["name"], "Found in the woods", "", site["at"])
			if show_labels and view_size < _small_names():
				_label(p + Vector2(0, 14 * k), site["name"], 13, Color(0.25, 0.18, 0.1, 0.9))
	for n: Node in get_tree().get_nodes_in_group(TreasureChest3D.GROUP):
		var chest: TreasureChest3D = n as TreasureChest3D
		var p: Vector2 = world_to_local(chest.ground())
		if chest.found and not chest.is_open and _minor_shows() and _visible(p, 8.0):
			chest_icon(_marks, p, k)
			_hit(p, 9.0 * k, "Chest", "You found it – not opened yet", "", chest.ground())
	if show_labels:
		for pond: Dictionary in GloamPlaces.all_ponds():
			if _known(pond["at"]) and _minor_shows():
				_label(world_to_local(pond["at"]), pond["name"], 15, Color(0.12, 0.25, 0.3))
		if view_size < _small_names():  # the small names once zoomed in
			for o: Vector3 in ForestTerrain.MEADOWS:
				if _known(Vector2(o.x, o.y)):
					_label(world_to_local(Vector2(o.x, o.y)), "Meadow", 14, Color(0.38, 0.33, 0.14, 0.85))
	if quest_pins.is_valid():
		_coins.clear()
		_rims.clear()
		var all_pins: Array = quest_pins.call()
		var layers: Array = [[], [], [], [], []]  # the goals' zones under everything, small marks, people on top; the main story's over the others
		for pin: Array in all_pins:
			var blue: int = 1 if pin.size() > 5 and pin[5] else 0
			layers[blue if pin[1] == "goal" else (3 + blue if pin[1] == "person" else 2)].append(pin)
		for pin: Array in layers[0] + layers[1] + layers[2] + layers[3] + layers[4]:
			var qp: Vector2 = world_to_local(pin[0])
			var title: String = pin[2] if pin.size() > 2 else ""
			var words: String = pin[3] if pin.size() > 3 else ""
			var story: bool = pin.size() > 5 and pin[5]
			if pin[1] == "goal" and not circle:
				_goal(qp, pin[4] if pin.size() > 4 else 0, k, story)
				_hit(qp, 14.0 * k, title, "Quest goal", words, pin[0])
			elif pin[1] == "person" and (not circle or _in_view(qp, 10.0)):
				_person(qp, pin[4], k, story)
				_hit(qp - Vector2(0, 14.0 * k), 14.0 * k, title, "Main story" if story else "Quest", words, pin[0])
			elif _visible(qp, 10.0) or (pin[1] in ["goal", "step", "trade"] and _in_view(qp, 10.0)):
				var qk: float = k
				if look.get("tidy", false):
					qk *= 0.62 if not _minor_shows() else 0.78
				quest_icon(_marks, qp, pin[1], qk, story)
				_hit(qp, 11.0 * k, title, ("Main story – " if story else "") + ("Quest goal" if pin[1] in ["goal", "step"] else ("To hunt" if pin[1] == "hunt" else "Merchant" if pin[1] == "trade" else "Quest")), words, pin[0])
			elif circle and pin[1] in ["goal", "person"]:
				_rim_pointer((qp - size * 0.5).angle(), story)
	var white: Enemy3D = stag.stag() if stag != null else null
	if white != null and player != null and is_instance_valid(player) and white.ground().distance_to(Vector2(player.global_position.x, player.global_position.z)) < STAG_SENSED:
		var sp: Vector2 = world_to_local(white.ground())
		if Rect2(Vector2.ZERO, size).grow(-6.0).has_point(sp) and (not circle or sp.distance_to(size * 0.5) < size.x * 0.5 - 6.0):
			stag_icon(_marks, sp, k * 1.4)
	_draw_names()
	if player != null and is_instance_valid(player):
		var me: Vector2 = world_to_local(Vector2(player.global_position.x, player.global_position.z))
		player_icon(_marks, me, player.facing(), k)
		_hit(me, 12.0 * k, "You", world.place_name(player.global_position.x, player.global_position.z), "", Vector2(player.global_position.x, player.global_position.z), 0.01)
	if tips and tip_at.x >= 0.0:
		_draw_tip()


const PLACE_WORDS: Dictionary = {
	"wolf": "Wolves' land – they hunt in packs", "bear": "Bears' land – slow, but they hit hard", "cave": "A cave – spiders in the dark",
	"ruin": "Ancient ruins – the dead walk here", "shrine": "A corrupted shrine", "bandit": "Bandits' camp", "battle": "An old battlefield – restless dead",
	"witch": "Witches' hollow", "hamlet": "Robbers' hamlet", "serpent": "Serpent Stones", "blight": "The Corrupted Forest – treants",
	"guardian": "The Guardian's Hollow – the boss", "grove": "The Ancient Grove – its great chest", "mine": "A mine – ore to dig, and those who hold it",
	"farm": "An abandoned farm – the hexed still work it", "pumpkin": "A pumpkin field – mind the lanterns", "mill": "A mill – somebody still grinds there", "kirk": "A kirk and its graves – the dead walk here",
	"scarecrow": "Scarecrows – not all of them are straw", "hexed": "The camp of the hexed", "bull": "Bulls grown through with bramble", "howe": "An old barrow", "reeve": "The Threshing Floor – the Hollow Reeve"}
const KEEPER_WORDS: Dictionary = {
	"bandit": "Held by bandits", "dead": "The dead walk here", "spider": "Giant spiders", "slime": "Slimes", "treant": "Treants",
	"goblin": "Goblins", "beast": "Wild beasts", "hexed": "The hexed", "witch": "Hedge witches", "straw": "Walking straw"}


## Something under the mouse can tell about itself (tips).
## `levels` > 0: the tooltip also says how strong what lives within that many metres of `at` is (WorldLevels).
func _hit(p: Vector2, r: float, title: String, what: String, more: String, at: Vector2, levels: float = 0.0) -> void:
	if tips and title != "":
		_hits.append([p, r, title, what, more, at, levels])


## Where the goals' numbers stand in this drawing.
var _coins: Array[Vector2] = []


## A tracked quest's goal: a soft gold wash over where it is to be done, a fine bright rim under a glow and in its
## middle the quest's number (as in the QuestTracker); off the map, a pointer on its edge with the number.
func _goal(p: Vector2, number: int, k: float, story: bool = false) -> void:
	if not _in_view(p, 10.0):
		_edge_pointer(p, number, story)
		return
	var beat: float = 0.5 + 0.5 * sin(Time.get_ticks_msec() / 1000.0 * 2.2)
	var r: float = maxf(GOAL_ZONE * minf(size.x, size.y) / view_size, 22.0 * k)
	var wash: Color = Color(0.3, 0.58, 1.0) if story else Color(1.0, 0.78, 0.32)
	_marks.draw_circle(p, r, Color(wash, 0.22 + 0.05 * beat))
	_marks.draw_arc(p, r + 1.5, 0, TAU, 64, Color(wash, 0.25), 6.0, true)
	_marks.draw_arc(p, r, 0, TAU, 64, Color(0.75, 0.88, 1.0) if story else Color(1.0, 0.9, 0.6), 1.2, true)
	var coin: float = 12.0 * maxf(k, 1.0)
	quest_badge(_marks, _free_spot(p, coin), number, coin, story)


## A tracked quest that leads to one person: no zone, only its number on a coin whose tip stands where they are.
func _person(p: Vector2, number: int, k: float, story: bool) -> void:
	if not _in_view(p, 10.0):
		_edge_pointer(p, number, story)
		return
	var coin: float = 12.0 * (k if circle else maxf(k, 1.0))
	var up: Vector2 = Vector2(0, -coin * 1.75)
	var at: Vector2 = _free_spot(p + up, coin)
	if at == p + up:
		person_tip(_marks, p, at, coin, story)
	quest_badge(_marks, at, number, coin, story)


## The tip under a person's coin at `at`, down to `p` where they stand.
static func person_tip(ci: CanvasItem, p: Vector2, at: Vector2, coin: float, story: bool) -> void:
	var gold: Color = Color(0.36, 0.64, 1.0) if story else Color(1.0, 0.8, 0.3)
	var dark: Color = Color(0.03, 0.08, 0.2) if story else Color(0.13, 0.08, 0.03)
	var tip: PackedVector2Array = [at + Vector2(-coin * 0.8, coin * 0.6), p, at + Vector2(coin * 0.8, coin * 0.6)]
	ci.draw_circle(p, coin * 0.28, Color(0, 0, 0, 0.35))
	ci.draw_colored_polygon(tip, gold)
	ci.draw_polyline(tip, dark, 1.6, true)


## Marks in one place stand side by side.
func _free_spot(p: Vector2, coin: float) -> Vector2:
	var at: Vector2 = p
	while _coins.any(func(c: Vector2) -> bool: return c.distance_to(at) < coin * 1.9):
		at.x += coin * 2.1
	_coins.append(at)
	return at


## Off the full map: a pointer on its edge with the quest's number.
func _edge_pointer(p: Vector2, number: int, story: bool) -> void:
	var dir: Vector2 = (p - size * 0.5).normalized()
	var edge: Vector2 = size * 0.5 + dir * minf(absf(size.x * 0.5 / maxf(absf(dir.x), 0.001)), absf(size.y * 0.5 / maxf(absf(dir.y), 0.001))) - dir * 22.0
	_pointer(edge, dir, STORY_BLUE if story else Color(1.0, 0.8, 0.34))
	quest_badge(_marks, edge - dir * 20.0, number, 10.0, story)


## Angles of the quests' pointers on the minimap's rim in this drawing.
var _rims: Array[float] = []


## A quest's pointer on the minimap's rim, blue for the main story, gold for a side quest; two the same way stand side by side.
func _rim_pointer(angle: float, story: bool) -> void:
	var at: float = angle
	var turn: int = 0
	while turn < 12 and _rims.any(func(a: float) -> bool: return absf(angle_difference(a, at)) < 0.19):
		turn += 1
		at = angle + 0.2 * ceilf(turn * 0.5) * (1.0 if turn % 2 == 1 else -1.0)
	_rims.append(at)
	var dir: Vector2 = Vector2.from_angle(at)
	_pointer(size * 0.5 + dir * (minf(size.x, size.y) * 0.5 - 13.0), dir, Color(0.24, 0.56, 1.0) if story else Color(1.0, 0.76, 0.2), 1.35)


## The quest's number (below 0: a "!", still to be taken) on a gold coin (a blue one for the main story), the same on the map and in the QuestTracker.
static func quest_badge(ci: CanvasItem, p: Vector2, number: int, r: float, story: bool = false) -> void:
	var font: Font = map_font()
	var text: String = str(number) if number > 0 else ("!" if number < 0 else "?")
	var fs: int = roundi(r * 1.45)
	var gold: Color = Color(0.36, 0.64, 1.0) if story else Color(1.0, 0.8, 0.3)
	var dark: Color = Color(0.03, 0.08, 0.2) if story else Color(0.13, 0.08, 0.03)
	var shine: Color = Color(0.8, 0.92, 1.0, 0.45) if story else Color(1.0, 0.93, 0.6, 0.45)
	ci.draw_circle(p + Vector2(0, 1.5), r + 1.5, Color(0, 0, 0, 0.35))
	ci.draw_circle(p, r, gold)
	ci.draw_circle(p + Vector2(-r * 0.25, -r * 0.3), r * 0.55, shine)
	ci.draw_arc(p, r, 0, TAU, 32, dark, 1.6, true)
	var w: Vector2 = font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs)
	ci.draw_string(font, p + Vector2(-w.x * 0.5, fs * 0.36), text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, dark)


## A short dark label with a gold word, centred over `p`.
func _tag(p: Vector2, text: String, fs: int, col: Color, dark: Color) -> void:
	if text == "":
		return
	var font: Font = map_font()
	var w: Vector2 = font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs)
	var box: Rect2 = Rect2(p - Vector2(w.x * 0.5 + 9.0, fs * 0.8), Vector2(w.x + 18.0, fs * 1.5))
	box.position = box.position.clamp(Vector2(4, 4), size - box.size - Vector2(4, 4))
	var sb: StyleBoxFlat = UiStyle.box(Color(dark, 0.86), Color(col, 0.42), 1, 5)
	_marks.draw_style_box(sb, box)
	_marks.draw_string(font, box.position + Vector2(9.0, fs * 1.08), text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, col)


## The tooltip of what is under the mouse: a dark card like the action bar's slots (round corners, a hairline edge,
## a gold diamond on top), the name in gold over a fine rule, what it is, its state (red danger, green cleared) and how far.
func _draw_tip() -> void:
	var best: Array = []
	var bd: float = INF
	for h: Array in _hits:
		var d: float = (h[0] as Vector2).distance_to(tip_at)
		if d < float(h[1]) + 4.0 and d < bd:
			bd = d
			best = h
	if best.is_empty():
		return
	var font: Font = map_font()
	var p: Vector2 = best[0]
	var r: float = float(best[1])
	var title: String = best[2]
	var what: String = best[3]
	var more: String = best[4]
	_marks.draw_arc(p, r + 3.0, 0, TAU, 32, Color(1.0, 0.92, 0.6, 0.9), 2.0, true)
	var dim: Color = Color(0.86, 0.8, 0.7)
	var lines: Array = [[title, 19, UiStyle.TITLE]]
	if what != "":
		lines.append([what, 15, dim])
	if more != "":
		var bad: bool = more == "Danger" or more.ends_with("goblins")
		lines.append([more, 15, Color(1.0, 0.5, 0.4) if bad else Color(0.62, 0.9, 0.5)])
	if float(best[6]) > 0.0 and world != null and world.levels != null:
		var span: Vector2i = world.levels.range_at(best[5], float(best[6]))
		var you: int = player.progression.level if player != null and is_instance_valid(player) else 1
		var tier: String = WorldLevels.tier(span.y, you)
		var words: String = ("Level %d" % span.x) if span.x == span.y else ("Level %d–%d" % [span.x, span.y])
		if title == "You":
			words = "Here: " + words.to_lower()
		elif tier == "skull":
			words += " – far beyond you"
		elif tier == "red":
			words += " – too strong for you"
		lines.append([words, 15, WorldLevels.tier_color(tier)])
	if player != null and is_instance_valid(player) and title != "You":
		lines.append(["%d m away" % roundi(Vector2(player.global_position.x, player.global_position.z).distance_to(best[5])), 14, Color(dim, 0.7)])
	var w: float = 0.0
	var h: float = 23.0
	for l: Array in lines:
		w = maxf(w, font.get_string_size(l[0], HORIZONTAL_ALIGNMENT_LEFT, -1, l[1]).x)
		h += float(l[1]) * 1.32
	var box: Rect2 = Rect2(p + Vector2(r + 14.0, -h * 0.5), Vector2(w + 30.0, h))
	if box.end.x > size.x - 6.0:
		box.position.x = p.x - r - 14.0 - box.size.x
	box.position = box.position.clamp(Vector2(6, 6), size - box.size - Vector2(6, 6))
	var sb: StyleBoxFlat = UiStyle.box(Color(0.09, 0.07, 0.05, 0.94), Color(UiStyle.SLOT_FULL_BORDER, 0.7), 1, 7)
	sb.shadow_color = Color(0, 0, 0, 0.45)
	sb.shadow_size = 8
	sb.shadow_offset = Vector2(0, 3)
	_marks.draw_style_box(sb, box)
	UiStyle.draw_diamond(_marks, Vector2(box.get_center().x, box.position.y), 4.0, Color(0.16, 0.11, 0.07), UiStyle.TITLE)
	var y: float = box.position.y + 8.0
	for i: int in lines.size():
		var l: Array = lines[i]
		y += float(l[1]) * 1.12
		_marks.draw_string(font, Vector2(box.position.x + 15.0, y), l[0], HORIZONTAL_ALIGNMENT_LEFT, -1, l[1], l[2])
		y += float(l[1]) * 0.2
		if i == 0:
			_marks.draw_line(Vector2(box.position.x + 15.0, y + 2.0), Vector2(box.end.x - 15.0, y + 2.0), Color(UiStyle.RULE, 0.7), 1.0)
			y += 7.0


## The brooks, where the player has been.
func _draw_brooks() -> void:
	var px: float = size.x / view_size
	var w: float = maxf(1.6, ForestStreams.HALF_WIDTH * 2.0 * px)
	var water: Color = look.get("brook", Color(0.2, 0.34, 0.37, 0.95))
	for bed: PackedVector2Array in world.terrain.streams:
		var run: PackedVector2Array = []
		for i: int in range(0, bed.size(), 2):
			var known: bool = _known(bed[i])
			if known:
				run.append(world_to_local(bed[i]))
			if (not known or i + 2 >= bed.size()) and run.size() > 1:
				_marks.draw_polyline(run, water, w, true)
				run = []
			elif not known:
				run = []


static func landmark_icon(ci: CanvasItem, p: Vector2, k: float = 1.0) -> void:
	var pts: PackedVector2Array = [p + Vector2(0, -9) * k, p + Vector2(5, 4) * k, p + Vector2(-5, 4) * k]
	ci.draw_colored_polygon(pts, Color(0.86, 0.76, 0.52) if icons != "light" else Color(0.97, 0.83, 0.52))
	ci.draw_polyline(pts + PackedVector2Array([pts[0]]), ink if icons != "light" else Color(halo, 1.0), 1.6 * k, true)
	ci.draw_circle(p + Vector2(0, -1) * k, 1.6 * k, ink)


func _known(at: Vector2) -> bool:
	return explored == null or explored.knows(at)


## In the view and not in the mist.
func _visible(p: Vector2, margin: float) -> bool:
	return _known(local_to_world(p)) and _in_view(p, margin)


## In the view, in the mist or not (a quest's goal shows where it is even where the player has not been).
func _in_view(p: Vector2, margin: float) -> bool:
	if circle:
		return p.distance_to(size * 0.5) < minf(size.x, size.y) * 0.5 - margin
	return Rect2(Vector2.ZERO, size).grow(-margin * 0.5).has_point(p)


func _small_names() -> float:
	return float(look.get("small_names_at", CLOSE_UP))


func _label(p: Vector2, text: String, font_size: int, color: Color) -> void:
	_names.append([p, text, font_size, color])


## Draws the frame's labels, the bigger (more important) names first, so that a small one gives way.
func _draw_names() -> void:
	_names.sort_custom(func(a: Array, b: Array) -> bool: return a[2] > b[2])
	for n: Array in _names:
		_draw_name(n[0], n[1], n[2], n[3])


func _draw_name(p: Vector2, text: String, font_size: int, color: Color) -> void:
	var f: Font = map_font()
	if look.has("label"):  # the look's inks: places of note in their own, the rest in one
		var place: bool = color.r > color.g * 1.8
		color = Color(look["label_place"] if place else look["label"], color.a)
	var w: float = f.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x
	var at: Vector2 = p + Vector2(-w * 0.5, font_size * 0.35)
	if look.get("tidy", false):
		var box: Rect2 = Rect2(at + Vector2(-3, -font_size * 0.9), Vector2(w + 6, font_size * 1.15))
		for other: Rect2 in _taken:
			if other.intersects(box):
				return
		_taken.append(box)
	_marks.draw_string_outline(f, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, 5, look.get("label_halo", Color(0.93, 0.88, 0.74, 0.85)))
	_marks.draw_string(f, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, color)


func _pointer(p: Vector2, dir: Vector2, color: Color, k: float = 1.0) -> void:
	var side: Vector2 = dir.orthogonal() * k
	dir *= k
	var pts: PackedVector2Array = [p + dir * 8.0, p - dir * 5.0 + side * 6.0, p - dir * 2.0, p - dir * 5.0 - side * 6.0]
	_marks.draw_colored_polygon(pts, color)
	pts.append(pts[0])
	_marks.draw_polyline(pts, INK, 1.5, true)


func _place_icon(p: Vector2, kind: String, k: float) -> void:
	match kind:
		"house":
			var s: float = 7.0 * k
			var body: PackedVector2Array = [p + Vector2(-s, s * 0.9), p + Vector2(-s, -s * 0.1), p + Vector2(0, -s),
				p + Vector2(s, -s * 0.1), p + Vector2(s, s * 0.9)]
			_marks.draw_colored_polygon(body, Color(0.72, 0.52, 0.32))
			body.append(body[0])
			_marks.draw_polyline(body, ink, 1.6, true)
			_marks.draw_rect(Rect2(p + Vector2(-s * 0.25, s * 0.25), Vector2(s * 0.5, s * 0.65)), ink)
		"ruin":
			for i: int in 3:
				var x: float = (i - 1) * 5.0 * k
				var h: float = [9.0, 13.0, 7.0][i] * k
				_marks.draw_rect(Rect2(p + Vector2(x - 1.8 * k, 6.0 * k - h), Vector2(3.6 * k, h)), Color(0.62, 0.6, 0.56))
				_marks.draw_rect(Rect2(p + Vector2(x - 1.8 * k, 6.0 * k - h), Vector2(3.6 * k, h)), ink, false, 1.2)
		"ring":
			for i: int in 7:
				var a: float = TAU * i / 7.0
				_marks.draw_circle(p + Vector2.from_angle(a) * 7.0 * k, 2.2 * k, Color(0.6, 0.58, 0.54))
				_marks.draw_arc(p + Vector2.from_angle(a) * 7.0 * k, 2.2 * k, 0, TAU, 10, ink, 1.0, true)


## The Waystone by the homestead: a dark standing stone with a blue sign in a soft blue halo; `lit` = brighter, larger.
static func waystone_icon(ci: CanvasItem, p: Vector2, k: float = 1.0, lit: bool = false) -> void:
	var blue: Color = Color(0.42, 0.74, 1.0)
	var g: float = 1.25 if lit else 1.0
	for i: int in 5:  # the halo
		ci.draw_circle(p, (15.0 - i * 2.3) * k * g, Color(blue, (0.1 if lit else 0.07) + i * 0.025))
	ci.draw_arc(p, 11.5 * k * g, 0, TAU, 32, Color(blue.lightened(0.3), 0.95 if lit else 0.7), 1.4, true)
	var stone: PackedVector2Array = [p + Vector2(-4.6, 8.5) * k, p + Vector2(-5.2, -3.0) * k, p + Vector2(-2.0, -10.0) * k,
		p + Vector2(2.4, -9.0) * k, p + Vector2(5.0, -2.0) * k, p + Vector2(4.4, 8.5) * k]
	ci.draw_colored_polygon(stone, Color(0.3, 0.32, 0.36))
	stone.append(stone[0])
	ci.draw_polyline(stone, INK, 1.4, true)
	ci.draw_line(p + Vector2(-7.5, 8.6) * k, p + Vector2(7.5, 8.6) * k, INK, 1.6, true)
	var rune: Color = Color(0.72, 0.9, 1.0) if lit else Color(0.55, 0.82, 1.0)
	ci.draw_line(p + Vector2(0, -6.0) * k, p + Vector2(0, 5.5) * k, rune, 1.5 * k, true)
	ci.draw_line(p + Vector2(0, -2.5) * k, p + Vector2(2.6, -5.0) * k, rune, 1.3 * k, true)
	ci.draw_line(p + Vector2(0, 1.5) * k, p + Vector2(-2.6, -1.0) * k, rune, 1.3 * k, true)


## The ground of a place's or lair's sign in the look's icon kind (`icons`); returns fg (the sign's colour),
## hole (its cut-outs), c (where the sign sits) and k (its scale).
static func badge(ci: CanvasItem, p: Vector2, r: float, tint: Color) -> Dictionary:
	match icons:
		"seal_small":
			var fill: Color = tint.lerp(ink, 0.45)
			ci.draw_circle(p, r * 0.86, fill)
			ci.draw_arc(p, r * 0.86, 0, TAU, 28, ink, 1.4, true)
			return {"fg": Color(halo, 1.0), "hole": fill.darkened(0.4), "c": p, "k": 0.82}
		"glyph":
			ci.draw_circle(p, r * 0.95, halo)
			return {"fg": tint.darkened(0.25), "hole": Color(halo, 1.0), "c": p, "k": 1.05}
		"pin":
			var c: Vector2 = p + Vector2(0, -r * 1.05)
			var fill: Color = tint.darkened(0.15)
			ci.draw_circle(p + Vector2(0, 1), r * 0.3, Color(0, 0, 0, 0.3))
			ci.draw_colored_polygon(PackedVector2Array([c + Vector2(-r * 0.6, r * 0.5), p, c + Vector2(r * 0.6, r * 0.5)]), fill)
			ci.draw_circle(c, r * 0.86, fill)
			ci.draw_arc(c, r * 0.86, 0, TAU, 28, fill.darkened(0.35), 1.2, true)
			return {"fg": BONE, "hole": fill.darkened(0.45), "c": c, "k": 0.72}
		"light":
			ci.draw_circle(p, r, halo)
			ci.draw_arc(p, r, 0, TAU, 28, Color(tint.lightened(0.35), 0.9), 1.4, true)
			return {"fg": tint.lightened(0.6), "hole": Color(halo, 1.0), "c": p, "k": 0.95}
		"dot":
			ci.draw_circle(p, r * 0.8, tint)
			ci.draw_arc(p, r * 0.8, 0, TAU, 20, Color(1, 1, 1, 0.9), 1.4, true)
			return {"fg": Color(1, 1, 1), "hole": tint.darkened(0.4), "c": p, "k": 0.68}
	ci.draw_circle(p, r, tint)
	ci.draw_arc(p, r, 0, TAU, 28, INK, 1.8, true)
	return {"fg": BONE, "hole": INK, "c": p, "k": 1.0}


## A parchment seal with a small drawing: the places of WorldPlaces.
static func place_icon(ci: CanvasItem, p: Vector2, kind: String, k: float = 1.0) -> void:
	var tint: Color = {"shrine": Color(0.42, 0.22, 0.5), "ruin": Color(0.3, 0.45, 0.42), "cave": Color(0.36, 0.34, 0.33),
		"bandit": Color(0.5, 0.36, 0.2), "battle": Color(0.48, 0.2, 0.16), "witch": Color(0.3, 0.38, 0.2), "hamlet": Color(0.46, 0.34, 0.22), "serpent": Color(0.2, 0.42, 0.4), "guardian": Color(0.2, 0.34, 0.12), "grove": Color(0.5, 0.42, 0.14), "blight": Color(0.17, 0.26, 0.14), "mine": Color(0.4, 0.3, 0.24),
		"farm": Color(0.36, 0.38, 0.22), "pumpkin": Color(0.52, 0.34, 0.12), "mill": Color(0.38, 0.36, 0.3), "kirk": Color(0.3, 0.34, 0.42), "scarecrow": Color(0.44, 0.38, 0.16), "hexed": Color(0.46, 0.2, 0.14),
		"bull": Color(0.4, 0.24, 0.18), "howe": Color(0.26, 0.36, 0.26), "reeve": Color(0.44, 0.34, 0.1)}.get(kind, Color(0.55, 0.3, 0.16))
	var bd: Dictionary = badge(ci, p, 12.0 * k, tint)
	var fg: Color = bd["fg"]
	var hole: Color = bd["hole"]
	var c: Vector2 = bd["c"]
	k *= bd["k"]
	var at: Callable = func(x: float, y: float) -> Vector2: return c + Vector2(x, y) * k
	match kind:
		"wolf", "bear":  # a paw, the bear's with claws
			ci.draw_circle(at.call(0, 3), 4.2 * k, fg)
			for i: int in 4:
				var a: float = -PI * 0.5 + (i - 1.5) * 0.52
				ci.draw_circle(at.call(cos(a) * 7.0, 3.0 + sin(a) * 8.0), 1.9 * k, fg)
				if kind == "bear":
					ci.draw_line(at.call(cos(a) * 8.0, 3.0 + sin(a) * 9.5), at.call(cos(a) * 9.5, 3.0 + sin(a) * 12.5), fg, 1.3 * k, true)
		"ruin":
			for x: float in [-5.0, 5.0]:
				ci.draw_rect(Rect2(at.call(x - 1.6, -5), Vector2(3.2, 11) * k), fg)
			ci.draw_line(at.call(-8, -6), at.call(8, -6), fg, 2.4 * k, true)
		"cave":
			ci.draw_circle(at.call(0, 1), 6.5 * k, fg)
			ci.draw_rect(Rect2(at.call(-6.5, 1), Vector2(13, 5) * k), fg)
			ci.draw_circle(at.call(0, 2.5), 3.6 * k, hole)
			ci.draw_rect(Rect2(at.call(-3.6, 2.5), Vector2(7.2, 3.5) * k), hole)
		"shrine":
			ci.draw_line(at.call(0, 7), at.call(0, -1), fg, 2.6 * k, true)
			for s: float in [-1.0, 1.0]:
				ci.draw_polyline(PackedVector2Array([at.call(0, 1), at.call(s * 4.0, -3), at.call(s * 3.5, -8)]), fg, 1.7 * k, true)
				ci.draw_line(at.call(s * 4.0, -3), at.call(s * 7.5, -5), fg, 1.4 * k, true)
		"mine":  # two crossed picks
			for s: float in [-1.0, 1.0]:
				ci.draw_line(at.call(s * 6.0, 7), at.call(-s * 4.0, -5), fg, 1.8 * k, true)
				ci.draw_polyline(PackedVector2Array([at.call(-s * 8.5, -1.5), at.call(-s * 6.0, -5.5), at.call(-s * 1.5, -7.5)]), fg, 2.2 * k, true)
		"bandit":
			ci.draw_line(at.call(-6, 6), at.call(5, -6), fg, 2.2 * k, true)
			ci.draw_line(at.call(6, 6), at.call(-5, -6), fg, 2.2 * k, true)
		"battle":  # a torn banner
			ci.draw_line(at.call(-4, 8), at.call(-4, -8), fg, 1.8 * k, true)
			ci.draw_colored_polygon(PackedVector2Array([at.call(-4, -8), at.call(7, -7), at.call(4, -3), at.call(7, 1), at.call(-4, 0)]), fg)
		"witch":  # a cauldron
			ci.draw_circle(at.call(0, 2), 5.6 * k, fg)
			ci.draw_line(at.call(-7, -3), at.call(7, -3), fg, 2.4 * k, true)
			for x: float in [-2.5, 2.0]:
				ci.draw_circle(at.call(x, -6.5 - x * 0.3), 1.4 * k, fg)
		"hamlet":  # a house with a broken roof
			ci.draw_colored_polygon(PackedVector2Array([at.call(-6, 7), at.call(-6, -1), at.call(-1, -7), at.call(0, -3), at.call(3, -4), at.call(6, 0), at.call(6, 7)]), fg)
			ci.draw_rect(Rect2(at.call(-1.6, 2), Vector2(3.2, 5) * k), hole)
		"guardian":  # antlers over two eyes
			for s: float in [-1.0, 1.0]:
				ci.draw_polyline(PackedVector2Array([at.call(s * 1.5, 2), at.call(s * 4.5, -2), at.call(s * 4.0, -8)]), fg, 1.9 * k, true)
				ci.draw_line(at.call(s * 4.5, -2), at.call(s * 8.0, -5), fg, 1.6 * k, true)
				ci.draw_circle(at.call(s * 2.4, 5), 1.6 * k, Color(0.6, 1.0, 0.35))
		"blight":  # a dead tree with a green heart
			ci.draw_line(at.call(0, 8), at.call(0, -1), fg, 2.8 * k, true)
			for s: float in [-1.0, 1.0]:
				ci.draw_polyline(PackedVector2Array([at.call(0, 0), at.call(s * 4.0, -4), at.call(s * 3.0, -8.5)]), fg, 1.6 * k, true)
				ci.draw_line(at.call(s * 4.0, -4), at.call(s * 7.5, -5.5), fg, 1.3 * k, true)
			ci.draw_circle(at.call(0, 2.5), 2.6 * k, Color(0.45, 0.95, 0.3))
		"grove":  # a round tree
			ci.draw_line(at.call(0, 8), at.call(0, 0), fg, 2.6 * k, true)
			for q: Vector2 in [Vector2(0, -5), Vector2(-4, -1), Vector2(4, -1)]:
				ci.draw_circle(at.call(q.x, q.y), 4.0 * k, fg)
		"farm":  # a barn
			ci.draw_colored_polygon(PackedVector2Array([at.call(-6.5, 6), at.call(-6.5, -1), at.call(-3.5, -6), at.call(3.5, -6), at.call(6.5, -1), at.call(6.5, 6)]), fg)
			ci.draw_rect(Rect2(at.call(-2.4, 0), Vector2(4.8, 6) * k), hole)
		"pumpkin":
			for x: float in [-3.6, 0.0, 3.6]:
				ci.draw_circle(at.call(x, 1.4), 4.4 * k, fg)
			ci.draw_line(at.call(0, -2.4), at.call(1.8, -7), fg, 2.0 * k, true)
			for s: float in [-1.0, 1.0]:
				ci.draw_colored_polygon(PackedVector2Array([at.call(s * 1.4, 0.6), at.call(s * 4.4, 0.6), at.call(s * 2.9, -2.0)]), hole)
			ci.draw_line(at.call(-3.4, 3.4), at.call(3.4, 3.4), hole, 1.3 * k, true)
		"mill", "reeve":  # its sails (the Reeve's with a crown of straw over them)
			ci.draw_colored_polygon(PackedVector2Array([at.call(-3.2, 7.5), at.call(-1.8, -1), at.call(1.8, -1), at.call(3.2, 7.5)]), fg)
			for i: int in 4:
				var d: Vector2 = Vector2.from_angle(PI * 0.25 + i * PI * 0.5) * 7.6
				ci.draw_line(at.call(0, -1.4), at.call(d.x, d.y - 1.4), fg, 2.0 * k, true)
			ci.draw_circle(at.call(0, -1.4), 1.3 * k, hole if kind == "mill" else Color(1.0, 0.82, 0.35))
		"kirk":
			ci.draw_colored_polygon(PackedVector2Array([at.call(-5, 7), at.call(-5, 1), at.call(0, -3), at.call(5, 1), at.call(5, 7)]), fg)
			ci.draw_line(at.call(0, -2), at.call(0, -9), fg, 1.6 * k, true)
			ci.draw_line(at.call(-2.4, -6.6), at.call(2.4, -6.6), fg, 1.6 * k, true)
			ci.draw_circle(at.call(0, 3.4), 1.5 * k, hole)
		"scarecrow":
			ci.draw_line(at.call(0, 8), at.call(0, -3), fg, 2.0 * k, true)
			ci.draw_line(at.call(-7, -0.5), at.call(7, -0.5), fg, 2.4 * k, true)
			ci.draw_circle(at.call(0, -4.6), 3.0 * k, fg)
		"hexed":  # a hood with two eyes
			ci.draw_colored_polygon(PackedVector2Array([at.call(0, -8), at.call(5.4, -1), at.call(4.6, 6), at.call(-4.6, 6), at.call(-5.4, -1)]), fg)
			for s: float in [-1.0, 1.0]:
				ci.draw_circle(at.call(s * 2.0, 0.4), 1.4 * k, hole)
		"bull":  # a head with horns
			ci.draw_colored_polygon(PackedVector2Array([at.call(-3.6, -2), at.call(3.6, -2), at.call(2.2, 6.5), at.call(-2.2, 6.5)]), fg)
			for s: float in [-1.0, 1.0]:
				ci.draw_polyline(PackedVector2Array([at.call(s * 3.0, -1.4), at.call(s * 6.8, -2.6), at.call(s * 7.2, -7)]), fg, 1.9 * k, true)
		"howe":  # a mound with its door
			ci.draw_colored_polygon(PackedVector2Array([at.call(-8, 5.5), at.call(-6, 0), at.call(-2.5, -3.6), at.call(2.5, -3.6), at.call(6, 0), at.call(8, 5.5)]), fg)
			ci.draw_rect(Rect2(at.call(-1.8, 0.6), Vector2(3.6, 4.9) * k), hole)
		"serpent":
			ci.draw_polyline(PackedVector2Array([at.call(-7, 5), at.call(-4, -1), at.call(-1, 1), at.call(1, 5), at.call(4, 4), at.call(4, -3), at.call(1, -7)]), fg, 2.4 * k, true)
			ci.draw_circle(at.call(1, -7), 2.2 * k, fg)


## Gold arrow pointing the way the player faces, on a soft glow.
static func player_icon(ci: CanvasItem, p: Vector2, facing: Vector2, k: float = 1.0) -> void:
	var d: Vector2 = facing.normalized() if facing.length() > 0.01 else Vector2(0, 1)
	var side: Vector2 = d.orthogonal()
	ci.draw_circle(p, 11.0 * k, Color(1.0, 0.95, 0.75, 0.25))
	var pts: PackedVector2Array = [p + d * 10.0 * k, p - d * 6.0 * k + side * 7.0 * k, p - d * 2.5 * k,
		p - d * 6.0 * k - side * 7.0 * k]
	ci.draw_colored_polygon(pts, GOLD)
	pts.append(pts[0])
	ci.draw_polyline(pts, INK, 2.0, true)


## A red badge with crossed blades (grey when the camp is cleared).
static func camp_icon(ci: CanvasItem, p: Vector2, alive: bool, k: float = 1.0) -> void:
	var r: float = 8.0 * k
	if alive and icons == "seal":
		ci.draw_circle(p, r + 3.0 * k, Color(0.8, 0.15, 0.05, 0.22))
	var bd: Dictionary = badge(ci, p, r * (1.0 if icons == "seal" else 1.1), (BLOOD if icons == "seal" else danger) if alive else Color(0.48, 0.46, 0.42))
	p = bd["c"]
	k *= bd["k"]
	var blade: Color = bd["fg"] if alive or icons != "seal" else Color(0.78, 0.76, 0.7)
	for s: float in [-1.0, 1.0]:
		var a: Vector2 = p + Vector2(-s * 4.5, 4.5) * k
		var b: Vector2 = p + Vector2(s * 4.5, -4.5) * k
		ci.draw_line(a, b, blade, 1.8 * k, true)
		var g: Vector2 = a.lerp(b, 0.25)
		var n: Vector2 = (b - a).orthogonal().normalized()
		ci.draw_line(g - n * 2.4 * k, g + n * 2.4 * k, blade, 1.5 * k, true)


## A little chest with a gold lock: found, still full.
static func chest_icon(ci: CanvasItem, p: Vector2, k: float = 1.0) -> void:
	if icons != "seal":
		k *= 0.8
	var box: Rect2 = Rect2(p + Vector2(-7.0, -5.0) * k, Vector2(14.0, 10.5) * k)
	ci.draw_rect(box.grow(1.6 * k), ink)
	ci.draw_rect(box, Color(0.62, 0.4, 0.2))
	ci.draw_rect(Rect2(box.position, Vector2(14.0, 4.0) * k), Color(0.76, 0.52, 0.28))
	ci.draw_line(p + Vector2(-7.0, -0.6) * k, p + Vector2(7.0, -0.6) * k, ink, 1.3 * k)
	ci.draw_rect(Rect2(p + Vector2(-1.7, -2.0) * k, Vector2(3.4, 4.2) * k), GOLD)


## The White Stag, felt rather than seen: a pale light with antlers.
static func stag_icon(ci: CanvasItem, p: Vector2, k: float = 1.0) -> void:
	ci.draw_circle(p, 11.0 * k, Color(0.7, 1.0, 0.92, 0.22))
	ci.draw_circle(p, 5.0 * k, Color(0.94, 1.0, 0.97))
	ci.draw_arc(p, 5.0 * k, 0, TAU, 16, Color(0.3, 0.55, 0.5), 1.2, true)
	for sx: float in [-1.0, 1.0]:
		ci.draw_polyline(PackedVector2Array([p + Vector2(sx * 2.0, -4.0) * k, p + Vector2(sx * 4.5, -9.0) * k, p + Vector2(sx * 7.5, -11.0) * k]), Color(0.94, 1.0, 0.97), 1.4 * k, true)
		ci.draw_line(p + Vector2(sx * 4.0, -8.0) * k, p + Vector2(sx * 2.0, -11.5) * k, Color(0.94, 1.0, 0.97), 1.2 * k, true)


## Who keeps a find in the woods, for its badge: "" = nobody hostile (or goblins, whose camps have their own badge).
static func keeper(site: Dictionary) -> String:
	var band: Array = site["band"]
	if band.is_empty() or band == WildSiteLayouts.GOBLINS:
		return ""
	for id: String in band:
		match id:
			"forest_bandit":
				return "bandit"
			"forest_skeleton":
				return "dead"
			"giant_spider":
				return "spider"
			"forest_slime":
				return "slime"
			"corrupted_treant", "blighted_treant":
				return "treant"
			"forest_goblin", "goblin_mage", "goblin_foreman":
				return "goblin"
			"hexed_farmer", "hexed_reaper", "hexed_miller":
				return "hexed"
			"hedge_witch", "witch_matron":
				return "witch"
			"field_scarecrow", "harvest_effigy", "pumpkin_head":
				return "straw"
			"shroud_walker":
				return "dead"
			"gourd_crawler":
				return "spider"
			"mandrake":
				return "slime"
			"wolf", "bear", "wild_boar", "gaunt_hound", "black_shuck", "bramble_bull", "field_hog", "black_goat":
				return "beast"
	return ""


## A red badge with a sign of who holds the place (grey once they are all dead).
static func keep_icon(ci: CanvasItem, p: Vector2, kind: String, alive: bool, k: float = 1.0) -> void:
	if kind == "goblin":
		camp_icon(ci, p, alive, k)
		return
	var r: float = 8.0 * k
	var fill: Color = {"bandit": Color(0.58, 0.2, 0.08), "dead": Color(0.42, 0.18, 0.2), "spider": Color(0.36, 0.14, 0.24), "slime": Color(0.22, 0.4, 0.22),
		"treant": Color(0.2, 0.36, 0.14), "beast": Color(0.55, 0.3, 0.1),
		"hexed": Color(0.5, 0.4, 0.14), "witch": Color(0.3, 0.38, 0.2), "straw": Color(0.44, 0.38, 0.16)}.get(kind, BLOOD)
	if alive and icons == "seal":
		ci.draw_circle(p, r + 3.0 * k, Color(fill.r, fill.g, fill.b, 0.25))
	if icons != "seal" and alive:
		fill = danger
	var bd: Dictionary = badge(ci, p, r * (1.0 if icons == "seal" else 1.1), fill if alive else Color(0.48, 0.46, 0.42))
	var hole: Color = bd["hole"]
	var c: Color = bd["fg"] if alive or icons != "seal" else Color(0.78, 0.76, 0.7)
	var o: Vector2 = bd["c"]
	k *= bd["k"]
	var at: Callable = func(x: float, y: float) -> Vector2: return o + Vector2(x, y) * k
	match kind:
		"bandit":  # a dagger
			ci.draw_colored_polygon(PackedVector2Array([at.call(0, -6), at.call(1.6, 1), at.call(-1.6, 1)]), c)
			ci.draw_line(at.call(-3.6, 1.4), at.call(3.6, 1.4), c, 1.6 * k, true)
			ci.draw_line(at.call(0, 1.4), at.call(0, 5.5), c, 1.8 * k, true)
		"dead":  # a skull
			ci.draw_circle(at.call(0, -1.2), 4.2 * k, c)
			ci.draw_rect(Rect2(at.call(-2.4, 1.6), Vector2(4.8, 3.0) * k), c)
			for x: float in [-1.7, 1.7]:
				ci.draw_circle(at.call(x, -1.2), 1.15 * k, hole)
			ci.draw_line(at.call(0, 2.0), at.call(0, 4.4), hole, 0.9 * k)
		"spider":
			ci.draw_circle(at.call(0, 0.8), 2.6 * k, c)
			ci.draw_circle(at.call(0, -2.6), 1.7 * k, c)
			for s: float in [-1.0, 1.0]:
				for i: int in 4:
					var y: float = -1.6 + i * 1.6
					ci.draw_polyline(PackedVector2Array([at.call(s * 1.5, y * 0.6 + 0.6), at.call(s * 4.6, y - 1.6), at.call(s * 6.0, y + 1.2)]), c, 1.0 * k, true)
		"slime":  # a drop
			ci.draw_circle(at.call(0, 1.6), 3.8 * k, c)
			ci.draw_colored_polygon(PackedVector2Array([at.call(0, -6), at.call(3.3, 0), at.call(-3.3, 0)]), c)
		"hexed":  # a scythe
			ci.draw_line(at.call(-3.0, 6), at.call(2.4, -5), c, 1.5 * k, true)
			ci.draw_polyline(PackedVector2Array([at.call(2.4, -5), at.call(-1.0, -5.4), at.call(-5.4, -2.6)]), c, 1.9 * k, true)
		"witch":  # a pointed hat
			ci.draw_colored_polygon(PackedVector2Array([at.call(1.6, -6.5), at.call(3.2, 2.4), at.call(-3.2, 2.4)]), c)
			ci.draw_line(at.call(-6, 3.2), at.call(6, 3.2), c, 1.8 * k, true)
		"straw":  # a scarecrow
			ci.draw_line(at.call(0, 6.4), at.call(0, -3), c, 1.6 * k, true)
			ci.draw_line(at.call(-5.4, -0.4), at.call(5.4, -0.4), c, 1.8 * k, true)
			ci.draw_circle(at.call(0, -4.2), 2.3 * k, c)
		"treant":  # a forked branch
			ci.draw_line(at.call(0, 6), at.call(0, -1), c, 2.0 * k, true)
			ci.draw_polyline(PackedVector2Array([at.call(0, -1), at.call(-4, -4), at.call(-4.6, -7)]), c, 1.6 * k, true)
			ci.draw_polyline(PackedVector2Array([at.call(0, 1), at.call(4, -3), at.call(4.4, -6.5)]), c, 1.6 * k, true)
		_:  # a paw
			ci.draw_circle(at.call(0, 2.2), 3.0 * k, c)
			for q: Vector2 in [Vector2(-3.6, -1.6), Vector2(-1.2, -4.0), Vector2(1.2, -4.0), Vector2(3.6, -1.6)]:
				ci.draw_circle(at.call(q.x, q.y), 1.35 * k, c)


## A small inked diamond: something found in the woods.
## A quest mark: "!" a quest to take, "?" one to hand in (gold) or taken (pale), "goal" a gold ring with a dot.
static func quest_icon(ci: CanvasItem, p: Vector2, kind: String, k: float = 1.0, story: bool = false) -> void:
	k *= 1.35
	var gold: Color = STORY_BLUE if story else Color(1.0, 0.78, 0.28)
	var dark: Color = Color(0.02, 0.06, 0.18, 0.9) if story else Color(0.16, 0.09, 0.03, 0.9)
	if kind in ["hunt", "step"]:  # a foe a tracked quest wants killed, one of the things to do in one place: a small gold dot with a dark rim
		ci.draw_circle(p, 4.6 * k, dark)
		ci.draw_circle(p, 3.2 * k, gold)
		return
	if kind == "trade":  # a coin
		ci.draw_circle(p, 8.6 * k, dark, true, -1.0, true)
		ci.draw_circle(p, 7.2 * k, gold, true, -1.0, true)
		ci.draw_arc(p, 5.2 * k, 0, TAU, 24, Color(dark, 0.55), 1.1 * k, true)
		UiStyle.draw_diamond(ci, p, 3.0 * k, dark, dark)
		return
	if kind == "person":  # in the legend
		person_tip(ci, p + Vector2(0, 9.0 * k), p + Vector2(0, -2.5 * k), 7.0 * k, story)
		quest_badge(ci, p + Vector2(0, -2.5 * k), 1, 7.0 * k, story)
		return
	if kind == "goal":
		ci.draw_arc(p, 9.0 * k, 0, TAU, 28, dark, 5.0 * k, true)
		ci.draw_arc(p, 9.0 * k, 0, TAU, 28, gold, 2.6 * k, true)
		ci.draw_circle(p, 2.6 * k, gold)
		return
	var col: Color = (Color(0.78, 0.85, 0.94) if story else Color(0.86, 0.84, 0.78)) if kind == "waiting" else gold
	var t: String = "!" if kind == "offer" else "?"
	var font: Font = map_font()
	if k < 1.1:  # small (the calmer looks): a gold coin with a dark sign, readable without a big dark blot
		var cfs: int = roundi(17 * k)
		var cat: Vector2 = p + Vector2(-font.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, cfs).x * 0.5, cfs * 0.36)
		ci.draw_circle(p, 8.0 * k, col)
		ci.draw_arc(p, 8.0 * k, 0, TAU, 20, dark, 1.4, true)
		ci.draw_string(font, cat, t, HORIZONTAL_ALIGNMENT_LEFT, -1, cfs, dark)
		return
	var fs: int = roundi(24 * k)
	var at: Vector2 = p + Vector2(-font.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x * 0.5, fs * 0.36)
	ci.draw_circle(p, 10.5 * k, Color(dark, 0.75))
	ci.draw_string_outline(font, at, t, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, roundi(5 * k), dark)
	ci.draw_string(font, at, t, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, col)


static func find_icon(ci: CanvasItem, p: Vector2, k: float = 1.0) -> void:
	for r: float in [5.4, 3.4]:
		ci.draw_colored_polygon([p + Vector2(0, -r) * k, p + Vector2(r, 0) * k, p + Vector2(0, r) * k, p + Vector2(-r, 0) * k],
			ink if r > 4.0 else Color(halo, 1.0))


## A war banner on a pole with a horned skull: the goblin encampment.
static func encampment_icon(ci: CanvasItem, p: Vector2, alive: bool, k: float = 1.0) -> void:
	var cloth: Color = BLOOD if alive else Color(0.48, 0.46, 0.42)
	ci.draw_circle(p, 15.0 * k, Color(0.8, 0.15, 0.05, 0.18) if alive else Color(0, 0, 0, 0.08))
	ci.draw_line(p + Vector2(-6, 12) * k, p + Vector2(-6, -13) * k, INK, 2.2 * k, true)
	var flag: PackedVector2Array = [p + Vector2(-6, -11) * k, p + Vector2(9, -11) * k, p + Vector2(9, 5) * k,
		p + Vector2(5, 2) * k, p + Vector2(1.5, 6) * k, p + Vector2(-2, 2) * k, p + Vector2(-6, 5) * k]
	ci.draw_colored_polygon(flag, cloth)
	flag.append(flag[0])
	ci.draw_polyline(flag, INK, 1.6, true)
	for i: int in 3:  # claw marks
		var x: float = -1.5 + i * 3.5
		ci.draw_line(p + Vector2(x, -8) * k, p + Vector2(x - 1.5, -1) * k, INK, 1.4 * k, true)
	ci.draw_circle(p + Vector2(-6, -14) * k, 2.8 * k, BONE)
	ci.draw_arc(p + Vector2(-6, -14) * k, 2.8 * k, 0, TAU, 10, INK, 1.0, true)
	for s: float in [-1.0, 1.0]:
		ci.draw_polyline(PackedVector2Array([p + Vector2(-6 + s * 2.5, -15) * k, p + Vector2(-6 + s * 6, -17) * k,
			p + Vector2(-6 + s * 6.5, -21) * k]), BONE, 1.6 * k, true)
