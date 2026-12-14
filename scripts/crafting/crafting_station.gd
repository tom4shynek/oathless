class_name CraftingStation
extends Node2D
## A crafting table in the world. Its Interactable child makes it usable with
## E; the HUD sees the interaction and opens the crafting window with
## `recipes`. Visuals and collision come from the Prop child.

@export var station_name: String = "Crafting Table"
@export var recipes: Array[RecipeDefinition] = []
## How far the player may walk away before the window closes, pixels.
@export var use_distance: float = 190.0

@onready var interactable: Interactable = $Interactable


func _ready() -> void:
	interactable.prompt = station_name
