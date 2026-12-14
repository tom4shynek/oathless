class_name Harvestable
extends Node
## Harvesting logic for one prop: health, damage multiplier, "is it done?".
## Pure logic – the owning Prop does the visuals and asks DropSpawner for
## drops. Created lazily on the first hit, so untouched trees cost nothing.

signal hit_taken(hit: HitInfo, remaining: int)
signal depleted

var definition: HarvestableDefinition
var health: HealthComponent


func setup(harvest_definition: HarvestableDefinition) -> void:
	definition = harvest_definition
	health = HealthComponent.new()
	health.name = "Health"
	health.max_health = definition.max_health
	add_child(health)
	health.died.connect(func() -> void: depleted.emit())


func take_hit(hit: HitInfo) -> bool:
	if not definition.harvestable or health.is_dead():
		return false
	var base: int = hit.weapon.damage_against(definition.kind) if hit.weapon != null else hit.damage
	var damage: int = maxi(1, roundi(float(base) * definition.damage_multiplier))
	var scaled: HitInfo = HitInfo.new(damage, hit.source_position, hit.knockback, hit.attacker)
	scaled.weapon = hit.weapon
	if not health.apply_hit(scaled):
		return false
	hit_taken.emit(scaled, health.current)
	return true
