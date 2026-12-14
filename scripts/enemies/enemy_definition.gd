class_name EnemyDefinition
extends Resource
## Everything that makes one kind of enemy: stats, behaviour tuning and its
## pre-rendered 8-direction sprite sheets. Systems refer to it by `id`.

@export var id: String = ""
@export var display_name: String = ""

@export_group("Stats")
@export var max_health: int = 3
## XP given to the player on death (used once progression exists).
@export var xp_reward: int = 5
## 1 = full knockback, 0 = immovable.
@export var knockback_scale: float = 1.0

@export_group("Behaviour")
@export var move_speed: float = 62.0
@export var idle_time_min: float = 1.2
@export var idle_time_max: float = 3.8
## After being hit: run away this fast, for this long.
@export var flee_speed: float = 185.0
@export var flee_time: float = 1.5
## Stagger before fleeing.
@export var hurt_time: float = 0.28

@export_group("Body")
@export var collision_radius: float = 15.0
@export var hurtbox_radius: float = 26.0
## Hurtbox / health bar heights above the feet.
@export var hurtbox_height: float = 34.0
@export var health_bar_height: float = 98.0

@export_group("Sprites")
@export var idle_sheet: Texture2D
@export var idle_frames: int = 8
@export var idle_fps: float = 6.0
@export var walk_sheet: Texture2D
@export var walk_frames: int = 8
## Pixels travelled per walk cycle.
@export var walk_cycle_distance: float = 90.0
@export var die_sheet: Texture2D
@export var die_frames: int = 6
@export var die_time: float = 0.45
## Ground contact pixel inside one frame.
@export var pivot: Vector2 = Vector2.ZERO
