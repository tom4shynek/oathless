shader_type spatial;
// The building grid round the cursor: thin lines on the cells, brighter at the cell the cursor is in,
// fading out with distance; lies on the ground (the mesh follows it).
render_mode unshaded, cull_disabled, depth_draw_never, blend_add;

uniform float cell = 3.0;
uniform vec3 focus = vec3(0.0);
uniform float reach = 10.0;
uniform vec4 tint : source_color = vec4(0.95, 0.82, 0.55, 1.0);
// The grid's yaw to the world (BaseBuilder.GRID_YAW).
uniform float grid_yaw = 0.785398;

vec2 to_grid(vec2 p) {
	float c = cos(grid_yaw);
	float s = sin(grid_yaw);
	return vec2(c * p.x - s * p.y, s * p.x + c * p.y);
}

varying vec3 world_pos;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 g = to_grid(world_pos.xz) / cell;
	vec2 f = abs(fract(g + 0.5) - 0.5);
	vec2 w = fwidth(g) * 1.2;
	float line = 1.0 - min(smoothstep(0.0, w.x, f.x), smoothstep(0.0, w.y, f.y));
	float d = length(world_pos.xz - focus.xz);
	float fade = 1.0 - smoothstep(reach * 0.25, reach, d);
	vec2 here = floor(to_grid(focus.xz) / cell);
	float inside = step(abs(floor(g.x) - here.x), 0.0) * step(abs(floor(g.y) - here.y), 0.0);
	ALBEDO = tint.rgb * (line * (0.55 + inside * 0.8) + inside * 0.05) * fade * 0.6;
	ALPHA = 1.0;
}
