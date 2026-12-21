class_name LooseGlints
extends MultiMeshInstance3D
## Makes the things lying about (harvestables of kind "loose": branches, stones, fibre, grass, flint, bones ...) and ore (ORES)
## easier to find: near the player each has a small warm twinkle over it that now and then flashes
## (assets/shaders/world/loose_glint.gdshader). `main.get_node("LooseGlints")`.

const REACH: float = 22.0
const MAX: int = 160
const LIFT: float = 0.38
## Ore worth a pickaxe twinkles too, over the top of its rock.
const ORES: PackedStringArray = ["ore_copper", "ore_iron", "ore_coal", "ore_crystal", "ore_ancient"]
const ORE_LIFT: float = 1.15

var player: Node3D
var harvest: ForestHarvest
var _wait: float = 0.0


func setup(p_harvest: ForestHarvest, p_player: Node3D) -> void:
	harvest = p_harvest
	player = p_player
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var q: QuadMesh = QuadMesh.new()
	q.size = Vector2(0.55, 0.55)
	var mat: ShaderMaterial = ShaderMaterial.new()
	mat.shader = load("res://assets/shaders/world/loose_glint.gdshader")
	q.material = mat
	multimesh = MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.mesh = q
	multimesh.instance_count = MAX
	multimesh.visible_instance_count = 0


func _process(delta: float) -> void:
	_wait -= delta
	if _wait <= 0.0:
		_wait = 0.25
		refresh()


## Puts a twinkle over every loose thing still lying within REACH of the player.
func refresh() -> void:
	if harvest == null or player == null:
		return
	var me: Vector2 = Vector2(player.global_position.x, player.global_position.z)
	var n: int = 0
	for t: Dictionary in harvest.targets_near(me, REACH):
		if n >= MAX:
			break
		var def: HarvestableDefinition = t["def"]
		var ore: bool = ORES.has(def.id)
		if not t["alive"] or (def.kind != "loose" and not ore):
			continue
		var p: Vector2 = t["pos"]
		multimesh.set_instance_transform(n, Transform3D(Basis(), Vector3(p.x, harvest.world.height_at(p.x, p.y) + (ORE_LIFT if ore else LIFT), p.y)))
		n += 1
	multimesh.visible_instance_count = n
