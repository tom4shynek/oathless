class_name HarvestableDefinition
extends Resource
## Makes forest kit families harvestable: how tough they are and what they drop.
## Shared by many models (all oaks, all boulders …); ForestHarvest finds one by
## families_3d. Edit the .tres files in data/harvestables/.

@export var id: String = ""
## What kind of thing it is for tools: "tree", "rock" … WeaponDefinition.harvest_damage
## is looked up by this (axe is good against "tree", pickaxe against "rock").
## "stump" (stumps and fallen logs) is worked like a tree.
## "plant" and "loose" are picked by hand (the interact key) or with any blow.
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
## Further finds, each with its own chance (resin from a pine …).
@export var extra_drops: Array[LootEntry] = []

@export_group("Where it occurs")
## For gatherables ForestScatter places itself (ores, herbs, things lying about; trees and rocks grow by their own rules).
## Patches per hectare over the parts of the world that fit `regions`, shade and water.
@export var patches_per_hectare: float = 0.0
@export var patch_min: int = 1
@export var patch_max: int = 3
@export var patch_radius: float = 2.5
## Patches round the homestead's clearing besides (HOME_FROM–HOME_TO m from it, open ground too): what the Prologue
## asks to be gathered by hand lies close to home.
@export var home_patches: int = 0
## Placed from a random stream of its own (added after the forest was laid out: the rest keeps its places).
@export var own_stream: bool = false
## Regions of ForestScatter.region(). Empty = everywhere.
@export var regions: PackedStringArray = []
## Shade under the trees, 0 = open, 1 = dense forest.
@export_range(0.0, 1.0) var shade_min: float = 0.0
@export_range(0.0, 1.0) var shade_max: float = 1.0
@export var near_water: bool = false
## Not closer to the Clearing than this (metres).
@export var min_spawn_distance: float = 0.0
## Patches in the named places: id of WorldPlaces -> count.
@export var places: Dictionary = {}
## Radius that blocks the way; 0 = walked through.
@export var solid_radius: float = 0.0
@export var scale_min: float = 0.9
@export var scale_max: float = 1.2

@export_group("3D world")
## Families of the 3D forest kit this applies to (e.g. "spruce", "oak", "boulder").
## Empty = a 2D-only definition.
@export var families_3d: PackedStringArray = []
## Kit family left behind when it's gone (trees: "stump"). Empty = nothing.
@export var leaves_family_3d: String = ""

@export_group("Feedback")
## fall = topples over (trees), crumble = collapses (rocks), pick = plucked from the ground (plants, loose things).
@export_enum("fall", "crumble", "pick") var destroy_effect: String = "crumble"
## Colour of the chips flying off on each hit.
@export var chip_color: Color = Color(0.55, 0.38, 0.22)


const DIR: String = "res://data/harvestables/"
## What grows in the Gloamfields (placed by GloamLand, not by the forest's passes).
const GLOAM: String = "res://data/harvestables_gloam/"


static func load_all(dir: String = DIR) -> Array[HarvestableDefinition]:
	var out: Array[HarvestableDefinition] = []
	for file: String in DirAccess.get_files_at(dir):
		file = file.trim_suffix(".remap")
		if file.ends_with(".tres"):
			var def: HarvestableDefinition = load(dir + file) as HarvestableDefinition
			if def != null:
				out.append(def)
	return out


## The kind a tool's harvest_damage is looked up by.
func tool_kind() -> String:
	return "tree" if kind == "stump" else kind


## Picked by hand, no tool needed.
func by_hand() -> bool:
	return kind == "plant" or kind == "loose"


func roll_drop_amount(rng: RandomNumberGenerator) -> int:
	return rng.randi_range(mini(drop_min, drop_max), maxi(drop_min, drop_max))
