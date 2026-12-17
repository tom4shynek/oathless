extends SceneTree
## Writes the skill tree from talent_plan.gd → data/talents/<path>.tres:
##   godot --headless --path . --script res://tools/talents/build_talents.gd
## (pictures first: tools/render/talent_icons.gd, then --import)

const KINDS: Dictionary = {
	"o": TalentDefinition.Kind.START, "a": TalentDefinition.Kind.ATTRIBUTE, "p": TalentDefinition.Kind.PASSIVE,
	"s": TalentDefinition.Kind.SKILL, "k": TalentDefinition.Kind.GREAT,
}


func _init() -> void:
	var plan: TalentPlan = TalentPlan.new()
	var middles: Dictionary = plan.place()
	for old: String in DirAccess.get_files_at("res://data/talents"):
		DirAccess.remove_absolute("res://data/talents/" + old)
	var all: Array = ["wanderer"]
	all.append_array(TalentPlan.RING)
	for id: String in all:
		var path: TalentPath = TalentPath.new()
		path.id = id
		path.calling = TalentPlan.calling_of(id)
		if TalentPlan.ABOUT.has(id):
			path.display_name = TalentPlan.ABOUT[id][0]
			path.motto = TalentPlan.ABOUT[id][1]
			path.angle = middles[id]
			path.half_width = deg_to_rad(TalentPlan.HALF_BRIDGE if TalentPlan.BRIDGES.has(id) else TalentPlan.HALF_PATH)
		else:
			path.display_name = "Wanderer"
		if TalentPlan.BRIDGES.has(id):
			path.other_calling = TalentPlan.BRIDGES[id][1]
		for t: TalentPlan.Talent in plan.talents:
			if t.path != id:
				continue
			var d: TalentDefinition = TalentDefinition.new()
			d.resource_name = t.id
			d.id = t.id
			d.display_name = t.name
			d.description = t.text
			d.kind = KINDS[t.kind]
			d.calling = t.calling
			d.path = id
			d.at = t.at.round()
			d.max_rank = t.max_rank
			d.bonus = t.bonus
			d.sleeps = t.sleeps
			for o: TalentPlan.Talent in t.links:
				d.links.append(o.id)
			if t.kind in ["p", "s", "k"]:
				d.icon = load("res://assets/icons/talents/%s.png" % t.id)
				if d.icon == null:
					push_error("no picture of " + t.id)
			path.talents.append(d)
		ResourceSaver.save(path, "res://data/talents/%s.tres" % id)
	print("%d talents written" % plan.talents.size())
	quit()
