extends SceneTree
## Proposals of the three active skills (Q, E, R) over the running game. Needs a window:
##   godot --path . --always-on-top --resolution 2560x1440 --script res://tools/render/skill_bar_variants.gd -- --out=/dir

const SKILLS: Array = [["whirlwind", "Q", "warrior", "Whirlwind"], ["shadowstep", "E", "hunter", "Shadowstep"], ["war_cry", "R", "warrior", "War Cry"]]
## What each of the three shows: share of the rest still to go, seconds.
const NOW: Array = [[0.0, 0.0], [0.62, 5.0], [0.0, 0.0]]
const VIEW: Vector2 = Vector2(1920, 1080)

var out: String = ""
var main: Node3D
var tour: Tour
var layer: CanvasLayer
var board: Node2D


class Tour extends Showcase:
	func _ready() -> void:
		player = main.player
		world = main.world
		camera = main.camera
		scripted = ScriptedInputProvider.new()
		(main.get_node("PlayerInput") as InputRouter).add_child(scripted)


func _init() -> void:
	_run.call_deferred()


func _run() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			out = a.substr(6)
	DirAccess.make_dir_recursive_absolute(out)
	main = (load("res://scenes/main/main_3d.tscn") as PackedScene).instantiate()
	root.add_child(main)
	current_scene = main
	while main.get("hint") == null or not (main.get("hint") as Control).visible:
		await process_frame
	tour = Tour.new()
	tour.setup(main, out)
	root.add_child(tour)
	(main.hint as Control).visible = false
	await _wait(60)
	var player: Player3D = main.player
	for id: String in ["guardian_iron_helm", "guardian_iron_chestplate", "guardian_iron_pants", "guardian_iron_boots", "iron_shield"]:
		player.inventory.add(load("res://data/items/%s.tres" % id), 1)
	for i: int in player.inventory.size():
		if player.inventory.get_slot(i) != null and player.inventory.get_slot(i).item.equipment != null:
			player.equipment.equip_from(i)
	player.progression.gain(300)
	await _fight()
	for look: String in ["hexes_beside", "crown", "medallions", "same_slots", "corner", "by_the_hero"]:
		await _look(look)
	await _states()
	await _talents()
	quit()


func _wait(n: int) -> void:
	for k: int in n:
		await process_frame


## Goblins round the hero, then time stands still.
func _fight() -> void:
	var player: Player3D = main.player
	var camps: EnemyCamps3D = main.enemies
	var sp: Vector2 = player.ground()
	var best: int = 0
	for i: int in camps.camps.size():
		if camps.camps[i].distance_to(sp) < camps.camps[best].distance_to(sp):
			best = i
	await tour._go(tour._open_side(camps.camps[best], 8.0), 17.0)
	var foes: Array[Enemy3D] = []
	for k: int in 400:
		await physics_frame
		player.health.heal(5)
		foes = Enemy3D.find_in_arc(self, player.ground(), Vector2.ZERO, 3.0)
		if foes.size() >= 2:
			break
	foes = Enemy3D.find_in_arc(self, player.ground(), Vector2.ZERO, 14.0).slice(0, 4)
	await tour._go(sp, 15.0)
	for k: int in foes.size():
		var to: Vector2 = player.ground() + Vector2.from_angle([0.1, -0.9, 2.9, -2.1][k]) * 1.9
		foes[k].global_position = Vector3(to.x, main.world.height_at(to.x, to.y), to.y)
	for k: int in 12:
		await physics_frame
		player.health.heal(5)
	player.face(Vector2(1, -0.2))
	tour.scripted.press(InputProvider.ATTACK)
	for k: int in 14:
		await physics_frame
	player.health.apply_hit(HitInfo.new(4, player.ground() + Vector2(1, 0), 0.0))
	await _wait(20)
	paused = true
	for n: Control in [main.loot_feed, main.announcer]:
		n.visible = false


func _fresh() -> void:
	if layer != null:
		layer.queue_free()
	layer = CanvasLayer.new()
	layer.layer = 120
	root.add_child(layer)
	board = Node2D.new()
	board.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	layer.add_child(board)


func _shot(name: String) -> Image:
	await _wait(4)
	await RenderingServer.frame_post_draw
	var im: Image = root.get_texture().get_image()
	im.save_jpg(out.path_join(name + ".jpg"), 0.92)
	return im


