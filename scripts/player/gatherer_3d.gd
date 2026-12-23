class_name Gatherer3D
extends Node
## The 3D player's tool and weapon use: hotbar keys pick an item from the
## ToolBelt (it shows in the hand), the attack action swings it. A swing turns
## the player to the nearest enemy in reach (else the nearest tree or rock),
## plays the weapon's anim_3d ("slash" for the sword, "chop" for tools) for its
## swing_time_3d and lands the blow at hit_at_3d: every Enemy3D in the arc
## takes damage_3d (HitInfo); with no enemy in the arc it goes to the world's
## ForestHarvest. A press during a swing queues one more, holding the action
## swings on; a second cut soon after the first comes back the other way
## ("slash_back"). He goes on running meanwhile, slowed by the weapon's
## move_multiplier, and keeps facing what he fights. A dodge roll breaks a swing off.

signal swung(item: ItemDefinition)
signal blow_landed(target: Dictionary, damage: int)
signal enemies_hit(enemies: Array[Enemy3D], damage: int)
signal bolt_fired(bolt: LightningBolt3D)
signal arrow_shot(arrow: Arrow3D)
## A bow in hand and no arrow for it.
signal no_arrows
## A station, a chest or a piece of furniture used from the bar: BuildMode puts it up.
signal build_wanted(item: ItemDefinition)

## A press waits this long for its turn (s) – over a roll, say.
const PATIENCE: float = 0.45
## The next cut within this time of the last is a backhand (s).
const COMBO: float = 0.5

@export var player: Player3D
@export var tools: ToolBelt
## Picks the target of ranged weapons (the wand).
@export var targeting: TargetSelector3D
@export var stats: PlayerStats

var _time: float = -1.0  # seconds into the current swing, < 0 = idle
var _hit_done: bool = false
var _next_slot: int = -1  # a hotbar key pressed during a swing
var _wish: float = 0.0  # a press waiting, seconds left
var _foe: Enemy3D  # what the current swing is meant for
var _forehand: bool = false  # the last cut was one
var _since_swing: float = 10.0
var _arc: SwingArc3D  # the streak of the current cut
var _charge: WandCharge3D
var _draw: BowDraw3D  # the bow being drawn
var _weapon: WeaponDefinition
var _duration: float = 0.5  # of the current swing
var _second: float = 0.0  # until the Twin Storm's second bolt (s)


func _ready() -> void:
	if tools:
		tools.tool_changed.connect(_on_tool_changed)
		if tools.inventory != null:  # a stone put into the weapon in hand: it shines at once
			tools.inventory.enchanted.connect(func(_i: int, item: ItemDefinition, _level: int) -> void:
				if item == tools.selected_item():
					_on_tool_changed(tools.selected, item))
		if player != null:
			player.wardrobe.changed.connect(func() -> void: _on_tool_changed(tools.selected, tools.selected_item()))
		# The player's model is ready only after this node: hold the tool a frame later.
		_on_tool_changed.call_deferred(tools.selected, tools.selected_item())


func _physics_process(delta: float) -> void:
	var input: InputProvider = player.input_provider if player and not player.is_dead() else null
	_wish = maxf(0.0, _wish - delta)
	_since_swing += delta
	if input and tools:
		for i: int in tools.slots.size():
			if input.consume_action(InputProvider.hotbar_action(i)):
				_next_slot = i
		if _next_slot >= 0 and _time < 0.0:
			use_slot(_next_slot)
			_next_slot = -1
		if input.consume_action(InputProvider.ATTACK):
			_wish = PATIENCE
		elif input.is_action_held(InputProvider.ATTACK) and _time < 0.0:
			_wish = maxf(_wish, delta)
	if _second > 0.0:
		_second -= delta
		if _second <= 0.0 and not player.is_dead() and _weapon.is_magic():
			_fire_bolt(stats.total(Stats.TWIN_STORM))
	if _time >= 0.0:
		_time += delta
		if _foe != null and is_instance_valid(_foe) and not _foe.is_dead():
			player.face(_foe.ground() - _ground_pos())
		if _arc == null and _weapon.anim_3d == &"slash" and _time >= _duration * 0.34:
			_arc = SwingArc3D.follow(player, _duration * 0.34)
		if not _hit_done and _time >= _duration * _weapon.hit_at_3d:
			_hit_done = true
			_land_blow()
		if _time >= _duration:
			_time = -1.0
			_since_swing = 0.0
			player.move_scale = 1.0
	if _time < 0.0 and _wish > 0.0 and swing():
		_wish = 0.0


## Breaks the swing off without a blow.
func cancel() -> void:
	if _charge != null and is_instance_valid(_charge):
		_charge.release(false)
	if _arc != null and is_instance_valid(_arc):
		_arc.let_go()
	_charge = null
	if _draw != null and is_instance_valid(_draw):
		_draw.let_go()
	_draw = null
	if _time >= 0.0:
		_time = -1.0
		player.move_scale = 1.0


