class_name GuardianHollow3D
extends EnemyBands3D
## The Guardian's Hollow: the boss that waits there, the helpers it calls, and the seal of thorns in the gate
## behind it. Once the Guardian falls the seal withers and the Ancient Grove stays open for good (saved).
## The place itself is GuardianLayouts.HOLLOW.

signal fight_began
## The Guardian lies (won = true) or went back to sleep.
signal fight_ended(won: bool)

const PLACE: String = "guardian_hollow"
const BOSS: String = "res://data/enemies/corrupted_guardian.tres"
## Who comes at the first and the second call.
const HELPERS: Array[Array] = [["giant_spider", "giant_spider"], ["giant_spider", "giant_spider", "blighted_treant"]]
## They crawl out this far from the middle.
const HELPERS_AT: float = 10.0
const SEAL_SIZE: Vector3 = Vector3(8.4, 6.0, 1.6)

## Another boss has another place and other friends (ReeveFloor3D).
var place: String = PLACE
var boss: String = BOSS
var stands: Vector2 = GuardianLayouts.BOSS_AT
var helpers: Array[Array] = HELPERS

var fallen: bool = false
var guardian: Guardian3D
var _centre: Vector2
var _seal: Node3D
var _glow: OmniLight3D
var _helpers: Array[Enemy3D] = []


func setup(p_world: ForestWorld, p_player: Player3D) -> void:
	_begin(p_world, p_player)
	_centre = WorldPlaces.centre(place)
	var at: Vector2 = _centre + stands
	_add_band(at, [load(boss)], 1.0, -1.0, [Vector3(at.x, at.y, 0.0)])
	_dress()
	guardian = spawn_camp(0)[0] as Guardian3D
	guardian.woke.connect(_on_woke)
	guardian.calmed.connect(_on_calmed)
	guardian.called.connect(_on_called)


## The gate and the light of the place.
func _dress() -> void:
	_close_gate()
	_shine(_centre + Vector2(-3.0, 9.0), _centre + Vector2(0.0, -2.0), 21.0, Color(0.86, 1.0, 0.8), 15.0, 46.0)
	_shine(WorldPlaces.centre("ancient_grove") + Vector2(4.0, 10.0), WorldPlaces.centre("ancient_grove"), 22.0, Color(1.0, 0.86, 0.55), 18.0, 44.0)


## A pale shaft of light from above, so that what is big and dark stands out.
func _shine(from: Vector2, to: Vector2, height: float, color: Color, energy: float, angle: float) -> void:
	var light: SpotLight3D = SpotLight3D.new()
	light.light_color = color
	light.light_energy = energy
	light.spot_range = height * 1.9
	light.spot_angle = angle
	light.spot_attenuation = 0.6
	light.spot_angle_attenuation = 1.4
	light.shadow_enabled = true
	light.shadow_bias = 0.12
	light.shadow_normal_bias = 3.0
	light.light_volumetric_fog_energy = 0.5
	light.distance_fade_enabled = true
	light.distance_fade_begin = 55.0
	light.distance_fade_length = 15.0
	add_child(light)
	light.look_at_from_position(Vector3(from.x, world.height_at(from.x, from.y) + height, from.y), Vector3(to.x, world.height_at(to.x, to.y), to.y))


func is_open() -> bool:
	return _seal == null


## It does not come back, nor do those it called.
func _on_died(e: Enemy3D) -> void:
	_helpers.erase(e)
	if e != guardian:
		enemy_died.emit(e)
		return
	fallen = true
	guardian = null
	_dismiss()
	_wither()
	if _glow != null:
		_glow.visible = false
	fight_ended.emit(true)
	enemy_died.emit(e)


## A warm glow goes with the hero, or he would be lost in the shadow of what he fights.
func _on_woke() -> void:
	if _glow == null:
		_glow = OmniLight3D.new()
		_glow.light_color = Color(1.0, 0.86, 0.64)
		_glow.light_energy = 2.6
		_glow.omni_range = 6.5
		_glow.position = Vector3(0.0, 3.2, 1.8)
		_glow.light_volumetric_fog_energy = 0.0
		player.add_child(_glow)
	_glow.visible = true
	fight_began.emit()


func _on_calmed() -> void:
	_glow.visible = false
	_dismiss()
	fight_ended.emit(false)


