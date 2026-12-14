class_name Player
extends CharacterBody2D
## Top-down player controller: 8-directional movement with acceleration,
## deceleration and collision. It knows nothing about input devices – it asks
## an InputProvider for intent each physics tick.

## Emitted when the 8-way facing direction changes.
signal facing_changed(facing: Vector2)

@export var input_provider: InputProvider

@export_group("Movement")
## Top speed in pixels per second.
@export var max_speed: float = 280.0
## Speed gained per second while moving.
@export var acceleration: float = 1900.0
## Speed lost per second when there is no input.
@export var deceleration: float = 2400.0
## Acceleration multiplier while reversing direction (snappier turns).
@export var turn_boost: float = 1.5

## Last movement direction snapped to one of 8 directions (unit vector).
var facing: Vector2 = Vector2.DOWN

## Optional attack/dodge component (child named "Combat").
@onready var combat: PlayerCombat = get_node_or_null("Combat") as PlayerCombat
@onready var health: HealthComponent = get_node_or_null("Health") as HealthComponent
@onready var pickup_collector: PickupCollector = get_node_or_null("PickupCollector") as PickupCollector
@onready var inventory: Inventory = get_node_or_null("Inventory") as Inventory
## Hotbar: which tool is in hand (child named "Tools").
@onready var tools: ToolBelt = get_node_or_null("Tools") as ToolBelt
@onready var visual: PlayerVisual = get_node_or_null("Visual") as PlayerVisual
## Building mode while the Hammer is in hand (child named "Builder").
@onready var builder: Builder = get_node_or_null("Builder") as Builder
## E: use the nearest crafting table / door (child named "Interactor").
@onready var interactor: Interactor = get_node_or_null("Interactor") as Interactor


func _ready() -> void:
	if combat != null and visual != null:
		combat.weapon_changed.connect(_on_weapon_changed)
	if builder != null:
		builder.inventory = inventory
		builder.exit_requested.connect(_on_builder_exit)
	if tools != null:
		tools.tool_changed.connect(_on_tool_changed)
		_on_tool_changed(tools.selected, tools.selected_item())


func _physics_process(delta: float) -> void:
	var intent: Vector2 = Vector2.ZERO
	if input_provider != null:
		intent = input_provider.get_move_vector().limit_length(1.0)
	_read_hotbar()
	if input_provider != null and interactor != null and input_provider.consume_action(InputProvider.INTERACT):
		interactor.try_interact()
	if builder != null and builder.active:
		builder.tick(input_provider, global_position)  # takes the click before combat
	if combat != null:
		combat.tick(input_provider, intent, delta)
	if combat != null and combat.is_dodging():
		velocity = combat.dodge_velocity()
	else:
		var multiplier: float = combat.move_multiplier() if combat != null else 1.0
		_apply_movement(intent * multiplier, delta)
	move_and_slide()
	if combat == null or not combat.locks_facing():
		_update_facing(intent)


## Turn to face a direction (snapped to 8 ways) regardless of movement.
func face(direction: Vector2) -> void:
	if direction.length_squared() < 0.0001:
		return
	var snapped_dir: Vector2 = snap_direction(direction)
	if not snapped_dir.is_equal_approx(facing):
		facing = snapped_dir
		facing_changed.emit(facing)


static func snap_direction(direction: Vector2) -> Vector2:
	return Vector2.from_angle(snappedf(direction.angle(), PI / 4.0))


func _read_hotbar() -> void:
	if input_provider == null or tools == null:
		return
	for i: int in tools.slots.size():
		if input_provider.consume_action(InputProvider.hotbar_action(i)):
			tools.select(i)


## The tool belt picked another item: hold it (attacks use its weapon data;
## the Hammer switches to building mode instead of attacking).
func _on_tool_changed(_index: int, item: ItemDefinition) -> void:
	var building: bool = item != null and item.opens_building_mode
	if combat != null:
		combat.attacks_enabled = not building
		if item != null and item.weapon != null:
			combat.equip(item.weapon)
	if builder != null:
		builder.set_active(building)


func _on_builder_exit() -> void:
	if tools != null and not tools.select(tools.previous):
		tools.select(0)


func _on_weapon_changed(weapon: WeaponDefinition) -> void:
	if weapon.character_sheets != null:
		visual.set_sheets(weapon.character_sheets)


func _apply_movement(intent: Vector2, delta: float) -> void:
	var target_velocity: Vector2 = intent * max_speed
	var rate: float = deceleration
	if intent != Vector2.ZERO:
		rate = acceleration
		if velocity.dot(target_velocity) < 0.0:
			rate *= turn_boost
	velocity = velocity.move_toward(target_velocity, rate * delta)


func _update_facing(intent: Vector2) -> void:
	if intent.length_squared() < 0.04:
		return
	face(intent)
