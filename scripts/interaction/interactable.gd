class_name Interactable
extends Area2D
## Something the player can use with E when close (crafting table, door).
## Sits on physics layer 9 (interactables); the player's Interactor finds it.
## The owner listens to `used` – this node knows nothing about what happens.

signal used(by: Node)

## Shown in the HUD prompt, e.g. "Crafting Table".
@export var prompt: String = "Use"
@export var enabled: bool = true


func _ready() -> void:
	collision_layer = 256
	collision_mask = 0
	monitoring = false


func interact(by: Node) -> void:
	if enabled:
		used.emit(by)
