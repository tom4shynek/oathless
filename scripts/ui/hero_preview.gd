class_name HeroPreview
extends SubViewportContainer
## The hero standing in a little world of his own, dressed and armed as in the
## game: for the character sheet (drag turns him) and the portrait on the HUD.

const MODEL: String = "res://assets/source_models/hero/wanderer.gltf"

var hero: Node3D
var _viewport: SubViewport
var _camera: Camera3D
var _player: Player3D
var _held: BoneAttachment3D
var _pivot: Node3D
var _portrait: bool = false
## The look to hold up instead of what is in his hand (the wardrobe shows its weapons so).
var showing: CosmeticDefinition
var _frames_left: int = 0


## `portrait` = head and shoulders, a still picture drawn anew when he changes clothes.
func setup(player: Player3D, portrait: bool = false) -> void:
	_player = player
	_portrait = portrait
	set_process(portrait)
	if portrait:
		process_mode = Node.PROCESS_MODE_ALWAYS  # he dresses while the game is paused
	stretch = true
	mouse_filter = Control.MOUSE_FILTER_IGNORE if portrait else Control.MOUSE_FILTER_PASS
	_viewport = SubViewport.new()
	_viewport.own_world_3d = true
	_viewport.transparent_bg = true
	_viewport.msaa_3d = Viewport.MSAA_4X
	_viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(_viewport)
	var env: Environment = Environment.new()
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.62, 0.66, 0.74)
	env.ambient_light_energy = 0.55
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	var we: WorldEnvironment = WorldEnvironment.new()
	we.environment = env
	_viewport.add_child(we)
	for l: Array in [[Vector3(-32, 34, 0), Color("#ffdcae"), 2.4], [Vector3(-18, -150, 0), Color("#ffb766"), 1.9], [Vector3(-10, -60, 0), Color("#8fb6ff"), 0.5]]:
		var sun: DirectionalLight3D = DirectionalLight3D.new()
		sun.rotation_degrees = l[0]
		sun.light_color = l[1]
		sun.light_energy = l[2]
		sun.shadow_enabled = l[2] > 2.0
		sun.directional_shadow_max_distance = 12.0
		_viewport.add_child(sun)
	_pivot = Node3D.new()
	_viewport.add_child(_pivot)
	hero = (load(MODEL) as PackedScene).instantiate()
	_pivot.add_child(hero)
	var anim: AnimationPlayer = hero.find_child("AnimationPlayer", true, false) as AnimationPlayer
	anim.get_animation("idle").loop_mode = Animation.LOOP_LINEAR
	anim.play("idle")
	if not portrait:
		CapeCloth.on(hero)
	_camera = Camera3D.new()
	_camera.fov = 24.0
	_viewport.add_child(_camera)
	if portrait:
		_camera.look_at_from_position(Vector3(0.24, 1.68, 1.28), Vector3(0.0, 1.63, 0.0))
	else:
		_camera.look_at_from_position(Vector3(0.0, 1.25, 5.3), Vector3(0.0, 0.98, 0.0))
	player.equipment.changed.connect(refresh)
	player.equipment.looks_changed.connect(refresh)
	player.tools.tool_changed.connect(func(_i: int, _item: ItemDefinition) -> void: refresh())
	refresh()


func refresh() -> void:
	_player.equipment.show_on(hero)
	if _held != null:
		_held.queue_free()
		_held = null
	var item: ItemDefinition = _player.tools.selected_item()
	var weapon: WeaponDefinition = item.weapon if item != null else null
	var look: CosmeticDefinition = showing if showing != null else _player.wardrobe.look_of(weapon)
	var path: String = look.model if look != null else weapon.model_3d if weapon != null else ""
	var bow: bool = look.kinds.has("bow") if look != null else weapon != null and weapon.is_bow()
	HeroOutfit.take_bow(hero, bow)
	if not _portrait and path != "" and ResourceLoader.exists(path):
		_held = BoneAttachment3D.new()
		hero.find_child("Skeleton3D", true, false).add_child(_held)
		_held.bone_name = Player3D.BOW_BONE if bow else Player3D.HAND_BONE
		var model: Node3D = (load(path) as PackedScene).instantiate()
		model.transform = HeroOutfit.bow_grip(hero) if bow else _player.grip
		_held.add_child(model)
		if look != null:
			CosmeticLook.finish(model, look)
	if _portrait:  # new clothes need a few frames before they show
		_viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		_frames_left = 30


func _process(_delta: float) -> void:
	if _frames_left > 0:
		_frames_left -= 1
		if _frames_left == 0:
			_viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED


## Runs only while somebody looks.
func set_live(on: bool) -> void:
	_viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS if on else SubViewport.UPDATE_DISABLED
	if on:
		_pivot.rotation.y = -0.3


## Turns him so many radians.
func turn(yaw: float) -> void:
	create_tween().set_pause_mode(Tween.TWEEN_PAUSE_PROCESS).tween_property(_pivot, "rotation:y", yaw, 0.35).set_trans(Tween.TRANS_SINE)


func texture() -> Texture2D:
	return _viewport.get_texture()


func _gui_input(event: InputEvent) -> void:
	var motion: InputEventMouseMotion = event as InputEventMouseMotion
	if motion != null and motion.button_mask & MOUSE_BUTTON_MASK_LEFT:
		_pivot.rotation.y += motion.relative.x * 0.011