## Starts a swing with the tool in hand. False = no tool / already swinging.
func swing() -> bool:
	if _time >= 0.0 or tools == null or player.is_dead() or player.is_rolling() or player.skills.caster.is_casting():
		return false
	var item: ItemDefinition = tools.selected_item()
	if item == null or item.weapon == null:
		return false
	if item.weapon.is_bow() and best_arrow() == null:
		if _wish >= PATIENCE - 0.05:
			no_arrows.emit()
		_wish = 0.0
		return false
	_weapon = item.weapon
	_foe = null
	var me: Vector2 = _ground_pos()
	var foes: Array[Enemy3D] = Enemy3D.find_in_arc(get_tree(), me, Vector2.ZERO, _weapon.reach_m + 1.5)
	var harvest: ForestHarvest = _harvest()
	if _weapon.ranged_3d:
		var t: Enemy3D = _ranged_target()
		_foe = t
		player.face(t.ground() - me if t != null else player.facing())
	elif not foes.is_empty():
		_foe = foes[0]
		player.face(_foe.ground() - me)
	elif harvest:
		var t: Dictionary = harvest.find_target(me, Vector2.ZERO, _weapon.reach_m + 0.8)
		if not t.is_empty():
			player.face((t["pos"] as Vector2) - me)
		else:
			player.face(_way())
	_duration = _weapon.swing_time_3d / player.prowess.pace(_weapon)
	var clip: StringName = _weapon.anim_3d
	_forehand = not (_forehand and _since_swing < COMBO)
	if clip == &"slash" and not _forehand:
		clip = &"slash_back"
	_arc = null
	player.play_action(clip, _duration)
	player.move_scale = player.prowess.swing_walk(_weapon)
	if _foe != null and not _weapon.ranged_3d and me.distance_to(_foe.ground()) > _foe.definition.body_radius_3d + 1.1:
		player.lunge(_foe.ground() - me, 3.2)
	if _weapon.is_bow():
		_draw = BowDraw3D.draw(player, best_arrow(), _duration * _weapon.hit_at_3d, _duration)
	elif _weapon.ranged_3d:
		_charge = WandCharge3D.new()
		_charge.setup(player, _duration * _weapon.hit_at_3d)
		player.get_parent().add_child(_charge)
	_time = 0.0
	_hit_done = false
	swung.emit(item)
	return true


## Where he is going, else where he looks: a swing at nothing goes there.
func _way() -> Vector2:
	var v: Vector2 = Vector2(player.velocity.x, player.velocity.z)
	return v if v.length() > 0.5 else player.facing()


## A hotbar key: takes the weapon or tool in hand, eats the food.
func use_slot(index: int) -> void:
	var item: ItemDefinition = tools.slots[index] if index >= 0 and index < tools.slots.size() else null
	if item != null and item.heals > 0:
		player.eat(item)
	elif item != null and item.weapon == null and BuildPieceDefinition.of_item(item) != null:
		if tools.is_available(index):
			build_wanted.emit(item)
	else:
		tools.select(index)


func is_swinging() -> bool:
	return _time >= 0.0


func _land_blow() -> void:
	var me: Vector2 = _ground_pos()
	if _weapon.is_bow():
		_shoot()
		return
	player.prowess.begin(_weapon)
	if _weapon.ranged_3d:
		_fire_bolt()
		return
	var foes: Array[Enemy3D] = Enemy3D.find_in_arc(get_tree(), me, player.facing(), _weapon.reach_m, _weapon.arc_degrees_3d + stats.total(Stats.ARC))
	if not foes.is_empty():
		for e: Enemy3D in foes:
			e.receive_hit(player.prowess.blow(_weapon, e))
		player.prowess.swing_landed(_weapon, foes[0])
		enemies_hit.emit(foes, _weapon.damage_3d)
		return
	var harvest: ForestHarvest = _harvest()
	if harvest == null:
		return
	var t: Dictionary = harvest.find_target(me, player.facing(), _weapon.reach_m, _weapon.arc_degrees_3d)
	if t.is_empty():
		return
	var dmg: int = harvest.hit(t, _weapon, me, stats.scale(Stats.HARVEST))
	blow_landed.emit(t, dmg)


# ---------------------------------------------------------------- arrows

## The best kind of arrow he carries, null = none.
func best_arrow() -> ItemDefinition:
	var best: ItemDefinition = null
	for i: int in tools.inventory.size():
		var stack: ItemStack = tools.inventory.get_slot(i)
		if stack != null and stack.item.arrow != null and (best == null or stack.item.arrow.damage > best.arrow.damage):
			best = stack.item
	return best


func arrow_count() -> int:
	var n: int = 0
	for i: int in tools.inventory.size():
		var stack: ItemStack = tools.inventory.get_slot(i)
		n += stack.amount if stack != null and stack.item.arrow != null else 0
	return n


## Takes one out of the quiver and onto the string.
func take_arrow() -> ItemDefinition:
	var item: ItemDefinition = best_arrow()
	if item != null:
		tools.inventory.remove(item.id, 1)
		player.prowess.arrow = item.arrow
	return item


