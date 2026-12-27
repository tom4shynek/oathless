class_name ReeveFloor3D
extends GuardianHollow3D
## The Threshing Floor at the far end of the Gloamfields: the Hollow Reeve waits before his mill, and calls his people
## twice. He falls once in a journey (saved); his chest, the Tithe, stands behind him.


func _init() -> void:
	place = "threshing_floor"
	boss = "res://data/enemies/hollow_reeve.tres"
	stands = Vector2(0.0, -6.0)
	helpers = [["hexed_farmer", "hexed_farmer", "hexed_reaper"], ["field_scarecrow", "field_scarecrow", "hexed_reaper", "hedge_witch"]]


## No seal: his gate stands open. Only the light.
func _dress() -> void:
	_shine(_centre + Vector2(-3.0, 9.0), _centre + Vector2(0.0, -3.0), 21.0, Color(1.0, 0.93, 0.78), 13.0, 46.0)
