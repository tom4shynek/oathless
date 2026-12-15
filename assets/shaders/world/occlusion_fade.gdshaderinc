// See-through for whatever stands between the camera and the player (tree
// crowns, tall rocks): dithered away in a soft tube round the line of sight,
// only above the player's head and never in the shadow pass (shadows stay).
// The player sets the global `player_world` each frame (y < -500 = off).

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
