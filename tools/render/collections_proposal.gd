extends SceneTree
## PROPOSAL, not in the game: how the journal's Collections would look, as whole screens 1920 x 1080. Needs a window and
## the pictures of journal_art.gd (the approved design; the real thing = JournalCollections):
##   Godot --path . --always-on-top --script res://tools/render/collections_proposal.gd -- --art=/abs/art --out=/abs/dir [--only=2_beasts]

const W: float = 1400.0
const H: float = 840.0
const PAD: float = 36.0
const LEFT: float = 360.0
const RX: float = PAD + LEFT + 60.0
const RW: float = W - RX - PAD
const INK: Color = Color(0.2, 0.12, 0.06)
const TEAL: Color = Color(0.5, 1.0, 0.88)
const DOCS: String = "res://docs/"
## category -> [name, picture, line]
const CATEGORIES: Array = [["Beasts & Foes", "alpha_wolf", "What walks the Wildwood, and what hunts in it."], ["Herbarium", "bloodroot", "Leaves, blossoms and caps, pressed and named."],
	["Treasures", "ring_of_vitality", "Small things somebody once held dear."], ["Places", "map", "Where the paths lead, and where they end."]]
## category -> sets: [name, line, [[id, name, have, need], ...], [xp, reward item, its name, lasting bonus]]
const SETS: Array = [
	[
		["Hoof and Paw", "The old neighbours. Learn their ways before you learn their taste.", [["rabbit", "Rabbit", 10, 10], ["deer", "Deer", 8, 8], ["wild_boar", "Wild Boar", 8, 8], ["wolf", "Wolf", 12, 12], ["bear", "Bear", 3, 5]], [250, "antler_trophy", "Stag Trophy", "+3 % movement speed"]],
		["The Goblin Warband", "", [["forest_goblin", "Forest Goblin", 20, 20], ["goblin_mage", "Goblin Mage", 6, 10], ["goblin_shaman", "Goblin Shaman", 0, 3], ["forest_goblin", "Goblin Chieftain", 0, 1]], []],
		["The Restless Dark", "", [["giant_spider", "Giant Spider", 10, 10], ["forest_slime", "Forest Slime", 10, 10], ["forest_skeleton", "Forest Skeleton", 4, 15], ["forest_bandit", "Forest Bandit", 7, 15]], []],
		["Children of the Blight", "", [["corrupted_treant", "Corrupted Treant", 2, 8], ["blighted_treant", "Blighted Treant", 0, 8], ["elder_treant", "Elder Treant", 0, 2], ["corrupted_guardian", "Forest Guardian", 0, 1]], []],
		["Living Legends", "Four names told by the fire. Few have seen even one.", [["alpha_wolf", "Alpha Wolf", 1, 1], ["giant_bear", "Giant Bear", 0, 1], ["ancient_guardian", "Ancient Guardian", 0, 1], ["deer", "White Stag", 0, 1]], [500, "wolf_trophy", "Wolf Trophy", "+5 % damage"]],
	],
	[
		["The Healer's Meadow", "Five herbs every healer knows by smell alone.", [["greenleaf", "Greenleaf", 10, 10], ["white_blossom", "White Blossom", 10, 10], ["bloodroot", "Bloodroot", 10, 10], ["wild_berry", "Wild Berries", 10, 10], ["sunpetal", "Sunpetal", 0, 10]], [150, "herb_rack", "Drying Rack", "+10 % healing from food"]],
		["The Night Garden", "", [["moonflower", "Moonflower", 10, 10], ["glowcap", "Glowcap", 10, 10], ["nightshade", "Nightshade", 10, 10], ["mooncap", "Mooncap", 10, 10]], [200, "flower_box", "Flower Box", "+10 % plants gathered"]],
		["Rare and Whispering", "", [["frost_fern", "Frost Fern", 10, 10], ["thornweed", "Thornweed", 10, 10], ["spirit_bloom", "Spirit Bloom", 0, 10], ["ancient_flower", "Ancient Flower", 0, 10], ["forest_bloom", "Forest Bloom", 0, 10]], []],
	],
	[
		["Five Lost Keepsakes", "Each was a promise once. The wood kept them all.", [["ring_of_vitality", "Ring of Vitality", 1, 1], ["hunters_pendant", "Hunter's Pendant", 1, 1], ["forest_amulet", "Forest Amulet", 1, 1], ["goblins_lucky_coin", "Goblin's Lucky Coin", 1, 1], ["ancient_ring", "Ancient Ring", 0, 1]], [300, "statue", "Stone Guardian", "+3 % critical chance"]],
		["The Miner's Shelf", "", [["flint", "Flint", 1, 1], ["coal", "Coal", 1, 1], ["copper_ore", "Copper Ore", 1, 1], ["iron_ore", "Iron Ore", 1, 1], ["crystal_shard", "Crystal Shard", 0, 1], ["ancient_stone", "Ancient Stone", 0, 1]], []],
		["The Hunter's Table", "", [["feather", "Feather", 1, 1], ["wolf_pelt", "Wolf Pelt", 1, 1], ["bear_claw", "Bear Claw", 1, 1], ["spider_silk", "Spider Silk", 1, 1], ["venom_sac", "Venom Sac", 0, 1]], []],
		["Hearts of the Forest", "", [["treant_core", "Treant Core", 1, 1], ["primal_essence", "Primal Essence", 0, 1], ["guardians_heart", "Guardian's Heart", 0, 1], ["guardian_seed", "Guardian Seed", 0, 1], ["forest_heart", "Forest Heart", 0, 1]], []],
	],
	[
		["Dens and Hollows", "Every one of them has somebody at home.", [["wolf_territory", "Wolf Territory", 1, 1], ["forest_cave", "Forest Cave", 1, 1], ["bear_territory", "Bear Territory", 1, 1], ["deepdelve", "Deepdelve Cave", 1, 1], ["moonfang_den", "Moonfang Den", 0, 1], ["grizzly_dell", "Grizzly Dell", 0, 1]], [300, "lantern_post", "Lantern Post", "+5 % experience"]],
		["The Old Stones", "", [["a", "Ancient Ruins", 1, 1], ["a", "Ancient Forest Shrine", 1, 1], ["a", "Serpent Stones", 1, 1], ["a", "Fallen Spires", 0, 1], ["a", "Blackroot Shrine", 0, 1], ["a", "Adder Stones", 0, 1]], []],
		["What the War Left", "", [["a", "Old Battlefield", 1, 1], ["a", "Forsaken Hamlet", 1, 1], ["a", "Field of Crows", 0, 1], ["a", "Ashford", 0, 1]], []],
		["Bad Company", "", [["a", "Bandit Hideout", 1, 1], ["a", "Witches' Hollow", 0, 1], ["a", "Cutthroat Camp", 0, 1], ["a", "Crone's Bog", 0, 1]], []],
		["Heart of the Blight", "", [["a", "Thorngate", 1, 1], ["a", "Wardens' Rest", 0, 1], ["a", "Weeping Pools", 0, 1], ["a", "The Hollow Giant", 0, 1], ["a", "Glade of Bones", 0, 1], ["a", "Thornheart", 0, 1], ["a", "Withered Circle", 0, 1], ["a", "Guardian's Hollow", 0, 1], ["a", "Ancient Grove", 0, 1]], []],
	],
]
## place -> [picture, the part of it shown (0-1)]
const PHOTOS: Dictionary = {"wolf_territory": ["locations/wolf_territory.jpg", Rect2(0.05, 0.12, 0.8, 0.8)], "forest_cave": ["locations/forest_cave.jpg", Rect2(0.2, 0.18, 0.78, 0.78)],
	"bear_territory": ["living_world/giant_bear.jpg", Rect2(0.27, 0.12, 0.55, 0.55)], "deepdelve": ["world2x/land_deepdelve.jpg", Rect2(0.27, 0.36, 0.5, 0.5)],
	"giant": ["blight/hollow_giant.jpg", Rect2(0, 0, 1, 1)], "grove": ["blight/grove.jpg", Rect2(0, 0, 1, 1)], "hud": ["ui/hud.jpg", Rect2(0, 0, 1, 1)]}
const PARCHMENT: String = "shader_type canvas_item;
uniform vec2 size;
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
float fbm(vec2 p) { return noise(p) * 0.5 + noise(p * 2.1) * 0.25 + noise(p * 4.3) * 0.15 + noise(p * 9.0) * 0.1; }
void fragment() {
	vec2 p = UV * size;
	float d = min(min(p.x, size.x - p.x), min(p.y, size.y - p.y)) - 9.0 * fbm(p / 14.0) ;
	vec2 q = min(p, size - p) + 30.0 * fbm(p / 60.0) - 22.0;
	float edge = smoothstep(0.0, 100.0, q.x) * smoothstep(0.0, 100.0, q.y);
	float blot = smoothstep(0.52, 0.75, fbm(p / 150.0 + 3.0));
	vec3 c = mix(vec3(0.46, 0.32, 0.17), vec3(0.80, 0.70, 0.51), edge);
	c *= 0.9 + 0.16 * fbm(p / 40.0) + 0.06 * (hash(floor(p)) - 0.5) + 0.05 * noise(vec2(p.x / 90.0, p.y / 1.6));
	c = mix(c, c * vec3(0.86, 0.78, 0.66), blot * 0.7);
	COLOR = vec4(c, smoothstep(0.0, 1.5, d));
}"

