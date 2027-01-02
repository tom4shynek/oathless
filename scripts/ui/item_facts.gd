class_name ItemFacts
extends RefCounted
## What a thing does, as lines [words, colour]: the same on the tooltip card and
## in the crafting window.

const KINDS: Dictionary[String, String] = {
	"weapon": "Weapon", "tool": "Tool", "food": "Food", "potion": "Potion", "material": "Material", "plant": "Plant", "resource": "Resource",
	"equipment": "Equipment", "ammo": "Arrows", "quest": "Quest item", "furniture": "Furniture", "station": "Crafting station", "build": "Building material", "light": "Light", "decoration": "Decoration",
	"oath": "Oath",
}
const RARITIES: PackedStringArray = ["Common", "Uncommon", "Rare", "Epic"]


## "Rare weapon", "Head"...
static func kind(item: ItemDefinition) -> String:
	var name: String = KINDS.get(item.category, item.category.capitalize())
	if item.equipment != null:
		name = item.equipment.slot.capitalize()
	return "%s %s" % [RARITIES[item.rarity], name.to_lower()] if item.rarity > 0 else name


static func of(item: ItemDefinition, held: ItemDefinition = null) -> Array[Array]:
	var out: Array[Array] = []
	if item.weapon != null:
		out.append_array(weapon(item.weapon, held))
	if item.equipment != null:
		out.append_array(bonus(item.equipment.bonus))
	if item.arrow != null:
		out.append(["%+d damage of the bow" % item.arrow.damage if item.arrow.damage > 0 else "For any bow", UiStyle.GOOD if item.arrow.damage > 0 else UiStyle.TEXT])
	if item.heals > 0:
		out.append_array(healing(item))
	if item.category == "oath":
		out.append(["To give them a place: right click it in the backpack, Build", UiStyle.CAPTION])
	if item.category == "station" or item.category == "furniture":
		out.append(["To put it up: right click it in the backpack, Build", UiStyle.CAPTION])
	return out


## Numbers of a weapon and how they differ from the one in hand.
static func weapon(w: WeaponDefinition, held: ItemDefinition = null) -> Array[Array]:
	var out: Array[Array] = []
	var now: WeaponDefinition = held.weapon if held != null and held.weapon != w else null
	for row: Array in [["Damage", float(w.damage_3d), float(now.damage_3d) if now else 0.0, "%.0f"],
			["Blows per second", 1.0 / w.swing_time_3d, 1.0 / now.swing_time_3d if now else 0.0, "%.1f"],
			["Range" if w.ranged_3d else "Reach", w.range_3d if w.ranged_3d else w.reach_m, (now.range_3d if now.ranged_3d else now.reach_m) if now else 0.0, "%.1f m"]]:
		var diff: float = float(row[1]) - float(row[2])
		var more: String = "" if now == null or absf(diff) < 0.05 else "   (%+.1f)" % diff
		out.append(["%s %s%s" % [row[3] % row[1], row[0], more], UiStyle.TEXT if more == "" else (UiStyle.GOOD if diff > 0.0 else UiStyle.BAD)])
	if w.stun_chance_3d > 0.0:
		out.append(["%d%% chance to stun for %.1f s" % [roundi(w.stun_chance_3d * 100.0), w.stun_3d], UiStyle.GOOD])
	for target: String in w.harvest_damage:
		if int(w.harvest_damage[target]) > 1:
			out.append(["%d against %s" % [w.harvest_damage[target], {"tree": "trees", "rock": "rocks"}.get(target, target)], UiStyle.TEXT])
	return out


static func bonus(amounts: Dictionary) -> Array[Array]:
	var out: Array[Array] = []
	for stat: StringName in amounts:
		out.append([Stats.line(stat, amounts[stat]), UiStyle.GOOD if float(amounts[stat]) > 0.0 else UiStyle.BAD])
	return out


static func healing(item: ItemDefinition) -> Array[Array]:
	var slowly: String = " over %d s" % roundi(item.heal_time) if item.heal_time > 0.0 else ""
	return [["Restores %d health%s" % [item.heals, slowly], UiStyle.GOOD]]
