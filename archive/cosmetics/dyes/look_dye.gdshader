shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;
// A look of the wardrobe under a dye: its own baked textures, but what shines in it shines in the dye's colour.
// (Tinting the emission would turn a green light under a red dye black.)

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap;
uniform sampler2D orm_tex : hint_default_white, filter_linear_mipmap;
uniform sampler2D glow_tex : source_color, hint_default_black, filter_linear_mipmap;
uniform vec3 dye : source_color = vec3(1.0);
uniform float energy = 1.0;

void fragment() {
	vec3 own = texture(albedo_tex, UV).rgb;
	vec3 glow = texture(glow_tex, UV).rgb;
	vec3 orm = texture(orm_tex, UV).rgb;
	float shine = max(glow.r, max(glow.g, glow.b));
	float grey = max(own.r, max(own.g, own.b));
	ALBEDO = mix(own, grey * dye, clamp(shine * 1.4, 0.0, 1.0));
	AO = orm.r;
	ROUGHNESS = orm.g;
	METALLIC = orm.b;
	NORMAL_MAP = texture(normal_tex, UV).rgb;
	EMISSION = dye * shine * energy;
}
