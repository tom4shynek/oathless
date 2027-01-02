class_name BuildMode
extends Node3D
## Building with the hammer: while the Building Hammer is in hand the build menu is open, the piece
## chosen in it follows the cursor as a see-through ghost (green: it may stand there, red: it may not,
## and why), a grid shows the cells round it. Left click places it (one piece from the backpack),
## R / Q turn it, right click puts it away, X takes pieces down (they come back to the backpack),
## Esc leaves for the weapon held before. Where a piece may go is BuildSnap's; the pieces are BaseBuilder's.
## What stands freely turns by 15 degrees with R and by one with Shift + wheel.
## start() puts one thing up without the hammer (a station or a chest from the backpack or the action bar): no menu, only
## the ghost; it ends when there is none left, or with the right button or Esc.
## Its keys are taken before the player's (it is added after PlayerInput), so a click never swings the hammer.

signal toggled(on: bool)
signal chosen_changed(def: BuildPieceDefinition)
## What the cursor says now: the piece's name, or why it can't stand there ("" = nothing).
signal hint_changed(text: String, good: bool)
signal placed(rec: Dictionary)
signal taken_down(def: BuildPieceDefinition)
## Tab / Shift+Tab: the menu shows the next tab.
signal tab_step(by: int)

const HAMMER: String = "building_hammer"
const GHOST_SHADER: Shader = preload("res://assets/shaders/fx/build_ghost.gdshader")
const GRID_SHADER: Shader = preload("res://assets/shaders/fx/build_grid.gdshader")
const GOOD: Color = Color(0.45, 1.0, 0.55)
const BAD: Color = Color(1.0, 0.32, 0.26)
const TAKE: Color = Color(1.0, 0.62, 0.22)
## Half the side of the grid round the cursor (m).
const GRID_HALF: int = 12

var base: BaseBuilder
var world: ForestWorld
var player: Player3D
var camera: Camera3D
var active: bool = false
var chosen: BuildPieceDefinition
var dismantling: bool = false
var turn: int = 0
## Degrees more than the steps of `turn`, for what stands freely.
var fine: float = 0.0
## Putting up one thing without the hammer (start).
var single: bool = false
## func(def) -> bool: does the menu show this piece? (Main: stations the story has not taught yet it does not.)
var shows: Callable = func(_def: BuildPieceDefinition) -> bool: return true
var _pan: float = 0.0
## The last answer of BuildSnap for the chosen piece ({} = none).
var fit: Dictionary = {}
## The piece under the cursor while taking down ({} = none).
var hover: Dictionary = {}
## Where the cursor is; tests and the showcase set it instead of the mouse (null = the mouse).
var aim: Variant = null

var _snap: BuildSnap
var _ghost: MeshInstance3D
var _ghost_mat: ShaderMaterial
var _take_mat: Material
var _grid: MeshInstance3D
var _grid_mat: ShaderMaterial
var _grid_at: Vector2i = Vector2i(999999, 0)
var _hint: String = ""
var _hint_good: bool = true


func setup(builder: BaseBuilder, who: Player3D, cam: Camera3D) -> void:
	base = builder
	world = builder.world
	player = who
	camera = cam
	_snap = BuildSnap.new(builder)
	_ghost_mat = ShaderMaterial.new()
	_ghost_mat.shader = GHOST_SHADER
	var take: StandardMaterial3D = StandardMaterial3D.new()  # the piece about to come down: warm and half see-through
	take.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	take.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	take.cull_mode = BaseMaterial3D.CULL_DISABLED
	take.albedo_color = Color(TAKE, 0.55)
	_take_mat = take
	_ghost = MeshInstance3D.new()
	_ghost.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_ghost.visible = false
	add_child(_ghost)
	_grid_mat = ShaderMaterial.new()
	_grid_mat.shader = GRID_SHADER
	_grid_mat.set_shader_parameter("grid_yaw", BaseBuilder.GRID_YAW)
	_grid_mat.set_shader_parameter("cell", BuildPieceDefinition.STEP)
	_grid = MeshInstance3D.new()
	_grid.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_grid.material_override = _grid_mat
	_grid.visible = false
	add_child(_grid)
	player.tools.tool_changed.connect(func(_i: int, item: ItemDefinition) -> void:
		if single:
			set_active(false)
		set_active(item != null and item.id == HAMMER))
	set_active(player.tools.selected_item() != null and player.tools.selected_item().id == HAMMER)


func set_active(on: bool) -> void:
	if on == active:
		return
	active = on
	if not on:
		choose(null)
		set_dismantling(false)
		single = false
	toggled.emit(on)


