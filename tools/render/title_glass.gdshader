shader_type canvas_item;
// Frosted glass: the picture behind, blurred and darkened a little.
uniform sampler2D screen : hint_screen_texture, filter_linear_mipmap, repeat_disable;
uniform float blur = 3.2;
uniform vec4 tint : source_color = vec4(0.03, 0.05, 0.05, 0.42);
uniform vec2 size = vec2(560.0, 920.0);
uniform float radius = 10.0;
void fragment() {
	vec3 c = vec3(0.0);
	float w = 0.0;
	for (int x = -3; x <= 3; x++) {
		for (int y = -3; y <= 3; y++) {
			float g = exp(-float(x * x + y * y) / 6.0);
			c += textureLod(screen, SCREEN_UV + vec2(float(x), float(y)) * SCREEN_PIXEL_SIZE * 6.0, blur).rgb * g;
			w += g;
		}
	}
	c = mix(c / w * 1.15, tint.rgb, tint.a);
	c += vec3(0.05, 0.07, 0.07) * (1.0 - smoothstep(0.0, 0.5, UV.y));
	vec2 q = abs(UV * size - size * 0.5) - size * 0.5 + radius;
	COLOR = vec4(c, 1.0 - smoothstep(-1.0, 0.0, length(max(q, 0.0)) - radius));
}
