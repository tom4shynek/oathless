@tool
class_name CastShadow
extends Sprite2D
## A 2D cast shadow: the owner's silhouette, flattened and slanted away from
## the sun: the silhouette is flipped onto the ground and slanted so it falls
## down and to the right of the object, where it stays readable. Drawn at z -1 so it never covers characters.
## Shared by props and the player so every shadow in the world agrees.

const SQUASH: float = -0.5
const SLANT: float = -0.8
const SHADOW_MATERIAL: ShaderMaterial = preload("res://assets/shaders/cast_shadow_material.tres")


func _init() -> void:
	z_index = -1
	material = SHADOW_MATERIAL
	scale = Vector2(1.0, SQUASH)
	skew = SLANT


## Mirrors texture, framing and flip of `source` (call after it changes).
func copy_from(source: Sprite2D) -> void:
	texture = source.texture
	centered = source.centered
	offset = source.offset
	flip_h = source.flip_h
	hframes = source.hframes
	vframes = source.vframes
	frame = source.frame