func _look(look: String) -> void:
	_fresh()
	var bar: Control = main.get_node("HUD/Bar")
	var home: float = (VIEW.x - bar.size.x) * 0.5
	var y: float = bar.position.y + bar.size.y - 35.0
	bar.position.x = home
	var names: Array = []
	match look:
		"hexes_beside":
			bar.position.x = home + 134.0
			board.draw.connect(func() -> void:
				for k: int in 3:
					_skill(Vector2(home - 98.0 + k * 84.0, y - 6.0), 44.0, "hex", k)
				var x: float = home + 118.0
				UiStyle.draw_diamond(board, Vector2(x, y), 5.0, UiStyle.WOOD_DARK, UiStyle.PANEL_BORDER)
				for s: float in [-1.0, 1.0]:
					board.draw_line(Vector2(x, y + s * 10.0), Vector2(x, y + s * 32.0), UiStyle.RULE, 1.5, true))
		"crown":
			board.draw.connect(func() -> void:
				var top: float = bar.position.y - 46.0
				for s: float in [-1.0, 1.0]:
					board.draw_line(Vector2(960 + s * 170.0, top + 6.0), Vector2(960 + s * 372.0, top + 34.0), UiStyle.RULE, 1.5, true)
				for k: int in [0, 2, 1]:
					_skill(Vector2(960.0 + (k - 1) * 98.0, top - (8.0 if k == 1 else 0.0)), 47.0 if k == 1 else 42.0, "hex", k))
		"medallions":
			bar.position.x = home
			board.draw.connect(func() -> void:
				for k: int in 3:
					_skill(Vector2(home - 216.0 + k * 92.0, y - 8.0), 39.0, "round", k))
			bar.position.x = home + 24.0
		"same_slots":
			bar.position.x = home + 122.0
			board.draw.connect(func() -> void:
				for k: int in 3:
					_skill(Vector2(home - 122.0 + 35.0 + k * 76.0, y), 35.0, "square", k)
				for k: int in 3:
					board.draw_line(Vector2(home - 122.0 + k * 76.0 + 4.0, y - 43.0), Vector2(home - 122.0 + k * 76.0 + 66.0, y - 43.0), Color(UiStyle.CALLING[SKILLS[k][2]], 0.8), 3.0, true))
		"corner":
			board.draw.connect(func() -> void:
				var at: Vector2 = Vector2(90, 940)
				for k: int in 3:
					_skill(at + [Vector2(0, 46), Vector2(51, -44), Vector2(102, 46)][k], 54.0, "hex", k))
		"by_the_hero":
			var camera: Camera3D = root.get_viewport().get_camera_3d()
			var at: Vector2 = camera.unproject_position(main.player.global_position)
			board.draw.connect(func() -> void:
				var c: Vector2 = at + Vector2(0, -34)
				board.draw_arc(c, 128.0, deg_to_rad(30.0), deg_to_rad(150.0), 64, Color(0, 0, 0, 0.35), 5.0, true)
				board.draw_arc(c, 128.0, deg_to_rad(30.0), deg_to_rad(150.0), 64, Color(UiStyle.PANEL_BORDER, 0.55), 1.8, true)
				for k: int in 3:
					_skill(c + Vector2.from_angle(deg_to_rad([128.0, 90.0, 52.0][k])) * 128.0, 29.0, "round", k))
	var im: Image = await _shot("%d_%s" % [["hexes_beside", "crown", "medallions", "same_slots", "corner", "by_the_hero"].find(look) + 1, look])
	bar.position.x = home


