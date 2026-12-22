class_name ForestFx
extends RefCounted
## Life and light in the prototype forest: campfire (flames, smoke, flickering
## light), glowing mushrooms, fireflies, falling leaves, dust in the sun,
## ground mist over the pond and in hollows.


## Where fires burn (x, z).
var fires: PackedVector2Array = []
## Beyond _fade_far's end.
const FLICKER: float = 95.0
var flicker_lights: Array[OmniLight3D] = []


static func _dot_texture(inner: Color, outer: Color) -> GradientTexture2D:
	var g: Gradient = Gradient.new()
	g.set_color(0, inner)
	g.set_color(1, outer)
	var t: GradientTexture2D = GradientTexture2D.new()
	t.gradient = g
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(1.0, 0.5)
	t.width = 64
	t.height = 64
	return t


static func _particle_material(tex: Texture2D, color: Color, emission: float, additive: bool) -> StandardMaterial3D:
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD if additive else BaseMaterial3D.BLEND_MODE_MIX
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.vertex_color_use_as_albedo = true
	m.albedo_texture = tex
	m.albedo_color = Color(color.r * emission, color.g * emission, color.b * emission, color.a)
	m.disable_receive_shadows = true
	m.distance_fade_mode = BaseMaterial3D.DISTANCE_FADE_PIXEL_ALPHA  # one right before the camera would fill the screen
	m.distance_fade_min_distance = 1.5
	m.distance_fade_max_distance = 4.0
	return m


static func _particles(parent: Node3D, name: String, amount: int, lifetime: float, box: Vector3,
		quad: float, mat: Material, process: ParticleProcessMaterial) -> GPUParticles3D:
	return _burning(parent, name, amount, lifetime, box, _pair(box, quad, mat, process))


## small_fires: x, height above the ground, z.
## fire_spots: camp fires (x, z), e.g. the goblin encampment's. The player's own burn in what he puts up (light_fire).
func build(parent: Node3D, terrain: ForestTerrain, glow_spots: Array[Vector3], fire_spots: Array[Vector2] = [],
		lamps: Array[Dictionary] = [], small_fires: Array[Vector3] = []) -> void:
	for f: Vector2 in fire_spots:
		_campfire(parent, terrain, f, 1.4)
	for f: Vector3 in small_fires:
		_campfire(parent, terrain, Vector2(f.x, f.z), 0.75, f.y)
	for s: Vector3 in glow_spots:
		var l: OmniLight3D = OmniLight3D.new()
		l.light_color = Color("#5ff2d8")
		l.light_energy = 1.4
		l.omni_range = 3.2
		l.omni_attenuation = 1.6
		l.light_volumetric_fog_energy = 0.0
		l.position = s
		_fade_far(l)
		parent.add_child(l)
	for lamp: Dictionary in lamps:
		var l: OmniLight3D = OmniLight3D.new()
		l.light_color = lamp["color"]
		l.light_energy = lamp["energy"]
		l.omni_range = lamp["range"]
		l.omni_attenuation = 1.4
		l.light_volumetric_fog_energy = 0.6
		l.position = lamp["pos"]
		_fade_far(l)
		parent.add_child(l)
	_fireflies(parent, terrain)
	_leaves(parent, terrain)
	_dust(parent, terrain)
	_mist(parent, terrain)


static func _fade_far(l: OmniLight3D) -> void:
	l.distance_fade_enabled = true
	l.distance_fade_begin = 70.0
	l.distance_fade_length = 15.0


func _campfire(parent: Node3D, terrain: ForestTerrain, c2: Vector2, size: float = 1.0, lift: float = 0.0) -> void:
	fires.append(c2)
	_flames(parent, Vector3(c2.x, terrain.height(c2.x, c2.y) + lift, c2.y), size)


