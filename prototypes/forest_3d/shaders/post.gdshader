shader_type canvas_item;
// Final grade of the 3D view: teal shadows, warm highlights, vignette, grain.

uniform sampler2D screen_tex : hint_screen_texture, filter_linear;
uniform vec3 shadow_tint : source_color = vec3(0.86, 0.98, 1.04);
uniform vec3 high_tint : source_color = vec3(1.04, 1.0, 0.92);
uniform float vignette = 0.42;
uniform float grain = 0.025;

float h(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

void fragment() {
	vec3 c = texture(screen_tex, SCREEN_UV).rgb;
	float l = dot(c, vec3(0.299, 0.587, 0.114));
	c *= mix(shadow_tint, high_tint, smoothstep(0.1, 0.7, l));
	vec2 q = SCREEN_UV - 0.5;
	float v = 1.0 - dot(q, q) * vignette * 2.2;
	c *= clamp(v, 0.0, 1.0);
	c += (h(SCREEN_UV * 1000.0 + TIME) - 0.5) * grain;
	COLOR = vec4(c, 1.0);
}