## One skill: its picture, the rest it needs, its key.
func _skill(at: Vector2, r: float, shape: String, k: int, state: Array = [], words: bool = false) -> void:
	var now: Array = state if not state.is_empty() else NOW[k]
	var c: Color = UiStyle.CALLING[SKILLS[k][2]]
	var rest: float = now[0]
	var ready: bool = rest <= 0.0
	var empty: bool = now.size() > 2 and now[2] == "empty"
	var flash: bool = now.size() > 2 and now[2] == "flash"
	if ready and not empty:
		for g: int in 24:
			board.draw_circle(at, r * (1.0 + g * (0.026 if flash else 0.016)), Color(c if not flash else Color(1, 0.85, 0.5), 0.032 if flash else 0.02), true, -1.0, true)
	var edge: PackedVector2Array = _outline(at, r, shape)
	board.draw_colored_polygon(_outline(at, r + 3.0, shape), Color(0, 0, 0, 0.45))
	board.draw_colored_polygon(edge, Color(0.045, 0.034, 0.024, 0.75))
	if not empty:
		var uv: PackedVector2Array = []
		for p: Vector2 in edge:
			uv.append(Vector2(0.5, 0.5) + (p - at) / r * (0.46 if shape != "square" else 0.40))
		board.draw_colored_polygon(edge, Color.WHITE if ready else Color(0.5, 0.48, 0.46), uv, load("res://assets/icons/talents/%s.png" % SKILLS[k][0]))
	if not ready:  # the shade goes round like a clock
		var pie: PackedVector2Array = [at]
		for s: int in 49:
			var a: float = -PI * 0.5 - TAU * rest * (1.0 - s / 48.0)
			pie.append(_ray(at, a, r, shape))
		board.draw_colored_polygon(pie, Color(0.02, 0.015, 0.01, 0.68))
		board.draw_line(at, pie[1], Color(1, 0.9, 0.65, 0.65), 1.5, true)
	var closed: PackedVector2Array = edge.duplicate()
	closed.append_array([edge[0], edge[1]])
	var rim: Color = UiStyle.SELECTED_BORDER if ready and not empty else Color(0.62, 0.54, 0.42, 0.65)
	if empty:
		rim = Color(UiStyle.TICK, 0.25)
	board.draw_polyline(closed, UiStyle.WOOD, 5.0, true)
	board.draw_polyline(closed, rim, 2.0, true)
	if not ready:
		var font: Font = ThemeDB.fallback_font
		var size_n: int = roundi(r * 0.72)
		var number: String = str(roundi(now[1]))
		var w: float = font.get_string_size(number, HORIZONTAL_ALIGNMENT_LEFT, -1, size_n).x
		board.draw_string_outline(font, at + Vector2(-w * 0.5, size_n * 0.36), number, HORIZONTAL_ALIGNMENT_LEFT, -1, size_n, 6, Color(0, 0, 0, 0.85))
		board.draw_string(font, at + Vector2(-w * 0.5, size_n * 0.36), number, HORIZONTAL_ALIGNMENT_LEFT, -1, size_n, UiStyle.TEXT)
	var key_at: Vector2 = at + (Vector2(-r + 13.0, -r + 12.0) if shape == "square" else Vector2(0, r + 1.0))
	UiStyle.draw_key(board, key_at, SKILLS[k][1], clampf(r * 0.29, 9.5, 14.0))


func _outline(at: Vector2, r: float, shape: String) -> PackedVector2Array:
	var points: PackedVector2Array = []
	match shape:
		"hex":
			for k: int in 6:
				points.append(at + Vector2.from_angle(TAU * k / 6.0 - PI * 0.5) * r)
		"round":
			for k: int in 64:
				points.append(at + Vector2.from_angle(TAU * k / 64.0) * r)
		_:
			for corner: int in 4:
				for s: int in 6:
					var a: float = PI * 0.5 * corner + PI * 0.5 * s / 5.0
					points.append(at + Vector2(1 if corner in [0, 3] else -1, 1 if corner < 2 else -1) * (r - 6.0) + Vector2.from_angle(a) * 6.0)
	return points


## Where a ray from the middle meets the edge.
func _ray(at: Vector2, a: float, r: float, shape: String) -> Vector2:
	var d: Vector2 = Vector2.from_angle(a)
	match shape:
		"round":
			return at + d * r
		"square":
			return at + d * r / maxf(absf(d.x), absf(d.y))
	var off: float = fposmod(a + PI * 0.5, TAU / 6.0) - TAU / 12.0
	return at + d * r * cos(TAU / 12.0) / cos(off)


func _label(at: Vector2, words: String, px: int, c: Color) -> void:
	var font: Font = MapView.map_font()
	var w: float = font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x
	board.draw_string_outline(font, at - Vector2(w * 0.5, 0), words, HORIZONTAL_ALIGNMENT_LEFT, -1, px, 6, Color(0, 0, 0, 0.8))
	board.draw_string(font, at - Vector2(w * 0.5, 0), words, HORIZONTAL_ALIGNMENT_LEFT, -1, px, c)


