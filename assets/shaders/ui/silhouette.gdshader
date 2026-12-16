shader_type canvas_item;
// A picture as a flat shape: what belongs into an empty slot.
uniform vec4 tint : source_color = vec4(0.95, 0.84, 0.6, 0.16);
void fragment() { COLOR = vec4(tint.rgb, tint.a * texture(TEXTURE, UV).a); }
