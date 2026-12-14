class_name PropDefinition
extends Resource
## Data for one placeable environment prop (tree, rock, bush, decor).
##
## The scene (scenes/world/prop.tscn) is generic; look, footprint and
## behaviour live here, so a new prop is a new .tres in data/props/, not code.

@export var display_name: String = ""
@export var texture: Texture2D
## Pixels between the bottom edge of the texture and the ground contact point.
## The prop's origin (and y-sort point) sits on that contact point.
@export var base_margin: float = 8.0
## Ground contact pixel inside the texture. Zero = use base_margin convention
## (horizontal centre, base_margin above the bottom edge).
@export var pivot: Vector2 = Vector2.ZERO

@export_group("Physics")
## Size of the solid ground footprint (capsule). Zero = walk-through decor.
@export var footprint: Vector2 = Vector2.ZERO
@export var footprint_offset: Vector2 = Vector2.ZERO

@export_group("Visuals")
## Squashed, skewed silhouette falling away from the light (behind the prop).
@export var cast_shadow: bool = false
## Soft contact blob under the prop, in pixels. Zero = none.
@export var shadow_size: Vector2 = Vector2.ZERO
@export var shadow_offset: Vector2 = Vector2.ZERO
## Wind sway at the top of the sprite, in pixels. Zero = static.
@export var sway_strength: float = 0.0

@export_group("Occlusion")
## Fade out when the player walks behind it (tall props like trees).
@export var fades_when_occluding: bool = false
## Area (relative to the prop origin) where the player counts as "behind".
@export var occlusion_rect: Rect2 = Rect2()
@export_range(0.0, 1.0) var occluded_alpha: float = 0.45

@export_group("Harvesting")
## Set = the player can chop / mine this prop (trees, rocks). Null = scenery.
@export var harvest: HarvestableDefinition
