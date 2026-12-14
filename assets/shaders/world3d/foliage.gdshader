shader_type spatial;
// Foliage cards with wind: the whole plant sways a little, leaves flutter.

uniform float wind_strength = 1.0;
uniform vec2 wind_dir = vec2(0.8, 0.6);

#include "res://assets/shaders/world3d/foliage_common.gdshaderinc"
#include "res://assets/shaders/world3d/wind.gdshaderinc"

void vertex() {
	vec3 inst = MODEL_MATRIX[3].xyz;
	VERTEX += wind_offset(VERTEX, inst, TIME, wind_strength, wind_dir, true, MODEL_MATRIX);
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