var art: String = ""
var cache: Dictionary = {}
var font: Font
var plain: Font
var glow_tex: GradientTexture2D
var ci: Control


func _init() -> void:
	_run.call_deferred()


func _run() -> void:
	var out: String = ""
	var only: PackedStringArray = []
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--art="):
			art = a.trim_prefix("--art=")
		if a.begins_with("--out="):
			out = a.trim_prefix("--out=")
		if a.begins_with("--only="):
			only = a.trim_prefix("--only=").split(",")
	DirAccess.make_dir_recursive_absolute(out)
	font = MapView.map_font()
	plain = ThemeDB.fallback_font
	glow_tex = GradientTexture2D.new()
	glow_tex.fill = GradientTexture2D.FILL_RADIAL
	glow_tex.fill_from = Vector2(0.5, 0.5)
	glow_tex.fill_to = Vector2(1.0, 0.5)
	var g: Gradient = Gradient.new()
	g.offsets = PackedFloat32Array([0.0, 0.45, 1.0])
	g.colors = PackedColorArray([Color.WHITE, Color(1, 1, 1, 0.36), Color(1, 1, 1, 0)])
	glow_tex.gradient = g
	var screens: Dictionary = {"1_overview": _overview, "2_beasts": _beasts, "3_herbarium": _herbarium, "4_treasures": _treasures, "5_places": _places, "6_complete": _complete, "7_in_game": _toast,
		"b1_overview": _b_overview, "b2_beasts": _b_page.bind("bear"), "b3_herbarium": _b_page.bind("bloodroot"), "b4_treasures": _b_page.bind("ring"), "b5_places": _b_page.bind("cave"),
		"b6_not_found": _b_page.bind("stag"), "b7_complete": _b_complete, "b8_in_game": _b_toast}
	var made: Dictionary = {}
	for id: String in screens:
		if not only.is_empty() and not only.has(id):
			continue
		var vp: SubViewport = SubViewport.new()
		vp.size = Vector2i(1920, 1080)
		vp.disable_3d = true
		vp.msaa_2d = Viewport.MSAA_4X
		vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		root.add_child(vp)
		(screens[id] as Callable).call(vp)
		made[id] = vp
	for i: int in 5:
		await process_frame
	await RenderingServer.frame_post_draw
	for id: String in made:
		(made[id] as SubViewport).get_texture().get_image().save_png(out.path_join(id + ".png"))
	print("Proposal done: ", made.keys())
	quit()


# ---------------------------------------------------------------- building blocks

func layer(parent: Node, at: Vector2, paint: Callable) -> Control:
	var c: Control = Control.new()
	c.position = at
	c.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	c.draw.connect(func() -> void:
		ci = c
		paint.call())
	parent.add_child(c)
	return c


func pic(id: String) -> Texture2D:
	if not cache.has(id):
		var path: String = art.path_join(id + ".png")
		if PHOTOS.has(id):
			path = ProjectSettings.globalize_path(DOCS + PHOTOS[id][0])
		elif id == "map":
			path = ProjectSettings.globalize_path("res://assets/icons/explorers_map.png")
		elif not FileAccess.file_exists(path):
			path = ProjectSettings.globalize_path("res://assets/icons/%s.png" % id)
		var im: Image = Image.load_from_file(path)
		im.generate_mipmaps()
		cache[id] = ImageTexture.create_from_image(im)
	return cache[id]


func soft(id: String) -> Texture2D:  # a photograph out of focus
	if not cache.has("soft_" + id):
		var im: Image = pic(id).get_image()
		im.clear_mipmaps()
		im.resize(48, 27, Image.INTERPOLATE_LANCZOS)
		im.resize(960, 540, Image.INTERPOLATE_CUBIC)
		cache["soft_" + id] = ImageTexture.create_from_image(im)
	return cache["soft_" + id]


func say(words: String, at: Vector2, size: int, color: Color = UiStyle.TEXT, serif: bool = false, align: int = 0, outline: bool = true) -> float:
	var f: Font = font if serif else plain
	var w: float = f.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	var p: Vector2 = at - Vector2(w * 0.5 * align, 0)
	if outline:
		ci.draw_string_outline(f, p, words, HORIZONTAL_ALIGNMENT_LEFT, -1, size, 5, Color(0, 0, 0, 0.7 * color.a))
	ci.draw_string(f, p, words, HORIZONTAL_ALIGNMENT_LEFT, -1, size, color)
	return w


func para(words: String, at: Vector2, width: float, size: int, color: Color, centred: bool = false) -> void:
	ci.draw_multiline_string(font, at, words, HORIZONTAL_ALIGNMENT_CENTER if centred else HORIZONTAL_ALIGNMENT_LEFT, width, size, 3, color)


func glow(at: Vector2, r: float, color: Color) -> void:
	ci.draw_texture_rect(glow_tex, Rect2(at - Vector2(r, r), Vector2(r, r) * 2.0), false, color)


func thing(id: String, at: Vector2, side: float, known: bool = true, dark: Color = Color(0.02, 0.015, 0.01, 0.92)) -> void:
	ci.draw_texture_rect(pic(id), Rect2(at - Vector2(side, side) * 0.5, Vector2(side, side)), false, Color.WHITE if known else dark)


func photo(id: String, rect: Rect2, tint: Color = Color.WHITE) -> void:
	var t: Texture2D = pic(id)
	var part: Rect2 = PHOTOS[id][1]
	var src: Rect2 = Rect2(part.position * t.get_size(), part.size * t.get_size())
	var want: float = rect.size.x / rect.size.y
	if src.size.x / src.size.y > want:  # fills the frame, never stretched
		var w: float = src.size.y * want
		src = Rect2(src.position.x + (src.size.x - w) * 0.5, src.position.y, w, src.size.y)
	else:
		var h: float = src.size.x / want
		src = Rect2(src.position.x, src.position.y + (src.size.y - h) * 0.5, src.size.x, h)
	ci.draw_texture_rect_region(t, rect, src, tint)


func plate(rect: Rect2, bg: Color, edge: Color = UiStyle.EDGE, radius: int = 7, shadow: int = 0) -> void:
	var b: StyleBoxFlat = UiStyle.box(bg, edge, 1, radius)
	if shadow > 0:
		b.shadow_color = Color(0, 0, 0, 0.5)
		b.shadow_size = shadow
	ci.draw_style_box(b, rect)


func bar(rect: Rect2, f: float, color: Color = UiStyle.SELECTED_BORDER) -> void:
	plate(rect, Color(0, 0, 0, 0.5), Color(1, 1, 1, 0.07), 3)
	if f > 0.0:
		plate(Rect2(rect.position + Vector2(1, 1), Vector2(maxf(rect.size.x * f - 2, 4), rect.size.y - 2)), Color(color, 0.85), Color.TRANSPARENT, 2)


func rule(from: Vector2, width: float) -> void:
	var c: float = from.x + width * 0.5
	ci.draw_line(from, Vector2(c - 11, from.y), UiStyle.RULE, 1.5)
	ci.draw_line(Vector2(c + 11, from.y), from + Vector2(width, 0), UiStyle.RULE, 1.5)
	UiStyle.draw_diamond(ci, Vector2(c, from.y), 4.0, Color(UiStyle.WOOD_DARK, 0), Color(UiStyle.PANEL_BORDER, 0.45))


func shade(rect: Rect2, top: Color, bottom: Color) -> void:
	var e: Vector2 = rect.end
	ci.draw_polygon(PackedVector2Array([rect.position, Vector2(e.x, rect.position.y), e, Vector2(rect.position.x, e.y)]), PackedColorArray([top, top, bottom, bottom]))


func side_shade(rect: Rect2, a: Color, b: Color) -> void:
	var e: Vector2 = rect.end
	ci.draw_polygon(PackedVector2Array([rect.position, Vector2(e.x, rect.position.y), e, Vector2(rect.position.x, e.y)]), PackedColorArray([a, b, b, a]))


## A small gold seal with a tick: this set is whole.
func seal(at: Vector2, r: float) -> void:
	glow(at, r * 2.4, Color(1.0, 0.75, 0.3, 0.35))
	UiStyle.draw_diamond(ci, at, r, Color(0.86, 0.62, 0.2), Color(1.0, 0.9, 0.6))
	ci.draw_polyline(PackedVector2Array([at + Vector2(-0.36, 0.0) * r, at + Vector2(-0.08, 0.3) * r, at + Vector2(0.38, -0.28) * r]), Color(0.16, 0.09, 0.03), 2.4, true)


