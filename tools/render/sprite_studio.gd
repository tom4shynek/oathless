extends Node
## Offscreen "photo studio" that turns 3D models into 2D sprites for the game.
##
## A fixed orthographic camera looks down at PITCH degrees, so every sprite
## shares one projection and one pixels-per-unit scale. The model is rendered
## for colour with a fixed key/fill light rig.
## Shadows are drawn in 2D by the game (see Prop), so only colour is rendered.
## Only used by tools; never at runtime.

const U: GDScript = preload("res://tools/render/model_utils.gd")
const CATCHER_SHADER: Shader = preload("res://tools/render/shadow_catcher.gdshader")

const PITCH_DEGREES: float = 48.0
## Pixels per world unit (before per-model scale).
const PPU: float = 140.0
const VIEW_SIZE: int = 1024

var viewport: SubViewport
var camera: Camera3D
var key_light: DirectionalLight3D
var _stage: Node3D
var _catcher: MeshInstance3D


func _ready() -> void:
	viewport = SubViewport.new()
	viewport.size = Vector2i(VIEW_SIZE, VIEW_SIZE)
	viewport.transparent_bg = true
	viewport.own_world_3d = true
	viewport.msaa_3d = Viewport.MSAA_8X
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	viewport.positional_shadow_atlas_size = 4096
	add_child(viewport)

	var env: Environment = Environment.new()
	env.background_mode = Environment.BG_CLEAR_COLOR
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.72, 0.8, 0.88)
	env.ambient_light_energy = 0.38
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	env.adjustment_enabled = true
	env.adjustment_saturation = 1.08
	env.adjustment_contrast = 1.1
	var world_env: WorldEnvironment = WorldEnvironment.new()
	world_env.environment = env
	viewport.add_child(world_env)

	var key: DirectionalLight3D = DirectionalLight3D.new()
	key.light_color = Color(1.0, 0.94, 0.84)
	key.light_energy = 1.05
	key.shadow_enabled = true
	key.shadow_blur = 2.5
	key.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	key.directional_shadow_max_distance = 80.0
	viewport.add_child(key)
	key_light = key
	# Light from the camera side, upper-left: shadows fall back and to the right.
	key.look_at_from_position(Vector3(-0.55, 1.0, 0.6) * 10.0, Vector3.ZERO, Vector3.UP)

	var fill: DirectionalLight3D = DirectionalLight3D.new()
	fill.light_color = Color(0.7, 0.8, 1.0)
	fill.light_energy = 0.35
	viewport.add_child(fill)
	fill.look_at_from_position(Vector3(1.0, 0.6, -0.4) * 10.0, Vector3.ZERO, Vector3.UP)

	camera = Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = float(VIEW_SIZE) / PPU
	camera.near = 0.05
	camera.far = 200.0
	viewport.add_child(camera)

	_catcher = MeshInstance3D.new()
	var plane: PlaneMesh = PlaneMesh.new()
	plane.size = Vector2(60, 60)
	_catcher.mesh = plane
	var mat: ShaderMaterial = ShaderMaterial.new()
	mat.shader = CATCHER_SHADER
	_catcher.material_override = mat
	_catcher.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	viewport.add_child(_catcher)

	_stage = Node3D.new()
	viewport.add_child(_stage)


## Leaf-heavy models self-shadow into acne with the default bias; they raise it.
func set_shadow_bias(raised: bool) -> void:
	if not key_light.has_meta("bias"):
		key_light.set_meta("bias", Vector2(key_light.shadow_bias, key_light.shadow_normal_bias))
	var normal: Vector2 = key_light.get_meta("bias")
	key_light.shadow_bias = 0.6 if raised else normal.x
	key_light.shadow_normal_bias = 3.0 if raised else normal.y


## Alpha-scissored leaf cards get alpha-to-coverage (soft edges with MSAA).
func smooth_foliage(model: Node) -> void:
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh_node: MeshInstance3D = node as MeshInstance3D
		for s: int in mesh_node.mesh.get_surface_count():
			var mat: BaseMaterial3D = mesh_node.mesh.surface_get_material(s) as BaseMaterial3D
			if mat != null and mat.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR:
				var copy: BaseMaterial3D = mat.duplicate() as BaseMaterial3D
				copy.alpha_antialiasing_mode = BaseMaterial3D.ALPHA_ANTIALIASING_ALPHA_TO_COVERAGE
				copy.alpha_scissor_threshold = 0.45
				mesh_node.set_surface_override_material(s, copy)


## Points the camera at `focus` (world units) from the fixed pitch.
func aim(focus: Vector3) -> void:
	var pitch: float = deg_to_rad(PITCH_DEGREES)
	var back: Vector3 = Vector3(0.0, sin(pitch), cos(pitch)) * 25.0
	camera.look_at_from_position(focus + back, focus, Vector3.UP)


## Instantiates a model on the stage. Caller frees it via clear_stage().
func place(scene: PackedScene, scale_factor: float, yaw_degrees: float) -> Node3D:
	clear_stage()
	var model: Node3D = scene.instantiate() as Node3D
	model.scale = Vector3.ONE * scale_factor
	model.rotation.y = deg_to_rad(yaw_degrees)
	_stage.add_child(model)
	return model


func clear_stage() -> void:
	for child: Node in _stage.get_children():
		_stage.remove_child(child)
		child.free()


## Renders the current stage. shadow_pass: model invisible, only its shadow.
func capture(model: Node3D, shadow_pass: bool) -> Image:
	_catcher.visible = shadow_pass
	U.set_cast_shadow(model, GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY if shadow_pass
		else GeometryInstance3D.SHADOW_CASTING_SETTING_ON)
	for i: int in 3:
		await RenderingServer.frame_post_draw
	var image: Image = viewport.get_texture().get_image()
	image.convert(Image.FORMAT_RGBA8)
	return image


## Pixel position of a world point in the viewport image.
func project(point: Vector3) -> Vector2:
	return camera.unproject_position(point)


## Screen-space footprint (pixels) of a world-space ground rectangle size.
func ground_to_pixels(size_xz: Vector2) -> Vector2:
	return Vector2(size_xz.x * PPU, size_xz.y * PPU * sin(deg_to_rad(PITCH_DEGREES)))


## Bounding rect of visible (alpha > 0) pixels; empty Rect2i if none.
## (Merging an empty rect would wrongly pull in the image origin.)
static func opaque_rect(image: Image, _threshold: float = 0.0) -> Rect2i:
	var rect: Rect2i = image.get_used_rect()
	return rect if rect.has_area() else Rect2i()
