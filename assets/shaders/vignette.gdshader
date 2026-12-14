shader_type canvas_item;
// Soft screen-edge darkening for a more cinematic, illustrated frame.

uniform float strength : hint_range(0.0, 1.0) = 0.38;
uniform vec4 tint : source_color = vec4(0.03, 0.06, 0.04, 1.0);

void fragment() {
	vec2 uv = UV - 0.5;
	uv.x *= 1.35;
	float v = smoothstep(0.35, 0.95, length(uv)) * strength;
	COLOR = vec4(tint.rgb, v);
}