func got(s: Array) -> int:
	return (s[2] as Array).filter(func(e: Array) -> bool: return e[2] >= e[3]).size()


func totals(cat: int) -> Vector2i:
	var t: Vector2i = Vector2i.ZERO
	for s: Array in SETS[cat]:
		t += Vector2i(got(s), (s[2] as Array).size())
	return t


# ---------------------------------------------------------------- the book

func book(vp: Node) -> Control:
	layer(vp, Vector2.ZERO, func() -> void:
		ci.draw_texture_rect(pic("hud"), Rect2(0, 0, 1920, 1080), false)
		ci.draw_rect(Rect2(0, 0, 1920, 1080), Color(0.03, 0.03, 0.02, 0.7)))
	var panel: WoodPanel = WoodPanel.make(0)
	panel.position = Vector2((1920 - W) * 0.5, (1080 - H) * 0.5)
	panel.custom_minimum_size = Vector2(W, H)
	panel.size = Vector2(W, H)
	vp.add_child(panel)
	return layer(vp, panel.position, func() -> void:
		ci.draw_line(Vector2(PAD + LEFT + 30, 44), Vector2(PAD + LEFT + 30, H - 44), UiStyle.RULE, 1.0)
		UiStyle.draw_diamond(ci, Vector2(PAD + LEFT + 30, H * 0.5), 5.0))


## The head of the left page: the journal's two halves.
func _head() -> void:
	say("Journal", Vector2(PAD, 74), 38, UiStyle.TITLE, true)
	for i: int in 2:
		var r: Rect2 = Rect2(PAD + i * 184, 96, 176, 38)
		plate(r, Color(0.36, 0.28, 0.16, 0.98) if i == 1 else Color(0.2, 0.16, 0.12, 0.7), Color(UiStyle.SELECTED_BORDER, 0.55) if i == 1 else Color(0.95, 0.84, 0.6, 0.16))
		say(["Quests", "Collections"][i], r.get_center() + Vector2(0, 6), 18, UiStyle.TITLE if i == 1 else UiStyle.TEXT_DIM, true, 1)
	ci.draw_circle(Vector2(PAD + 184 + 170, 100), 5.0, UiStyle.SELECTED_BORDER)  # something waits to be claimed


## The left page: four kinds, the sets of the chosen one, the whole count.
func _left(cat: int, chosen: int) -> void:
	_head()
	for i: int in 4:
		var c: Vector2 = Vector2(PAD + 40 + i * 93.3, 184)
		var on: bool = i == cat
		if on:
			glow(c, 58, Color(1.0, 0.75, 0.35, 0.3))
		ci.draw_circle(c, 32, Color(0.24, 0.18, 0.11) if on else Color(0.1, 0.08, 0.06, 0.9))
		thing(CATEGORIES[i][1], c, 46)
		ci.draw_arc(c, 32, 0, TAU, 64, Color(1, 1, 1, 0.1), 2.0, true)
		var t: Vector2i = totals(i)
		ci.draw_arc(c, 32, -PI / 2, -PI / 2 + TAU * t.x / t.y, 64, Color(UiStyle.SELECTED_BORDER, 1.0 if on else 0.5), 2.0, true)
	var t: Vector2i = totals(cat)
	say(CATEGORIES[cat][0], Vector2(PAD, 252), 24, UiStyle.TITLE, true)
	say("%d of %d" % [t.x, t.y], Vector2(PAD + LEFT, 251), 16, UiStyle.TEXT_DIM, false, 2)
	var y: float = 268.0
	for i: int in (SETS[cat] as Array).size():
		_row(SETS[cat][i], Rect2(PAD, y, LEFT, 84), i == chosen, cat == 3)
		y += 91
	var all: Vector2i = totals(0) + totals(1) + totals(2) + totals(3)
	say("All collections", Vector2(PAD, H - 56), 15, UiStyle.TEXT_DIM)
	say("%d of %d" % [all.x, all.y], Vector2(PAD + LEFT, H - 56), 15, UiStyle.TEXT, false, 2)
	bar(Rect2(PAD, H - 44, LEFT, 7), float(all.x) / all.y)


func _row(s: Array, r: Rect2, on: bool, pips: bool) -> void:
	plate(r, Color(1, 0.85, 0.5, 0.09) if on else Color(0, 0, 0, 0.16), Color(UiStyle.SELECTED_BORDER, 0.5) if on else Color(1, 1, 1, 0.05))
	var n: int = (s[2] as Array).size()
	var whole: bool = got(s) == n
	say(s[0], r.position + Vector2(14, 28), 19, UiStyle.TITLE if on or whole else UiStyle.TEXT, true)
	if whole:
		seal(r.position + Vector2(r.size.x - 24, 22), 11)
	else:
		say("%d / %d" % [got(s), n], r.position + Vector2(r.size.x - 14, 27), 15, UiStyle.TEXT_DIM, false, 2)
	for i: int in n:
		var e: Array = s[2][i]
		if pips:
			UiStyle.draw_diamond(ci, r.position + Vector2(24 + i * 26, 58), 8.0, UiStyle.SELECTED_BORDER if e[2] >= e[3] else Color(0.1, 0.08, 0.06), Color(UiStyle.SELECTED_BORDER, 1.0 if e[2] >= e[3] else 0.3))
			continue
		var c: Vector2 = r.position + Vector2(34 + i * 50, 58)
		plate(Rect2(c - Vector2(21, 19), Vector2(42, 38)), Color(0.32, 0.27, 0.2, 0.6) if e[2] > 0 else Color(0.2, 0.17, 0.13, 0.7), Color(UiStyle.SELECTED_BORDER, 0.4) if e[2] >= e[3] else Color(1, 1, 1, 0.05), 5)
		thing(e[0], c, 34, e[2] > 0)


func _title(s: Array) -> void:
	say(s[0], Vector2(RX, 74), 38, UiStyle.TITLE, true)
	say(s[1], Vector2(RX, 104), 18, Color(0.93, 0.89, 0.8, 0.85), true)
	var n: int = (s[2] as Array).size()
	for i: int in n:
		var has: bool = s[2][i][2] >= s[2][i][3]
		UiStyle.draw_diamond(ci, Vector2(RX + RW - 12 - (n - 1 - i) * 28, 62), 10.0, UiStyle.SELECTED_BORDER if has else Color(0.1, 0.08, 0.06), Color(UiStyle.SELECTED_BORDER, 1.0 if has else 0.35))
	say("%d of %d" % [got(s), n], Vector2(RX + RW, 104), 16, UiStyle.TEXT_DIM, false, 2)


## What the whole set gives, along the foot of the right page.
func _reward(s: Array) -> void:
	var r: Rect2 = Rect2(RX, H - 134, RW, 98)
	plate(r, Color(0, 0, 0, 0.24), Color(UiStyle.SELECTED_BORDER, 0.22))
	say("FOR THE", r.position + Vector2(20, 45), 13, UiStyle.TEXT_DIM)
	say("WHOLE SET", r.position + Vector2(20, 64), 13, UiStyle.TEXT_DIM)
	_gifts(s[3], r.position + Vector2(126, 17))
	var missing: int = (s[2] as Array).size() - got(s)
	say("%d more to go" % missing, r.end - Vector2(20, 43), 17, UiStyle.CAPTION, true, 2)


func _gifts(gift: Array, at: Vector2) -> void:
	plate(Rect2(at, Vector2(92, 64)), Color(0.05, 0.14, 0.12, 0.95), Color(TEAL, 0.4))
	say("%d XP" % gift[0], at + Vector2(46, 39), 20, TEAL, true, 1)
	var b: Vector2 = at + Vector2(108, 0)
	plate(Rect2(b, Vector2(64, 64)), UiStyle.SLOT_FULL_BG, Color(UiStyle.RARITY[2], 0.6))
	glow(b + Vector2(32, 32), 32, Color(1.0, 0.9, 0.7, 0.4))
	thing(gift[1], b + Vector2(32, 32), 54)
	say(gift[2], b + Vector2(76, 29), 18, UiStyle.TEXT, true)
	say("for your home", b + Vector2(76, 49), 14, UiStyle.TEXT_DIM)
	var c: Vector2 = at + Vector2(352, 0)
	ci.draw_line(c + Vector2(-14, 6), c + Vector2(-14, 58), UiStyle.RULE, 1.0)
	say(gift[3], c + Vector2(4, 29), 18, UiStyle.GOOD, true)
	say("for good", c + Vector2(4, 49), 14, UiStyle.TEXT_DIM)


# ---------------------------------------------------------------- the screens

