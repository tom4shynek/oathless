class_name WeaponDefinition
extends Resource
## Data for a melee weapon. Timings are in seconds; one attack is
## windup (anticipation) -> active (the hit happens at its start) -> recovery.

@export var id: String = ""
@export var display_name: String = ""
@export var damage: int = 1
## Radius of the swing around the wielder's chest, in pixels.
@export var reach: float = 84.0
## Width of the swing in degrees, centred on the facing direction.
@export var arc_degrees: float = 130.0
@export var windup: float = 0.07
@export var active: float = 0.06
@export var recovery: float = 0.12
## Knockback speed given to targets, pixels per second.
@export var knockback: float = 430.0
## Movement speed multiplier while swinging.
@export var move_multiplier: float = 0.8
## Small forward step at the start of the swing, pixels per second.
@export var lunge_speed: float = 110.0
## Freeze-frame on a landed hit, real seconds.
@export var hitstop: float = 0.045


func total_time() -> float:
	return windup + active + recovery
