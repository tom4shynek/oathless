class_name DebrisBurst
extends RefCounted
## Small one-shot burst of chips (wood splinters, stone bits). Frees itself.


static func spawn(parent: Node, world_position: Vector2, color: Color, amount: int = 8, speed: float = 160.0) -> void:
	var p: CPUParticles2D = CPUParticles2D.new()
	p.top_level = true
	p.z_index = 30
	p.global_position = world_position
	p.one_shot = true
	p.explosiveness = 0.95
	p.amount = amount
	p.lifetime = 0.55
	p.direction = Vector2.UP
	p.spread = 70.0
	p.initial_velocity_min = speed * 0.5
	p.initial_velocity_max = speed
	p.gravity = Vector2(0, 520)
	p.angular_velocity_min = -360.0
	p.angular_velocity_max = 360.0
	p.scale_amount_min = 3.0
	p.scale_amount_max = 6.0
	var fade: Gradient = Gradient.new()
	fade.set_color(0, color)
	fade.set_color(1, Color(color, 0.0))
	fade.add_point(0.7, color)
	p.color_ramp = fade
	parent.add_child(p)
	p.emitting = true
	p.finished.connect(p.queue_free)
