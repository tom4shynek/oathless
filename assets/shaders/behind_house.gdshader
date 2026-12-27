shader_type spatial;
// Who is hidden behind a house shows through it as a soft flat shape. Drawn over the model (the hero's overlay, after the
// red edge of foes) only where a house left its mark in the stencil and stands clearly nearer to the eye than he does.
// The colour is mixed with the picture beneath, not blended, so that overlapping parts of a model don't add up.

render_mode unshaded, depth_test_disabled, depth_draw_never, shadows_disabled, fog_disabled;
stencil_mode read, compare_equal, 1;

uniform vec4 color : source_color = vec4(0.95, 0.86, 0.62, 0.55);
uniform float nearer = 1.1;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest;
uniform sampler2D screen_tex : hint_screen_texture, filter_nearest;

void fragment() {
	vec4 p = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, texture(depth_tex, SCREEN_UV).r, 1.0);
	if (p.z / p.w - VERTEX.z < nearer) {
		discard;
	}
	ALBEDO = mix(texture(screen_tex, SCREEN_UV).rgb, color.rgb, color.a);
	ALPHA = 1.0;
}