## Puts up a thing from the backpack straight away. False = it can't be put up.
func start(item: ItemDefinition) -> bool:
	var def: BuildPieceDefinition = BuildPieceDefinition.of_item(item)
	if def == null or owned(def) <= 0 or player.is_dead():
		return false
	if not active:
		single = true
		set_active(true)
	turn = -roundi(rad_to_deg(BaseBuilder.GRID_YAW) / def.turn_step)  # its front to the camera
	fine = 0.0
	choose(def)
	return true


## Ends what start() began.
func _finish_single() -> void:
	if single:
		set_active(false)


## Which way a free piece looks, in degrees from facing the camera.
func angle() -> int:
	return posmod(roundi(rad_to_deg(fit.get("yaw", 0.0))), 360)


func choose(def: BuildPieceDefinition) -> void:
	chosen = def
	if def != null:
		dismantling = false
		_ghost.mesh = base.mesh_of(def)
		_ghost.material_override = _ghost_mat
	_ghost.visible = false
	fit = {}
	_set_hover({})
	chosen_changed.emit(def)


func set_dismantling(on: bool) -> void:
	dismantling = on
	if on and chosen != null:
		choose(null)
	if not on:
		_set_hover({})
	chosen_changed.emit(chosen)


## How many of a piece the backpack can build: pieces of it made earlier, and as many as its material is enough for.
func owned(def: BuildPieceDefinition) -> int:
	if def == null or def.item == null:
		return 0
	var n: int = player.inventory.get_amount(def.item.id)
	if def.material != null and def.cost > 0:
		n += player.inventory.get_amount(def.material.id) / def.cost
	return n


## What taking a piece down gives back: its material, or the piece itself.
static func refund(def: BuildPieceDefinition) -> Array:
	if def.material != null and def.cost > 0:
		return [def.material, def.cost]
	return [def.item, 1]


# ---------------------------------------------------------------- keys

func _unhandled_input(event: InputEvent) -> void:
	if not active or player.is_dead():
		return
	var mb: InputEventMouseButton = event as InputEventMouseButton
	if mb != null and mb.pressed:
		if mb.button_index == MOUSE_BUTTON_LEFT:
			if chosen != null:
				place()
			elif dismantling:
				take_down()
			_eat()
		elif mb.button_index == MOUSE_BUTTON_RIGHT:
			if single:
				_finish_single()
			elif chosen != null:
				choose(null)
			elif dismantling:
				set_dismantling(false)
			_eat()
		elif mb.shift_pressed and _turns_freely():  # a Mac turns Shift + wheel sideways
			if mb.button_index == MOUSE_BUTTON_WHEEL_UP or mb.button_index == MOUSE_BUTTON_WHEEL_LEFT:
				fine += 1.0
				_eat()
			elif mb.button_index == MOUSE_BUTTON_WHEEL_DOWN or mb.button_index == MOUSE_BUTTON_WHEEL_RIGHT:
				fine -= 1.0
				_eat()
		return
	var pan: InputEventPanGesture = event as InputEventPanGesture  # two fingers on a trackpad
	if pan != null and pan.shift_pressed and _turns_freely():
		_pan += pan.delta.x + pan.delta.y
		var steps: float = floorf(absf(_pan)) * signf(_pan)
		fine -= steps
		_pan -= steps
		_eat()
		return
	var key: InputEventKey = event as InputEventKey
	if key == null or not key.pressed or key.echo:
		return
	if single and key.physical_keycode in [KEY_X, KEY_TAB]:
		return
	match key.physical_keycode:
		KEY_R:
			turn += -1 if key.shift_pressed else 1
			_eat()
		KEY_Q:
			turn -= 1
			_eat()
		KEY_X:
			set_dismantling(not dismantling)
			_eat()
		KEY_TAB:
			tab_step.emit(-1 if key.shift_pressed else 1)
			_eat()
		KEY_ESCAPE:
			if single:
				_finish_single()
			elif chosen != null:
				choose(null)
			elif dismantling:
				set_dismantling(false)
			else:
				leave()
			_eat()


func _turns_freely() -> bool:
	return chosen != null and chosen.snap == "free"


func _eat() -> void:
	get_viewport().set_input_as_handled()


## Back to what was in hand before the hammer.
func leave() -> void:
	var tools: ToolBelt = player.tools
	if tools.previous >= 0 and tools.select(tools.previous):
		return
	for i: int in tools.slots.size():
		if tools.slots[i] != null and tools.slots[i].id != HAMMER and tools.select(i):
			return
	set_active(false)


