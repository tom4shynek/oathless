@tool
class_name Prop
extends Node2D
## Generic environment prop driven by a PropDefinition.
##
## The node origin is the ground contact point, which is what the y-sorted
## Entities layer sorts by, so the player correctly walks in front of / behind
## props. Builds its collision, shadow, wind sway and occlusion fade from data.

const SWAY_SHADER: Shader = preload("res://assets/shaders/foliage_sway.gdshader")
const FADE_TIME: float = 0.25

## Shared sway materials, one per strength value (keeps draw calls batchable).
static var _sway_materials: Dictionary = {}

@export var definition: PropDefinition:
	set(value):
		definition = value
		if is_node_ready():
			_apply()

@export var flip_h: bool = false:
	set(value):
		flip_h = value
		if is_node_ready():
			_apply()

var _occluders: int = 0
var _fade_tween: Tween

@onready var _sprite: Sprite2D = $Sprite
@onready var _shadow: Sprite2D = $Shadow
@onready var _cast_shadow: CastShadow = $CastShadow
@onready var _body: StaticBody2D = $Body
@onready var _collision: CollisionShape2D = $Body/Collision
@onready var _occlusion: Area2D = $Occlusion
@onready var _occlusion_shape: CollisionShape2D = $Occlusion/Shape


func _ready() -> void:
	_apply()
	if Engine.is_editor_hint():
		return
	_occlusion.body_entered.connect(_on_occluder_entered)
	_occlusion.body_exited.connect(_on_occluder_exited)


## True while something (the player) stands behind this prop.
func is_occluding() -> bool:
	return _occluders > 0


func _apply() -> void:
	if definition == null or definition.texture == null:
		return
	var size: Vector2 = definition.texture.get_size()
	_sprite.texture = definition.texture
	_sprite.centered = false
	_sprite.flip_h = flip_h
	if definition.pivot != Vector2.ZERO:
		_sprite.offset = -definition.pivot
	else:
		_sprite.offset = Vector2(-size.x * 0.5, -size.y + definition.base_margin)
	_cast_shadow.visible = definition.cast_shadow
	if definition.cast_shadow:
		_cast_shadow.copy_from(_sprite)
	_apply_shadow()
	_apply_collision()
	_apply_occlusion()
	_apply_sway()


func _apply_shadow() -> void:
	_shadow.visible = definition.shadow_size != Vector2.ZERO
	if _shadow.visible and _shadow.texture != null:
		_shadow.scale = definition.shadow_size / _shadow.texture.get_size()
		_shadow.position = definition.shadow_offset


func _apply_collision() -> void:
	var footprint: Vector2 = definition.footprint
	if footprint == Vector2.ZERO:
		_collision.disabled = true
		_body.collision_layer = 0
		return
	var shape: CapsuleShape2D = CapsuleShape2D.new()
	if footprint.x >= footprint.y:
		shape.radius = footprint.y * 0.5
		shape.height = footprint.x
		_collision.rotation = PI * 0.5
	else:
		shape.radius = footprint.x * 0.5
		shape.height = footprint.y
		_collision.rotation = 0.0
	_collision.shape = shape
	var offset: Vector2 = definition.footprint_offset
	_collision.position = Vector2(-offset.x if flip_h else offset.x, offset.y)
	_collision.disabled = false
	_body.collision_layer = 1


func _apply_occlusion() -> void:
	var active: bool = definition.fades_when_occluding and definition.occlusion_rect.has_area()
	_occlusion_shape.disabled = not active
	_occlusion.monitoring = active
	if active:
		var rect_shape: RectangleShape2D = RectangleShape2D.new()
		rect_shape.size = definition.occlusion_rect.size
		_occlusion_shape.shape = rect_shape
		_occlusion_shape.position = definition.occlusion_rect.get_center()


func _apply_sway() -> void:
	if definition.sway_strength <= 0.0:
		_sprite.material = null
		return
	var key: float = snappedf(definition.sway_strength, 0.1)
	if not _sway_materials.has(key):
		var material: ShaderMaterial = ShaderMaterial.new()
		material.shader = SWAY_SHADER
		material.set_shader_parameter("strength", key)
		_sway_materials[key] = material
	_sprite.material = _sway_materials[key]


func _on_occluder_entered(_body_entered: Node2D) -> void:
	_occluders += 1
	_fade_to(definition.occluded_alpha)


func _on_occluder_exited(_body_exited: Node2D) -> void:
	_occluders = maxi(_occluders - 1, 0)
	if _occluders == 0:
		_fade_to(1.0)


func _fade_to(alpha: float) -> void:
	if _fade_tween != null:
		_fade_tween.kill()
	_fade_tween = create_tween()
	_fade_tween.tween_property(_sprite, "modulate:a", alpha, FADE_TIME).set_trans(Tween.TRANS_SINE)
