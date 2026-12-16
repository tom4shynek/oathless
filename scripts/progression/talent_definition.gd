class_name TalentDefinition
extends Resource
## One talent of the skill tree (GDD §3.3): where it stands, what it needs and
## what each rank gives.

@export var id: String = ""
@export var display_name: String = ""
@export_multiline var description: String = ""
@export var icon: Texture2D
@export_enum("warrior", "ranger", "survivor") var branch: String = "warrior"
## Row from the root (0) up; a row opens once enough points are in the branch.
@export_range(0, 4) var tier: int = 0
## 0 = left, 1 = middle, 2 = right.
@export_range(0, 2) var column: int = 1
@export var max_rank: int = 1
## Talent that must be complete first ("" = none).
@export var requires: String = ""
## Stats id -> amount per rank.
@export var bonus: Dictionary = {}
## The great talent at the end of a branch.
@export var keystone: bool = false