func _overview(vp: Node) -> void:
	var page: Control = book(vp)
	layer(page, Vector2.ZERO, func() -> void:
		_head()
		var all: Vector2i = totals(0) + totals(1) + totals(2) + totals(3)
		var c: Vector2 = Vector2(PAD + LEFT * 0.5, 272)
		glow(c, 170, Color(1.0, 0.7, 0.3, 0.16))
		ci.draw_arc(c, 92, 0, TAU, 96, Color(0, 0, 0, 0.45), 9.0, true)
		ci.draw_arc(c, 92, -PI / 2, -PI / 2 + TAU * all.x / all.y, 96, UiStyle.SELECTED_BORDER, 5.0, true)
		for i: int in 24:
			var d: Vector2 = Vector2.from_angle(TAU * i / 24)
			ci.draw_line(c + d * 78, c + d * (72 if i % 6 == 0 else 75), UiStyle.TICK, 1.5, true)
		say(str(all.x), c + Vector2(0, 14), 60, UiStyle.TITLE, true, 1)
		say("of %d found" % all.y, c + Vector2(0, 40), 16, UiStyle.TEXT_DIM, false, 1)
		var whole: int = 0
		var sets: int = 0
		for cat: Array in SETS:
			for s: Array in cat:
				sets += 1
				whole += int(got(s) == (s[2] as Array).size())
		say("%d of %d sets whole" % [whole, sets], Vector2(PAD + LEFT * 0.5, 406), 18, UiStyle.CAPTION, true, 1)
		say("READY TO CLAIM", Vector2(PAD, 454), 13, UiStyle.TEXT_DIM)
		_row(SETS[1][1], Rect2(PAD, 464, LEFT, 84), true, false)
		say("ALMOST WHOLE", Vector2(PAD, 584), 13, UiStyle.TEXT_DIM)
		_row(SETS[0][0], Rect2(PAD, 594, LEFT, 84), false, false)
		_row(SETS[2][0], Rect2(PAD, 685, LEFT, 84), false, false))
	layer(page, Vector2.ZERO, func() -> void:
		say("Collections", Vector2(RX, 74), 38, UiStyle.TITLE, true)
		say("Everything the Wildwood has shown you so far.", Vector2(RX, 104), 18, Color(0.93, 0.89, 0.8, 0.85), true)
		var size: Vector2 = Vector2((RW - 18) * 0.5, (H - 128 - PAD - 18) * 0.5)
		for i: int in 4:
			_kind_card(i, Rect2(Vector2(RX + (i % 2) * (size.x + 18), 128 + floorf(i / 2.0) * (size.y + 18)), size)))


func _kind_card(i: int, r: Rect2) -> void:
	plate(r, Color(0.06, 0.05, 0.04), UiStyle.EDGE, 7, 8)
	var inner: Rect2 = r.grow(-1)
	var c: Vector2 = r.position + Vector2(r.size.x * 0.5, r.size.y * 0.4)
	match i:
		0:
			ci.draw_texture_rect_region(soft("wolf_territory"), inner, Rect2(100, 60, 760, 510), Color(0.5, 0.5, 0.55))
			glow(c, 240, Color(0.7, 0.8, 1.0, 0.22))
			thing("giant_bear", c + Vector2(-134, 4), 190, false, Color(0.03, 0.03, 0.04, 0.85))
			thing("forest_goblin", c + Vector2(158, 14), 186)
			thing("alpha_wolf", c + Vector2(-8, 18), 218)
		1:
			ci.draw_texture_rect_region(soft("grove"), inner, Rect2(100, 0, 760, 510), Color(0.5, 0.55, 0.42))
			glow(c, 240, Color(0.95, 1.0, 0.6, 0.22))
			thing("white_blossom", c + Vector2(-128, 4), 196)
			thing("moonflower", c + Vector2(132, 24), 180)
			thing("bloodroot", c + Vector2(4, 18), 230)
		2:
			shade(inner, Color(0.2, 0.12, 0.07), Color(0.08, 0.05, 0.03))
			glow(c, 240, Color(1.0, 0.7, 0.3, 0.42))
			thing("hunters_pendant", c + Vector2(-130, 0), 186)
			thing("forest_amulet", c + Vector2(130, 0), 186)
			thing("ring_of_vitality", c + Vector2(0, 22), 190)
		3:
			photo("giant", inner)
	shade(Rect2(inner.position + Vector2(0, inner.size.y * 0.5), Vector2(inner.size.x, inner.size.y * 0.5)), Color(0.05, 0.035, 0.025, 0.0), Color(0.05, 0.035, 0.025, 0.97))
	var t: Vector2i = totals(i)
	var b: Vector2 = Vector2(r.position.x + 22, r.end.y)
	say(CATEGORIES[i][0], b + Vector2(0, -62), 27, UiStyle.TITLE, true)
	say(CATEGORIES[i][2], b + Vector2(0, -37), 16, Color(0.93, 0.89, 0.8, 0.9), true)
	say("%d / %d" % [t.x, t.y], Vector2(r.end.x - 22, r.end.y - 62), 20, UiStyle.TEXT, false, 2)
	bar(Rect2(b + Vector2(0, -22), Vector2(r.size.x - 44, 6)), float(t.x) / t.y)


func _beasts(vp: Node) -> void:
	var s: Array = SETS[0][0]
	var page: Control = book(vp)
	layer(page, Vector2.ZERO, func() -> void:
		_left(0, 0)
		_title(s)
		_reward(s)
		var r: Rect2 = Rect2(RX, 126, RW, 384)
		plate(r, Color(0.05, 0.05, 0.05), UiStyle.EDGE, 7, 8)
		var inner: Rect2 = r.grow(-1)
		ci.draw_texture_rect_region(soft("wolf_territory"), inner, Rect2(0, 60, 960, 406), Color(0.62, 0.64, 0.68))
		side_shade(Rect2(inner.position, Vector2(RW * 0.62, inner.size.y)), Color(0.05, 0.04, 0.03, 0.96), Color(0.05, 0.04, 0.03, 0.0))
		shade(Rect2(inner.position + Vector2(0, 260), Vector2(inner.size.x, inner.size.y - 260)), Color(0.04, 0.03, 0.02, 0), Color(0.04, 0.03, 0.02, 0.75))
		var c: Vector2 = r.position + Vector2(RW - 262, 196)
		glow(c + Vector2(20, -40), 300, Color(0.75, 0.85, 1.0, 0.26))
		ci.draw_set_transform(c + Vector2(0, 150), 0.0, Vector2(1.0, 0.16))
		glow(Vector2.ZERO, 250, Color(0, 0, 0, 1.0))
		ci.draw_set_transform(Vector2.ZERO)
		thing("bear", c, 408)
		var x: float = RX + 28
		say("Bear", Vector2(x, 184), 42, UiStyle.TITLE, true)
		say("Around level 8  ·  dens and deep woods", Vector2(x, 212), 15, UiStyle.TEXT_DIM)
		para("It stands up before it strikes. That is the only warning you will get.", Vector2(x, 248), 330, 19, Color(0.93, 0.89, 0.8))
		say("FELLED", Vector2(x, 334), 13, UiStyle.TEXT_DIM)
		say("3 of 5", Vector2(x + 300, 334), 16, UiStyle.TEXT, false, 2)
		bar(Rect2(x, 344, 300, 8), 0.6)
		say("LEAVES BEHIND", Vector2(x, 394), 13, UiStyle.TEXT_DIM)
		var drops: PackedStringArray = ["raw_meat", "bear_hide", "animal_bone", "bear_claw"]
		for i: int in 4:
			plate(Rect2(x + i * 66, 406, 58, 58), UiStyle.SLOT_FULL_BG, UiStyle.SLOT_FULL_BORDER)
			thing(drops[i], Vector2(x + i * 66 + 29, 435), 48)
		var w: float = (RW - 4 * 12) / 5.0
		for i: int in 5:
			var e: Array = s[2][i]
			var done: bool = e[2] >= e[3]
			var t: Rect2 = Rect2(RX + i * (w + 12), 524, w, 168)
			plate(t, Color(0.2, 0.165, 0.12, 0.75), Color(UiStyle.SELECTED_BORDER, 0.95 if i == 4 else 0.25))
			glow(t.position + Vector2(w * 0.5, 62), 78, Color(0.95, 0.85, 0.65, 0.2))
			thing(e[0], t.position + Vector2(w * 0.5, 66), 112)
			say(e[1], t.position + Vector2(w * 0.5, 144), 18, UiStyle.TITLE if i == 4 else UiStyle.TEXT, true, 1)
			if done:
				seal(t.position + Vector2(w - 18, 18), 9)
			bar(Rect2(t.position + Vector2(20, 154), Vector2(w - 40, 5)), float(e[2]) / e[3]))


