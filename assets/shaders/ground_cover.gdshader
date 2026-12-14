shader_type canvas_item;
// Grass / flowers drawn as one MultiMesh per sprite. Per-instance data:
// INSTANCE_CUSTOM.x = sway phase, .y = sway strength (pixels at the top).

uniform float speed = 1.3;

void vertex() {
	float height = clamp(1.0 - UV.y, 0.0, 1.0);
	float t = TIME * speed + INSTANCE_CUSTOM.x;
	VERTEX.x += (sin(t) + 0.4 * sin(t * 2.3 + 1.7)) * INSTANCE_CUSTOM.y * height * height;
}
