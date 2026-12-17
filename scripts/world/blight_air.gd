class_name BlightAir
extends Node3D
## The air of the Corrupted Forest: where the camera looks the sun fades, green fog thickens and spores drift; in the
## Guardian's Hollow it lets up a little, in the Ancient Grove altogether (ForestTerrain.taint()).
## Only changes the world's sun and environment; asks nobody but the terrain.

## How fast the light follows (share of the way per second).
const EASE: float = 1.6

var world: ForestWorld
var _now: float = -1.0
var _fair: Dictionary = {}
var _spores: GPUParticles3D


func setup(p_world: ForestWorld) -> void:
	world = p_world
	var env: Environment = world.environment
	_fair = {"sun": world.sun.light_energy, "sun_color": world.sun.light_color, "ambient": env.ambient_light_energy, "fog": env.fog_light_color, "dense": env.fog_density,
		"vdense": env.volumetric_fog_density, "valbedo": env.volumetric_fog_albedo, "vglow": env.volumetric_fog_emission, "saturation": env.adjustment_saturation, "sky": env.background_energy_multiplier}
	_spores = ForestFx.spores(self)


func _process(delta: float) -> void:
	var cam: Camera3D = get_viewport().get_camera_3d()
	if cam == null or world.environment == null:
		return
	# The ground in the middle of the picture, not the camera itself.
	var look: Vector3 = -cam.global_basis.z
	var at: Vector3 = cam.global_position + look * minf(12.0 if look.y > -0.2 else (cam.global_position.y - world.height_at(cam.global_position.x, cam.global_position.z)) / -look.y, 30.0)
	var want: float = thickness(Vector2(at.x, at.z))
	_spores.global_position = Vector3(at.x, world.height_at(at.x, at.z) + 2.5, at.z)
	_spores.emitting = want > 0.25
	if _now < 0.0:
		_now = want
	elif absf(_now - want) < 0.001:
		return
	_now = lerpf(_now, want, 1.0 - exp(-EASE * delta))
	_apply(_now)


func thickness(p: Vector2) -> float:
	var hollow: float = p.distance_to(WorldPlaces.centre("guardian_hollow"))
	return world.terrain.taint(p) * lerpf(0.6, 1.0, smoothstep(14.0, 30.0, hollow))


func _apply(k: float) -> void:
	var env: Environment = world.environment
	world.sun.light_energy = lerpf(_fair["sun"], 1.75, k)
	world.sun.light_color = (_fair["sun_color"] as Color).lerp(Color("#c4dcc0"), k)
	env.ambient_light_energy = lerpf(_fair["ambient"], 0.95, k)
	env.background_energy_multiplier = lerpf(_fair["sky"], 0.75, k)
	env.fog_light_color = (_fair["fog"] as Color).lerp(Color("#33473c"), k)
	env.fog_density = lerpf(_fair["dense"], 0.0042, k)
	env.volumetric_fog_density = lerpf(_fair["vdense"], 0.0062, k)
	env.volumetric_fog_albedo = (_fair["valbedo"] as Color).lerp(Color("#7fb488"), k)
	env.volumetric_fog_emission = (_fair["vglow"] as Color).lerp(Color("#0a150d"), k)
	env.adjustment_saturation = lerpf(_fair["saturation"], 0.9, k)