func _herbarium(vp: Node) -> void:
	var s: Array = SETS[1][0]
	var page: Control = book(vp)
	layer(page, Vector2.ZERO, func() -> void:
		_left(1, 0)
		_title(s)
		_reward(s)
		plate(Rect2(RX + 8, 134, RW - 16, 552), Color(0, 0, 0, 0.3), Color.TRANSPARENT, 4, 16))
	var sheet: ColorRect = ColorRect.new()
	sheet.position = Vector2(RX, 124)
	sheet.size = Vector2(RW, 570)
	var mat: ShaderMaterial = ShaderMaterial.new()
	mat.shader = Shader.new()
	mat.shader.code = PARCHMENT
	mat.set_shader_parameter("size", sheet.size)
	sheet.material = mat
	page.add_child(sheet)
	var notes: PackedStringArray = ["The healer's first herb. Grows almost anywhere with light.", "Sweet-smelling and calming.", "Its sap is red. Likes damp soil.", "Sour, filling, safe.", "Follows the sun across the meadows."]
	var spots: PackedVector2Array = [Vector2(162, 116), Vector2(RW * 0.5, 122), Vector2(RW - 162, 116), Vector2(276, 392), Vector2(RW - 276, 384)]
	var sides: PackedFloat32Array = [190, 206, 196, 196, 186]
	layer(page, sheet.position, func() -> void:
		for i: int in 5:
			var e: Array = s[2][i]
			var at: Vector2 = spots[i]
			var known: bool = e[2] > 0
			if known:
				thing(e[0], at + Vector2(7, 9), sides[i] * 1.01, false, Color(0.22, 0.12, 0.04, 0.32))
				thing(e[0], at, sides[i])
				var turn: float = [-0.2, 0.12, 0.25, -0.12, 0.0][i]  # a strip of linen holds the stem
				ci.draw_set_transform(at + Vector2([0, 0, -4, -3, 0][i], sides[i] * [0.2, 0.34, 0.3, 0.27, 0.0][i]), turn)
				ci.draw_rect(Rect2(-33, -7, 68, 17), Color(0.1, 0.05, 0.0, 0.25))
				ci.draw_rect(Rect2(-34, -9, 68, 17), Color(0.9, 0.83, 0.66, 0.92))
				for k: int in 11:
					ci.draw_line(Vector2(-31 + k * 6.2, -9), Vector2(-31 + k * 6.2, 8), Color(0.5, 0.38, 0.2, 0.16), 1.0)
				ci.draw_set_transform(Vector2.ZERO)
			else:
				thing(e[0], at, sides[i], false, Color(INK, 0.17))
				say("?", at + Vector2(0, 24), 64, Color(INK, 0.55), true, 1, false)
			var foot: float = at.y + sides[i] * 0.5 + 27
			say(e[1] if known else "Not found yet", Vector2(at.x, foot), 23, INK if known else Color(INK, 0.6), true, 1, false)
			para(notes[i], Vector2(at.x - 125, foot + 21), 250, 15, Color(INK, 0.85 if known else 0.65), true))


func _treasures(vp: Node) -> void:
	var s: Array = SETS[2][0]
	var page: Control = book(vp)
	var lines: PackedStringArray = ["Warm, like something alive.", "For luck, and for straight aim.", "A leaf that never withers.", "It was not lucky for the goblin.", "Its keeper still wears a crown."]
	var lights: PackedColorArray = [Color(1.0, 0.45, 0.3), Color(1.0, 0.8, 0.5), Color(0.5, 1.0, 0.55), Color(1.0, 0.78, 0.3), Color(0.5, 0.6, 0.75)]
	layer(page, Vector2.ZERO, func() -> void:
		_left(2, 0)
		_title(s)
		_reward(s)
		var r: Rect2 = Rect2(RX, 126, RW, 566)
		plate(r, Color(0.17, 0.105, 0.06), Color(0.95, 0.84, 0.6, 0.16), 7, 8)
		for k: int in 60:  # the grain of the cabinet
			var y: float = r.position.y + 5 + k * 9.4
			ci.draw_line(Vector2(r.position.x + 3, y), Vector2(r.end.x - 3, y + sin(k * 2.3) * 3.0), Color(0, 0, 0, 0.10 + 0.07 * sin(k * 1.7)), 2.0, true)
		var w: float = (RW - 4 * 20) / 3.0
		for i: int in 6:
			var n: Rect2 = Rect2(RX + 20 + (i % 3) * (w + 20), 146 + floorf(i / 3.0) * 273, w, 252)
			_niche(n, lights[i] if i < 5 else Color(1.0, 0.75, 0.35), i < 4)
			var c: Vector2 = n.position + Vector2(w * 0.5, 100)
			if i == 5:  # the last place waits for what the set gives
				thing(s[3][1], c + Vector2(0, 4), 150, false, Color(1.0, 0.86, 0.66, 0.5))
				say("Kept for the reward", n.position + Vector2(w * 0.5, 215), 19, Color(UiStyle.CAPTION, 0.75), true, 1)
				say(s[3][2], n.position + Vector2(w * 0.5, 236), 14, UiStyle.TEXT_DIM, false, 1)
				continue
			var known: bool = s[2][i][2] > 0
			ci.draw_set_transform(n.position + Vector2(w * 0.5, 181), 0.0, Vector2(1.0, 0.2))
			glow(Vector2.ZERO, 90, Color(0, 0, 0, 0.9))
			ci.draw_set_transform(Vector2.ZERO)
			thing(s[2][i][0], c, 154, known)
			if not known:
				say("?", c + Vector2(0, 18), 46, Color(UiStyle.CAPTION, 0.75), true, 1)
			say(s[2][i][1] if known else "Not found yet", n.position + Vector2(w * 0.5, 215), 20, UiStyle.TITLE if known else UiStyle.TEXT_DIM, true, 1)
			say(lines[i], n.position + Vector2(w * 0.5, 236), 15, Color(0.93, 0.89, 0.8, 0.85), true, 1))


func _niche(n: Rect2, light: Color, lit: bool) -> void:
	var arch: PackedVector2Array = []
	var floor_y: float = n.position.y + 186
	var half: float = n.size.x * 0.5
	for k: int in 33:
		var a: float = PI + PI * k / 32.0
		arch.append(Vector2(n.position.x + half + cos(a) * half, n.position.y + 62 + sin(a) * 62))
	arch.append(Vector2(n.end.x, floor_y))
	arch.append(Vector2(n.position.x, floor_y))
	ci.draw_colored_polygon(arch, Color(0.045, 0.03, 0.022))
	glow(n.position + Vector2(half, 98), 118, Color(light, 0.5 if lit else 0.16))
	var edge: PackedVector2Array = arch.duplicate()
	edge.append(arch[0])
	ci.draw_polyline(edge, Color(0, 0, 0, 0.7), 6.0, true)
	ci.draw_polyline(edge, Color(0.95, 0.84, 0.6, 0.3), 1.5, true)
	plate(Rect2(n.position.x - 5, floor_y - 3, n.size.x + 10, 12), Color(0.33, 0.21, 0.12), Color(0.95, 0.84, 0.6, 0.25), 2, 5)


func _places(vp: Node) -> void:
	var s: Array = SETS[3][0]
	var page: Control = book(vp)
	var lines: PackedStringArray = ["Not all of the bones are old.", "The miners left in a hurry.", "Claw marks higher than you can reach.", "The rails go on into the dark."]
	var hints: PackedStringArray = ["Listen for howling, far from home.", "Follow the scratched trees."]
	var w: float = (RW - 36) / 3.0
	var h: float = 274.0
	layer(page, Vector2.ZERO, func() -> void:
		_left(3, 0)
		_title(s)
		_reward(s)
		for i: int in 6:
			var e: Array = s[2][i]
			var known: bool = e[2] > 0
			var r: Rect2 = Rect2(RX + (i % 3) * (w + 18), 126 + floorf(i / 3.0) * (h + 18), w, h)
			plate(r, Color(0.8, 0.71, 0.54) if known else Color(0.13, 0.105, 0.075), Color(0.95, 0.84, 0.6, 0.3 if known else 0.15), 4, 9)
			var f: Rect2 = Rect2(r.position + Vector2(10, 10), Vector2(w - 20, 182))
			var mid: float = r.position.x + w * 0.5
			if known:
				photo(e[0], f, Color(1.35, 1.28, 1.12) if i > 1 else Color(1.05, 1.0, 0.92))
				shade(Rect2(f.position.x, f.end.y - 60, f.size.x, 60), Color(0.1, 0.05, 0.02, 0), Color(0.1, 0.05, 0.02, 0.5))
				ci.draw_rect(f, Color(INK, 0.7), false, 1.5)
				say(e[1], Vector2(mid, r.position.y + 222), 22, INK, true, 1, false)
				para(lines[i], Vector2(r.position.x + 12, r.position.y + 246), w - 24, 15, Color(INK, 0.85), true)
			else:
				_fog(f, i)
				say("?", Vector2(mid, f.get_center().y + 22), 62, Color(UiStyle.CAPTION, 0.65), true, 1)
				say("Not found yet", Vector2(mid, r.position.y + 222), 21, UiStyle.TEXT_DIM, true, 1)
				say(hints[i - 4], Vector2(mid, r.position.y + 246), 15, Color(0.93, 0.89, 0.8, 0.7), true, 1))


