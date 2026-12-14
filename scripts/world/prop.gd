@tool
class_name Prop
extends Node2D
## Generic environment prop driven by a PropDefinition.
##
## The node origin is the ground contact point, which is what the y-sorted
## Entities layer sorts by, so the player correctly walks in front of / behind
## props. Builds its collision, shadow, wind sway and occlusion fade from data.
##
## Harvesting: if definition.harvest is set, the prop answers receive_hit()
## (the same damage interface as enemy hurtboxes) – it flashes and shakes,
## and when depleted it topples / crumbles, scatters drops (DropSpawner) and
## is replaced by e.g. a stump or removed.

## Emitted when the prop has been fully harvested (just before it changes).
signal harvested(prop: Prop, harvest: HarvestableDefinition)

const SWAY_SHADER: Shader = preload("res://assets/shaders/foliage_sway.gdshader")
const FADE_TIME: float = 0.25
## Physics layer 6: lets attacks find harvestable props.
const HARVESTABLE_LAYER: int = 32
const PROP_DATA_DIR: String = "res://data/props/"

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
var _harvestable: Harvestable
var _last_hit_from: Vector2 = Vector2.ZERO
var _flash: float = 0.0
var _shake: float = 0.0
var _shake_time: float = 0.0

@onready var _sprite: Sprite2D = $Sprite
@onready var _shadow: Sprite2D = $Shadow
@onready var _cast_shadow: CastShadow = $CastShadow
@onready var _body: StaticBody2D = $Body
@onready var _collision: CollisionShape2D = $Body/Collision
@onready var _occlusion: Area2D = $Occlusion
@onready var _occlusion_shape: CollisionShape2D = $Occlusion/Shape


func _ready() -> void:
	set_process(false)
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
	_body.collision_layer = 1 | (HARVESTABLE_LAYER if is_harvestable() else 0)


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


# ------------------------------------------------------------------ harvesting

func is_harvestable() -> bool:
	return definition != null and definition.harvest != null and definition.harvest.harvestable


## Remaining hits before it breaks (full health if never hit). 0 = not harvestable.
func harvest_health() -> int:
	if _harvestable != null:
		return _harvestable.health.current
	return definition.harvest.max_health if is_harvestable() else 0


## Shared damage interface (see Hurtbox.receive_hit). Returns true if it took the hit.
func receive_hit(hit: HitInfo) -> bool:
	if Engine.is_editor_hint() or not is_harvestable():
		return false
	if _harvestable == null:
		_harvestable = Harvestable.new()
		_harvestable.name = "Harvestable"
		add_child(_harvestable)
		_harvestable.setup(definition.harvest)
		_harvestable.depleted.connect(_on_depleted)
	_last_hit_from = hit.source_position
	if not _harvestable.take_hit(hit):
		return false
	if _harvestable != null:  # still standing
		_flash = 1.0
		_shake = 1.0
		set_process(true)
		DebrisBurst.spawn(get_parent(), _impact_point(), definition.harvest.chip_color, 7)
	return true


func _impact_point() -> Vector2:
	var toward: Vector2 = (_last_hit_from - global_position)
	return global_position + Vector2(clampf(toward.x, -30.0, 30.0), -40.0)


func _process(delta: float) -> void:
	_flash = move_toward(_flash, 0.0, delta * 7.0)
	_shake = move_toward(_shake, 0.0, delta * 5.0)
	_shake_time += delta
	var bright: float = 1.0 + 0.9 * _flash
	_sprite.modulate = Color(bright, bright, bright, _sprite.modulate.a)
	_sprite.position = Vector2(sin(_shake_time * 70.0) * 4.0 * _shake, 0.0)
	if _flash <= 0.0 and _shake <= 0.0:
		_sprite.position = Vector2.ZERO
		set_process(false)


func _on_depleted() -> void:
	var harvest: HarvestableDefinition = definition.harvest
	var away: Vector2 = (global_position - _last_hit_from).normalized()
	_spawn_destroy_effect(harvest, away)
	DebrisBurst.spawn(get_parent(), global_position + Vector2(0, -50), harvest.chip_color, 16, 240.0)
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.randomize()
	DropSpawner.scatter(get_parent(), harvest.drop_item, harvest.roll_drop_amount(rng), global_position, away, rng)
	harvested.emit(self, harvest)
	_harvestable.queue_free()
	_harvestable = null
	_flash = 0.0
	_shake = 0.0
	_sprite.position = Vector2.ZERO
	if harvest.leaves_prop_ids.is_empty():
		queue_free()
		return
	var pick: int = posmod(int(global_position.x * 7.0 + global_position.y * 13.0), harvest.leaves_prop_ids.size())
	var leftover: PropDefinition = load(PROP_DATA_DIR + harvest.leaves_prop_ids[pick] + ".tres") as PropDefinition
	if leftover == null:
		queue_free()
		return
	_sprite.modulate = Color.WHITE
	definition = leftover  # rebuilds sprite, collision, shadow, occlusion


## A throw-away copy of the sprite that topples over or crumbles and fades.
func _spawn_destroy_effect(harvest: HarvestableDefinition, away: Vector2) -> void:
	var ghost: Sprite2D = Sprite2D.new()
	ghost.texture = _sprite.texture
	ghost.centered = false
	ghost.offset = _sprite.offset
	ghost.flip_h = _sprite.flip_h
	ghost.material = _sprite.material
	ghost.position = position
	ghost.scale = scale
	get_parent().add_child(ghost)
	var tween: Tween = ghost.create_tween()
	if harvest.destroy_effect == "fall":
		var side: float = 1.0 if away.x >= 0.0 else -1.0
		tween.tween_property(ghost, "rotation", side * 1.45, 0.6).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
		tween.parallel().tween_property(ghost, "modulate:a", 0.0, 0.3).set_delay(0.45)
	else:
		tween.tween_property(ghost, "scale", Vector2(scale.x * 1.15, scale.y * 0.25), 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
		tween.parallel().tween_property(ghost, "modulate:a", 0.0, 0.3).set_delay(0.08)
	tween.tween_callback(ghost.queue_free)
