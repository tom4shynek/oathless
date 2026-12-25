class_name AmbientLife
extends Node3D
## The small life round the player that makes the woods feel lived in: flocks crossing the
## sky, birds bursting up from the undergrowth, crows circling over the battlefields and the
## beacon, butterflies in the meadows, leaves falling in the leafy woods, motes in the light;
## and what goes with it to the ear: birdsong and wind, the brook nearby, rain in a storm.
## Asks only the world (terrain, regions); WorldEvents sets `storm`.

const FLAP_SHADER: Shader = preload("res://assets/shaders/fx/flapping.gdshader")
const SOUNDS: String = "res://assets/audio/"
## Seconds between two flocks over the sky, and between two startled birds (moving in the woods).
const FLOCK_EVERY: Vector2 = Vector2(18.0, 45.0)
const STARTLE_EVERY: Vector2 = Vector2(14.0, 34.0)
## Where crows wheel (places, landmarks by name) and how far away they can still be seen.
const CROW_PLACES: Array[String] = ["old_battlefield", "field_of_crows", "forsaken_hamlet", "witch_hollow"]
const CROW_SEEN: float = 240.0
## Woods whose leaves fall, and their colours.
const LEAFY: Dictionary = {"autumn": [Color("#b0602a"), Color("#d6a03a")], "oldwood": [Color("#8a8a2e"), Color("#a0582a")],
	"fernwood": [Color("#7d8a34"), Color("#a88a3a")], "birchwood": [Color("#c9b04a"), Color("#a3a23e")],
	"mixed": [Color("#7f8636"), Color("#9a6a30")], "meadow": [Color("#8a8a2e"), Color("#a0582a")], "deadfall": [Color("#9a8a3a"), Color("#7a6a30")]}

var world: ForestWorld
## Whom the birds take fright at (set by main).
var player: Node3D
## 0 .. 1: how much a storm is on (WorldEvents): the rain, fewer birds, more wind.
var storm: float = 0.0
## 0 .. 1: how much it is night (WorldAmbience): the birds sleep.
var night: float = 0.0
var flocks: Array[Dictionary] = []
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _next_flock: float = 6.0
var _next_startle: float = 8.0
var _leaves: GPUParticles3D
var _butterflies: GPUParticles3D
var _motes: GPUParticles3D
var _rain: GPUParticles3D
var _songs: AudioStreamPlayer
var _wind: AudioStreamPlayer
var _rain_sound: AudioStreamPlayer
var _brook: AudioStreamPlayer3D
var _wings: AudioStreamPlayer3D
var _crow_call: AudioStreamPlayer3D
var _next_caw: float = 5.0
var _last_at: Vector2 = Vector2.INF
var _bird_mesh: ArrayMesh
var _crow_mat: ShaderMaterial
var _bird_mat: ShaderMaterial
var _goose_mat: ShaderMaterial


func setup(p_world: ForestWorld) -> void:
	world = p_world
	_rng.seed = 2611
	_bird_mesh = _make_bird()
	_bird_mat = _flap_material(Color(0.16, 0.14, 0.12), 11.0)
	_crow_mat = _flap_material(Color(0.05, 0.05, 0.055), 6.0)
	_goose_mat = _flap_material(Color(0.2, 0.19, 0.17), 4.5)
	_leaves = _make_leaves()
	_butterflies = _make_butterflies()
	_motes = _make_motes()
	_rain = _make_rain()
	_songs = _loop("forest_day", -9.0, GameSettings.FOREST)
	_wind = _loop("wind_high", -40.0, GameSettings.WEATHER)
	_rain_sound = _loop("rain", -60.0, GameSettings.WEATHER)
	_brook = AudioStreamPlayer3D.new()
	_brook.stream = _looping(load(SOUNDS + "brook.wav"))
	_brook.unit_size = 4.0
	_brook.max_distance = 34.0
	_brook.volume_db = -16.0  # heard from where the hero stands (SoundPlayer)
	_brook.max_db = -12.0
	add_child(_brook)
	_brook.play()
	_wings = AudioStreamPlayer3D.new()
	_wings.stream = load(SoundBank.file("wing_burst", 1))
	_wings.unit_size = 6.0
	_wings.volume_db = -8.0
	_wings.max_db = -8.0
	add_child(_wings)
	_crow_call = AudioStreamPlayer3D.new()
	_crow_call.stream = load(SoundBank.file("crow_call", 1))
	_crow_call.unit_size = 30.0
	_crow_call.max_distance = 220.0
	_crow_call.volume_db = -6.0
	_crow_call.max_db = -6.0
	add_child(_crow_call)
	for near: AudioStreamPlayer3D in [_brook, _wings, _crow_call]:
		near.bus = GameSettings.bus(GameSettings.FOREST)
	for id: String in CROW_PLACES:
		_crows(WorldPlaces.centre(id), 9)
	for mark: Dictionary in WorldPlaces.LANDMARKS:
		if mark.has("fire"):
			_crows(mark["at"], 5, 30.0)


