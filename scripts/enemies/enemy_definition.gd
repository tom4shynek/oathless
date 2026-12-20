class_name EnemyDefinition
extends Resource
## Everything that makes one kind of creature: model, health, movement, temper,
## attacks and loot. Systems refer to it by `id`. Spawned as an Enemy3D by the
## bands of EnemyCamps3D and WildSpawns3D.

@export var id: String = ""
@export var display_name: String = ""
## Elites carry their name over a wide health bar.
@export var elite: bool = false
## The level its numbers are made for; where it lives stronger (WorldLevels) it grows from them (Enemy3D.level).
@export var base_level: int = 1

@export_group("Body")
## Skinned model with idle, walk, run, hurt, die and the attack clips.
@export_file("*.glb", "*.gltf") var model_3d: String = ""
## Its own scene if it needs more than Enemy3D (a boss); empty = the common one.
@export_file("*.tscn") var scene_3d: String = ""
@export var model_scale_3d: float = 1.0
## A spirit: pale and lit from within, sparks about it, a light of its own (SpiritGlow3D); it fades away when it falls.
@export var spirit: bool = false
@export var max_health_3d: int = 10
@export var body_radius_3d: float = 0.32
## Health bar height above the feet.
@export var height_3d: float = 1.45
## Half the length of a four-legged body: it leans with the ground (0 = stands upright).
@export var body_length_3d: float = 0.0
## 0 = full knockback and every blow staggers, 1 = unmoved and never staggered.
@export_range(0.0, 1.0) var poise_3d: float = 0.0

@export_group("Temper")
## aggressive: hunts whoever comes within aggro_radius_3d; neutral: fights only
## when hurt; skittish: runs when hurt; timid: runs when someone comes near.
@export_enum("aggressive", "neutral", "skittish", "timid") var temper: String = "aggressive"
## Notices the player this close (m); gives up when the player is this far from its home.
@export var aggro_radius_3d: float = 11.0
@export var leash_radius_3d: float = 24.0
## Clip it passes the time with now and then (graze, howl).
@export var pastime: StringName = &""

@export_group("Movement")
## Walking about (m/s) and charging or fleeing.
@export var wander_speed_3d: float = 1.1
@export var chase_speed_3d: float = 3.3
## Ground speeds at which the feet of the walk and run clips don't slide (creatures_rig.py prints them).
@export var walk_anim_speed_3d: float = 2.4
@export var run_anim_speed_3d: float = 3.0

@export_group("Attack")
## melee: a blow within attack_range_3d in front; ranged: a Fireball3D of projectile_style.
@export_enum("melee", "ranged") var attack_kind_3d: String = "melee"
@export var attack_anim_3d: StringName = &"attack"
## Melee: reach from its feet to the player's; ranged: casts from this far.
@export var attack_range_3d: float = 1.5
@export var attack_damage_3d: int = 3
@export var attack_time_3d: float = 0.9
## When in the attack (0..1) the blow lands / the projectile leaves the hand.
@export var attack_hit_at_3d: float = 0.5
@export var attack_cooldown_3d: float = 1.1
## Points of poison the blow leaves.
@export var attack_poison: int = 0
## Ranged: backs off when the player is closer than this.
@export var keep_distance_3d: float = 5.0
@export var projectile_speed_3d: float = 10.0
@export_enum("fire", "crystal", "venom", "web", "knife") var projectile_style: String = "fire"

@export_group("Second attack")
## bolt: special_count projectiles of special_style; roots: GroundStrike3D under
## the player; shock: one round itself; howl: drives its band on.
@export_enum("none", "bolt", "roots", "shock", "howl") var special: String = "none"
@export var special_anim: StringName = &"cast"
## Used when the player is this far away (m).
@export var special_min: float = 3.0
@export var special_max: float = 9.0
@export var special_damage: int = 2
@export var special_time: float = 1.0
@export var special_hit_at: float = 0.5
@export var special_cooldown: float = 6.0
@export_enum("fire", "crystal", "venom", "web", "knife") var special_style: String = "web"
@export var special_count: int = 1
## Radius of roots and shock.
@export var special_radius: float = 1.7
@export var special_poison: int = 0
## The hit walks at special_slow of its speed for special_slow_time seconds.
@export_range(0.0, 1.0) var special_slow: float = 1.0
@export var special_slow_time: float = 0.0

@export_group("Loot")
## Each line is rolled on its own.
@export var loot: Array[LootEntry] = []


## Experience for killing it: by its health, twice that for elites.
func experience() -> int:
	return maxi(1, roundi(max_health_3d * (1.6 if elite else 0.8)))


func loot_for(item_id: String) -> LootEntry:
	for entry: LootEntry in loot:
		if entry.item != null and entry.item.id == item_id:
			return entry
	return null
