extends Node
## Ilerleme kaydi: acilan bolum, ucak seviyeleri/XP, en yuksek puan, secili ucak. Yalnizca yerel dosyaya yazar (user://save.json).

const PATH := "user://save.json"
const XP_STEP := [0, 100, 260, 480, 800]      # 1..5 seviye icin gereken toplam XP

var cleared_level := 0          # en yuksek bitirilen bolum (0 = hic)
var hi_score := 0
var selected := "spitfire"
var aircraft_xp := {}           # id -> xp
var path_override := ""         # testlerde baska dosya

func _ready() -> void:
	load_data()

func _path() -> String:
	return path_override if path_override != "" else PATH

func load_data() -> void:
	var p := _path()
	if not FileAccess.file_exists(p):
		return
	var f := FileAccess.open(p, FileAccess.READ)
	if f == null:
		return
	var d: Variant = JSON.parse_string(f.get_as_text())
	if typeof(d) != TYPE_DICTIONARY:
		return
	cleared_level = int(d.get("cleared_level", 0))
	hi_score = int(d.get("hi_score", 0))
	selected = str(d.get("selected", "spitfire"))
	var ax: Variant = d.get("aircraft_xp", {})
	aircraft_xp = ax if typeof(ax) == TYPE_DICTIONARY else {}

func save_data() -> void:
	var f := FileAccess.open(_path(), FileAccess.WRITE)
	if f == null:
		return
	f.store_string(JSON.stringify({"cleared_level": cleared_level, "hi_score": hi_score, "selected": selected, "aircraft_xp": aircraft_xp}))

func reset_all() -> void:
	cleared_level = 0
	hi_score = 0
	selected = "spitfire"
	aircraft_xp = {}
	save_data()

func is_unlocked(a: Dictionary) -> bool:
	return int(a.get("unlock", 0)) <= cleared_level

func xp_of(id: String) -> int:
	return int(aircraft_xp.get(id, 0))

func level_of(id: String) -> int:
	var xp := xp_of(id)
	var lv := 1
	for i in range(XP_STEP.size()):
		if xp >= XP_STEP[i]:
			lv = i + 1
	return lv

func add_xp(id: String, amount: int) -> int:
	var before := level_of(id)
	aircraft_xp[id] = xp_of(id) + amount
	return level_of(id) - before