# ---------------------------------------------------------------- every frame

func _process(delta: float) -> void:
	var cam: Camera3D = get_viewport().get_camera_3d()
	if cam == null:
		return
	var eye: Vector3 = cam.global_position
	var look: Vector3 = -cam.global_basis.z
	var reach: float = minf(14.0 if look.y > -0.2 else (eye.y - world.height_at(eye.x, eye.z)) / -look.y, 30.0)
	var at3: Vector3 = eye + look * reach
	var at: Vector2 = Vector2(at3.x, at3.z)
	var ground: float = world.height_at(at.x, at.y)
	var region: String = world.scatter.region(at.x, at.y)
	var tainted: bool = world.terrain.taint(at) > 0.2
	var fair: bool = not tainted and storm < 0.5
	var open: float = world.terrain.opening_mask(at)
	# Leaves where the woods drop them, butterflies where the sun reaches the grass, motes in the air.
	_leaves.global_position = Vector3(at.x, ground + 9.0, at.y)
	_leaves.emitting = fair and LEAFY.has(region) and open < 0.5
	if _leaves.emitting:
		var c: Array = LEAFY[region]
		var g: Gradient = ((_leaves.process_material as ParticleProcessMaterial).color_initial_ramp as GradientTexture1D).gradient
		g.set_color(0, c[0])
		g.set_color(1, c[1])
	_butterflies.global_position = Vector3(at.x, ground + 1.0, at.y)
	_butterflies.emitting = fair and storm < 0.1 and (open > 0.35 or region in ["meadow", "deadfall", "hill"])
	_motes.global_position = Vector3(at.x, ground + 2.5, at.y)
	_motes.emitting = fair
	_rain.global_position = Vector3(eye.x, eye.y + 9.0, eye.z) + look * 6.0
	_rain.emitting = storm > 0.15
	_rain.amount_ratio = clampf(storm, 0.0, 1.0)
	_sound(delta, at, region, tainted)
	_flocks(delta, eye, at, fair)


func _sound(delta: float, at: Vector2, region: String, tainted: bool) -> void:
	var k: float = 1.0 - exp(-delta * 0.8)
	var birds: float = 0.0 if tainted else (1.0 - storm * 0.85) * (1.0 - night) * (0.65 if region in ["pinewood", "plateau", "darkspruce"] else 1.0)
	var windy: float = clampf((0.55 if region in ["pinewood", "plateau", "hill", "wolfwood"] else 0.18) + storm * 0.8, 0.0, 1.0)
	_songs.volume_db = lerpf(_songs.volume_db, linear_to_db(maxf(birds, 0.001)) - 9.0, k)
	_wind.volume_db = lerpf(_wind.volume_db, linear_to_db(maxf(windy, 0.001)) - 8.0, k)
	_rain_sound.volume_db = lerpf(_rain_sound.volume_db, linear_to_db(maxf(storm, 0.001)) - 3.0, k)
	if _last_at == Vector2.INF or at.distance_to(_last_at) > 3.0:
		_last_at = at
		var best: float = 40.0
		var where: Vector2 = Vector2.INF
		for bed: PackedVector2Array in world.terrain.streams:
			for i: int in range(0, bed.size(), 2):
				var d: float = bed[i].distance_to(at)
				if d < best:
					best = d
					where = bed[i]
		_brook.global_position = Vector3(where.x, world.height_at(where.x, where.y) + 0.3, where.y) if where != Vector2.INF else Vector3(0, -500, 0)


# ---------------------------------------------------------------- birds

