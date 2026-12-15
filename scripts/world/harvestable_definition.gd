class_name HarvestableDefinition
extends Resource
## Makes a prop harvestable: how tough it is and what it drops.
## Shared by many props (all oaks, all small rocks …); linked from
## PropDefinition.harvest. Edit the .tres files in data/harvestables/.

@export var id: String = ""
## What kind of thing it is for tools: "tree", "rock" … WeaponDefinition.harvest_damage
## is looked up by this (axe is good against "tree", pickaxe against "rock").
@export var kind: String = "tree"
## Off = the prop ignores hits (e.g. a quest tree).
@export var harvestable: bool = true
## Health; each hit takes the tool's damage against `kind` (sword: 1).
@export var max_health: int = 5
## Scales incoming damage (e.g. 0.5 = twice as tough). Every hit does at least 1.
@export var damage_multiplier: float = 1.0

@export_group("Drops")
@export var drop_item: ItemDefinition
@export var drop_min: int = 2
@export var drop_max: int = 4

@export_group("After harvesting")
## Prop ids (data/props/<id>.tres) that replace it, e.g. stumps. Empty = it disappears.
@export var leaves_prop_ids: PackedStringArray = []
## Seconds until it regrows. -1 = never. (Not implemented yet.)
@export var respawn_time: float = -1.0

@export_group("3D world")
## Families of the 3D forest kit this applies to (e.g. "spruce", "oak", "boulder").
## Empty = a 2D-only definition.
@export var families_3d: PackedStringArray = []
## Model of one dropped unit: a glTF path (res://…) or a kit family (e.g. "log"), and its scale.
@export var drop_model_3d: String = ""
@export var drop_scale_3d: float = 0.2
## Kit family left behind when it's gone (trees: "stump"). Empty = nothing.
@export var leaves_family_3d: String = ""

@export_group("Feedback")
## fall = topples over (trees), crumble = collapses (rocks).
@export_enum("fall", "crumble") var destroy_effect: String = "crumble"
## Colour of the chips flying off on each hit.
@export var chip_color: Color = Color(0.55, 0.38, 0.22)


func roll_drop_amount(rng: RandomNumberGenerator) -> int:
	return rng.randi_range(mini(drop_min, drop_max), maxi(drop_min, drop_max))
