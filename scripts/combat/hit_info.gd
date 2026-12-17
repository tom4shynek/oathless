class_name HitInfo
extends RefCounted
## One hit delivered to a Hurtbox: how much damage, where it came from and
## how hard it pushes.

var damage: int = 1
## World position the hit came from (knockback pushes away from it).
var source_position: Vector2 = Vector2.ZERO
## Knockback speed in pixels per second.
var knockback: float = 0.0
var attacker: Node = null
## What it was hit with (null = unknown, e.g. a trap). Harvestables use its
## harvest_damage instead of `damage`.
var weapon: WeaponDefinition = null
## What it leaves behind (StatusEffects): points of poison and of bleeding, and walking at
## slow_scale of the normal speed for slow_time seconds (0 = held fast).
var poison: int = 0
var bleed: int = 0
var slow_time: float = 0.0
var slow_scale: float = 1.0
## Stunned for this long (s); those who stand firm (poise) shake it off sooner.
var stun: float = 0.0
## Struck by magic: some talents of the attacker make use of it for a while.
var charged: bool = false
## A tick of such an effect, not a blow: nobody flinches.
var lingering: bool = false
## A lucky, harder blow (the damage already counts it).
var critical: bool = false


func _init(p_damage: int = 1, p_source: Vector2 = Vector2.ZERO, p_knockback: float = 0.0, p_attacker: Node = null) -> void:
	damage = p_damage
	source_position = p_source
	knockback = p_knockback
	attacker = p_attacker


## Another blow that leaves the same things behind.
func echo(p_damage: int, p_source: Vector2, p_knockback: float) -> HitInfo:
	var hit: HitInfo = HitInfo.new(p_damage, p_source, p_knockback, attacker)
	for part: StringName in [&"weapon", &"poison", &"bleed", &"slow_time", &"slow_scale", &"stun", &"charged", &"critical"]:
		hit.set(part, get(part))
	return hit
