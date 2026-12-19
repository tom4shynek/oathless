shader_type spatial;
// Wings that beat: a bird's or a butterfly's. The mesh marks how far out along a wing each
// vertex is in UV2.x (0 = body, 1 = wing tip); wings turn up and down about the body's long
// axis (z). Birds (MultiMesh): INSTANCE_CUSTOM.x = phase, .y = how hard they beat (0 = gliding).
// Butterflies (particles): every one its own phase, always beating, coloured by the particle.

render_mode cull_disabled, diffuse_burley, specular_disabled;

uniform vec3 tint : source_color = vec3(0.12, 0.11, 0.1);
uniform float beats = 9.0;
uniform float lift = 0.9;
uniform float glide_angle = 0.12;
uniform bool particles = false;
uniform sampler2D wing_tex : source_color, hint_default_white;
uniform bool use_tex = false;

varying float tip;
varying vec3 shade;

void vertex() {
	float phase = INSTANCE_CUSTOM.x * 6.2831;
	float beat = INSTANCE_CUSTOM.y;
	shade = tint;
	if (particles) {
		phase = float(INSTANCE_ID) * 2.399;
		beat = 1.0;
		shade = COLOR.rgb;
	}
	tip = UV2.x;
	float a = mix(glide_angle, sin(TIME * beats + phase) * lift, beat) * step(0.001, UV2.x);
	VERTEX = vec3(VERTEX.x * cos(a), VERTEX.y + abs(VERTEX.x) * sin(a), VERTEX.z);
}

void fragment() {
	vec3 col = shade;
	float alpha = 1.0;
	if (use_tex) {
		vec4 t = texture(wing_tex, UV);
		col = mix(shade, t.rgb * shade * 1.6, t.a > 0.0 ? 1.0 : 0.0);
		alpha = t.a;
	}
	ALBEDO = col * mix(1.0, 0.75, tip);
	if (particles) {
		EMISSION = col * 0.18;  // thin wings with the light through them: they read even in the shade
	}
	ROUGHNESS = 1.0;
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	ALPHA = alpha;
}
