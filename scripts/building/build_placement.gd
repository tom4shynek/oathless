class_name BuildPlacement
extends RefCounted
## Where a piece would go: produced by BuildingGrid.snap(), judged by
## BuildingGrid.validate(), consumed by BuildingGrid.place(). The ghost
## preview and the real piece both use `position` and `rotation`, so what you
## see is exactly what gets built.

const NO_EDGE: Vector3i = Vector3i(0x7fffffff, 0, 0)

var definition: BuildPieceDefinition
var cell: Vector2i = Vector2i.ZERO
## Edge pieces: the grid line segment (x, y, 0 = vertical line left of cell x
## | 1 = horizontal line above cell y). Cell pieces: NO_EDGE.
var edge: Vector3i = NO_EDGE
## 0 = east, 1 = north, 2 = west, 3 = south.
var rotation: int = 0
## World position of the piece's origin.
var position: Vector2 = Vector2.ZERO
var valid: bool = false
## Why it's invalid, for the HUD ("" when valid).
var reason: String = ""
