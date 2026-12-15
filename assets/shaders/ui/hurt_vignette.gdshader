shader_type canvas_item;
// The red flash when hurt: strong at the screen's edges, the middle stays clear.

void fragment() {
	COLOR.a *= 0.12 + 1.5 * smoothstep(0.28, 0.75, length(UV - 0.5));
}