## A fire in something the player put up (a campfire; a low flame in an oven: size 0.3), at `at` in its own space.
func light_fire(holder: Node3D, at: Vector3, size: float) -> void:
	var fire: Node3D = _flames(holder, at, size)
	fires.append(_spot_of(fire))
	fire.tree_exiting.connect(_put_out.bind(fire))


## What it burns in was taken down.
func _put_out(fire: Node3D) -> void:
	var i: int = fires.find(_spot_of(fire))
	if i >= 0:
		fires.remove_at(i)
	flicker_lights = flicker_lights.filter(func(l: OmniLight3D) -> bool: return is_instance_valid(l) and not fire.is_ancestor_of(l))


static func _spot_of(fire: Node3D) -> Vector2:
	return Vector2(fire.global_position.x, fire.global_position.z)


## What all fires of a sort burn with: made once, shared by all of them. `big` = brighter flames.
static var _looks: Dictionary[bool, Dictionary] = {}


static func _fire_look(big: bool) -> Dictionary:
	if _looks.has(big):
		return _looks[big]
	var out: Dictionary = {}
	# Flames: additive, rising, shrinking.
	var pm: ParticleProcessMaterial = ParticleProcessMaterial.new()
	pm.direction = Vector3.UP
	pm.spread = 12.0
	pm.initial_velocity_min = 0.6
	pm.initial_velocity_max = 1.2
	pm.gravity = Vector3(0, 0.6, 0)
	pm.scale_min = 0.6
	pm.scale_max = 1.1
	var curve: CurveTexture = CurveTexture.new()
	var cv: Curve = Curve.new()
	cv.add_point(Vector2(0, 0.6))
	cv.add_point(Vector2(0.25, 1.0))
	cv.add_point(Vector2(1, 0.0))
	curve.curve = cv
	pm.scale_curve = curve
	var grad: Gradient = Gradient.new()
	grad.set_color(0, Color(1.0, 0.85, 0.45, 1.0))
	grad.set_color(1, Color(0.9, 0.2, 0.05, 0.0))
	var gt: GradientTexture1D = GradientTexture1D.new()
	gt.gradient = grad
	pm.color_ramp = gt
	out["flames"] = _pair(Vector3(0.22, 0.05, 0.22), 0.55,
		_particle_material(_dot_texture(Color(1, 1, 1, 1), Color(1, 1, 1, 0)), Color(1, 0.7, 0.35), 2.1 if big else 1.2, true), pm)
	# Embers.
	var em: ParticleProcessMaterial = pm.duplicate()
	em.initial_velocity_min = 1.0
	em.initial_velocity_max = 2.2
	em.scale_min = 0.08
	em.scale_max = 0.15
	em.turbulence_enabled = true
	em.turbulence_noise_strength = 2.0
	out["embers"] = _pair(Vector3(0.3, 0.05, 0.3), 0.12,
		_particle_material(_dot_texture(Color(1, 1, 1, 1), Color(1, 1, 1, 0)), Color(1, 0.6, 0.2), 4.0, true), em)
	# Smoke.
	var sm: ParticleProcessMaterial = ParticleProcessMaterial.new()
	sm.direction = Vector3.UP
	sm.spread = 8.0
	sm.initial_velocity_min = 0.5
	sm.initial_velocity_max = 0.9
	sm.gravity = Vector3(0.25, 0.1, 0.15)
	sm.scale_min = 1.0
	sm.scale_max = 2.0
	var sc: Curve = Curve.new()
	sc.add_point(Vector2(0, 0.4))
	sc.add_point(Vector2(1, 2.5))
	var sct: CurveTexture = CurveTexture.new()
	sct.curve = sc
	sm.scale_curve = sct
	var sg: Gradient = Gradient.new()
	sg.set_color(0, Color(0.3, 0.3, 0.3, 0.0))
	sg.add_point(0.15, Color(0.35, 0.36, 0.36, 0.35))
	sg.set_color(sg.get_point_count() - 1, Color(0.4, 0.42, 0.42, 0.0))
	var sgt: GradientTexture1D = GradientTexture1D.new()
	sgt.gradient = sg
	sm.color_ramp = sgt
	var smoke_mat: StandardMaterial3D = _particle_material(_dot_texture(Color(1, 1, 1, 0.6), Color(1, 1, 1, 0)),
		Color(1, 1, 1), 1.0, false)
	smoke_mat.shading_mode = BaseMaterial3D.SHADING_MODE_PER_PIXEL
	out["smoke"] = _pair(Vector3(0.2, 0.05, 0.2), 1.0, smoke_mat, sm)
	_looks[big] = out
	return out


