class_name SkillDefinition
extends Resource
## An active skill: one file per skill in data/skills/, named by the id of the
## talent that teaches it (words and picture stand there). What happens is
## written in SkillCaster under the same id; the numbers are here.

const FOLDER: String = "res://data/skills"
const NEEDS: Dictionary[String, String] = {"none": "", "blade": "needs a blade in hand", "shield": "needs a shield", "bow": "needs a bow in hand"}

@export var id: String = ""
## Seconds before it can be used again.
@export var rest: float = 10.0
## Mana it takes: spells only, the arts of blade and bow need none.
@export var mana: float = 0.0
## What he must have: "blade" = something to strike with in hand, "shield" = one worn, "bow" = in hand.
@export_enum("none", "blade", "shield", "bow") var needs: String = "none"
## Arrows it takes.
@export var arrows: int = 0
## The hero's movement, how long it takes (s) and when in it the thing happens (s).
@export var anim: StringName = &"zap"
@export var time: float = 0.5
@export var lands: float = 0.2
## How fast he walks meanwhile.
@export var walk: float = 0.5
## Damage as a multiple of the weapon's.
@export var power: float = 1.0
## Its own weapon: what it strikes with, whatever is in hand. A better one of the same sort in hand
## takes its place. None = always the one in hand.
@export var weapon: WeaponDefinition
@export var reach: float = 0.0
@export var radius: float = 0.0
## How long it lasts (s), how many (cuts, knives, leaps) and the strength of what is no damage.
@export var lasts: float = 0.0
@export var count: int = 1
@export var amount: float = 0.0


static var _all: Dictionary[String, SkillDefinition] = {}


## The skill a talent teaches, null = it teaches none (yet).
static func of(talent_id: String) -> SkillDefinition:
	if not _all.has(talent_id):
		var path: String = FOLDER.path_join(talent_id + ".tres")
		_all[talent_id] = load(path) as SkillDefinition if talent_id != "" and ResourceLoader.exists(path) else null
	return _all[talent_id]
