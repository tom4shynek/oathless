class_name BlightAir
extends Node3D
## The air of the Corrupted Forest: where the camera looks the sun fades, green fog thickens and spores drift; in the
## Guardian's Hollow it lets up a little, in the Ancient Grove altogether (ForestTerrain.taint()).
## In the Gloamfields (GloamTerrain.mist()) it is pale, damp and grey-green instead.
## Only changes the world's sun and environment; asks nobody but the terrain.

## How fast the light follows (share of the way per second).
const EASE: float = 1.6

var world: ForestWorld
## A storm over the land (WorldEvents): 0 .. 1, and a lightning flash (fades by itself).
var storm: float = 0.0
var flash: float = 0.0
## How dark the night is (WorldClock): 0 = day, 1 = deep night (moonlight, blue fog, the sky dim).
var night: float = 0.0
var _night_now: float = 0.0
var _storm_now: float = 0.0
var _now: float = -1.0
## How deep in the Gloamfields' mist the camera looks, 0 .. 1.
var _mist_now: float = 0.0
var _fair: Dictionary = {}
var _spores: GPUParticles3D


func setup(p_world: ForestWorld) -> void:
	world = p_world
	var env: Environment = world.environment
	_fair = {"sun": world.sun.light_energy, "sun_color": world.sun.light_color, "ambient": env.ambient_light_energy, "fog": env.fog_light_color, "dense": env.fog_density,
		"vdense": env.volumetric_fog_density, "valbedo": env.volumetric_fog_albedo, "vglow": env.volumetric_fog_emission, "saturation": env.adjustment_saturation, "sky": env.background_energy_multiplier,
		"contrast": env.adjustment_contrast, "exposure": env.tonemap_exposure}
	_spores = ForestFx.spores(self)


func _process(delta: float) -> void:
	var cam: Camera3D = get_viewport().get_camera_3d()
	if cam == null or world.environment == null:
		return
	# The ground in the middle of the picture, not the camera itself.
	var look: Vector3 = -cam.global_basis.z
	var at: Vector3 = cam.global_position + look * minf(12.0 if look.y > -0.2 else (cam.global_position.y - world.height_at(cam.global_position.x, cam.global_position.z)) / -look.y, 30.0)
	var want: float = thickness(Vector2(at.x, at.z))
	var mist: float = 0.0
	if at.x > ForestTerrain.WIDE and world.terrain.east != null:
		mist = world.terrain.east.mist(Vector2(at.x, at.z))
	_spores.global_position = Vector3(at.x, world.height_at(at.x, at.z) + 2.5, at.z)
	_spores.emitting = want > 0.25
	flash = maxf(0.0, flash - delta * 6.0)
	if _now < 0.0:
		_now = want
		_mist_now = mist
	elif absf(_now - want) < 0.001 and absf(_mist_now - mist) < 0.001 and absf(_storm_now - storm) < 0.001 and absf(_night_now - night) < 0.001 and flash <= 0.0:
		return
	_night_now = move_toward(_night_now, night, delta * 0.5)
	_now = lerpf(_now, want, 1.0 - exp(-EASE * delta))
	_mist_now = lerpf(_mist_now, mist, 1.0 - exp(-EASE * delta))
	_storm_now = lerpf(_storm_now, storm, 1.0 - exp(-EASE * delta))
	_apply(_now)


## 0 by day, 1 at full night, as the picture shows it now.
func dark() -> float:
	return maxf(_night_now, 0.0)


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
	var m: float = _mist_now
	if m > 0.0:
		world.sun.light_energy = lerpf(world.sun.light_energy, 2.7, m)
		world.sun.light_color = world.sun.light_color.lerp(Color("#eeead2"), m)
		env.ambient_light_energy = lerpf(env.ambient_light_energy, 1.05, m)
		env.fog_light_color = env.fog_light_color.lerp(Color("#93a598"), m)
		env.fog_density = lerpf(env.fog_density, 0.004, m)
		env.volumetric_fog_density = lerpf(env.volumetric_fog_density, 0.0018, m)
		env.volumetric_fog_albedo = env.volumetric_fog_albedo.lerp(Color("#c2ccc0"), m)
		env.volumetric_fog_emission = env.volumetric_fog_emission.lerp(Color("#0d1410"), m)
		env.adjustment_saturation = lerpf(env.adjustment_saturation, 0.95, m)
		env.adjustment_contrast = lerpf(_fair["contrast"], 1.2, m)
		env.tonemap_exposure = lerpf(_fair["exposure"], 1.35, m)
	else:
		env.adjustment_contrast = _fair["contrast"]
		env.tonemap_exposure = _fair["exposure"]
	# A storm darkens it all, greys the air and thickens it; lightning lights it up for a blink.
	var n: float = _night_now
	if n > 0.0:  # night: the sun becomes the moon, cold and low; the air blue-grey
		world.sun.light_energy *= 1.0 - 0.8 * n
		world.sun.light_color = world.sun.light_color.lerp(Color("#9db3dc"), n)
		env.ambient_light_energy *= 1.0 - 0.55 * n
		env.background_energy_multiplier *= 1.0 - 0.85 * n
		env.fog_light_color = env.fog_light_color.lerp(Color("#1c2534"), n * 0.85)
		env.volumetric_fog_albedo = env.volumetric_fog_albedo.lerp(Color("#5d6f8e"), n * 0.6)
		env.adjustment_saturation *= 1.0 - 0.35 * n
	var s: float = _storm_now
	if s > 0.0 or flash > 0.0:
		world.sun.light_energy *= 1.0 - 0.7 * s
		env.ambient_light_energy *= 1.0 - 0.3 * s
		env.background_energy_multiplier *= 1.0 - 0.55 * s
		env.fog_light_color = env.fog_light_color.lerp(Color("#5b6468"), s * 0.75)
		env.fog_density += 0.005 * s
		env.volumetric_fog_density += 0.012 * s
		env.adjustment_saturation *= 1.0 - 0.3 * s
		env.ambient_light_energy += flash * 2.4
		env.background_energy_multiplier += flash * 1.5
		world.sun.light_energy += flash * 1.2
