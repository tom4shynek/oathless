class_name TalentDefinition
extends Resource
## One node of the skill tree (GDD §3.3): where it stands on the great circle,
## what it is joined to and what each rank gives. Written by
## tools/talents/build_talents.gd from the plan beside it.

enum Kind { START, ATTRIBUTE, PASSIVE, SKILL, GREAT }

@export var id: String = ""
@export var display_name: String = ""
@export_multiline var description: String = ""
@export var icon: Texture2D
@export var kind: Kind = Kind.PASSIVE
## Whose colour it has: warrior | hunter | mage | core.
@export var calling: String = "core"
@export var path: String = ""
## Centre of the circle = (0, 0).
@export var at: Vector2 = Vector2.ZERO
## Ids of its neighbours (both know of each other).
@export var links: PackedStringArray = []
@export var max_rank: int = 1
## Stats id -> amount per rank.
@export var bonus: Dictionary = {}
## The game can't do it yet: shown, can't be learned, the way leads through it.
@export var sleeps: bool = false
