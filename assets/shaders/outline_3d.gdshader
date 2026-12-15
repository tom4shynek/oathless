shader_type spatial;
// Target outline for skinned characters, used as material_overlay: the hull is
// pushed out along the normals and only its back faces are drawn, so a rim
// shows round the silhouette. Pulses gently.
render_mode unshaded, cull_front, shadows_disabled;

uniform vec4 color : source_color = vec4(1.0, 0.82, 0.38, 0.95);
uniform float width = 0.022;

void vertex() {
	VERTEX += NORMAL * width * (1.0 + 0.35 * sin(TIME * 6.0));
}

void fragment() {
	ALBEDO = color.rgb;
	ALPHA = color.a;
}