## [what a particle looks like, how they move]
static func _pair(box: Vector3, quad: float, mat: Material, process: ParticleProcessMaterial) -> Array:
	process.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	process.emission_box_extents = box
	var q: QuadMesh = QuadMesh.new()
	q.size = Vector2(quad, quad)
	q.material = mat
	return [q, process]


static func _burning(parent: Node3D, name: String, amount: int, lifetime: float, box: Vector3, pair: Array) -> GPUParticles3D:
	var p: GPUParticles3D = GPUParticles3D.new()
	p.name = name
	p.amount = amount
	p.lifetime = lifetime
	p.preprocess = lifetime
	p.visibility_aabb = AABB(-box - Vector3(4, 4, 4), (box + Vector3(4, 4, 4)) * 2.0)
	p.process_material = pair[1]
	p.draw_pass_1 = pair[0]
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(p)
	return p


func _flames(parent: Node3D, at: Vector3, size: float) -> Node3D:
	var fire: Node3D = Node3D.new()
	fire.name = "Campfire" if size == 1.0 else "CampfireBig"
	fire.position = at
	fire.scale = Vector3.ONE * size
	parent.add_child(fire)
	var look: Dictionary = _fire_look(size > 0.5)
	_burning(fire, "Flames", 48, 0.8, Vector3(0.22, 0.05, 0.22), look["flames"]).position.y = 0.15
	_burning(fire, "Embers", 24, 2.2, Vector3(0.3, 0.05, 0.3), look["embers"]).position.y = 0.3
	_burning(fire, "Smoke", 26, 5.0, Vector3(0.2, 0.05, 0.2), look["smoke"]).position.y = 0.8
	var light: OmniLight3D = OmniLight3D.new()
	light.light_color = Color("#ff9a48")
	var power: float = 1.0 if size > 0.5 else 0.4
	light.set_meta(&"power", power)
	light.light_energy = 5.0 * power
	light.omni_range = 11.0 if size > 0.5 else 6.0
	light.omni_attenuation = 1.4
	light.shadow_enabled = false  # a cube shadow map re-renders the whole camp each frame
	light.light_volumetric_fog_energy = 1.5
	light.position = Vector3(0, 0.9, 0)
	_fade_far(light)
	fire.add_child(light)
	flicker_lights.append(light)
	return fire


