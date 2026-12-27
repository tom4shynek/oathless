shader_type spatial;
// Target outline for skinned characters, used as material_overlay: the hull is
// pushed out along the normals and only its back faces are drawn. `behind`
// sets them that many metres farther from the eye, so the model hides all but
// the rim round its silhouette (creatures are built of many overlapping
// shells). Pulses gently (`pulse`).
render_mode unshaded, cull_front, shadows_disabled;

uniform vec4 color : source_color = vec4(1.0, 0.82, 0.38, 0.95);
uniform float width = 0.022;
uniform float behind = 0.4;
uniform float pulse = 0.35;

void vertex() {
	VERTEX += NORMAL * width * (1.0 + pulse * sin(TIME * 6.0));
	vec4 eye = MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	vec4 clip = PROJECTION_MATRIX * eye;
	vec4 far = PROJECTION_MATRIX * vec4(eye.xyz + normalize(eye.xyz) * behind, 1.0);
	clip.z = far.z / far.w * clip.w;
	POSITION = clip;
}

void fragment() {
	ALBEDO = color.rgb;
	ALPHA = color.a;
}
