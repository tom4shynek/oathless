class_name ItemDefinition
extends Resource
## One kind of item (GDD §11.4). Systems refer to items by `id`, never by
## display name. Resources like wood and stone are items too.

@export var id: String = ""
@export var display_name: String = ""
@export_multiline var description: String = ""
@export var icon: Texture2D
@export var max_stack: int = 99
## resource | tool | weapon | food | material | furniture | equipment | quest
@export var category: String = "resource"
