class_name EnemyDefinition
extends Resource
## Everything that makes one kind of enemy: model, health, movement, attack and
## loot. Systems refer to it by `id`. Spawned as an Enemy3D by EnemyCamps3D.

@export var id: String = ""
@export var display_name: String = ""

@export_group("Body")
## Skinned model (glb) with idle, walk, hurt, die and attack_anim_3d.
@export_file("*.glb", "*.gltf") var model_3d: String = ""
@export var max_health_3d: int = 10

@export_group("Movement")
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
@export_group("Attack")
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
@export_group("Loot")
@export var drop_item: ItemDefinition
@export var drop_min: int = 0
@export var drop_max: int = 0
@export_file("*.glb", "*.gltf") var drop_model_3d: String = ""
## How many piles the loot spills as.
@export var drop_piles_3d: int = 3


func roll_drop_amount(rng: RandomNumberGenerator) -> int:
	return rng.randi_range(drop_min, maxi(drop_min, drop_max))