# ---------------------------------------------------------------- placing

func place() -> bool:
	if chosen == null or fit.is_empty() or not fit["ok"]:
		return false
	if owned(chosen) <= 0:
		return false
	# A piece made earlier goes first, then the material.
	if not player.inventory.remove(chosen.item.id, 1):
		if chosen.material == null or not player.inventory.remove(chosen.material.id, chosen.cost):
			return false
	var rec: Dictionary = base.add(chosen, fit["pos"], fit["yaw"], fit["key"])
	if fit.get("on", "") != "":
		rec["on"] = fit["on"]
	_pop(rec["node"])
	placed.emit(rec)
	if single and owned(chosen) <= 0:
		_finish_single()
	else:
		_refresh()
	return true


func take_down() -> bool:
	if hover.is_empty():
		return false
	var rec: Dictionary = hover
	_set_hover({})
	var all: Array[Dictionary] = base.depends_on(rec)
	all.append(rec)
	if all.any(BaseBuilder.is_full):
		_say("Empty the chest first", false)
		return false
	var room: Dictionary[ItemDefinition, int] = {}
	for r: Dictionary in all:
		var back: Array = refund(r["def"])
		room[back[0]] = room.get(back[0], 0) + int(back[1])
	for item: ItemDefinition in room:
		if player.inventory.space_for(item) < room[item]:
			_say("The backpack is full", false)
			return false
	for r: Dictionary in all:
		var def: BuildPieceDefinition = r["def"]
		base.remove(r)
		var back: Array = refund(def)
		if back[0] != null:
			var left: int = player.inventory.add(back[0], back[1])
			if left == 0:
				player.pickup.picked_up.emit(back[0], back[1])
		taken_down.emit(def)
	_refresh()
	return true


## A placed piece settles in: up from a little low, a touch big, then still.
func _pop(node: Node3D) -> void:
	var to: Vector3 = node.position
	node.position = to - Vector3(0, 0.25, 0)
	node.scale = Vector3.ONE * 0.94
	var tw: Tween = node.create_tween().set_parallel().set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(node, "position", to, 0.28)
	tw.tween_property(node, "scale", Vector3.ONE, 0.28)


# ---------------------------------------------------------------- every frame

func _process(_delta: float) -> void:
	if single and (player.is_dead() or owned(chosen) <= 0):
		_finish_single()
	if not active:
		_ghost.visible = false
		_grid.visible = false
		return
	_refresh()


func _refresh() -> void:
	var ray: Array = _ray()
	if ray.is_empty():
		return
	var ground: Vector3 = _ground(ray[0], ray[1])
	var hit: Dictionary = _pick(ray[0], ray[1])
	if dismantling:
		_ghost.visible = false
		var rec: Dictionary = base.piece_of(hit.get("collider", null))
		if rec.is_empty():  # the floor under the cursor, then
			var c: Vector2i = BaseBuilder.cell_of(Vector2(ground.x, ground.z))
			rec = base.floors.get(c, {})
		_set_hover(rec)
		if BaseBuilder.is_full(rec):
			_say("Empty the chest first", false)
		else:
			var def: BuildPieceDefinition = rec.get("def")
			_say("" if def == null else "Take down " + def.item.display_name if def.npc == "" else "%s  ·  take the oath back into the backpack" % NpcDefinition.by_id(def.npc).display_name, true)
		_show_grid(false, ground)
		return
	if chosen == null:
		_ghost.visible = false
		_show_grid(false, ground)
		_say("", true)
		return
	fit = _snap.fit(chosen, ground, ray, hit, turn, player.global_position, fine)
	var ok: bool = fit["ok"] and owned(chosen) > 0
	_ghost.visible = true
	_ghost.global_transform = Transform3D(Basis(Vector3.UP, fit["yaw"]), fit["pos"])
	if chosen.snap == "door" or chosen.snap == "gate":
		_ghost.global_transform = Transform3D(Basis(Vector3.UP, fit["yaw"]), fit["pos"])
	_ghost_mat.set_shader_parameter("tint", GOOD if ok else BAD)
	var missing: String = ("Needs %d %s, made at %s" % [chosen.cost, chosen.material.display_name, chosen.maker()]) if chosen.material != null else "None in the backpack, " + chosen.from_where()
	var why: String = fit["why"] if not fit["ok"] else (missing if owned(chosen) <= 0 else "")
	_say(why if why != "" else "%s  ·  %d%s" % [chosen.item.display_name, owned(chosen), "  ·  %d°" % angle() if _turns_freely() else ""], why == "")
	_show_grid(chosen.is_structure(), fit["pos"], BaseBuilder.turned_size(chosen, fit["yaw"]))