## The map nobody has drawn yet: contour lines only.
func _fog(f: Rect2, n: int) -> void:
	ci.draw_rect(f, Color(0.075, 0.06, 0.045))
	var hill: FastNoiseLite = FastNoiseLite.new()
	hill.seed = n
	hill.frequency = 0.45
	hill.fractal_octaves = 1
	var c: Vector2 = f.get_center()
	for k: int in range(1, 6):
		var ring: PackedVector2Array = []
		for a: int in 73:
			var d: Vector2 = Vector2.from_angle(TAU * a / 72.0)
			var reach: float = k * 25.0 * (1.0 + 0.6 * hill.get_noise_2d(d.x * 2.2 + k * 0.25, d.y * 2.2))
			ring.append((c + d * reach * Vector2(1.45, 0.9)).clamp(f.position, f.end))
		ci.draw_polyline(ring, Color(0.95, 0.8, 0.5, 0.17), 1.3, true)
	ci.draw_rect(f, Color(0.95, 0.84, 0.6, 0.15), false, 1.0)


func _complete(vp: Node) -> void:
	var s: Array = SETS[1][1]
	layer(vp, Vector2.ZERO, func() -> void:
		ci.draw_texture_rect(soft("hud"), Rect2(0, 0, 1920, 1080), false)
		ci.draw_rect(Rect2(0, 0, 1920, 1080), Color(0.02, 0.025, 0.035, 0.84))
		var m: Vector2 = Vector2(960, 520)
		glow(m, 760, Color(0.35, 0.7, 0.85, 0.2))
		for k: int in 36:  # rays
			var d: Vector2 = Vector2.from_angle(TAU * k / 36.0)
			var side: Vector2 = d.orthogonal() * (26.0 if k % 3 == 0 else 12.0)
			ci.draw_polygon(PackedVector2Array([m, m + d * 640 + side, m + d * 640 - side]), PackedColorArray([Color(0.6, 0.9, 1.0, 0.07), Color(0.6, 0.9, 1.0, 0), Color(0.6, 0.9, 1.0, 0)]))
		say("COLLECTION COMPLETE", Vector2(960, 172), 19, Color(UiStyle.CAPTION, 0.9), false, 1)
		for side: float in [-1.0, 1.0]:
			ci.draw_polyline_colors(PackedVector2Array([Vector2(960 + side * 18, 200), Vector2(960 + side * 400, 200)]), PackedColorArray([Color(UiStyle.SELECTED_BORDER, 0.9), Color(UiStyle.SELECTED_BORDER, 0)]), 2.0, true)
		UiStyle.draw_diamond(ci, Vector2(960, 200), 9.0)
		say(s[0], Vector2(960, 272), 66, UiStyle.TITLE, true, 1)
		say("They open when nobody is looking. You looked.", Vector2(960, 314), 22, Color(0.93, 0.89, 0.8), true, 1)
		var lights: PackedColorArray = [Color(0.8, 0.88, 1.0), Color(0.3, 1.0, 0.85), Color(0.65, 0.45, 1.0), Color(0.72, 0.78, 1.0)]
		for i: int in 4:
			var c: Vector2 = Vector2(960 + (i - 1.5) * 300, 520 + absf(i - 1.5) * 26 - 26)
			glow(c, 190, Color(lights[i], 0.36))
			ci.draw_circle(c, 122, Color(0.03, 0.035, 0.05, 0.6))
			ci.draw_arc(c, 122, 0, TAU, 96, Color(UiStyle.SELECTED_BORDER, 0.6), 1.6, true)
			UiStyle.draw_diamond(ci, c + Vector2(0, -122), 7.0, UiStyle.SELECTED_BORDER)
			glow(c, 118, Color(lights[i], 0.3))
			thing(s[2][i][0], c, 178)
			say(s[2][i][1], c + Vector2(0, 162), 23, UiStyle.TEXT, true, 1)
		var random: RandomNumberGenerator = RandomNumberGenerator.new()
		random.seed = 4
		for k: int in 70:  # motes
			var p: Vector2 = Vector2(random.randf_range(260, 1660), random.randf_range(340, 760))
			glow(p, random.randf_range(4, 13), Color(0.75, 1.0, 0.92, random.randf_range(0.25, 0.8)))
		var r: Rect2 = Rect2(960 - 310, 776, 620, 98)
		plate(r, Color(0.07, 0.055, 0.04, 0.9), Color(UiStyle.SELECTED_BORDER, 0.35))
		_gifts(s[3], r.position + Vector2(34, 17))
		var b: Rect2 = Rect2(960 - 100, 904, 200, 50)
		glow(b.get_center(), 170, Color(1.0, 0.72, 0.3, 0.22))
		plate(b, Color(0.38, 0.29, 0.15), Color(UiStyle.SELECTED_BORDER, 0.85))
		say("Claim", b.get_center() + Vector2(0, 8), 24, UiStyle.TITLE, true, 1))


func _toast(vp: Node) -> void:
	var s: Array = SETS[1][1]
	layer(vp, Vector2.ZERO, func() -> void:
		ci.draw_texture_rect(pic("hud"), Rect2(0, 0, 1920, 1080), false)
		var r: Rect2 = Rect2(1920 - 24 - 400, 690, 400, 112)
		plate(r, Color(0.08, 0.06, 0.045, 0.92), Color(UiStyle.SELECTED_BORDER, 0.4), 7, 12)
		var c: Vector2 = r.position + Vector2(58, 56)
		glow(c, 62, Color(0.8, 0.88, 1.0, 0.35))
		thing("moonflower", c, 88)
		say("NEW IN THE HERBARIUM", r.position + Vector2(118, 30), 13, UiStyle.SELECTED_BORDER)
		say("Moonflower", r.position + Vector2(118, 60), 27, UiStyle.TITLE, true)
		var w: float = say("The Night Garden", r.position + Vector2(118, 89), 17, Color(0.93, 0.89, 0.8, 0.9), true)
		for i: int in 4:
			UiStyle.draw_diamond(ci, r.position + Vector2(118 + w + 20 + i * 20, 83), 7.0, UiStyle.SELECTED_BORDER if i < 3 else Color(0.1, 0.08, 0.06), Color(UiStyle.SELECTED_BORDER, 1.0 if i < 3 else 0.4)))


# ---------------------------------------------------------------- the second round: everything in the manner of the beasts' page

## page -> category, set, entry; name, line under it, words; what is counted; heading and pictures of the small slots; backdrop, its tint, the light behind, side of the picture
const HEROES: Dictionary = {
	"bear": [0, 0, 4, "Bear", "Around level 8  ·  dens and deep woods", "It stands up before it strikes. That is the only warning you will get.", "FELLED",
		"LEAVES BEHIND", ["raw_meat", "bear_hide", "animal_bone", "bear_claw"], "wolf_territory", Color(0.62, 0.64, 0.68), Color(0.75, 0.85, 1.0, 0.26), 408.0],
	"bloodroot": [1, 0, 2, "Bloodroot", "Marshes and the edges of ponds", "Its sap is red. Likes damp soil, and does not wash off your hands.", "PICKED",
		"GOES INTO", ["health_potion"], "grove", Color(0.5, 0.56, 0.42), Color(0.95, 1.0, 0.65, 0.24), 372.0],
	"ring": [2, 0, 0, "Ring of Vitality", "A rare find", "Warm, like something alive. Nobody remembers whose hand it left.", "FOUND",
		"WHERE IT HIDES", ["giant_bear", "bandit_chest", "ancient_chest"], "forest_cave", Color(0.62, 0.42, 0.27), Color(1.0, 0.62, 0.3, 0.42), 350.0],
	"cave": [3, 0, 1, "Forest Cave", "Around level 7  ·  east of the homestead", "The miners left in a hurry. The lamp by the gate still burns.", "DISCOVERED",
		"WAITING INSIDE", ["giant_spider", "wooden_chest"], "", Color.WHITE, Color.WHITE, 0.0],
	"stag": [0, 4, 3, "Not found yet", "Anywhere, and never for long", "Hunters speak of a light between the trees. Then the light is gone.", "FELLED",
		"LEAVES BEHIND", ["", ""], "wolf_territory", Color(0.3, 0.42, 0.46), Color(0.62, 1.0, 0.93, 0.62), 372.0],
}


## The great picture of a page, on the right of its panel; words go over the dark left side.
func _hero(r: Rect2, h: Array, known: bool, id: String) -> void:
	var inner: Rect2 = r.grow(-1)
	ci.draw_rect(inner, Color(0.05, 0.04, 0.03))
	if h[12] == 0.0:
		photo(id, Rect2(inner.position + Vector2(inner.size.x - 640, 0), Vector2(640, inner.size.y)), Color(1.08, 1.02, 0.92))
		side_shade(Rect2(inner.position + Vector2(inner.size.x - 641, 0), Vector2(330, inner.size.y)), Color(0.05, 0.04, 0.03, 1.0), Color(0.05, 0.04, 0.03, 0.0))
	else:
		ci.draw_texture_rect_region(soft(h[9]), inner, Rect2(0, 60, 960, 406), h[10])
		side_shade(Rect2(inner.position, Vector2(inner.size.x * 0.62, inner.size.y)), Color(0.05, 0.04, 0.03, 0.96), Color(0.05, 0.04, 0.03, 0.0))
	shade(Rect2(inner.position + Vector2(0, 260), Vector2(inner.size.x, inner.size.y - 260)), Color(0.04, 0.03, 0.02, 0), Color(0.04, 0.03, 0.02, 0.75))
	if h[12] == 0.0:
		return
	var c: Vector2 = r.position + Vector2(r.size.x - 262, 196)
	glow(c + Vector2(10, -20), 300, h[11])
	ci.draw_set_transform(c + Vector2(0, h[12] * 0.37), 0.0, Vector2(1.0, 0.16))
	glow(Vector2.ZERO, h[12] * 0.6, Color(0, 0, 0, 1.0))
	ci.draw_set_transform(Vector2.ZERO)
	thing(id, c, h[12], known, Color(0.015, 0.03, 0.03, 0.96))


