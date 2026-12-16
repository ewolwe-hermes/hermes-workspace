class_name Data
extends RefCounted
## data/*.json okuyucu ve assets/*.png onbellegi.

static var _cache := {}
static var _tex := {}

static func load_json(name: String) -> Variant:
	if _cache.has(name):
		return _cache[name]
	var f := FileAccess.open("res://data/%s.json" % name, FileAccess.READ)
	if f == null:
		push_error("veri yok: " + name)
		return null
	var v: Variant = JSON.parse_string(f.get_as_text())
	_cache[name] = v
	return v

static func aircraft() -> Array:
	return load_json("aircraft")

static func aircraft_by_id(id: String) -> Dictionary:
	for a in aircraft():
		if a["id"] == id:
			return a
	return aircraft()[0]

static func weapons() -> Dictionary:
	var out := {}
	for w in load_json("weapons"):
		out[w["id"]] = w
	return out

static func weapon_ids() -> Array:
	var out := []
	for w in load_json("weapons"):
		out.append(w["id"])
	return out

static func enemies() -> Dictionary:
	var out := {}
	for e in load_json("enemies"):
		out[e["id"]] = e
	return out

static func levels() -> Array:
	return load_json("levels")

static func scoring() -> Dictionary:
	return load_json("scoring")

static func tex(name: String) -> Texture2D:
	if _tex.has(name):
		return _tex[name]
	var path := "res://assets/%s.png" % name
	var t: Texture2D = null
	if ResourceLoader.exists(path):
		t = load(path)
	_tex[name] = t
	return t
