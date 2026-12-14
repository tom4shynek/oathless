shader_type canvas_item;
// Flat-coloured silhouette for 2D cast shadows (uses only the texture's alpha).

uniform vec4 shadow_color : source_color = vec4(0.02, 0.08, 0.05, 0.3);

void fragment() {
	COLOR = vec4(shadow_color.rgb, texture(TEXTURE, UV).a * shadow_color.a);
}
