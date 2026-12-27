// See-through for whatever stands between the camera and the player (tree
// crowns, tall rocks): dithered away in a soft tube round the line of sight,
// only above the player's head and never in the shadow pass (shadows stay).
// The player sets the global `player_world` each frame (y < -500 = off).
// Houses (HOUSE defined before the include) stay whole while he is outside. HouseView names the one he is in: only
// there the tube works, and all above `house_turn.z` goes away as `house_open` grows.

global uniform vec3 player_world;
varying vec3 world_pos;

float bayer4(vec2 p) {
	ivec2 i = ivec2(mod(p, 4.0));
	int m[16] = int[](0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5);
	return (float(m[i.y * 4 + i.x]) + 0.5) / 16.0;
}

void occlusion_fade(vec3 wp, vec3 cam, vec2 frag) {
	if (player_world.y < -500.0) {
		return;
	}
	vec3 a = cam;
	vec3 b = player_world + vec3(0.0, 1.0, 0.0);
	vec3 ab = b - a;
	float t = clamp(dot(wp - a, ab) / dot(ab, ab), 0.0, 1.0);
	float d = length(wp - (a + ab * t));
	float above = smoothstep(1.2, 2.2, wp.y - player_world.y);
	float hide = (1.0 - smoothstep(2.0, 3.8, d)) * above * 0.9;
	if (hide > bayer4(frag)) {
		discard;
	}
}

#ifdef HOUSE
global uniform vec4 house_at;  // middle x, z, half its size along its own x and z
global uniform vec4 house_turn;  // cos and sin of its yaw, the height it is cut at, how much the tube works in it
global uniform float house_open;

void house_fade(vec3 wp, vec3 cam, vec2 frag, bool shadow) {
	vec2 d = wp.xz - house_at.xy;
	vec2 own = abs(vec2(house_turn.x * d.x - house_turn.y * d.y, house_turn.y * d.x + house_turn.x * d.y));
	if (own.x > house_at.z || own.y > house_at.w) {
		return;
	}
	float b = bayer4(frag);
	if (house_open * smoothstep(-0.1, 0.1, wp.y - house_turn.z) > b) {
		discard;
	}
	if (!shadow && house_turn.w > b) {
		occlusion_fade(wp, cam, frag);
	}
}
#endif
