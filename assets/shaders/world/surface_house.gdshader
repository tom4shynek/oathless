shader_type spatial;
// The surfaces of houses: as surface.gdshader, but whole until the hero is inside (occlusion_fade.gdshaderinc). They
// leave their mark in the stencil, so that who stands behind them shows through (behind_house.gdshader).

stencil_mode write, 1;

#define HOUSE
#include "res://assets/shaders/world/surface_common.gdshaderinc"
