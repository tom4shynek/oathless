class_name WeaponDefinition
extends Resource
## Data for a weapon or tool (sword, wand, axe, pickaxe): the swing, its damage
## and the model in the hand. Equipped through an ItemDefinition.weapon.

@export var id: String = ""
@export var display_name: String = ""
## Which attribute and talents it goes by: strength for swords, clubs, spears and tools, dexterity for daggers and bows, intelligence for wands and staves.
@export_enum("sword", "dagger", "spear", "tool", "wand", "staff", "bow", "club") var kind: String = "tool"
## Damage per hit against harvestables not in harvest_damage.
@export var damage: int = 1
## Movement speed multiplier while swinging.
@export var move_multiplier: float = 0.65

@export_group("Harvesting")
## Damage per hit against harvestables, by HarvestableDefinition.kind
## (e.g. {"tree": 3, "rock": 1} for an axe). Kinds not listed use `damage`.
@export var harvest_damage: Dictionary = {}

@export_group("Swing")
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
## Clubs: how often a blow stuns (0..1) and for how long (s).
@export_range(0.0, 1.0, 0.01) var stun_chance_3d: float = 0.0
@export var stun_3d: float = 0.0
## Hero animation of the swing ("chop" for tools, "slash" for blades (every other cut is a "slash_back"), "zap" for the wand, "shoot" for bows).
@export var anim_3d: StringName = &"chop"
## Ranged: at hit_at_3d a LightningBolt3D (wands, staves) or an Arrow3D (bows, from the backpack) flies at the auto-target
## (the nearest enemy within range_3d) instead of a blow in reach.
@export var ranged_3d: bool = false
@export var range_3d: float = 15.0
@export var projectile_speed_3d: float = 28.0
## The bolt bursts: half of its damage to everyone else this near (m). 0 = it does not (wands).
@export var splash_3d: float = 0.0


func damage_against(kind: String) -> int:
	return int(harvest_damage.get(kind, damage))


func is_magic() -> bool:
	return kind in ["wand", "staff"]


func is_bow() -> bool:
	return kind == "bow"
