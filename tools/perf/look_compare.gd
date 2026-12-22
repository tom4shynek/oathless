extends SceneTree
## Compares two folders of world_look.gd pixel by pixel and fingerprint by fingerprint:
##   godot --headless --path . --script res://tools/perf/look_compare.gd -- --a=/abs/before --b=/abs/after


func _initialize() -> void:
	var a: String = ""
	var b: String = ""
	for s: String in OS.get_cmdline_user_args():
		if s.begins_with("--a="):
			a = s.substr(4)
		if s.begins_with("--b="):
			b = s.substr(4)
	var same: int = 0
	var worst: int = 0
	var files: int = 0
	for f: String in DirAccess.get_files_at(a):
		if not f.ends_with(".png"):
			continue
		files += 1
		if not FileAccess.file_exists(b.path_join(f)):
			print("MISSING ", f)
			continue
		var x: PackedByteArray = _bytes(a.path_join(f))
		var y: PackedByteArray = _bytes(b.path_join(f))
		if x == y:
			same += 1
			continue
		if x.size() != y.size():
			print("SIZE ", f)
			continue
		var n: int = 0
		var big: int = 0
		var top: int = 0
		var sum: int = 0
		for i: int in range(0, x.size(), 3):
			var d: int = maxi(absi(x[i] - y[i]), maxi(absi(x[i + 1] - y[i + 1]), absi(x[i + 2] - y[i + 2])))
			if d > 0:
				n += 1
				sum += d
				top = maxi(top, d)
				if d > 8:
					big += 1
		worst = maxi(worst, top)
		print("%-28s %.4f %% of pixels differ, by %.2f on average, %d at most, %d by more than 8/255" % [f, 300.0 * n / x.size(), float(sum) / n, top, big])
	print("%d of %d pictures identical, greatest difference %d/255" % [same, files, worst])
	if FileAccess.file_exists(a.path_join("data.txt")) and FileAccess.file_exists(b.path_join("data.txt")):
		var la: PackedStringArray = FileAccess.get_file_as_string(a.path_join("data.txt")).split("\n")
		var lb: PackedStringArray = FileAccess.get_file_as_string(b.path_join("data.txt")).split("\n")
		var off: int = 0
		for l: String in la:
			if not lb.has(l):
				off += 1
				print("DATA DIFFERS ", l.left(70))
		print("%d of %d fingerprints the same" % [la.size() - off, la.size()])
	quit()


func _bytes(path: String) -> PackedByteArray:
	var img: Image = Image.load_from_file(path)
	img.convert(Image.FORMAT_RGB8)
	return img.get_data()
