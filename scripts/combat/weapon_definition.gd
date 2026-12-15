class_name WeaponDefinition
extends Resource
## Data for a melee weapon or tool (sword, axe, pickaxe). Timings are in
## seconds; one attack is windup (anticipation) -> active (the hit happens at
## its start) -> recovery. Equipped through an ItemDefinition.weapon.

@export var id: String = ""
@export var display_name: String = ""
## Damage per hit against enemies (and harvestables not in harvest_damage).
@export var damage: int = 1
## Radius of the swing around the wielder's chest, in pixels.
@export var reach: float = 84.0
## Width of the swing in degrees, centred on the facing direction.
@export var arc_degrees: float = 130.0
@export var windup: float = 0.07
@export var active: float = 0.06
@export var recovery: float = 0.12
## Knockback speed given to targets, pixels per second.
@export var knockback: float = 430.0
## Movement speed multiplier while swinging.
@export var move_multiplier: float = 0.8
## Small forward step at the start of the swing, pixels per second.
@export var lunge_speed: float = 110.0
## Freeze-frame on a landed hit, real seconds.
@export var hitstop: float = 0.045

@export_group("Harvesting")
## Damage per hit against harvestables, by HarvestableDefinition.kind
## (e.g. {"tree": 3, "rock": 1} for an axe). Kinds not listed use `damage`.
@export var harvest_damage: Dictionary = {}

@export_group("3D")
## Reach of a swing in the 3D world, metres from the player's feet.
@export var reach_m: float = 1.9
## Width of the 3D swing in degrees, centred on where the player faces.
@export var arc_degrees_3d: float = 110.0
## Length of one swing in the 3D world (seconds) and when in it the blow lands (0..1).
@export var swing_time_3d: float = 0.78
@export var hit_at_3d: float = 0.5
## Model held in the hand (glTF / glb). Empty = nothing shown.
@export_file("*.gltf", "*.glb") var model_3d: String = ""
## Damage to enemies (Enemy3D) per blow, and how hard it shoves them (m/s).
@export var damage_3d: int = 1
@export var knockback_3d: float = 2.5
## Hero animation of the swing ("chop" for tools, "slash" for the sword, "zap" for the wand).
@export var anim_3d: StringName = &"chop"
## Ranged (the wand): at hit_at_3d a LightningBolt3D flies at the auto-target
## (the nearest enemy within range_3d) instead of a blow in reach.
@export var ranged_3d: bool = false
@export var range_3d: float = 15.0
@export var projectile_speed_3d: float = 28.0

@export_group("Visuals")
## Player sheets showing this weapon in hand. Null = keep the current ones.
@export var character_sheets: CharacterSheets


func total_time() -> float:
	return windup + active + recovery


func damage_against(kind: String) -> int:
	return int(harvest_damage.get(kind, damage))
