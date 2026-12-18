class_name ItemDefinition
extends Resource
## One kind of item (GDD §11.4). Systems refer to items by `id`, never by
## display name. Resources like wood and stone are items too.

@export var id: String = ""
@export var display_name: String = ""
@export_multiline var description: String = ""
@export var icon: Texture2D
## How many fit in one inventory slot. Tools and weapons: 1 (they don't stack).
@export var max_stack: int = 99
## resource (always in the HUD's list) | tool | weapon | food | potion | material | plant | furniture | equipment | ammo | quest
@export var category: String = "resource"
## Set for tools and weapons: what attacking with this item in hand does.
@export var weapon: WeaponDefinition
## What lies on the ground when it is dropped: a glTF / glb path, or a model of the forest kit ("greenleaf_01").
@export var model_3d: String = ""
@export var model_scale: float = 1.0
## Set for armour, shields and jewellery: where it is worn and what it gives.
@export var equipment: EquipmentDefinition
## Set for arrows: what they add to the bow that shoots them.
@export var arrow: ArrowDefinition
## Health it gives back when eaten or drunk (0 = neither).
@export var heals: int = 0
## Over how long it does (s); 0 = at once.
@export var heal_time: float = 0.0
## Colours its slot and name: common, uncommon, rare, epic.
@export_enum("common", "uncommon", "rare", "epic") var rarity: int = 0
## Shines by itself where it lies (a bright light of this colour, a halo round its icon); alpha 0 = it does not.
@export var glow: Color = Color(0, 0, 0, 0)
## Dropped on a weapon in the backpack, it raises the weapon's enchantment by this much (the White Stag's stone: 1); 0 = it can't.
@export var enchant_power: int = 0


## The highest enchantment a weapon can take.
const MAX_ENCHANT: int = 9


## Can a weapon of this kind be enchanted? (Not tools: an axe or a pickaxe stays plain.)
func enchantable() -> bool:
	return weapon != null and weapon.kind != "tool"


## Its name with the enchantment: "Iron Sword +3".
func named(enchant: int = 0) -> String:
	return display_name + (" +%d" % enchant if enchant > 0 else "")


## Ids that journeys from before the four tiers still know -> today's.
const RENAMED: Dictionary[String, String] = {
	"iron_helmet": "guardian_iron_helm", "iron_chestplate": "guardian_iron_chestplate", "iron_leggings": "guardian_iron_pants", "iron_boots": "guardian_iron_boots",
	"hunter_hood": "shadow_scout_hood", "hunter_tunic": "shadow_scout_tunic", "hunter_pants": "shadow_scout_pants", "hunter_boots": "shadow_scout_boots",
	"druid_hood": "ancient_druid_hood", "druid_robe": "ancient_druid_robe", "druid_pants": "ancient_druid_pants", "druid_boots": "ancient_druid_boots",
}


## The item with this id from data/items, null = no such (any more).
static func by_id(p_id: String) -> ItemDefinition:
	p_id = RENAMED.get(p_id, p_id)
	var path: String = "res://data/items/%s.tres" % p_id
	return load(path) as ItemDefinition if p_id.is_valid_filename() and ResourceLoader.exists(path) else null