func _say(text: String, good: bool) -> void:
	if text != _hint or good != _hint_good:
		_hint = text
		_hint_good = good
		hint_changed.emit(text, good)


func _set_hover(rec: Dictionary) -> void:
	if rec == hover:
		return
	if not hover.is_empty() and is_instance_valid(hover.get("mesh")):
		(hover["mesh"] as MeshInstance3D).material_override = null
		if (hover["def"] as BuildPieceDefinition).npc != "":
			(hover["mesh"] as MeshInstance3D).layers = 0
	hover = rec
	if not hover.is_empty():
		(hover["mesh"] as MeshInstance3D).material_override = _take_mat
		(hover["mesh"] as MeshInstance3D).layers = 1  # (one of the people: their piece is not seen otherwise)


## [from, dir] of the cursor's ray, or [] off the screen.
func _ray() -> Array:
	if aim is Vector3:  # tests and pictures aim from straight above
		return [(aim as Vector3) + Vector3(0, 40, 0.001), Vector3.DOWN]
	if camera == null:
		return []
	var mouse: Vector2 = get_viewport().get_mouse_position()
	return [camera.project_ray_origin(mouse), camera.project_ray_normal(mouse)]


## Where the ray meets the ground (or a floor).
func _ground(from: Vector3, dir: Vector3) -> Vector3:
	var below: Callable = func(p: Vector3) -> bool:
		return p.y <= maxf(world.height_at(p.x, p.z), base.floor_at(p.x, p.z))
	var t0: float = 0.0
	var t1: float = -1.0
	var t: float = 0.0
	while t < 160.0:
		t += 0.75
		if below.call(from + dir * t):
			t1 = t
			break
		t0 = t
	if t1 < 0.0:
		return from + dir * 30.0
	for i: int in 10:
		var mid: float = (t0 + t1) * 0.5
		if below.call(from + dir * mid):
			t1 = mid
		else:
			t0 = mid
	return from + dir * t1


## The built piece the ray hits first ({collider, position} or {}).
func _pick(from: Vector3, dir: Vector3) -> Dictionary:
	var q: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(from, from + dir * 160.0, BaseBuilder.PICK_LAYER)
	var hit: Dictionary = get_world_3d().direct_space_state.intersect_ray(q)
	if hit.is_empty():
		return {}
	var rec: Dictionary = base.piece_of(hit["collider"])
	if not rec.is_empty() and not (rec["mesh"] as MeshInstance3D).is_visible_in_tree():
		return {}  # a hidden roof
	return hit


## The grid lies on the ground round the cursor, rebuilt when the cursor goes to another cell; what the chosen
## piece would cover (size, turned, in the grid's frame) shows brighter.
func _show_grid(on: bool, at: Vector3, size: Vector2 = Vector2.ZERO) -> void:
	_grid.visible = on
	if not on:
		return
	_grid_mat.set_shader_parameter("focus", at)
	var g: Vector2 = BaseBuilder.to_grid(Vector2(at.x, at.z))
	var half: Vector2 = size.max(Vector2.ONE * 0.3) / 2.0
	_grid_mat.set_shader_parameter("area", Vector4(g.x - half.x, g.y - half.y, g.x + half.x, g.y + half.y))
	var c: Vector2i = Vector2i(floori(at.x), floori(at.z))
	if c == _grid_at:
		return
	_grid_at = c
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n: int = GRID_HALF * 2
	var h: Array[float] = []
	for j: int in n + 1:
		for i: int in n + 1:
			var x: float = c.x - GRID_HALF + i
			var z: float = c.y - GRID_HALF + j
			h.append(maxf(world.height_at(x, z), base.floor_at(x, z)) + 0.07)
	for j: int in n:
		for i: int in n:
			var x: float = c.x - GRID_HALF + i
			var z: float = c.y - GRID_HALF + j
			var a: Vector3 = Vector3(x, h[j * (n + 1) + i], z)
			var b: Vector3 = Vector3(x + 1, h[j * (n + 1) + i + 1], z)
			var d: Vector3 = Vector3(x, h[(j + 1) * (n + 1) + i], z + 1)
			var e: Vector3 = Vector3(x + 1, h[(j + 1) * (n + 1) + i + 1], z + 1)
			for p: Vector3 in [a, b, e, a, e, d]:
				st.add_vertex(p)
	_grid.mesh = st.commit()