func _fireflies(parent: Node3D, terrain: ForestTerrain) -> void:
	var pm: ParticleProcessMaterial = ParticleProcessMaterial.new()
	pm.gravity = Vector3.ZERO
	pm.initial_velocity_min = 0.1
	pm.initial_velocity_max = 0.3
	pm.spread = 180.0
	pm.turbulence_enabled = true
	pm.turbulence_noise_strength = 1.2
	pm.turbulence_noise_scale = 4.0
	var a: Gradient = Gradient.new()
	a.set_color(0, Color(1, 1, 1, 0))
	a.add_point(0.2, Color(1, 1, 1, 1))
	a.add_point(0.5, Color(1, 1, 1, 0.2))
	a.add_point(0.7, Color(1, 1, 1, 1))
	a.set_color(a.get_point_count() - 1, Color(1, 1, 1, 0))
	var at: GradientTexture1D = GradientTexture1D.new()
	at.gradient = a
	pm.color_ramp = at
	var yellow: Color = Color(0.85, 1.0, 0.45)
	var spots: Array = [[ForestTerrain.CLEARING_C, yellow], [Vector2(-30, -20), yellow], [Vector2(20, 40), yellow],
		[WorldPlaces.centre("ancient_forest_shrine"), Color(0.75, 0.3, 1.0)], [WorldPlaces.centre("ancient_ruins"), Color(0.4, 1.0, 0.8)]]
	for pond: Dictionary in WorldPlaces.PONDS:
		spots.append([pond["at"], yellow])
	for o: Vector3 in ForestTerrain.MEADOWS:
		spots.append([Vector2(o.x, o.y), yellow])
	for s: Array in spots:
		var spot: Vector2 = s[0]
		var p: GPUParticles3D = _particles(parent, "Fireflies", 70, 7.0, Vector3(16, 1.2, 16), 0.09,
			_particle_material(_dot_texture(Color(1, 1, 1, 1), Color(1, 1, 1, 0)), s[1], 5.0, true), pm)
		p.position = Vector3(spot.x, terrain.height(spot.x, spot.y) + 1.4, spot.y)


## Green spores drifting round whoever walks through the Corrupted Forest (BlightAir moves them along).
static func spores(parent: Node3D) -> GPUParticles3D:
	var pm: ParticleProcessMaterial = ParticleProcessMaterial.new()
	pm.gravity = Vector3(0.05, 0.06, 0.02)
	pm.initial_velocity_min = 0.05
	pm.initial_velocity_max = 0.25
	pm.spread = 180.0
	pm.turbulence_enabled = true
	pm.turbulence_noise_strength = 0.9
	pm.turbulence_noise_scale = 5.0
	pm.scale_min = 0.4
	pm.scale_max = 1.3
	var g: Gradient = Gradient.new()
	g.set_color(0, Color(1, 1, 1, 0))
	g.add_point(0.25, Color(1, 1, 1, 0.9))
	g.add_point(0.7, Color(1, 1, 1, 0.5))
	g.set_color(g.get_point_count() - 1, Color(1, 1, 1, 0))
	var gt: GradientTexture1D = GradientTexture1D.new()
	gt.gradient = g
	pm.color_ramp = gt
	var p: GPUParticles3D = _particles(parent, "Spores", 130, 9.0, Vector3(17, 2.6, 15), 0.075,
		_particle_material(_dot_texture(Color(1, 1, 1, 1), Color(1, 1, 1, 0)), Color(0.5, 1.0, 0.32), 3.4, true), pm)
	p.local_coords = false
	p.emitting = false
	return p


func _leaves(parent: Node3D, terrain: ForestTerrain) -> void:
	var pm: ParticleProcessMaterial = ParticleProcessMaterial.new()
	pm.gravity = Vector3(0.4, -0.7, 0.25)
	pm.initial_velocity_min = 0.0
	pm.initial_velocity_max = 0.2
	pm.turbulence_enabled = true
	pm.turbulence_noise_strength = 1.5
	pm.angle_min = 0.0
	pm.angle_max = 360.0
	pm.angular_velocity_min = -180.0
	pm.angular_velocity_max = 180.0
	var g: Gradient = Gradient.new()
	g.set_color(0, Color("#8a8a2e"))
	g.set_color(1, Color("#a0582a"))
	var gt: GradientTexture1D = GradientTexture1D.new()
	gt.gradient = g
	pm.color_initial_ramp = gt
	var tex: GradientTexture2D = _dot_texture(Color(1, 1, 1, 1), Color(1, 1, 1, 0))
	var mat: StandardMaterial3D = _particle_material(tex, Color(1, 1, 1), 1.0, false)
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_PER_PIXEL
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	var spots: Array[Vector2] = [Vector2(0, 0), Vector2(-20, 30), Vector2(30, 20)]
	for wood: Dictionary in WorldPlaces.WOODS:
		if wood["kind"] in ["autumn", "birchwood", "oldwood"]:
			spots.append(wood["at"])
	for spot: Vector2 in spots:
		var p: GPUParticles3D = _particles(parent, "Leaves", 50, 14.0, Vector3(24, 1, 24), 0.14, mat, pm)
		p.position = Vector3(spot.x, terrain.height(spot.x, spot.y) + 11.0, spot.y)


