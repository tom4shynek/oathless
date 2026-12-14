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
## resource | tool | weapon | food | material | furniture | equipment | quest
@export var category: String = "resource"
## Set for tools and weapons: what attacking with this item in hand does.
@export var weapon: WeaponDefinition
## Set for building pieces: the Hammer's building mode places this.
@export var build_piece: BuildPieceDefinition
## The Hammer: selecting it enters building mode instead of attacking.
@export var opens_building_mode: bool = false
