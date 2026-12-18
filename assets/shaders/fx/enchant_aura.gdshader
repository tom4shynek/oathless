shader_type spatial;
// The shining edges of an enchanted blade, drawn over the model (material_overlay) so the steel stays steel; only
// above `blade_from` (the guard, in the model's own units). EnchantGlow3D sets colour, strength and the blade.
render_mode blend_add, unshaded, cull_back, depth_draw_never, shadows_disabled;

uniform vec3 glow_color : source_color = vec3(0.3, 1.0, 0.85);
uniform float energy = 1.0;
uniform float grow = 0.0015;
uniform float blade_from = -100.0;
// a weapon without edges (club, staff, wand, bow): its whole head shines softly instead
uniform bool whole = false;
varying vec3 local;
varying vec3 local_normal;

void vertex() {
	local = VERTEX;
	local_normal = NORMAL;
	VERTEX += NORMAL * grow;
}

void fragment() {
	float on = smoothstep(blade_from, blade_from + 0.05, local.y);
	float pulse = 0.85 + 0.15 * sin(TIME * 2.3);
	float edge = whole ? 0.11 : smoothstep(0.35, 0.8, abs(local_normal.z));
	float run = 0.7 + 0.3 * sin(local.y * 40.0 - TIME * 5.0);
	ALBEDO = glow_color * energy * pulse * on * edge * run * 1.4;
}
