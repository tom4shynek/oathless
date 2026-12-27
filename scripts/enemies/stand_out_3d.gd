class_name StandOut3D
extends Node3D
## Keeps the hero and those who are after him from melting into the dark forest: a soft lamp that shines on nothing but
## the hero, and the fine red edge round the foes that know of him (`edge`, put on by Enemy3D), dimmer at night. Behind a
## house he and they show through it (`_through`): a pale shape of him, red ones of them, only while a house is near.

## Visual layer of who is lit; added to his own.
const HERO: int = 1 << 11
## Strength by day and by night.
const HERO_POWER: Vector2 = Vector2(1.5, 0.55)
const EDGE_DAY: Color = Color(0.72, 0.13, 0.07, 0.8)
const EDGE_NIGHT: Color = Color(0.46, 0.08, 0.04, 0.8)
const EDGE_WIDTH: float = 0.026
const EDGE_SHADER: Shader = preload("res://assets/shaders/outline_3d.gdshader")

const BEHIND_SHADER: Shader = preload("res://assets/shaders/behind_house.gdshader")
const BEHIND_HERO: Color = Color(0.8, 0.72, 0.52, 0.12)
const BEHIND_FOE: Color = Color(0.62, 0.1, 0.06, 0.22)

static var _edge: ShaderMaterial

var world: ForestWorld
var player: Player3D
var hero: DirectionalLight3D
## Knows whether a house is near (null = they are never seen through one).
var houses: HouseView
var behind_hero: ShaderMaterial = _behind(BEHIND_HERO)
var behind_foe: ShaderMaterial = _behind(BEHIND_FOE)
var _since: float = 1.0
var _night: float = -1.0


func setup(p_world: ForestWorld, p_player: Player3D) -> void:
	world = p_world
	player = p_player
	hero = _lamp("Hero", HERO)
	_apply(0.0)


## The red edge, one material for all of them.
static func edge() -> ShaderMaterial:
	if _edge == null:
		_edge = ShaderMaterial.new()
		_edge.shader = EDGE_SHADER
		_edge.set_shader_parameter("color", EDGE_DAY)
		_edge.set_shader_parameter("width", EDGE_WIDTH)
		_edge.set_shader_parameter("behind", 0.3)
		_edge.set_shader_parameter("pulse", 0.0)
	return _edge


## Lets the lamp of `layer` shine on everything under `root`, or not.
static func light_up(root: Node, layer: int, on: bool) -> void:
	for n: Node in root.find_children("*", "MeshInstance3D", true, false):
		var mi: MeshInstance3D = n
		var now: int = mi.layers | layer if on else mi.layers & ~layer
		if now != mi.layers:
			mi.layers = now


static func _behind(color: Color) -> ShaderMaterial:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = BEHIND_SHADER
	m.set_shader_parameter("color", color)
	return m


## The shapes seen through houses, put on or off: the hero's parts have it as their overlay (but for what glows of its
## own), foes after their red edge or their outline.
func _through() -> void:
	var on: bool = houses != null and houses.near
	for n: Node in player.get_node("Visual").find_children("*", "MeshInstance3D", true, false):
		var mi: MeshInstance3D = n
		if on and mi.material_overlay == null:
			mi.material_overlay = behind_hero
		elif not on and mi.material_overlay == behind_hero:
			mi.material_overlay = null
	var foe: Material = behind_foe if on else null
	if edge().next_pass != foe:
		edge().next_pass = foe
	for e: Node in get_tree().get_nodes_in_group(Enemy3D.AWAKE):
		(e as Enemy3D).show_behind(foe)


func _lamp(what: String, layer: int) -> DirectionalLight3D:
	var l: DirectionalLight3D = DirectionalLight3D.new()
	l.name = what
	l.light_cull_mask = layer
	l.light_color = Color(1.0, 0.9, 0.76)
	l.light_specular = 0.3
	l.light_volumetric_fog_energy = 0.0
	l.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
	l.shadow_enabled = false
	l.rotation_degrees = Vector3(-38.0, 25.0, 0.0)  # from the camera's side
	add_child(l)
	return l


func _process(delta: float) -> void:
	if world == null:
		return
	var n: float = world.air.dark() if world.air != null else 0.0
	if absf(n - _night) > 0.004:
		_apply(n)
	_since += delta
	if _since > 0.3 and player != null and is_instance_valid(player):  # what he puts on or takes in hand is lit too
		_since = 0.0
		light_up(player.get_node("Visual"), HERO, true)
		_through()


func _apply(n: float) -> void:
	_night = n
	hero.light_energy = lerpf(HERO_POWER.x, HERO_POWER.y, n)
	edge().set_shader_parameter("color", EDGE_DAY.lerp(EDGE_NIGHT, n))