func _flocks(delta: float, eye: Vector3, at: Vector2, fair: bool) -> void:
	_next_flock -= delta
	_next_startle -= delta
	if _next_flock <= 0.0:
		_next_flock = _rng.randf_range(FLOCK_EVERY.x, FLOCK_EVERY.y) * (2.5 if not fair else 1.0)
		if fair:
			_crossing(eye)
	if player != null and is_instance_valid(player) and _next_startle <= 0.0 and fair:
		var p: Vector2 = Vector2(player.global_position.x, player.global_position.z)
		if world.scatter.density(p.x, p.y) > 0.25 or world.scatter.region(p.x, p.y) in ["meadow", "deadfall"]:
			_next_startle = _rng.randf_range(STARTLE_EVERY.x, STARTLE_EVERY.y)
			_startle(player.global_position, -player.global_basis.z)
	_next_caw -= delta
	var t: float = Time.get_ticks_msec() / 1000.0
	for i: int in range(flocks.size() - 1, -1, -1):
		var f: Dictionary = flocks[i]
		var mm: MultiMesh = (f["node"] as MultiMeshInstance3D).multimesh
		var n: int = mm.instance_count
		if f["kind"] == "circle":
			var c: Vector3 = f["at"]
			var seen: bool = Vector2(c.x, c.z).distance_to(Vector2(eye.x, eye.z)) < CROW_SEEN
			(f["node"] as Node3D).visible = seen
			if not seen:
				continue
			if _next_caw <= 0.0 and night < 0.5 and Vector2(c.x, c.z).distance_to(Vector2(eye.x, eye.z)) < 120.0:
				_next_caw = _rng.randf_range(9.0, 22.0)
				_crow_call.global_position = c
				_crow_call.pitch_scale = _rng.randf_range(0.9, 1.08)
				_crow_call.play()
			for k: int in n:
				var o: Vector4 = f["slots"][k]  # radius, speed, height, phase
				var a: float = t * o.y + o.w
				var p: Vector3 = c + Vector3(cos(a) * o.x, o.z + sin(t * 0.7 + o.w) * 1.5, sin(a) * o.x)
				var dir: Vector3 = Vector3(-sin(a), 0.0, cos(a)) * signf(o.y)
				var bank: Basis = Basis.looking_at(dir, Vector3.UP).rotated(dir, -0.35 * signf(o.y))
				mm.set_instance_transform(k, Transform3D(bank.scaled(Vector3.ONE * f["size"]), p - (f["node"] as Node3D).global_position))
				mm.set_instance_custom_data(k, Color(o.w / TAU, 1.0 if fmod(t * 0.5 + o.w, 3.0) < 1.0 else 0.0, 0, 0))
			continue
		f["t"] = float(f["t"]) + delta
		var u: float = float(f["t"]) / float(f["dur"])
		if u >= 1.0:
			(f["node"] as Node).queue_free()
			flocks.remove_at(i)
			continue
		var from: Vector3 = f["from"]
		var to: Vector3 = f["to"]
		var mid: Vector3 = f["mid"]
		var ease: float = u if f["kind"] == "cross" else 1.0 - pow(1.0 - u, 1.6)
		var centre: Vector3 = from.lerp(mid, ease).lerp(mid.lerp(to, ease), ease)
		var ahead: Vector3 = from.lerp(mid, minf(ease + 0.01, 1.0)).lerp(mid.lerp(to, minf(ease + 0.01, 1.0)), minf(ease + 0.01, 1.0))
		var dir: Vector3 = (ahead - centre).normalized()
		if dir.length() < 0.5:
			dir = (to - from).normalized()
		var basis: Basis = Basis.looking_at(dir, Vector3.UP)
		for k: int in n:
			var off: Vector3 = f["slots"][k]
			var wob: Vector3 = Vector3(sin(t * 1.3 + k), sin(t * 1.7 + k * 2.0) * 0.6, cos(t * 1.1 + k)) * 0.6
			var spread: float = 1.0 if f["kind"] == "cross" else lerpf(0.3, 1.6, u)
			var p: Vector3 = centre + basis * (off * spread) + wob
			mm.set_instance_transform(k, Transform3D(basis.scaled(Vector3.ONE * f["size"]), p - (f["node"] as Node3D).global_position))
			var beating: float = 1.0 if f["kind"] == "startle" or fmod(t * 0.8 + k * 0.37, 2.2) < 1.3 else 0.0
			mm.set_instance_custom_data(k, Color(fposmod(k * 0.27, 1.0), beating, 0, 0))


