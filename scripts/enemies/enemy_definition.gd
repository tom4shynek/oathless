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

@export_group("3D")
## Skinned model (glb) with idle, walk, hurt, die and attack_anim_3d.
@export_file("*.glb", "*.gltf") var model_3d: String = ""
@export var max_health_3d: int = 10
## Walking about (m/s) and charging the player.
@export var wander_speed_3d: float = 1.1
@export var chase_speed_3d: float = 3.3
## Ground speed at which the walk animation's feet don't slide.
@export var walk_anim_speed_3d: float = 2.4
## Notices the player this close (m); gives up when the player is this far from its home.
@export var aggro_radius_3d: float = 11.0
@export var leash_radius_3d: float = 24.0
@export var body_radius_3d: float = 0.32
## Health bar height above the feet.
@export var height_3d: float = 1.45
## Model size (a chief is a bigger warrior).
@export var model_scale_3d: float = 1.0
## 0 = full knockback and every blow staggers, 1 = unmoved and never staggered.
@export_range(0.0, 1.0) var poise_3d: float = 0.0
@export_subgroup("Attack")
## melee: a blow within attack_range_3d in front; ranged: a Fireball3D.
@export_enum("melee", "ranged") var attack_kind_3d: String = "melee"
@export var attack_anim_3d: StringName = &"attack"
## Melee: reach from its feet to the player's; ranged: casts from this far.
@export var attack_range_3d: float = 1.5
@export var attack_damage_3d: int = 3
@export var attack_time_3d: float = 0.9
## When in the attack (0..1) the blow lands / the fireball leaves the hand.
@export var attack_hit_at_3d: float = 0.5
@export var attack_cooldown_3d: float = 1.1
## Ranged: backs off when the player is closer than this.
@export var keep_distance_3d: float = 5.0
@export var projectile_speed_3d: float = 10.0
@export_subgroup("Loot")
@export var drop_item: ItemDefinition
@export var drop_min: int = 0
@export var drop_max: int = 0
@export_file("*.glb", "*.gltf") var drop_model_3d: String = ""
## How many piles the loot spills as.
@export var drop_piles_3d: int = 3


func roll_drop_amount(rng: RandomNumberGenerator) -> int:
	return rng.randi_range(drop_min, maxi(drop_min, drop_max))