## The same in a window of its own, so that no light spills over the edge.
func _hero_layer(page: Control, r: Rect2, h: Array, known: bool, id: String) -> void:
	layer(page, Vector2.ZERO, func() -> void: plate(r, Color(0.05, 0.04, 0.03), UiStyle.EDGE, 3, 8))
	var view: Control = layer(page, r.position, func() -> void: _hero(Rect2(Vector2.ZERO, r.size), h, known, id))
	view.size = r.size
	view.clip_contents = true


## The cards of a set under the great picture.
func _cards(s: Array, on: int, from: Vector2, width: float, places: bool, tall: float = 168.0) -> void:
	var n: int = (s[2] as Array).size()
	var w: float = (width - (n - 1) * 12) / n
	for i: int in n:
		var e: Array = s[2][i]
		var known: bool = e[2] > 0
		var t: Rect2 = Rect2(from.x + i * (w + 12), from.y, w, tall)
		var mid: float = t.position.x + w * 0.5
		plate(t, Color(0.2, 0.165, 0.12, 0.75) if known else Color(0.13, 0.11, 0.085, 0.75), Color(UiStyle.SELECTED_BORDER, 0.95 if i == on else 0.25 if known else 0.1))
		if places:
			var f: Rect2 = Rect2(t.position + Vector2(8, 8), Vector2(w - 16, 104))
			if known:
				photo(e[0], f, Color(1.35, 1.28, 1.12) if i > 1 else Color.WHITE)
				ci.draw_rect(f, Color(0.95, 0.84, 0.6, 0.25), false, 1.0)
			else:
				_fog(f, i)
				say("?", f.get_center() + Vector2(0, 14), 40, Color(UiStyle.CAPTION, 0.6), true, 1)
		else:
			glow(t.position + Vector2(w * 0.5, 62), 78, Color(0.95, 0.85, 0.65, 0.2 if known else 0.16))
			thing(e[0], t.position + Vector2(w * 0.5, 66), 112, known)
			if not known:
				say("?", t.position + Vector2(w * 0.5, 80), 38, Color(UiStyle.CAPTION, 0.75), true, 1)
		var words: String = e[1] if known else "Not found yet"
		var fs: int = 17 if places else 18
		while font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > w - 18:
			fs -= 1
		say(words, Vector2(mid, t.position.y + 142), fs, UiStyle.TITLE if i == on else UiStyle.TEXT if known else UiStyle.TEXT_DIM, true, 1)
		if e[2] >= e[3]:
			seal(t.position + Vector2(w - 18, 18), 9)
		bar(Rect2(t.position + Vector2(20, 154), Vector2(w - 40, 5)), float(e[2]) / e[3])


func _slots(ids: Array, at: Vector2) -> void:
	for i: int in ids.size():
		var r: Rect2 = Rect2(at + Vector2(i * 66, 0), Vector2(58, 58))
		plate(r, UiStyle.SLOT_FULL_BG if ids[i] != "" else Color(0.06, 0.05, 0.04, 0.7), UiStyle.SLOT_FULL_BORDER if ids[i] != "" else Color(1, 1, 1, 0.09))
		if ids[i] == "":
			say("?", r.get_center() + Vector2(0, 10), 26, Color(UiStyle.CAPTION, 0.45), true, 1)
		else:
			glow(r.get_center(), 28, Color(1.0, 0.9, 0.7, 0.3))
			thing(ids[i], r.get_center(), 48)


func _b_page(vp: Node, page_id: String) -> void:
	var h: Array = HEROES[page_id]
	var s: Array = SETS[h[0]][h[1]]
	var e: Array = s[2][h[2]]
	var page: Control = book(vp)
	layer(page, Vector2.ZERO, func() -> void:
		_left(h[0], h[1])
		_title(s)
		_reward(s))
	_hero_layer(page, Rect2(RX, 126, RW, 384), h, e[2] > 0, e[0])
	layer(page, Vector2.ZERO, func() -> void:
		var x: float = RX + 28
		say(h[3], Vector2(x, 184), 42, UiStyle.TITLE if e[2] > 0 else UiStyle.TEXT_DIM, true)
		say(h[4], Vector2(x, 212), 15, UiStyle.TEXT_DIM)
		para(h[5], Vector2(x, 248), 330, 19, Color(0.93, 0.89, 0.8))
		say(h[6], Vector2(x, 344), 13, UiStyle.TEXT_DIM)
		if e[2] >= e[3]:
			seal(Vector2(x + 290, 338), 9)
			if e[3] > 1:
				say("%d of %d" % [e[2], e[3]], Vector2(x + 270, 344), 16, UiStyle.TEXT, false, 2)
		else:
			say("%d of %d" % [e[2], e[3]], Vector2(x + 300, 344), 16, UiStyle.TEXT, false, 2)
		bar(Rect2(x, 354, 300, 8), float(e[2]) / e[3])
		say(h[7], Vector2(x, 400), 13, UiStyle.TEXT_DIM)
		_slots(h[8], Vector2(x, 412))
		_cards(s, h[2], Vector2(RX, 524), RW, h[0] == 3))


func _b_overview(vp: Node) -> void:
	var page: Control = book(vp)
	layer(page, Vector2.ZERO, func() -> void:
		_head()
		var all: Vector2i = totals(0) + totals(1) + totals(2) + totals(3)
		var c: Vector2 = Vector2(PAD + LEFT * 0.5, 268)
		glow(c, 170, Color(1.0, 0.7, 0.3, 0.16))
		ci.draw_arc(c, 92, 0, TAU, 96, Color(0, 0, 0, 0.45), 9.0, true)
		ci.draw_arc(c, 92, -PI / 2, -PI / 2 + TAU * all.x / all.y, 96, UiStyle.SELECTED_BORDER, 5.0, true)
		for i: int in 24:
			var d: Vector2 = Vector2.from_angle(TAU * i / 24)
			ci.draw_line(c + d * 78, c + d * (72 if i % 6 == 0 else 75), UiStyle.TICK, 1.5, true)
		say(str(all.x), c + Vector2(0, 14), 60, UiStyle.TITLE, true, 1)
		say("of %d found" % all.y, c + Vector2(0, 40), 16, UiStyle.TEXT_DIM, false, 1)
		say("ALMOST WHOLE", Vector2(PAD, 422), 13, UiStyle.TEXT_DIM)
		var near: Array = [SETS[0][0], SETS[1][0], SETS[2][0], SETS[2][2]]
		for i: int in 4:
			_row(near[i], Rect2(PAD, 434 + i * 91, LEFT, 84), i == 0, false))
	layer(page, Vector2.ZERO, func() -> void:
		say("Collections", Vector2(RX, 74), 38, UiStyle.TITLE, true)
		say("Everything the Wildwood has shown you so far.", Vector2(RX, 104), 18, Color(0.93, 0.89, 0.8, 0.85), true)
		say("1 of 17 sets whole", Vector2(RX + RW, 104), 16, UiStyle.TEXT_DIM, false, 2)
		var s: Array = SETS[0][0]
		_hero(Rect2(RX, 126, RW, 300), ["", "", "", "", "", "", "", "", [], "wolf_territory", Color(0.62, 0.64, 0.68), Color(0.75, 0.85, 1.0, 0.0), 1.0], true, "bear")
		var c: Vector2 = Vector2(RX + RW - 230, 276)
		glow(c + Vector2(10, -20), 240, Color(0.75, 0.85, 1.0, 0.28))
		thing("bear", c + Vector2(0, 8), 310)
		var x: float = RX + 28
		say("CLOSEST TO WHOLE", Vector2(x, 164), 13, UiStyle.SELECTED_BORDER)
		say(s[0], Vector2(x, 208), 42, UiStyle.TITLE, true)
		say("Only the bear is missing: two more to fell.", Vector2(x, 238), 19, Color(0.93, 0.89, 0.8), true)
		for i: int in 5:
			var e: Array = s[2][i]
			var r: Rect2 = Rect2(x + i * 74, 262, 66, 66)
			plate(r, Color(0.2, 0.165, 0.12, 0.85), Color(UiStyle.SELECTED_BORDER, 0.45 if i < 4 else 0.15))
			thing(e[0], r.get_center(), 54)
			if i < 4:
				seal(r.position + Vector2(62, 5), 7)
		say("BEARS FELLED", Vector2(x, 372), 13, UiStyle.TEXT_DIM)
		say("3 of 5", Vector2(x + 362, 372), 16, UiStyle.TEXT, false, 2)
		bar(Rect2(x, 382, 362, 8), 0.6)
		var w: float = (RW - 36) / 4.0
		for i: int in 4:
			_b_kind(i, Rect2(RX + i * (w + 12), 440, w, 252))
		var ready: Array = SETS[1][1]
		var r: Rect2 = Rect2(RX, H - 134, RW, 98)
		plate(r, Color(0.16, 0.115, 0.05, 0.55), Color(UiStyle.SELECTED_BORDER, 0.5))
		seal(r.position + Vector2(40, 49), 15)
		say("READY TO CLAIM", r.position + Vector2(74, 40), 13, UiStyle.TEXT_DIM)
		say(ready[0], r.position + Vector2(74, 68), 25, UiStyle.TITLE, true)
		for i: int in 4:
			var q: Rect2 = Rect2(r.position + Vector2(334 + i * 74, 16), Vector2(66, 66))
			plate(q, Color(0.2, 0.165, 0.12, 0.85), Color(UiStyle.SELECTED_BORDER, 0.35))
			thing(ready[2][i][0], q.get_center(), 54)
		_claim(Rect2(r.end - Vector2(170, 73), Vector2(148, 48))))


