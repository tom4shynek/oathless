class_name BuildPieceDefinition
extends Resource
## One kind of building piece (wooden wall, floor …). The inventory item that
## places it points here (ItemDefinition.build_piece). New piece = new .tres in
## data/building/, reusing scenes/building/build_piece.tscn.
##
## Placed pieces can be picked back up (RMB) unless something rests on them.
## Placement says where it goes on the BuildingGrid and what it needs:
##   FLOOR  – a cell; free ground (no trees/rocks)
##   WALL   – a cell edge; a floor on at least one side
##   DOOR   – an edge that has a wall with `accepts_door`
##   ROOF   – above a floored cell next to a wall or another roof
##   STAIRS – a free cell, climbing (rotation) towards an adjacent floor

enum Placement { FLOOR, WALL, DOOR, ROOF, STAIRS }
enum Collision { NONE, EDGE, EDGE_DOORWAY, DOOR_PANEL, CELL }

@export var id: String = ""
@export var display_name: String = ""
@export var placement: Placement = Placement.FLOOR
## Sprite set in assets/sprites/building/manifest.json.
@export var art_id: String = ""
## Doors: sprite set when open (E toggles).
@export var open_art_id: String = ""
@export var collision: Collision = Collision.NONE
## Walls with a door opening: a DOOR piece can be fitted into them.
@export var accepts_door: bool = false
## Draw order: floors and stairs lie under characters (negative), walls and
## roofs y-sort with them (0).
@export var z_layer: int = 0
## Moves the y-sort point down (pixels) without moving the sprite. Roofs sort
## by the south edge of their cell so whoever stands inside is covered.
@export var y_sort_offset: float = 0.0
## Fade out when the player is behind / under it (walls, roofs).
@export var fades_when_occluding: bool = false
@export_range(0.0, 1.0) var occluded_alpha: float = 0.4


## Grid slot the piece occupies ("ground" and "roof" per cell, "wall" and
## "door" per edge). Two pieces can't share a slot.
func slot() -> String:
	match placement:
		Placement.WALL:
			return "wall"
		Placement.DOOR:
			return "door"
		Placement.ROOF:
			return "roof"
	return "ground"


func is_edge_piece() -> bool:
	return placement == Placement.WALL or placement == Placement.DOOR
