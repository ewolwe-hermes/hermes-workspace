extends Node
## Ilerleme kaydi: acilan bolum, ucak seviyeleri/XP, en yuksek puan, secili ucak. Yalnizca yerel dosyaya yazar (user://save.json).

const PATH := "user://save.json"
const MAX_LEVEL := 6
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
	var js := JSON.new()                  # parse_string bozuk dosyada motor ERROR'u basar; burada sessiz
	if js.parse(f.get_as_text()) != OK:
		return
	var d: Variant = js.data
	if typeof(d) != TYPE_DICTIONARY:
		return
	var dd: Dictionary = d
	cleared_level = clampi(_int(dd.get("cleared_level", 0)), 0, MAX_LEVEL)
	hi_score = maxi(0, _int(dd.get("hi_score", 0)))
	var sel: Variant = dd.get("selected", "spitfire")
	selected = sel if sel is String and not Data.aircraft_by_id(sel).is_empty() else "spitfire"
	aircraft_xp = {}
	var ax: Variant = dd.get("aircraft_xp", {})
	if typeof(ax) == TYPE_DICTIONARY:
		for k in ax:
			if Data.aircraft_by_id(str(k)).is_empty():
				continue
			aircraft_xp[str(k)] = maxi(0, _int(ax[k]))

## Bozuk kayitta (dizi, metin, NaN...) tur hatasi olmasin.
func _int(v: Variant) -> int:
	if v is int:
		return v
	if v is float:
		return int(v) if is_finite(v) and absf(v) < 9.0e15 else 0
	if v is String and (v as String).is_valid_int():
		return (v as String).to_int()
	return 0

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