func _dust(parent: Node3D, terrain: ForestTerrain) -> void:
	var pm: ParticleProcessMaterial = ParticleProcessMaterial.new()
	pm.gravity = Vector3(0.05, -0.02, 0.03)
	pm.initial_velocity_max = 0.05
	pm.turbulence_enabled = true
	pm.turbulence_noise_strength = 0.3
	var a: Gradient = Gradient.new()
	a.set_color(0, Color(1, 1, 1, 0))
	a.add_point(0.5, Color(1, 1, 1, 0.8))
	a.set_color(a.get_point_count() - 1, Color(1, 1, 1, 0))
	var at: GradientTexture1D = GradientTexture1D.new()
	at.gradient = a
	pm.color_ramp = at
	var mat: StandardMaterial3D = _particle_material(_dot_texture(Color(1, 1, 1, 1), Color(1, 1, 1, 0)),
		Color(1.0, 0.95, 0.8), 1.2, true)
	var c: Vector2 = ForestTerrain.CLEARING_C
	var p: GPUParticles3D = _particles(parent, "Dust", 160, 10.0, Vector3(14, 3, 14), 0.035, mat, pm)
	p.position = Vector3(c.x, terrain.height(c.x, c.y) + 3.0, c.y)


func _mist(parent: Node3D, terrain: ForestTerrain) -> void:
	var fm: FogMaterial = FogMaterial.new()
	fm.density = 0.12
	fm.albedo = Color("#c6d4d0")
	fm.height_falloff = 0.8
	fm.edge_fade = 0.6
	var spots: Array = [[WorldPlaces.centre("ancient_forest_shrine"), Vector3(38, 2.0, 38)]]
	for pond: Dictionary in WorldPlaces.PONDS:
		var r: Vector2 = pond["size"]
		spots.append([pond["at"], Vector3(r.x * 2.5, 2.0, r.y * 2.6)])
	# Low hollows in the woods.
	for p: Vector2 in [Vector2(-40, -5), Vector2(-10, -40)]:
		spots.append([p, Vector3(22, 2.5, 18)])
	# Mist lying along the brooks and in the damp dark woods.
	for bed: PackedVector2Array in terrain.streams:
		for i: int in range(6, bed.size() - 4, 14):
			spots.append([bed[i], Vector3(16, 1.8, 16)])
	for wood: Dictionary in WorldPlaces.WOODS:
		if wood["kind"] in ["mire", "darkspruce", "fernwood"]:
			var c: Vector2 = wood["at"]
			var r: float = wood["radius"]
			spots.append([c, Vector3(r * 1.1, 3.0, r * 1.1)])
	for s: Array in spots:
		var v: FogVolume = FogVolume.new()
		v.shape = RenderingServer.FOG_VOLUME_SHAPE_ELLIPSOID
		v.size = s[1]
		v.material = fm
		var p2: Vector2 = s[0]
		v.position = Vector3(p2.x, terrain.height(p2.x, p2.y) + 0.4, p2.y)
		parent.add_child(v)


## Only the fires that can be seen flicker: farther from the camera their light has faded out (_fade_far).
func process(t: float, eye: Vector3 = Vector3.INF) -> void:
	for l: OmniLight3D in flicker_lights:
		if eye != Vector3.INF and l.global_position.distance_squared_to(eye) > FLICKER * FLICKER:
			continue
		l.light_energy = (4.6 + sin(t * 13.0) * 0.4 + sin(t * 23.7) * 0.3 + sin(t * 7.1) * 0.5) * float(l.get_meta(&"power"))
