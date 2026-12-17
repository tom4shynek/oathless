class_name ChestDefinition
extends Resource
## One kind of treasure chest (Content Bible, chapter 12): its model, what lies
## inside, who has to be beaten first, and when it fills up again. Where the
## chests stand is up to WorldChests3D.

const DIR: String = "res://data/chests/"

@export var id: String = ""
@export var display_name: String = ""
@export var icon: Texture2D
## Two nodes: `Body` and `Lid`, whose origin is the hinge; front = +Z.
@export_file("*.gltf") var model_3d: String = ""
## Half width and half depth of what blocks the way (m).
@export var half_size: Vector2 = Vector2(0.45, 0.28)
## Light that comes out of it.
@export var glow: Color = Color("#ffc070")

## A great chest that has its place: it stands exactly where WorldChests3D says, straight, seen from afar, with more light.
@export var grand: bool = false

@export_group("Opening")
## Aggressive creatures this close keep it shut (0 = nobody minds).
@export var guard_radius: float = 0.0
@export var experience: int = 5
## Fills up again after this long (s), once the player is far away; 0 = never, it opens once in a journey.
@export var refill_time: float = 900.0

@export_group("Loot")
## Each line is rolled on its own.
@export var loot: Array[LootEntry] = []
## The special finds: `treasure_count` different ones are drawn, `chance` is the weight of each.
@export var treasures: Array[LootEntry] = []
@export var treasure_count: int = 1
## How likely there is any special find at all.
@export_range(0.0, 1.0, 0.01) var treasure_chance: float = 1.0


static func load_all() -> Dictionary[String, ChestDefinition]:
	var out: Dictionary[String, ChestDefinition] = {}
	for file: String in DirAccess.get_files_at(DIR):
		var f: String = file.trim_suffix(".remap")
		if f.ends_with(".tres"):
			var def: ChestDefinition = load(DIR + f) as ChestDefinition
			out[def.id] = def
	return out


## What is inside this time: item -> amount.
func roll(rng: RandomNumberGenerator) -> Dictionary[ItemDefinition, int]:
	var out: Dictionary[ItemDefinition, int] = {}
	for entry: LootEntry in loot:
		var amount: int = entry.roll(rng)
		if amount > 0:
			out[entry.item] = out.get(entry.item, 0) + amount
	if rng.randf() > treasure_chance:
		return out
	var pool: Array[LootEntry] = treasures.duplicate()
	for k: int in mini(treasure_count, treasures.size()):
		var total: float = 0.0
		for entry: LootEntry in pool:
			total += entry.chance
		var at: float = rng.randf() * total
		for entry: LootEntry in pool:
			at -= entry.chance
			if at <= 0.0 or entry == pool.back():
				out[entry.item] = out.get(entry.item, 0) + rng.randi_range(entry.min_amount, maxi(entry.min_amount, entry.max_amount))
				pool.erase(entry)
				break
	return out
