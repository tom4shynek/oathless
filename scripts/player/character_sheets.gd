class_name CharacterSheets
extends Resource
## One set of pre-rendered 8-direction sheets for the player (one per held
## tool – tools/render renders `character_archer[_axe|_pickaxe]`).

@export var idle_sheet: Texture2D
@export var idle_frames: int = 8
@export var walk_sheet: Texture2D
@export var walk_frames: int = 10
@export var attack_sheet: Texture2D
@export var attack_frames: int = 8
## Played (fast) during a dodge.
@export var dodge_sheet: Texture2D
@export var dodge_frames: int = 10
## Ground contact pixel inside one frame (from the render's .json).
@export var pivot: Vector2 = Vector2(92.0, 129.0)
