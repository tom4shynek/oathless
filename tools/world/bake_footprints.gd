extends SceneTree
## Outlines of the things the places are built from, for collision: everything between
## knee and head height is gathered in half-metre cells, and the cells into circles
## [x, z, radius] in the model's own space. Run after changing a model or a layout:
##   Godot --headless --path . --script res://tools/world/bake_footprints.gd
## -> assets/source_models/wildwood/footprints.json (read by ForestLocations)

const KIT: String = "res://assets/source_models/wildwood/"
## -- --kit=gloam: the Gloamfields' kit, every built thing and rock of it → gloam/footprints.json
const GLOAM: String = "res://assets/source_models/gloam/"
const CELL: float = 0.5
const LOW: float = 0.45
const HIGH: float = 1.7
## Stepped over or walked on.
const FLAT: PackedStringArray = ["anc_floor", "cave_rails", "cave_eggs", "shrine_dais", "wolf_bones", "wolf_kill", "wolf_lair",
	"wolf_trap", "shrine_offering", "gob_bones", "berry_bush", "rune_dial", "camp_bedroll", "old_walk", "cave_web", "reeds", "hex_ring", "dell_ring", "war_spears", "boss_floor", "boss_pool", "boss_relic", "boss_pods", "blight_caps",
	"quarry_rails", "howe_offering", "hexed_bones", "hound_bones", "hound_chain", "hog_wallow", "hog_rooting", "witch_circle", "mandrake_bed", "reeve_floor", "patch_heap", "pumpkin", "pumpkinrot", "pumpkinvine", "pumpkinrow", "cabbagerow",
	"turniprow", "beetrow", "furrow", "barley", "cabbagehead", "fieldpebbles", "lorn_doll", "lorn_boots", "bull_wallow", "sheep_wool", "hareform", "fox_earth", "howe_mound"]

## These stand sunk in the ground this deep.
const SUNK: Dictionary[String, float] = {"boss_gate_01": GuardianLayouts.SUNK}


func _initialize() -> void:
	if OS.get_cmdline_user_args().has("--kit=gloam"):
		_bake_gloam()
		return
	var out: Dictionary = {}
	var models: PackedStringArray = []
	for id: String in LocationLayouts.LAYOUTS:
		for o: Array in LocationLayouts.LAYOUTS[id]["objects"]:
			models.append(o[0])
	for id: String in WildSiteLayouts.SITES:
		models.append_array(WildSiteLayouts.models(id))
	for id: String in PlaceOutskirts.OUTSKIRTS:
		for cluster: Array in PlaceOutskirts.OUTSKIRTS[id]["clusters"]:
			for o: Array in cluster:
				if (o[0] as String).get_slice("_", (o[0] as String).get_slice_count("_") - 1).is_valid_int():  # a model, not a family
					models.append(o[0])
	for model: String in models:
		if not out.has(model) and not FLAT.has(model.substr(0, model.rfind("_"))):
			out[model] = _circles(model)
	var f: FileAccess = FileAccess.open(KIT + "footprints.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(out, "", true))
	f.close()
	var n: int = 0
	for m: String in out:
		n += (out[m] as Array).size()
		print("%-22s %d" % [m, (out[m] as Array).size()])
	print("Footprints: %d models, %d circles" % [out.size(), n])
	quit()


func _bake_gloam() -> void:
	var out: Dictionary = {}
	var kinds: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(GLOAM + "catalog.json"))
	for model: String in kinds:
		if not kinds[model] in ["tree", "plant", "bush"] and not FLAT.has(model.substr(0, model.rfind("_"))):
			out[model] = _circles(model, GLOAM)
	var f: FileAccess = FileAccess.open(GLOAM + "footprints.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(out, "", true))
	f.close()
	print("Footprints: %d models" % out.size())
	quit()


func _circles(model: String, kit: String = KIT) -> Array:
	var root_node: Node = (load(kit + model + ".gltf") as PackedScene).instantiate()
	var cells: Dictionary = {}
	var down: Vector3 = Vector3.UP * SUNK.get(model, 0.0)
	for mi: MeshInstance3D in root_node.find_children("*", "MeshInstance3D", true, false):
		for i: int in mi.mesh.get_surface_count():
			var mat: String = mi.mesh.surface_get_material(i).resource_name
			if mat.contains("foliage") or mat.contains("flame"):
				continue
			var arrays: Array = mi.mesh.surface_get_arrays(i)
			var v: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var idx: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
			for k: int in range(0, idx.size(), 3):
				_mark(cells, v[idx[k]] - down, v[idx[k + 1]] - down, v[idx[k + 2]] - down)
	root_node.free()
	return _merge(cells)


func _mark(cells: Dictionary, a: Vector3, b: Vector3, c: Vector3) -> void:
	if maxf(a.y, maxf(b.y, c.y)) < LOW or minf(a.y, minf(b.y, c.y)) > HIGH:
		return
	var n: int = ceili(maxf(a.distance_to(b), maxf(b.distance_to(c), c.distance_to(a))) / 0.2)
	for i: int in n + 1:
		for j: int in n + 1 - i:
			var p: Vector3 = a + (b - a) * (float(i) / maxi(n, 1)) + (c - a) * (float(j) / maxi(n, 1))
			if p.y > LOW and p.y < HIGH:
				cells[Vector2i(floori(p.x / CELL), floori(p.z / CELL))] = true


## Full squares of cells become one circle, biggest first; a hollow thing keeps its hollow.
func _merge(cells: Dictionary) -> Array:
	var out: Array = []
	for side: int in [6, 5, 4, 3, 2, 1]:
		for c: Vector2i in cells.keys():
			if not cells.has(c):
				continue
			var full: bool = true
			for dz: int in side:
				for dx: int in side:
					full = full and cells.has(c + Vector2i(dx, dz))
			if not full:
				continue
			for dz: int in side:
				for dx: int in side:
					cells.erase(c + Vector2i(dx, dz))
			out.append([snappedf((c.x + side * 0.5) * CELL, 0.01), snappedf((c.y + side * 0.5) * CELL, 0.01), snappedf(side * CELL * 0.56, 0.01)])
	return out