## A flock high over the trees, from one side of the sky to the other, passing near.
func _crossing(eye: Vector3) -> void:
	var side: Vector2 = Vector2.from_angle(_rng.randf() * TAU)
	var pass_by: Vector2 = Vector2(eye.x, eye.z) + side.orthogonal() * _rng.randf_range(-30.0, 30.0)
	var h: float = world.height_at(pass_by.x, pass_by.y) + _rng.randf_range(24.0, 38.0)
	var from: Vector3 = Vector3(pass_by.x - side.x * 150.0, h, pass_by.y - side.y * 150.0)
	var to: Vector3 = Vector3(pass_by.x + side.x * 150.0, h + _rng.randf_range(-6.0, 6.0), pass_by.y + side.y * 150.0)
	var n: int = _rng.randi_range(6, 14)
	var slots: Array[Vector3] = []
	for k: int in n:  # a loose V or a straggling line
		var row: int = (k + 1) / 2
		slots.append(Vector3((row * 2.6) * (1 if k % 2 == 0 else -1), _rng.randf_range(-0.6, 0.6), row * 2.4) + Vector3(_rng.randf_range(-0.5, 0.5), 0, _rng.randf_range(-0.5, 0.5)))
	# Big birds go over the forest in a skein (geese, herons); a small flock lower down, now and then.
	var big: bool = _rng.randf() < 0.6
	if not big:
		from.y -= 8.0
		to.y -= 8.0
	_flock("cross", from, (from + to) * 0.5 + Vector3(0, 4.0, 0), to, slots, 300.0 / _rng.randf_range(11.0, 15.0), 2.6 if big else 1.1, _goose_mat if big else _bird_mat)


## A few birds burst up out of the undergrowth ahead of whoever walks there.
func _startle(at: Vector3, facing: Vector3) -> void:
	var ahead: Vector2 = Vector2(at.x + facing.x * 7.0, at.z + facing.z * 7.0) + Vector2(_rng.randf_range(-3, 3), _rng.randf_range(-3, 3))
	var from: Vector3 = Vector3(ahead.x, world.height_at(ahead.x, ahead.y) + 0.6, ahead.y)
	var away: Vector2 = Vector2(facing.x, facing.z).normalized().rotated(_rng.randf_range(-1.0, 1.0))
	var to: Vector3 = from + Vector3(away.x * 70.0, 26.0, away.y * 70.0)
	var slots: Array[Vector3] = []
	for k: int in _rng.randi_range(3, 6):
		slots.append(Vector3(_rng.randf_range(-1.2, 1.2), _rng.randf_range(-0.8, 0.8), _rng.randf_range(-1.2, 1.2)))
	_flock("startle", from, from + Vector3(away.x * 6.0, 9.0, away.y * 6.0), to, slots, 4.5, 0.8, _bird_mat)
	_wings.global_position = from
	_wings.pitch_scale = _rng.randf_range(0.92, 1.1)
	_wings.play()


func _crows(at: Vector2, n: int, height: float = 24.0) -> void:
	var c: Vector3 = Vector3(at.x, world.height_at(at.x, at.y) + height, at.y)
	var slots: Array[Vector4] = []
	for k: int in n:
		slots.append(Vector4(_rng.randf_range(8.0, 20.0), _rng.randf_range(0.25, 0.42) * (1.0 if k % 4 != 0 else -1.0), _rng.randf_range(-4.0, 5.0), _rng.randf() * TAU))
	var f: Dictionary = _flock("circle", c, c, c, [], 1.0, 1.5, _crow_mat, n)
	f["at"] = c
	f["slots"] = slots


func _flock(kind: String, from: Vector3, mid: Vector3, to: Vector3, slots: Array, dur: float, size: float, mat: Material, count: int = -1) -> Dictionary:
	var mm: MultiMesh = MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = _bird_mesh
	mm.instance_count = count if count > 0 else slots.size()
	var node: MultiMeshInstance3D = MultiMeshInstance3D.new()
	node.name = "Flock_" + kind
	node.multimesh = mm
	node.material_override = mat
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.position = from
	node.custom_aabb = AABB(Vector3(-400, -100, -400), Vector3(800, 300, 800))
	add_child(node)
	var f: Dictionary = {"kind": kind, "node": node, "from": from, "mid": mid, "to": to, "slots": slots, "t": 0.0, "dur": dur, "size": size}
	flocks.append(f)
	return f


