shader_type canvas_item;
// Gentle wind sway for foliage sprites. The base stays planted, the top moves.
// Phase comes from world position so neighbouring plants don't move in sync.

uniform float strength = 3.0;
uniform float speed = 1.3;

void vertex() {
	vec2 world = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
	float height = clamp(1.0 - UV.y, 0.0, 1.0);
	float t = TIME * speed + world.x * 0.004 + world.y * 0.002;
	VERTEX.x += (sin(t) + 0.4 * sin(t * 2.3 + 1.7)) * strength * height * height;
}
