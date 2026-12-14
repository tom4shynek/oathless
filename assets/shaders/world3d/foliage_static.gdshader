shader_type spatial;
// Foliage cards without wind (low plants: grass, clover, ivy, flowers). Saves the
// vertex work on tens of thousands of instances.

#include "res://assets/shaders/world3d/foliage_common.gdshaderinc"

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
