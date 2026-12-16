shader_type canvas_item;
// Talents out of reach: grey and dim. colour 1 = as painted.
uniform float colour = 1.0;
uniform float light = 1.0;
void fragment() {
	vec4 c = texture(TEXTURE, UV);
	float g = dot(c.rgb, vec3(0.3, 0.59, 0.11));
	COLOR = vec4(mix(vec3(g) * vec3(1.0, 0.94, 0.84), c.rgb, colour) * light, c.a);
}
