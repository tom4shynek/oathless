shader_type canvas_item;
render_mode blend_add;
// A soft halo round the shape of a picture.
uniform vec4 glow : source_color = vec4(1.0, 0.6, 0.3, 1.0);
uniform float spread = 0.07;
void fragment() {
	float a = 0.0;
	for (int i = 0; i < 12; i++) {
		for (int k = 1; k <= 4; k++) {
			vec2 o = vec2(cos(float(i) * 0.5236), sin(float(i) * 0.5236)) * spread * float(k) / 4.0;
			vec2 uv = UV + o;
			if (uv.x > 0.0 && uv.y > 0.0 && uv.x < 1.0 && uv.y < 1.0) { a += textureLod(TEXTURE, uv, 2.0).a * (1.25 - float(k) * 0.25); }
		}
	}
	COLOR = vec4(glow.rgb, clamp(a / 30.0, 0.0, 1.0) * glow.a);
}
