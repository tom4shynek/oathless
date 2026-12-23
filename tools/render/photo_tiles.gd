extends SceneTree
## Puts finished pictures together into one sheet (no window needed), all equally tall, row after row:
##   godot --headless --path . --script res://tools/render/photo_tiles.gd -- --out=/abs/sheet.jpg --cols=2 --width=800 /abs/a.jpg /abs/b.jpg ...
## width = of the first picture, cols = how many such fit in a row (wider ones take more room).

const GAP: int = 8


func _init() -> void:
	var out: String = ""
	var cols: int = 2
	var width: int = 800
	var tall: int = 0
	var images: Array[Image] = []
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			out = a.trim_prefix("--out=")
		elif a.begins_with("--cols="):
			cols = a.trim_prefix("--cols=").to_int()
		elif a.begins_with("--width="):
			width = a.trim_prefix("--width=").to_int()
		else:
			var im: Image = Image.load_from_file(a) if FileAccess.file_exists(a) else null
			if im == null:
				print("Missing: ", a)
				continue
			im.convert(Image.FORMAT_RGB8)
			if tall == 0:
				tall = roundi(im.get_height() * width / float(im.get_width()))
			im.resize(roundi(im.get_width() * tall / float(im.get_height())), tall, Image.INTERPOLATE_LANCZOS)
			images.append(im)
	var wide: int = cols * (width + GAP) + GAP
	var spots: Array[Vector2i] = []
	var at: Vector2i = Vector2i(GAP, GAP)
	for im: Image in images:
		if at.x > GAP and at.x + im.get_width() > wide:
			at = Vector2i(GAP, at.y + tall + GAP)
		spots.append(at)
		at.x += im.get_width() + GAP
	var sheet: Image = Image.create(wide, at.y + tall + GAP, false, Image.FORMAT_RGB8)
	sheet.fill(Color("#0b1112"))
	for i: int in images.size():
		sheet.blit_rect(images[i], Rect2i(Vector2i.ZERO, images[i].get_size()), spots[i])
	sheet.save_jpg(out, 0.9)
	print(out, " ", sheet.get_size())
	quit()