## A bird as it is seen against the sky: a body with a head, a fanned tail, and wings in two parts
## (arm and hand, the hand swept back, a little V). UV2.x = how far out along the wing.
func _make_bird() -> ArrayMesh:
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var tri: Callable = func(a: Vector3, b: Vector3, c: Vector3, wa: float, wb: float, wc: float) -> void:
		var n: Vector3 = (b - a).cross(c - a).normalized()
		for v: Array in [[a, wa], [b, wb], [c, wc]]:
			st.set_uv2(Vector2(v[1], 0.0))
			st.set_normal(n if n.y >= 0.0 else -n)
			st.add_vertex(v[0])
	# Body: a spindle from beak to rump, four sides.
	var ring: Array[Vector3] = [Vector3(0, 0.028, 0), Vector3(0.032, 0, 0), Vector3(0, -0.026, 0), Vector3(-0.032, 0, 0)]
	var stations: Array = [[-0.2, 0.15], [-0.16, 0.55], [-0.1, 0.9], [0.0, 1.0], [0.1, 0.7], [0.16, 0.35]]
	for k: int in stations.size() - 1:
		for q: int in 4:
			var a0: Vector3 = ring[q] * float(stations[k][1]) + Vector3(0, 0, stations[k][0])
			var a1: Vector3 = ring[(q + 1) % 4] * float(stations[k][1]) + Vector3(0, 0, stations[k][0])
			var b0: Vector3 = ring[q] * float(stations[k + 1][1]) + Vector3(0, 0, stations[k + 1][0])
			var b1: Vector3 = ring[(q + 1) % 4] * float(stations[k + 1][1]) + Vector3(0, 0, stations[k + 1][0])
			tri.call(a0, b0, a1, 0.0, 0.0, 0.0)
			tri.call(a1, b0, b1, 0.0, 0.0, 0.0)
	# Tail: a fan.
	tri.call(Vector3(-0.012, 0, 0.13), Vector3(-0.055, 0, 0.27), Vector3(0.0, 0, 0.25), 0.0, 0.0, 0.0)
	tri.call(Vector3(0.012, 0, 0.13), Vector3(0.0, 0, 0.25), Vector3(0.055, 0, 0.27), 0.0, 0.0, 0.0)
	tri.call(Vector3(-0.012, 0, 0.13), Vector3(0.012, 0, 0.13), Vector3(0.0, 0, 0.25), 0.0, 0.0, 0.0)
	# Wings: the arm (broad), the hand (swept back, tapering to fingered tips).
	for s: float in [-1.0, 1.0]:
		var r0: Vector3 = Vector3(0.025 * s, 0.006, -0.08)
		var r1: Vector3 = Vector3(0.025 * s, 0.0, 0.05)
		var e0: Vector3 = Vector3(0.2 * s, 0.03, -0.075)
		var e1: Vector3 = Vector3(0.2 * s, 0.03, 0.075)
		tri.call(r0, e0, r1, 0.05, 0.5, 0.05)
		tri.call(e0, e1, r1, 0.5, 0.5, 0.05)
		var tips: Array[Vector3] = [Vector3(0.36 * s, 0.05, -0.02), Vector3(0.4 * s, 0.05, 0.03), Vector3(0.39 * s, 0.05, 0.07), Vector3(0.34 * s, 0.045, 0.1)]
		var last: Vector3 = e0
		for k: int in tips.size():
			tri.call(last, tips[k], e1, 0.5, 1.0, 0.5)
			last = tips[k]
	return st.commit()


func _flap_material(color: Color, beats: float) -> ShaderMaterial:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = FLAP_SHADER
	m.set_shader_parameter("tint", color)
	m.set_shader_parameter("beats", beats)
	return m


# ---------------------------------------------------------------- particles

