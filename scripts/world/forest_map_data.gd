class_name ForestMapData
extends RefCounted
## What the map shader paints the world from: the height field (hill shading,
## contour lines, the pond), the terrain's splat maps (grass, dry meadow grass,
## forest floor, paths, gravel, mud) and a canopy texture baked here – tree
## crowns in R, built things (huts, palisade, ruins) in G, one pixel per metre.

const CANOPY_RES: int = int(ForestTerrain.SIZE)

var heights: ImageTexture
var splat_a: Texture2D
var splat_b: Texture2D
var canopy: ImageTexture
var taint: ImageTexture
var pond_levels: PackedFloat32Array = []
## The same of the Gloamfields (none in a world without them).
var heights_east: ImageTexture
var canopy_east: ImageTexture
var splat_east: Array[Texture2D] = []


func _init(world: ForestWorld) -> void:
	var t: ForestTerrain = world.terrain
	var img: Image = Image.create_from_data(ForestTerrain.RES, ForestTerrain.ROWS, false, Image.FORMAT_RF,
		t.heights.to_byte_array())
	heights = ImageTexture.create_from_image(img)
	if world.splat_textures.size() >= 2:
		splat_a = world.splat_textures[0]
		splat_b = world.splat_textures[1]
	else:
		var blank: Image = Image.create(4, 4, false, Image.FORMAT_RGBA8)
		splat_a = ImageTexture.create_from_image(blank)
		splat_b = splat_a
	pond_levels = t.all_pond_levels()
	taint = t.taint_texture()
	canopy = ImageTexture.create_from_image(_bake_canopy(world.scatter, 0.0))
	if t.east != null and world.splat_textures.size() >= 4:
		heights_east = ImageTexture.create_from_image(Image.create_from_data(GloamTerrain.COLS, GloamTerrain.ROWS, false, Image.FORMAT_RF, t.east.heights.to_byte_array()))
		canopy_east = ImageTexture.create_from_image(_bake_canopy(world.scatter, ForestTerrain.SIZE))
		splat_east = [world.splat_textures[2], world.splat_textures[3]]


## `from` = metres east of the forest's western edge.
static func _bake_canopy(s: ForestScatter, from: float) -> Image:
	var n: int = CANOPY_RES
	var data: PackedByteArray = PackedByteArray()
	data.resize(n * int(ForestTerrain.DEEP) * 2)
	data.fill(0)
	for tr: Vector3 in s.trees:
		_disc(data, n, 0, Vector2(tr.x - from, tr.y), tr.z * 0.85, 1.2)
	for b: Vector3 in s.built:
		_disc(data, n, 1, Vector2(b.x - from, b.y), b.z * 0.75, 0.6)
	return Image.create_from_data(n, int(ForestTerrain.DEEP), false, Image.FORMAT_RG8, data)


## Max-blends a soft disc (radius r, soft edge in metres) into one channel.
static func _disc(data: PackedByteArray, n: int, ch: int, c: Vector2, r: float, soft: float) -> void:
	var half: float = ForestTerrain.WIDE
	var cx: float = c.x + half
	var cz: float = c.y + ForestTerrain.TOP
	var reach: float = r + soft
	for z: int in range(maxi(0, int(cz - reach)), mini(int(ForestTerrain.DEEP) - 1, int(cz + reach) + 1) + 1):
		for x: int in range(maxi(0, int(cx - reach)), mini(n - 1, int(cx + reach) + 1) + 1):
			var d: float = Vector2(x + 0.5 - cx, z + 0.5 - cz).length()
			var v: int = int(clampf((r + soft * 0.5 - d) / soft, 0.0, 1.0) * 255.0)
			var k: int = (z * n + x) * 2 + ch
			if v > data[k]:
				data[k] = v


## Applies the textures and world constants to a map ShaderMaterial.
func apply(mat: ShaderMaterial) -> void:
	mat.set_shader_parameter("height_tex", heights)
	mat.set_shader_parameter("splat_a", splat_a)
	mat.set_shader_parameter("splat_b", splat_b)
	mat.set_shader_parameter("canopy_tex", canopy)
	mat.set_shader_parameter("world_from", Vector2(-ForestTerrain.WIDE, -ForestTerrain.TOP))
	mat.set_shader_parameter("world_span", Vector2(ForestTerrain.SIZE, ForestTerrain.DEEP))
	mat.set_shader_parameter("blight_tex", taint)
	mat.set_shader_parameter("has_east", heights_east != null)
	if heights_east != null:
		mat.set_shader_parameter("height_east", heights_east)
		mat.set_shader_parameter("canopy_east", canopy_east)
		mat.set_shader_parameter("splat_a_east", splat_east[0])
		mat.set_shader_parameter("splat_b_east", splat_east[1])
	var ponds: PackedVector4Array = []
	for pond: Dictionary in GloamPlaces.all_ponds():
		ponds.append(Vector4(pond["at"].x, pond["at"].y, pond["size"].x, pond["size"].y))
	mat.set_shader_parameter("ponds", ponds)
	mat.set_shader_parameter("pond_levels", pond_levels)
	mat.set_shader_parameter("pond_count", mini(pond_levels.size(), 26))
	mat.set_shader_parameter("encamp_c", ForestTerrain.ENCAMP_C)
	mat.set_shader_parameter("encamp_r", ForestTerrain.ENCAMP_R)
	mat.set_shader_parameter("encamp_gate", (ForestTerrain.encamp_gate() - ForestTerrain.ENCAMP_C).normalized())