func _on_called(phase: int) -> void:
	var who: Array = helpers[mini(phase, helpers.size()) - 1]
	for i: int in who.size():
		var def: EnemyDefinition = load("res://data/enemies/%s.tres" % who[i])
		var p: Vector2 = _nearest_open(_centre + Vector2.from_angle(TAU * (i + 0.25 * phase) / who.size()) * HELPERS_AT, def.body_radius_3d + 0.2)
		var e: Enemy3D = ENEMY_SCENE.instantiate() as Enemy3D
		e.definition = def
		e.world = world
		e.target = player
		e.camp = 0
		e.member = 100 + i
		e.position = Vector3(p.x, world.height_at(p.x, p.y), p.y)
		add_child(e)
		e.died.connect(_on_died)
		_helpers.append(e)
		add_child(_burst(e.position, 1.2))
		enemy_spawned.emit(e)
		e.alert()


func _dismiss() -> void:
	for e: Enemy3D in _helpers:
		if is_instance_valid(e) and not e.is_dead():
			e.set_targeted(false)
			add_child(_burst(e.position, 1.2))
			e.queue_free()
	_helpers.clear()


# ---------------------------------------------------------------- the gate

func _close_gate() -> void:
	var at: Vector2 = _centre + GuardianLayouts.SEAL_AT
	_seal = Node3D.new()
	_seal.name = "Seal"
	add_child(_seal)
	_seal.position = Vector3(at.x, world.height_at(at.x, at.y), at.y)
	var mesh: MeshInstance3D = MeshInstance3D.new()
	mesh.mesh = world.scatter.kit_mesh("boss_seal_01")
	mesh.position.y = -GuardianLayouts.SUNK
	mesh.visibility_range_end = 110.0
	_seal.add_child(mesh)
	var body: StaticBody3D = StaticBody3D.new()
	var shape: CollisionShape3D = CollisionShape3D.new()
	var box: BoxShape3D = BoxShape3D.new()
	box.size = SEAL_SIZE
	shape.shape = box
	shape.position.y = SEAL_SIZE.y * 0.5 - 0.5
	body.add_child(shape)
	_seal.add_child(body)


## The thorns let go: they shake, sink into the ground and leave the way free.
func _wither() -> void:
	if _seal == null:
		return
	var seal: Node3D = _seal
	_seal = null
	var mesh: Node3D = seal.get_child(0)
	var tw: Tween = create_tween()
	tw.tween_interval(2.6)
	tw.tween_callback(func() -> void: add_child(_burst(seal.position, 4.0)))
	for i: int in 8:
		tw.tween_property(mesh, "position:x", 0.06 * (1.0 if i % 2 == 0 else -1.0), 0.06)
	tw.tween_property(mesh, "position:y", -10.5, 3.4).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.parallel().tween_property(mesh, "scale", Vector3(0.8, 1.0, 0.7), 3.4)
	tw.tween_callback(seal.queue_free)


func _burst(at: Vector3, width: float) -> CPUParticles3D:
	var p: CPUParticles3D = CPUParticles3D.new()
	var box: BoxMesh = BoxMesh.new()
	box.size = Vector3(0.12, 0.08, 0.1)
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = Color(0.2, 0.16, 0.1)
	m.roughness = 1.0
	p.mesh = box
	p.material_override = m
	p.position = at
	p.amount = int(40 * width)
	p.lifetime = 1.1
	p.one_shot = true
	p.explosiveness = 0.85
	p.direction = Vector3.UP
	p.spread = 45.0
	p.initial_velocity_min = 2.0
	p.initial_velocity_max = 5.5
	p.gravity = Vector3(0.0, -11.0, 0.0)
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	p.emission_box_extents = Vector3(width, 0.1, 0.6)
	p.emitting = true
	p.finished.connect(p.queue_free)
	return p


# ---------------------------------------------------------------- saving

func save_state() -> Dictionary:
	return {"fallen": fallen}


func load_state(state: Dictionary) -> void:
	if not state.get("fallen", false) or fallen:
		return
	fallen = true
	if guardian != null:
		guardian.queue_free()
		remove_child(guardian)
		guardian = null
	if _seal != null:
		_seal.queue_free()
		_seal = null