func _make_leaves() -> GPUParticles3D:
	var pm: ParticleProcessMaterial = ParticleProcessMaterial.new()
	pm.gravity = Vector3(0.35, -0.65, 0.2)
	pm.initial_velocity_max = 0.2
	pm.turbulence_enabled = true
	pm.turbulence_noise_strength = 1.6
	pm.angle_max = 360.0
	pm.angular_velocity_min = -200.0
	pm.angular_velocity_max = 200.0
	var g: Gradient = Gradient.new()
	var gt: GradientTexture1D = GradientTexture1D.new()
	gt.gradient = g
	pm.color_initial_ramp = gt
	var mat: StandardMaterial3D = ForestFx._particle_material(_leaf_texture(), Color(1, 1, 1), 1.0, false)
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_PER_PIXEL
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	var p: GPUParticles3D = ForestFx._particles(self, "Leaves", 46, 13.0, Vector3(16, 1.5, 16), 0.13, mat, pm)
	p.local_coords = false
	p.emitting = false
	return p


func _make_butterflies() -> GPUParticles3D:
	var pm: ParticleProcessMaterial = ParticleProcessMaterial.new()
	pm.gravity = Vector3.ZERO
	pm.initial_velocity_min = 0.4
	pm.initial_velocity_max = 0.9
	pm.spread = 180.0
	pm.flatness = 0.7
	pm.turbulence_enabled = true
	pm.turbulence_noise_strength = 2.4
	pm.turbulence_noise_scale = 3.0
	pm.turbulence_influence_min = 0.4
	pm.turbulence_influence_max = 0.8
	pm.particle_flag_align_y = false
	var g: Gradient = Gradient.new()  # pale cream, sulphur, rust, a dusky blue
	g.offsets = PackedFloat32Array([0.0, 0.3, 0.55, 0.8, 1.0])
	g.colors = PackedColorArray([Color("#e8dfc2"), Color("#d9c25a"), Color("#c0662e"), Color("#8f9cb0"), Color("#e8dfc2")])
	g.interpolation_mode = Gradient.GRADIENT_INTERPOLATE_CONSTANT
	var gt: GradientTexture1D = GradientTexture1D.new()
	gt.gradient = g
	pm.color_initial_ramp = gt
	var a: Gradient = Gradient.new()
	a.set_color(0, Color(1, 1, 1, 0))
	a.add_point(0.1, Color(1, 1, 1, 1))
	a.add_point(0.9, Color(1, 1, 1, 1))
	a.set_color(a.get_point_count() - 1, Color(1, 1, 1, 0))
	var mat: ShaderMaterial = ShaderMaterial.new()
	mat.shader = FLAP_SHADER
	mat.set_shader_parameter("particles", true)
	mat.set_shader_parameter("beats", 16.0)
	mat.set_shader_parameter("lift", 1.1)
	mat.set_shader_parameter("use_tex", true)
	mat.set_shader_parameter("wing_tex", _wing_texture())
	var p: GPUParticles3D = ForestFx._particles(self, "Butterflies", 30, 12.0, Vector3(11, 0.7, 11), 1.0, mat, pm)
	p.draw_pass_1 = _butterfly_mesh(mat)
	p.local_coords = false
	p.emitting = false
	return p


func _make_motes() -> GPUParticles3D:
	var pm: ParticleProcessMaterial = ParticleProcessMaterial.new()
	pm.gravity = Vector3(0.04, -0.01, 0.02)
	pm.initial_velocity_max = 0.05
	pm.turbulence_enabled = true
	pm.turbulence_noise_strength = 0.4
	var a: Gradient = Gradient.new()
	a.set_color(0, Color(1, 1, 1, 0))
	a.add_point(0.5, Color(1, 1, 1, 0.7))
	a.set_color(a.get_point_count() - 1, Color(1, 1, 1, 0))
	var at: GradientTexture1D = GradientTexture1D.new()
	at.gradient = a
	pm.color_ramp = at
	var mat: StandardMaterial3D = ForestFx._particle_material(ForestFx._dot_texture(Color(1, 1, 1, 1), Color(1, 1, 1, 0)), Color(1.0, 0.94, 0.78), 1.0, true)
	var p: GPUParticles3D = ForestFx._particles(self, "Motes", 90, 9.0, Vector3(12, 2.5, 12), 0.03, mat, pm)
	p.local_coords = false
	return p