## The life of one slot, large.
func _states() -> void:
	_fresh()
	(main.get_node("HUD") as CanvasLayer).visible = false
	board.draw.connect(func() -> void:
		board.draw_rect(Rect2(Vector2.ZERO, VIEW), Color(0.03, 0.025, 0.02, 0.86))
		_label(Vector2(960, 150), "One skill, five moments", 46, UiStyle.TITLE)
		var rows: Array = [[[0.0, 0.0], "Ready"], [[0.96, 8.0], "Just used"], [[0.4, 3.0], "Resting"], [[0.0, 0.0, "flash"], "Ready again"], [[0.0, 0.0, "empty"], "Nothing chosen"]]
		for r: int in 3:
			for k: int in 5:
				var at: Vector2 = Vector2(520.0 + k * 250.0, 320.0 + r * 230.0)
				_skill(at, [78.0, 70.0, 66.0][r], ["hex", "round", "square"][r], r, rows[k][0])
			_label(Vector2(230, 328.0 + r * 230.0), ["Hexagon", "Medallion", "Slot"][r], 28, UiStyle.TEXT_DIM)
		for k: int in 5:
			_label(Vector2(520.0 + k * 250.0, 940), rows[k][1], 26, UiStyle.CAPTION))
	await _shot("7_states")
	(main.get_node("HUD") as CanvasLayer).visible = true


## Choosing them in the skill tree.
func _talents() -> void:
	_fresh()
	var player: Player3D = main.player
	var tree: TalentTree = player.talents
	for id: String in ["whirlwind", "shadowstep", "war_cry"]:  # only in this picture; the game still lets them sleep
		var t: TalentDefinition = tree.get_talent(id)
		t.sleeps = false
		t.bonus = {}
	player.progression.refund(80)
	for goal: String in ["whirlwind", "shadowstep", "war_cry", "backstab"]:
		for id: String in tree.way_to(goal):
			while tree.learn(id):
				pass
	var window: TalentWindow = main.talent_window
	window.set_open(true)
	await _wait(30)
	window.board.look_at(Vector2(-560, -330), 0.62, true)
	window.tip.hide_card()
	board.draw.connect(func() -> void:
		board.draw_style_box(UiStyle.box(Color(0.04, 0.034, 0.028, 0.97), UiStyle.EDGE, 1, 12), Rect2(710, 834, 500, 178))
		_label(Vector2(960, 872), "Your three skills", 24, UiStyle.TITLE)
		for k: int in 3:
			_skill(Vector2(810.0 + k * 150.0, 938), 46.0, "hex", k, [0.0, 0.0] if k < 2 else [0.0, 0.0, "empty"])
		# the third is being dragged there
		var from: Vector2 = window.board.rect_of(tree.get_talent("war_cry")).get_center()
		var to: Vector2 = Vector2(1080, 770)
		for s: int in 18:
			board.draw_circle(from.lerp(to, (s + 1) / 19.0) + Vector2(0, -60.0 * sin(PI * (s + 1) / 19.0)), 2.5, Color(1, 0.85, 0.5, 0.15 + 0.6 * s / 18.0), true, -1.0, true)
		_skill_ghost(to, 44.0, 2)
		board.draw_colored_polygon([to + Vector2(14, 14), to + Vector2(14, 40), to + Vector2(21, 34), to + Vector2(32, 33)], Color(1, 1, 1))
		board.draw_polyline([to + Vector2(14, 14), to + Vector2(14, 40), to + Vector2(21, 34), to + Vector2(32, 33), to + Vector2(14, 14)], Color(0, 0, 0), 1.5, true))
	board.queue_redraw()
	await _shot("8_choosing_them")


func _skill_ghost(at: Vector2, r: float, k: int) -> void:
	var edge: PackedVector2Array = _outline(at, r, "hex")
	var uv: PackedVector2Array = []
	for p: Vector2 in edge:
		uv.append(Vector2(0.5, 0.5) + (p - at) / r * 0.46)
	board.draw_colored_polygon(edge, Color(1, 1, 1, 0.9), uv, load("res://assets/icons/talents/%s.png" % SKILLS[k][0]))
	edge.append_array([edge[0], edge[1]])
	board.draw_polyline(edge, UiStyle.SELECTED_BORDER, 2.5, true)
