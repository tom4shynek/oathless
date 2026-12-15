class_name LootEntry
extends Resource
## One line of a loot table (enemies, harvestables): an item, how many, how often.

@export var item: ItemDefinition
@export var min_amount: int = 1
@export var max_amount: int = 1
## 0..1; 1 = always.
@export_range(0.0, 1.0, 0.01) var chance: float = 1.0


## How many this time (0 = none).
func roll(rng: RandomNumberGenerator) -> int:
	if item == null or rng.randf() > chance:
		return 0
	return rng.randi_range(mini(min_amount, max_amount), maxi(min_amount, max_amount))