func _make_rain() -> GPUParticles3D:
	var pm: ParticleProcessMaterial = ParticleProcessMaterial.new()
	pm.direction = Vector3(0.12, -1, 0.06)
	pm.spread = 3.0
	pm.initial_velocity_min = 15.0
	pm.initial_velocity_max = 18.0
	pm.gravity = Vector3(0, -6, 0)
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = Color(0.72, 0.78, 0.8, 0.28)
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_FIXED_Y
	mat.billboard_keep_scale = true
	mat.disable_receive_shadows = true
	var p: GPUParticles3D = ForestFx._particles(self, "Rain", 2600, 1.0, Vector3(16, 1, 16), 1.0, mat, pm)
	var q: QuadMesh = QuadMesh.new()
	q.size = Vector2(0.012, 0.55)
	q.material = mat
	p.draw_pass_1 = q
	p.local_coords = false
	p.emitting = false
	return p


func _leaf_texture() -> ImageTexture:
	var img: Image = Image.create(32, 32, false, Image.FORMAT_RGBA8)
	for y: int in 32:
		for x: int in 32:
			var u: float = (x - 15.5) / 16.0
			var v: float = (y - 15.5) / 16.0
			var inside: bool = absf(u) < 0.55 * (1.0 - v * v) and absf(v) < 0.95
			var vein: float = 0.82 if absf(u) < 0.06 else 1.0
			img.set_pixel(x, y, Color(vein, vein, vein, 1.0) if inside else Color(0, 0, 0, 0))
	return ImageTexture.create_from_image(img)


## Two lobes with a dark edge and a spot: tinted by each butterfly's colour.
func _wing_texture() -> ImageTexture:
	var img: Image = Image.create(64, 32, false, Image.FORMAT_RGBA8)
	for y: int in 32:
		for x: int in 64:
			var u: float = absf(x - 31.5) / 32.0  # 0 at the body, 1 at the tip
			var v: float = (y - 15.5) / 16.0
			var fore: float = Vector2((u - 0.5) / 0.5, (v + 0.3) / 0.75).length()
			var hind: float = Vector2((u - 0.35) / 0.36, (v - 0.45) / 0.55).length()
			var d: float = minf(fore, hind)
			if d > 1.0 or u < 0.05:
				img.set_pixel(x, y, Color(0, 0, 0, 0))
				continue
			var c: float = 1.0
			if d > 0.78:
				c = 0.28  # dark rim
			if Vector2(u - 0.62, v + 0.25).length() < 0.09:
				c = 0.2  # the eye spot
			img.set_pixel(x, y, Color(c, c, c, 1.0))
	return ImageTexture.create_from_image(img)


## A butterfly: two textured wings on a thin body (UV2.x = how far out).
func _butterfly_mesh(mat: Material) -> ArrayMesh:
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var w: float = 0.1
	var h: float = 0.07
	for s: float in [-1.0, 1.0]:
		var quad: Array = [[Vector3(0, 0, -h), Vector2(0.5, 0), 0.0], [Vector3(w * s, 0, -h), Vector2(0.5 + 0.5 * s, 0), 1.0],
			[Vector3(w * s, 0, h), Vector2(0.5 + 0.5 * s, 1), 1.0], [Vector3(0, 0, h), Vector2(0.5, 1), 0.0]]
		for idx: int in [0, 1, 2, 0, 2, 3]:
			st.set_uv(quad[idx][1])
			st.set_uv2(Vector2(quad[idx][2], 0))
			st.set_color(Color(1, 1, 1))
			st.set_normal(Vector3.UP)
			st.add_vertex(quad[idx][0])
	st.set_material(mat)
	return st.commit()


# ---------------------------------------------------------------- sound

func _loop(sound: String, db: float, bus: StringName) -> AudioStreamPlayer:
	var p: AudioStreamPlayer = AudioStreamPlayer.new()
	p.stream = _looping(load(SOUNDS + sound + ".wav"))
	p.volume_db = db
	p.bus = GameSettings.bus(bus)
	add_child(p)
	p.play(_rng.randf() * 10.0)
	return p


static func _looping(s: AudioStreamWAV) -> AudioStreamWAV:
	var w: AudioStreamWAV = s.duplicate() as AudioStreamWAV
	w.loop_mode = AudioStreamWAV.LOOP_FORWARD
	w.loop_begin = 0
	w.loop_end = int(w.get_length() * w.mix_rate)
	return w
