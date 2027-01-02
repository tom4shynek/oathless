class_name GloamLoader
extends Node
## Brings the models of the Gloamfields while the player is still on his way there, a few at a time on another thread, so
## that who stays in the forest never pays for them and who crosses the border sees no hitch.

## This far from the border (m) it begins.
const FROM: float = 240.0
const AT_ONCE: int = 2

var scatter: ForestScatter
var _left: Array[String] = []
var _coming: Array[String] = []


func setup(p_scatter: ForestScatter) -> void:
	scatter = p_scatter
	for name: String in scatter.plants:
		if scatter.is_gloam(name):
			_left.append(name)


func _process(_delta: float) -> void:
	var camera: Camera3D = get_viewport().get_camera_3d()
	if camera == null or camera.global_position.x < ForestTerrain.WIDE - FROM:
		return
	if _left.is_empty() and _coming.is_empty():
		set_process(false)
		return
	for name: String in _coming.duplicate():
		var path: String = ForestScatter.GLOAM_DIR + name + ".gltf"
		if ResourceLoader.load_threaded_get_status(path) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			continue
		var fam: String = name.substr(0, name.rfind("_"))
		_kept.append(ResourceLoader.load_threaded_get(path))
		scatter._mesh(name, scatter.is_small(fam), fam in ForestScatter.STILL)
		_coming.erase(name)
		break  # one a frame
	while _coming.size() < AT_ONCE and not _left.is_empty():
		var next: String = _left.pop_back()
		if not scatter.meshes.has(next):
			ResourceLoader.load_threaded_request(ForestScatter.GLOAM_DIR + next + ".gltf")
			_coming.append(next)


## The scenes stay loaded, or the last one gone would take a shared texture with it.
var _kept: Array[Resource] = []
