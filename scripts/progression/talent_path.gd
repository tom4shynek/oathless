class_name TalentPath
extends Resource
## One sector of the skill tree with all its talents: a path (Guardian ...), a
## bridge between two callings (Reaver ...) or the circle in the middle.

@export var id: String = ""
@export var display_name: String = ""
@export var motto: String = ""
@export var calling: String = "core"
## The calling on its other side; only bridges have one.
@export var other_calling: String = ""
## Direction of its middle from the centre, and half of what it takes of the circle (radians).
@export var angle: float = 0.0
@export var half_width: float = 0.0
@export var talents: Array[TalentDefinition] = []


func is_bridge() -> bool:
	return other_calling != ""
