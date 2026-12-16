shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
// A ribbon of lightning (LightningArc): UV.x runs across it (-1..1), COLOR.a is how strong it is there.
// A thin white-hot core in a wide blue glow.
uniform vec3 glow : source_color = vec3(0.16, 0.36, 1.0);
uniform vec3 core : source_color = vec3(0.86, 0.94, 1.0);

void fragment() {
	float d = abs(UV.x);
	float heart = smoothstep(0.2, 0.06, d);
	float halo = pow(max(1.0 - d, 0.0), 2.6);
	ALBEDO = (core * heart * 4.5 + glow * halo * 1.5) * COLOR.a * COLOR.rgb;
}
