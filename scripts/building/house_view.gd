class_name HouseView
extends Node
## Houses stay whole while the hero is outside. Once he is in one, its roof melts away and the wall between him and the
## camera opens round him; when he leaves, it closes again. Works for what he built (BaseBuilder.house_at) and for the
## houses of the world that have a way in (INSIDE). Tells the shader of houses (occlusion_fade.gdshaderinc) which it is.
## Who stands behind a house shows through it: StandOut3D, here only whether any house is near.

## Models one can walk into: their rooms, in the model's own metres (x, z).
const INSIDE: Dictionary[String, Array] = {
	"gob_longhut_01": [Rect2(-2.6, -4.1, 5.2, 8.2)], "croft_barn_01": [Rect2(-5.9, -3.7, 11.8, 7.2), Rect2(-1.2, 3.4, 2.4, 3.8)],
	"croft_barn_02": [Rect2(-4.4, -1.9, 8.8, 3.6), Rect2(-0.7, 1.6, 1.4, 1.7)], "croft_barn_03": [Rect2(-6.1, -2.6, 4.7, 5.0)],
	"croft_byre_01": [Rect2(-3.4, -1.1, 2.8, 2.2)], "croft_shed_01": [Rect2(-2.1, -1.1, 4.0, 2.5)], "thorpe_house_03": [Rect2(-0.1, -1.6, 2.0, 3.5)]}
## A house of the world is cut this high above his feet, one he built at the top of its walls (m).
const CUT: float = 2.3
const CUT_BUILT: float = BuildPieceDefinition.WALL_H + 0.05
## How long it takes to open and to close (s).
const TIME: float = 0.28
## A house nearer than this may hide him or a foe (m).
const NEAR: float = 17.0
## Once inside he is out only when this far from the room (m).
const STEP_OUT: float = 0.35

var world: ForestWorld
var player: Player3D
var base: BaseBuilder
var mode: BuildMode
## Is there any house about?
var near: bool = true
## The house he is in ({} = none): {key, at, half, yaw, roofed, cut, cells}.
var house: Dictionary = {}
## The one the shader knows (it closes after he has left) and how far the roof is away and the walls open, 0–1.
var shown: Dictionary = {}
var open: float = 0.0
var see: float = 0.0
var _rooms: Array[Dictionary] = []
var _all: PackedVector2Array = []
var _tick: float = 0.0


func setup(p_world: ForestWorld, p_player: Player3D, p_base: BaseBuilder, p_mode: BuildMode) -> void:
	world = p_world
	player = p_player
	base = p_base
	mode = p_mode
	var s: ForestScatter = world.scatter
	for name: String in s.plants:
		if not ForestScatter.is_house(name):
			continue
		for c: Vector2i in s.plants[name]:
			for i: int in s.count_in(name, c):
				var t: Transform3D = s.instance(name, c, i)
				_all.append(Vector2(t.origin.x, t.origin.z))
				if INSIDE.has(name):
					_rooms.append({"name": name, "t": t, "back": t.affine_inverse()})
	base.changed.connect(func() -> void: _tick = 0.0)
	_tell()


## The house of the world a point is in ({} = none).
func room_at(p: Vector3) -> Dictionary:
	for i: int in _rooms.size():
		var room: Dictionary = _rooms[i]
		var t: Transform3D = room["t"]
		if Vector2(t.origin.x - p.x, t.origin.z - p.z).length_squared() > 400.0:
			continue
		var key: String = "world|%d" % i
		var q: Vector3 = (room["back"] as Transform3D) * p
		var slack: float = STEP_OUT if house.get("key", "") == key else 0.0
		if not INSIDE[room["name"]].any(func(rect: Rect2) -> bool: return rect.grow(slack).has_point(Vector2(q.x, q.z))):
			continue
		var box: AABB = world.scatter.kit_mesh(room["name"]).get_aabb().grow(0.2)
		var mid: Vector3 = t * box.get_center()
		var scale: Vector3 = t.basis.get_scale()
		return {"key": key, "at": Vector2(mid.x, mid.z), "half": Vector2(box.size.x * scale.x, box.size.z * scale.z) / 2.0,
			"yaw": t.basis.get_euler().y, "roofed": true, "cut": p.y + CUT, "cells": {}}
	return {}


func _find() -> Dictionary:
	var me: Vector3 = player.global_position
	var built: Dictionary = base.house_at(me)
	if not built.is_empty():
		var box: Rect2 = (built["box"] as Rect2).grow(0.7)
		return {"key": "built", "at": BaseBuilder.to_world(box.get_center()), "half": box.size / 2.0, "yaw": BaseBuilder.GRID_YAW,
			"roofed": built["roofed"], "cut": me.y + CUT_BUILT, "cells": built["cells"]}
	var room: Dictionary = room_at(me)
	if room.is_empty() and mode != null and mode.active:  # while he builds, no wall may be in his way
		return {"key": "work", "at": Vector2(me.x, me.z), "half": Vector2.ONE * 40.0, "yaw": 0.0, "roofed": false, "cut": 0.0, "cells": {}}
	return room


func _process(delta: float) -> void:
	if player == null:
		return
	_tick -= delta
	if _tick <= 0.0:
		_tick = 0.15
		house = _find()
		var me: Vector2 = Vector2(player.global_position.x, player.global_position.z)
		near = base.is_near(me, NEAR)
		for p: Vector2 in _all:
			if near:
				break
			near = p.distance_squared_to(me) < NEAR * NEAR
		if not house.is_empty() and house["key"] == shown.get("key", ""):
			shown = house  # it may have grown, the ground under him may be higher
			_hide()
	var here: bool = not house.is_empty() and house["key"] == shown.get("key", "")
	if not here and open <= 0.0 and see <= 0.0 and not (house.is_empty() and shown.is_empty()):
		shown = house
		here = not house.is_empty()
	var was: Vector2 = Vector2(open, see)
	open = move_toward(open, 1.0 if here and shown["roofed"] else 0.0, delta / TIME)
	see = move_toward(see, 1.0 if here else 0.0, delta / TIME)
	if (open >= 1.0) != (was.x >= 1.0):
		_hide()
	if was != Vector2(open, see) or here:
		_tell()


## With the roof melted away the built pieces themselves go too (they cast shadows and catch the hammer).
func _hide() -> void:
	base.hide_over(shown["cells"] if open >= 1.0 and not shown.is_empty() else {}, float(shown.get("cut", 0.0)) - 0.8)


func _tell() -> void:
	if shown.is_empty():
		RenderingServer.global_shader_parameter_set(&"house_at", Vector4.ZERO)
		return
	var at: Vector2 = shown["at"]
	var half: Vector2 = shown["half"]
	RenderingServer.global_shader_parameter_set(&"house_at", Vector4(at.x, at.y, half.x, half.y))
	RenderingServer.global_shader_parameter_set(&"house_turn", Vector4(cos(shown["yaw"]), sin(shown["yaw"]), shown["cut"], see))
	RenderingServer.global_shader_parameter_set(&"house_open", open)


func _exit_tree() -> void:
	RenderingServer.global_shader_parameter_set(&"house_at", Vector4.ZERO)
