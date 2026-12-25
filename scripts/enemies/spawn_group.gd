class_name SpawnGroup
extends Resource
## Who lives where (data/spawns): `bands` bands of `members`, either at a place
## of WorldPlaces or somewhere in a habitat. Read by WildSpawns3D.

@export var id: String = ""
@export var members: Array[EnemyDefinition] = []
## A place of WorldPlaces: members stand where the place's layout (LocationLayouts "beings") puts them, the rest near.
@export var place: String = ""
## A leader who is there only once: nothing of this group round the place, by its outskirts.
@export var alone: bool = false
## Else: "meadow", "wood" (any), "road", "water", or a kind of WorldPlaces.WOODS ("autumn", "wolfwood", "mire" ...).
@export var habitats: PackedStringArray = []
@export var bands: int = 1
## Draws its spots from a stream of its own: added later without moving the others.
@export var own_stream: bool = false
## Metres round the band's spot they spread over.
@export var spread: float = 4.0
## Metres from the spawn (danger grows outwards), and between two bands of this group.
@export var min_from_spawn: float = 20.0
@export var max_from_spawn: float = 900.0
@export var apart: float = 35.0
@export var respawn_time: float = 180.0
## Metres a second the band drifts through the land, grazing as it goes (0 = it keeps to its spot).
@export var roam: float = 0.0