func _shoot() -> void:
	var item: ItemDefinition = take_arrow()
	if item == null:
		return
	player.prowess.begin(_weapon)
	var t: Enemy3D = _ranged_target()
	loose_arrow(item, _weapon, t, player.prowess.blow(_weapon, t), player.facing())


## An arrow from the bow at `t`, or straight along `way`.
func loose_arrow(item: ItemDefinition, w: WeaponDefinition, t: Enemy3D, hit: HitInfo, way: Vector2) -> Arrow3D:
	var from: Vector3 = player.global_position + Vector3(way.x * 0.7, 1.38, way.y * 0.7)
	var far: float = player.prowess.reach(w)
	var at: Vector3 = t.global_position + Vector3.UP * minf(t.definition.height_3d * 0.6, 1.3) if t != null else from + Vector3(way.x, -0.03, way.y) * far
	var arrow: Arrow3D = Arrow3D.new()
	arrow.setup(player, item, hit, t, far + 4.0)
	player.get_parent().add_child(arrow)
	arrow.launch(from, at, w.projectile_speed_3d)
	arrow_shot.emit(arrow)
	return arrow


# ---------------------------------------------------------------- bolts

## Wand or staff: a bolt from its tip at the auto-target (or straight ahead). `share` = of its strength.
func _fire_bolt(share: float = 1.0) -> void:
	if _charge != null and is_instance_valid(_charge):
		_charge.release()
	_charge = null
	var t: Enemy3D = _ranged_target()
	var hit: HitInfo = player.prowess.blow(_weapon, t)
	if share < 1.0:
		hit.damage = maxi(1, PlayerStats.whole(hit.damage * share))
	elif stats.has(Stats.TWIN_STORM):
		_second = 0.14
	_loose(t, hit, _weapon)


## A bolt that comes of itself (the Living Rune).
func loose_bolt(foe: Enemy3D, damage: int) -> void:
	var hit: HitInfo = HitInfo.new(damage, _ground_pos(), 1.0, player)
	hit.charged = true
	_loose(foe, hit, null)


## A bolt of a skill.
func send_bolt(foe: Enemy3D, hit: HitInfo, w: WeaponDefinition) -> LightningBolt3D:
	return _loose(foe, hit, w)


func _loose(t: Enemy3D, hit: HitInfo, w: WeaponDefinition) -> LightningBolt3D:
	var f: Vector2 = player.facing()
	var from: Vector3 = player.tool_tip()
	if from.distance_to(player.global_position + Vector3.UP * 1.2) > 1.7 or Vector2(from.x, from.z).distance_to(_ground_pos() + f * 0.6) > 0.75:
		from = player.global_position + Vector3(f.x * 0.75 - f.y * 0.2, 1.4, f.y * 0.75 + f.x * 0.2)
	var far: float = player.prowess.reach(w) if w != null else 12.0
	var at: Vector3 = t.global_position + Vector3(0.0, 0.7, 0.0) if t != null \
		else from + Vector3(f.x, -0.05, f.y) * far
	var bolt: LightningBolt3D = LightningBolt3D.new()
	bolt.hit = hit
	if w != null:
		bolt.chain = stats.total(Stats.CHAIN)
		if bolt.chain <= 0.0 and randf() < stats.total(Stats.LEAP_CHANCE):
			bolt.chain = 0.6
		if w.splash_3d > 0.0:
			bolt.splash = w.splash_3d * stats.scale(Stats.SPELL_AREA)
			bolt.roots = stats.has(Stats.WORLD_ROOT)
	bolt.world = player.world
	bolt.attacker = player
	bolt.target = t
	bolt.max_distance = far + 4.0
	player.get_parent().add_child(bolt)
	bolt.tied = true
	bolt.launch(from, at, w.projectile_speed_3d if w != null else 28.0)
	bolt_fired.emit(bolt)
	return bolt


func _ranged_target() -> Enemy3D:
	if targeting != null and targeting.target != null and is_instance_valid(targeting.target) and not targeting.target.is_dead():
		return targeting.target
	var found: Array[Enemy3D] = Enemy3D.find_in_arc(get_tree(), _ground_pos(), Vector2.ZERO, player.prowess.reach(_weapon))
	return Enemy3D.worst(found)


func _harvest() -> ForestHarvest:
	return player.world.harvest if player and player.world else null


func _ground_pos() -> Vector2:
	return Vector2(player.global_position.x, player.global_position.z)


func _on_tool_changed(_index: int, item: ItemDefinition) -> void:
	if player == null:
		return
	var w: WeaponDefinition = item.weapon if item != null else null
	var look: CosmeticDefinition = player.wardrobe.look_of(w)
	player.hold(look.model if look != null else w.model_3d if w != null else "", w != null and w.is_bow())
	if look != null and player.held_tool() != null:  # its own light, not the enchantment's
		CosmeticLook.finish(player.held_tool().get_child(0), look)
		return
	var level: int = tools.inventory.enchant_of(item.id) if item != null and tools.inventory != null else 0
	if level > 0 and item.enchantable() and player.held_tool() != null:
		EnchantGlow3D.on(player.held_tool(), level, w.kind)