func _claim(b: Rect2) -> void:
	glow(b.get_center(), 110, Color(1.0, 0.72, 0.3, 0.22))
	plate(b, Color(0.38, 0.29, 0.15), Color(UiStyle.SELECTED_BORDER, 0.85))
	say("Claim", b.get_center() + Vector2(0, 8), 23, UiStyle.TITLE, true, 1)


## One of the four kinds, on a tall card.
func _b_kind(i: int, r: Rect2) -> void:
	plate(r, Color(0.06, 0.05, 0.04), Color(UiStyle.SELECTED_BORDER, 0.25), 7, 6)
	var f: Rect2 = Rect2(r.position + Vector2(1, 1), Vector2(r.size.x - 2, 176))
	var c: Vector2 = f.get_center() + Vector2(0, 2)
	if i == 3:
		photo("giant", f)
	else:
		ci.draw_texture_rect_region(soft(["wolf_territory", "grove", "forest_cave"][i]), f, Rect2(300, 60, 440, 356), [Color(0.55, 0.57, 0.62), Color(0.5, 0.56, 0.42), Color(0.62, 0.42, 0.27)][i])
		glow(c, 130, [Color(0.75, 0.85, 1.0, 0.26), Color(0.95, 1.0, 0.65, 0.24), Color(1.0, 0.62, 0.3, 0.42)][i])
		thing(["alpha_wolf", "white_blossom", "forest_amulet"][i], c, 164)
	shade(Rect2(f.position + Vector2(0, 96), Vector2(f.size.x, 80)), Color(0.06, 0.05, 0.04, 0), Color(0.06, 0.05, 0.04, 1))
	var t: Vector2i = totals(i)
	say(CATEGORIES[i][0], Vector2(r.get_center().x, r.position.y + 200), 23, UiStyle.TITLE, true, 1)
	say("%d of %d" % [t.x, t.y], Vector2(r.get_center().x, r.position.y + 222), 15, UiStyle.TEXT_DIM, false, 1)
	bar(Rect2(r.position + Vector2(20, 234), Vector2(r.size.x - 40, 5)), float(t.x) / t.y)


func _b_complete(vp: Node) -> void:
	var s: Array = SETS[1][1]
	layer(vp, Vector2.ZERO, func() -> void:
		ci.draw_texture_rect(pic("hud"), Rect2(0, 0, 1920, 1080), false)
		ci.draw_rect(Rect2(0, 0, 1920, 1080), Color(0.02, 0.02, 0.02, 0.8))
		glow(Vector2(960, 480), 900, Color(0.3, 0.75, 0.8, 0.16)))
	var panel: WoodPanel = WoodPanel.make(0)
	panel.position = Vector2(440, 100)
	panel.custom_minimum_size = Vector2(1040, 880)
	panel.size = panel.custom_minimum_size
	vp.add_child(panel)
	layer(vp, panel.position, func() -> void:
		var w: float = 1040.0 - PAD * 2
		say("COLLECTION COMPLETE", Vector2(520, 52), 15, UiStyle.SELECTED_BORDER, false, 1)
		rule(Vector2(PAD + 160, 70), w - 320)
		say(s[0], Vector2(520, 126), 52, UiStyle.TITLE, true, 1)
		say("They open when nobody is looking. You looked.", Vector2(520, 158), 19, Color(0.93, 0.89, 0.8), true, 1)
		var r: Rect2 = Rect2(PAD, 182, w, 366)
		plate(r, Color(0.03, 0.04, 0.05), UiStyle.EDGE, 7, 8)
		var inner: Rect2 = r.grow(-1)
		ci.draw_texture_rect_region(soft("giant"), inner, Rect2(0, 60, 960, 363), Color(0.42, 0.5, 0.72))
		shade(Rect2(inner.position + Vector2(0, 190), Vector2(inner.size.x, inner.size.y - 190)), Color(0.02, 0.025, 0.035, 0), Color(0.02, 0.025, 0.035, 0.9))
		var spots: PackedVector2Array = [Vector2(166, 236), Vector2(832, 232), Vector2(620, 236), Vector2(376, 200)]
		var sides: PackedFloat32Array = [250, 250, 220, 310]
		var order: PackedInt32Array = [2, 3, 0, 1]
		var lights: PackedColorArray = [Color(0.8, 0.88, 1.0), Color(0.3, 1.0, 0.85), Color(0.65, 0.45, 1.0), Color(0.72, 0.78, 1.0)]
		for k: int in 4:
			var i: int = order[k]
			var c: Vector2 = r.position + spots[k]
			glow(c, sides[k] * 0.72, Color(lights[i], 0.4))
			ci.draw_set_transform(c + Vector2(0, sides[k] * 0.36), 0.0, Vector2(1.0, 0.16))
			glow(Vector2.ZERO, sides[k] * 0.55, Color(0, 0, 0, 0.9))
			ci.draw_set_transform(Vector2.ZERO)
			thing(s[2][i][0], c, sides[k])
		var random: RandomNumberGenerator = RandomNumberGenerator.new()
		random.seed = 9
		for k: int in 46:
			glow(r.position + Vector2(random.randf_range(14, w - 14), random.randf_range(14, 350)), random.randf_range(4, 11), Color(0.75, 1.0, 0.92, random.randf_range(0.25, 0.8)))
		_cards(s, -1, Vector2(PAD, 562), w, false)
		var b: Rect2 = Rect2(PAD, 744, w, 98)
		plate(b, Color(0.16, 0.115, 0.05, 0.55), Color(UiStyle.SELECTED_BORDER, 0.5))
		say("YOURS", b.position + Vector2(24, 54), 13, UiStyle.TEXT_DIM)
		_gifts(s[3], b.position + Vector2(96, 17))
		_claim(Rect2(b.end - Vector2(176, 73), Vector2(152, 48))))


func _b_toast(vp: Node) -> void:
	var s: Array = SETS[1][1]
	layer(vp, Vector2.ZERO, func() -> void:
		ci.draw_texture_rect(pic("hud"), Rect2(0, 0, 1920, 1080), false)
		var r: Rect2 = Rect2(1920 - 24 - 440, 660, 440, 150)
		plate(r, Color(0.05, 0.045, 0.04, 0.97), Color(UiStyle.SELECTED_BORDER, 0.45), 7, 14)
		var inner: Rect2 = r.grow(-1)
		ci.draw_texture_rect_region(soft("grove"), inner, Rect2(0, 60, 960, 324), Color(0.36, 0.42, 0.46))
		side_shade(Rect2(inner.position, Vector2(330, inner.size.y)), Color(0.05, 0.04, 0.03, 0.97), Color(0.05, 0.04, 0.03, 0.0))
		var c: Vector2 = r.position + Vector2(352, 72)
		glow(c, 100, Color(0.8, 0.9, 1.0, 0.42))
		thing("moonflower", c, 142)
		var x: Vector2 = r.position + Vector2(22, 0)
		say("NEW IN THE HERBARIUM", x + Vector2(0, 32), 13, UiStyle.SELECTED_BORDER)
		say("Moonflower", x + Vector2(0, 70), 32, UiStyle.TITLE, true)
		say(s[0], x + Vector2(0, 100), 18, Color(0.93, 0.89, 0.8), true)
		for i: int in 4:
			UiStyle.draw_diamond(ci, x + Vector2(8 + i * 24, 124), 8.0, UiStyle.SELECTED_BORDER if i < 3 else Color(0.1, 0.08, 0.06), Color(UiStyle.SELECTED_BORDER, 1.0 if i < 3 else 0.4)))
