class_name Game
extends Node2D
## Oyun cekirdegi: bir bolumun simulasyonu + cizimi. step() 60 Hz sabit adimdir (testler dogrudan cagirir).
## Dunya 480x270 mantiksal birim, ekrana x2 olcekli cizilir (960x540).

signal level_cleared(info: Dictionary)
signal game_over(info: Dictionary)
signal pause_requested

const W := 480.0
const H := 270.0
const Z := 2.0
const ZC := Vector2(480.0, 270.0)       # ekran merkezi (yakinlastirma merkezi)
const TERRAIN := ["farm", "desert", "ocean", "arctic", "lava", "city"]
const DIFF_HP := [0.8, 1.0, 1.25]
const DIFF_FIRE := [1.3, 1.0, 0.8]
const DIFF_DMG := [0.7, 1.0, 1.3]
const FX_MAX := 300                      # efekt parcacigi ust siniri
const PLANE_K := 0.33                    # oyuncu ucagi sprite olcegi (64 px -> ~23 dunya = 46 ekran px)
const ENEMY_K := 0.36                    # dusman ucak
const BOSS_K := 0.64
const GROUND_K := 0.38
const CLEAR_CENTER := 80                 # patron patlamasi bitti, ortaya gelis baslar
const CLEAR_LAUNCH := 130                # hizlanip yukari kalkis baslar
const CLEAR_END := 250                   # level_cleared sinyali

var air := {}
var air_level := 1
var level_idx := 0
var lv := {}
var weapons := {}
var edefs := {}
var sco := {}

var t := 0
var scroll := 0.0
var p := {}
var bullets := []
var ebullets := []
var enemies := []
var pickups := []
var fx := []
var floaters := []
var events := []
var ev_i := 0
var score := 0
var combo := 1.0
var combo_t := 0
var kills := 0
var air_kills := 0
var ground_kills := 0
var boss_kills := 0
var hit_taken := false
var continues := 3
var next_life := 0
var boss: Dictionary = {}
var state := "play"          # play | clear | over
var state_t := 0
var shake := 0.0
var flash := 0.0
var banner := ""
var banner_t := 0
var warned := false
var warn_t := 0              # uyari basladiktan beri gecen adim
var boss_t := 0              # patronun ortaya cikacagi adim
var smul := 1.0              # zemin kayma hizi carpani
var zk := 1.0                # kamera yakinlastirma
var flame_k := 0.0           # motor alevi uzamasi (gecis sahnesi)
var launch_v := 0.0
var test_mode := false
var test_vec := Vector2.ZERO
var test_fire := false
var test_bomb := false
var stats := {"shots": 0, "hits": 0, "kills": 0, "bombs": 0, "pickups": 0, "deaths": 0, "max_enemies": 0, "max_ebullets": 0}
var rng := RandomNumberGenerator.new()
var frng := RandomNumberGenerator.new()   # yalniz gorsel efektler (simulasyon rastgeleligini bozmaz)
var _bomb_ready_said := false
var _prev_bomb := false
var _prev_pause := false
var _tw_cache := {}

# ---------------- ucak atis tablosu ----------------
static var _shots := {}

## [dx, aci(derece), agirlik, güdümlü(0/1), her n voleyde bir, stil-ezme]
static func _b(dx: float, ang := 0.0, m := 1.0, hm := 0, n := 1, sty := "") -> Array:
	return [dx, ang, m, hm, n, sty]

static func _mk(w: String, sty: String, col: Color, glow: Color, ln: float, wd: float, tr: float, mz: Color, mzs: float, spd: float, cd: float, pw: float, pit: float, pat: Array) -> Dictionary:
	return {"w": w, "sty": sty, "col": col, "glow": glow, "len": ln, "wd": wd, "tr": tr, "mz": mz, "mzs": mzs, "spd": spd, "cd": cd, "pw": pw, "pit": pit, "pat": pat}

static func shots() -> Dictionary:
	if not _shots.is_empty():
		return _shots
	var s := {}
	# spitfire: hizli ince cift namlu
	s["spitfire"] = _mk("twin", "tracer", Color(1, 0.96, 0.7), Color(1, 0.72, 0.25), 9, 1.1, 8, Color(1, 0.9, 0.5), 3.0, 1.2, 0.9, 1.0, 1.15, [
		[_b(-3), _b(3)],
		[_b(-6), _b(-2), _b(2), _b(6)],
		[_b(-8), _b(-5), _b(-2), _b(2), _b(5), _b(8)]])
	# bf109: tek merkez top + iki kanat mermisi
	s["bf109"] = _mk("twin", "orb", Color(1, 0.93, 0.55), Color(1, 0.5, 0.12), 0, 2.0, 6, Color(1, 0.7, 0.3), 3.5, 1.0, 1.0, 1.0, 0.9, [
		[_b(0, 0, 2.4), _b(-7, 0, 0.8), _b(7, 0, 0.8)],
		[_b(0, 0, 2.8), _b(-6, 0, 0.8), _b(-10, 0, 0.8), _b(6, 0, 0.8), _b(10, 0, 0.8)],
		[_b(-2, 0, 2.0), _b(2, 0, 2.0), _b(-7, -2, 0.8), _b(-11, -4, 0.8), _b(7, 2, 0.8), _b(11, 4, 0.8)]])
	# p51: alti hafif kanat makinelisi yelpazesi
	s["p51"] = _mk("spread", "tracer", Color(0.9, 1, 0.85), Color(0.4, 1, 0.5), 6, 1.0, 6, Color(0.8, 1, 0.6), 2.6, 1.1, 0.8, 1.0, 1.0, [
		[_b(-6, -9), _b(-3, -3), _b(3, 3), _b(6, 9)],
		[_b(-8, -15), _b(-6, -9), _b(-3, -3), _b(3, 3), _b(6, 9), _b(8, 15)],
		[_b(-9, -21), _b(-7, -15), _b(-5, -9), _b(-2, -3), _b(2, 3), _b(5, 9), _b(7, 15), _b(9, 21)]])
	# zero: hizli kucuk 20mm cift
	s["zero"] = _mk("twin", "orb", Color(0.8, 1, 0.9), Color(0.3, 0.9, 0.7), 0, 1.5, 7, Color(0.6, 1, 0.8), 2.4, 1.3, 0.75, 1.0, 1.25, [
		[_b(-4), _b(4)],
		[_b(-8), _b(-3), _b(3), _b(8)],
		[_b(-9, -1.5), _b(-5), _b(-1), _b(1), _b(5), _b(9, 1.5)]])
	# mosquito: agir top + roket paketi
	s["mosquito"] = _mk("missile", "orb", Color(1, 0.85, 0.4), Color(1, 0.4, 0.1), 0, 2.6, 6, Color(1, 0.6, 0.2), 4.0, 1.0, 0.8, 1.0, 0.8, [
		[_b(-4, 0, 1.4), _b(4, 0, 1.4), _b(0, 0, 3.0, 0, 3, "missile")],
		[_b(-4, 0, 1.4), _b(4, 0, 1.4), _b(-10, 0, 2.0, 0, 2, "missile"), _b(10, 0, 2.0, 0, 2, "missile")],
		[_b(-3, 0, 1.4), _b(3, 0, 1.4), _b(-8, -2, 2.0, 0, 2, "missile"), _b(8, 2, 2.0, 0, 2, "missile"), _b(-12, -4, 1.5, 0, 2, "missile"), _b(12, 4, 1.5, 0, 2, "missile")]])
	# f86: dort 12.7 sik atis
	s["f86"] = _mk("missile", "tracer", Color(1, 1, 0.85), Color(1, 0.85, 0.3), 7, 1.0, 6, Color(1, 0.95, 0.6), 2.8, 1.25, 0.25, 1.0, 1.1, [
		[_b(-5), _b(-2), _b(2), _b(5)],
		[_b(-7), _b(-4), _b(-1.5), _b(1.5), _b(4), _b(7)],
		[_b(-9), _b(-6), _b(-3), _b(0), _b(3), _b(6), _b(9)]])
	# f16: vulcan hizli seri + yan fuzeler
	s["f16"] = _mk("laser", "tracer", Color(1, 0.98, 0.8), Color(1, 0.55, 0.15), 11, 1.3, 11, Color(1, 0.85, 0.4), 3.2, 1.45, 0.7, 1.0, 1.35, [
		[_b(0)],
		[_b(-2.5), _b(2.5), _b(-10, 0, 3, 0, 6, "missile"), _b(10, 0, 3, 0, 6, "missile")],
		[_b(-4), _b(0), _b(4), _b(-10, -3, 3, 0, 5, "missile"), _b(10, 3, 3, 0, 5, "missile")]])
	# mig29: cift agir top
	s["mig29"] = _mk("twin", "orb", Color(0.85, 0.92, 1), Color(0.35, 0.55, 1), 0, 3.0, 8, Color(0.6, 0.8, 1), 4.2, 1.0, 1.35, 1.0, 0.7, [
		[_b(-6), _b(6)],
		[_b(-6), _b(6), _b(-12, -4), _b(12, 4)],
		[_b(-5), _b(5), _b(-10, -3), _b(10, 3), _b(-15, -7), _b(15, 7)]])
	# gripen: kucuk gudumlu fuzeler
	s["gripen"] = _mk("spread", "missile", Color(0.9, 0.95, 1), Color(0.5, 0.9, 1), 7, 1.6, 10, Color(0.6, 0.95, 1), 3.0, 0.9, 1.4, 1.0, 0.95, [
		[_b(-5, -8, 1, 1), _b(5, 8, 1, 1)],
		[_b(-5, -6, 1, 1), _b(5, 6, 1, 1), _b(-9, -16, 1, 1), _b(9, 16, 1, 1)],
		[_b(-4, -4, 1, 1), _b(4, 4, 1, 1), _b(-8, -12, 1, 1), _b(8, 12, 1, 1), _b(-12, -22, 1, 1), _b(12, 22, 1, 1)]])
	# rafale: genis yelpaze, dis mermiler hedef takipli
	s["rafale"] = _mk("spread", "orb", Color(1, 0.9, 0.9), Color(1, 0.35, 0.45), 0, 1.8, 7, Color(1, 0.6, 0.6), 3.4, 1.05, 1.1, 1.0, 1.05, [
		[_b(0, 0), _b(-3, -10), _b(3, 10), _b(-6, -20, 1, 1), _b(6, 20, 1, 1)],
		[_b(0, 0), _b(-3, -9), _b(3, 9), _b(-5, -18), _b(5, 18), _b(-8, -27, 1, 1), _b(8, 27, 1, 1)],
		[_b(0, 0), _b(-3, -8), _b(3, 8), _b(-5, -16), _b(5, 16), _b(-7, -24), _b(7, 24), _b(-9, -32, 1, 1), _b(9, 32, 1, 1)]])
	# typhoon: yuksek hasarli cift lazer-benzeri
	s["typhoon"] = _mk("twin", "laser", Color(1, 0.85, 1), Color(0.9, 0.2, 1), 15, 1.6, 0, Color(1, 0.6, 1), 4.0, 1.5, 1.3, 1.05, 0.85, [
		[_b(-5), _b(5)],
		[_b(-5), _b(5), _b(-11, -2), _b(11, 2)],
		[_b(-4), _b(4), _b(-9, -2), _b(9, 2), _b(0, 0, 1.2)]])
	# su35: cift buyuk fuze
	s["su35"] = _mk("missile", "missile", Color(1, 0.95, 0.8), Color(1, 0.5, 0.15), 13, 2.6, 12, Color(1, 0.7, 0.3), 4.6, 1.0, 0.9, 1.0, 0.7, [
		[_b(-6), _b(6)],
		[_b(-6), _b(6), _b(-11, -4), _b(11, 4)],
		[_b(-5), _b(5), _b(-10, -4), _b(10, 4), _b(0, 0, 1.2, 1)]])
	# f35: guclu tek plazma topu + yan destek
	s["f35"] = _mk("missile", "plasma", Color(0.85, 1, 1), Color(0.2, 0.75, 1), 0, 4.2, 9, Color(0.5, 0.9, 1), 5.0, 1.0, 0.85, 1.0, 0.9, [
		[_b(0, 0, 3.0), _b(-8, 0, 0.8, 0, 1, "orb"), _b(8, 0, 0.8, 0, 1, "orb")],
		[_b(0, 0, 3.6), _b(-9, -3, 1.0, 0, 1, "orb"), _b(9, 3, 1.0, 0, 1, "orb")],
		[_b(0, 0, 4.2), _b(-8, -2, 1.0, 0, 1, "orb"), _b(8, 2, 1.0, 0, 1, "orb"), _b(-13, -6, 1.0, 1, 2, "orb"), _b(13, 6, 1.0, 1, 2, "orb")]])
	# f22: surekli ince lazer demetleri
	s["f22"] = _mk("laser", "laser", Color(1, 1, 1), Color(0.3, 1, 0.8), 18, 1.0, 0, Color(0.6, 1, 0.9), 3.0, 1.6, 0.8, 1.0, 1.4, [
		[_b(-3), _b(3)],
		[_b(-3), _b(3), _b(0)],
		[_b(-3), _b(3), _b(-7), _b(7), _b(0)]])
	_shots = s
	return s

# ---------------- kurulum ----------------
func _ready() -> void:
	# kesirli olcek ve kesirli kaydirma icin yumusak filtre: en yakin komsu, hareket ederken piksel titresimi (takilma gibi) yapiyordu
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR

func setup(aircraft_id: String, level_index: int, carry: Dictionary = {}) -> void:
	weapons = Data.weapons()
	edefs = Data.enemies()
	sco = Data.scoring()
	air = Data.aircraft_by_id(aircraft_id)
	air_level = Save.level_of(aircraft_id) if not test_mode else int(carry.get("air_level", 1))
	level_idx = clampi(level_index, 0, Data.levels().size() - 1)
	lv = Data.levels()[level_idx]
	rng.seed = 1000 + level_idx * 77
	frng.seed = 4242 + level_idx
	var df: int = Settings.difficulty
	var lm := 1.0 + 0.03 * (air_level - 1)
	var spd: float = (1.2 + float(air["speed"]) * 0.28) * lm
	var maxhp: float = float(air["armor"]) * (1.0 + 0.06 * (air_level - 1))
	var spec: Dictionary = shots().get(str(air["id"]), {})
	p = {
		"x": W / 2, "y": H - 40, "spd": spd, "hp": maxhp, "maxhp": maxhp, "cd": 0, "inv": 90, "shield": 0,
		"wid": str(air["weapon"]), "wl": int(carry.get("wl", 1)), "gauge": float(carry.get("gauge", 0.0)),
		"dmgmul": float(air["damage"]) / 8.0 * (1.0 + 0.05 * (air_level - 1)), "cdmul": 8.0 / float(air["fire"]), "bomb_pow": int(air["bomb"]),
		"dmgtaken": DIFF_DMG[df], "roll": 0.0, "mz": 0, "vc": 0, "spec": spec, "mzp": [],
	}
	score = int(carry.get("score", 0))
	continues = int(carry.get("continues", 3))
	next_life = (score / int(sco.get("extraLifeEvery", 50000)) + 1) * int(sco.get("extraLifeEvery", 50000))
	bullets.clear(); ebullets.clear(); enemies.clear(); pickups.clear(); fx.clear(); floaters.clear()
	events = _expand_waves(lv["waves"])
	ev_i = 0; t = 0; scroll = 0.0; combo = 1.0; combo_t = 0; kills = 0; hit_taken = false
	air_kills = 0; ground_kills = 0; boss_kills = 0
	_bomb_ready_said = false; _prev_bomb = false; _prev_pause = false
	boss = {}; state = "play"; state_t = 0; shake = 0.0; flash = 0.0; warned = false; warn_t = 0
	smul = 1.0; zk = 1.0; flame_k = 0.0; launch_v = 0.0
	var last: int = events[events.size() - 1]["t"] if events.size() > 0 else 0
	boss_t = last + 270
	banner = "%s %d" % [I18n.t("stage"), level_idx + 1]; banner_t = 150
	if not test_mode:
		Audio.play_music("level%d" % (level_idx + 1))

func _expand_waves(waves: Array) -> Array:
	var out := []
	for w in waves:
		var cnt := int(w.get("count", 1))
		for i in cnt:
			out.append({"t": int(w["t"]) + i * int(w.get("gap", 0)), "type": str(w["type"]), "x": float(w["x"]), "mv": str(w.get("movement", "straight"))})
	out.sort_custom(func(a, b): return a["t"] < b["t"])
	return out

# ---------------- girdi ----------------
func _move_vec() -> Vector2:
	var v: Vector2 = test_vec if test_mode else Settings.move_vector()
	if not (is_finite(v.x) and is_finite(v.y)):
		return Vector2.ZERO          # NaN/sonsuz girdi konumu kalici bozmasin
	return v

func _fire_held() -> bool:
	return test_fire if test_mode else Input.is_action_pressed("fire")

func _bomb_pressed() -> bool:
	var cur := test_bomb if test_mode else Input.is_action_pressed("bomb")
	var edge := cur and not _prev_bomb
	_prev_bomb = cur
	return edge

# ---------------- ana adim ----------------
## olcum: bir bolumun suresi esigi asarsa user://slow.log'a yazar
func _tl(label: String, t0_usec: int, min_ms := 8.0) -> void:
	var ms := (Time.get_ticks_usec() - t0_usec) / 1000.0
	if ms < min_ms:
		return
	var f := FileAccess.open("user://slow.log", FileAccess.READ_WRITE if FileAccess.file_exists("user://slow.log") else FileAccess.WRITE)
	if f != null:
		f.seek_end()
		f.store_line("  [olcum] %s: %.1f ms (t=%d durum=%s)" % [label, ms, t, state])
		f.close()

func step() -> void:
	var _t0 := Time.get_ticks_usec()
	_step_inner()
	_tl("step()", _t0)

func _step_inner() -> void:
	if state == "over":
		return
	t += 1
	state_t += 1
	if banner_t > 0:
		banner_t -= 1
	if shake > 0.0:
		shake = maxf(0.0, shake - 0.8)
	if flash > 0.0:
		flash = maxf(0.0, flash - 0.04)
	# zemin kayma hizi: uyarida dalgalanir, gecis sahnesinde buyur
	var smul_t := 1.0
	if warned and boss.is_empty() and state == "play":
		warn_t += 1
		smul_t = 1.0   # sabit: hiz dalgalanmasi takilma hissi veriyordu
	elif state == "clear":
		smul_t = 1.0 + 4.0 * clampf(float(state_t - CLEAR_CENTER) / float(CLEAR_END - CLEAR_CENTER), 0.0, 1.0)
	smul += (smul_t - smul) * 0.06
	scroll += float(lv.get("scrollSpeed", 1.0)) * 1.1 * smul
	if state == "play":
		_player_step()
		_spawn_step()
	elif state == "clear":
		_clear_step()
	_enemies_step()
	_bullets_step()
	_pickups_step()
	_collide()
	_fx_step()
	if state == "clear" and state_t > CLEAR_END:
		state = "over"
		level_cleared.emit(_info())
	stats["max_enemies"] = maxi(stats["max_enemies"], enemies.size())
	stats["max_ebullets"] = maxi(stats["max_ebullets"], ebullets.size())

func _info() -> Dictionary:
	return {"score": score, "kills": kills, "air_kills": air_kills, "ground_kills": ground_kills, "boss_kills": boss_kills,
		"no_hit": not hit_taken, "level": level_idx + 1, "continues": continues, "wl": p["wl"], "gauge": p["gauge"], "time": t}

func _player_step() -> void:
	var v := _move_vec()
	p["x"] = clampf(float(p["x"]) + v.x * float(p["spd"]), 12.0, W - 12.0)
	p["y"] = clampf(float(p["y"]) + v.y * float(p["spd"]), 20.0, H - 16.0)
	# yatis (roll): yatay girdiye gore yumusak gecis, duz giderken 0'a doner
	p["roll"] = float(p["roll"]) + (clampf(v.x, -1.0, 1.0) - float(p["roll"])) * 0.18
	if p["inv"] > 0: p["inv"] -= 1
	if p["shield"] > 0: p["shield"] -= 1
	if p["cd"] > 0: p["cd"] -= 1
	if p["mz"] > 0: p["mz"] -= 1
	if combo_t > 0:
		combo_t -= 1
		if combo_t == 0:
			combo = 1.0
	if _fire_held() and p["cd"] <= 0:
		_fire_player()
	if _bomb_pressed():
		_use_bomb()
	# hasarli ucak duman izi
	if float(p["hp"]) < float(p["maxhp"]) * 0.5 and t % 4 == 0:
		_smoke(float(p["x"]), float(p["y"]) + 6.0, 3.0, 0.5, 40, 0.2)

## oyuncu atisi: ucaga ozgun desen (spec) ya da (silah kutusuyla degisince) genel silah
func _fire_player() -> void:
	var w: Dictionary = weapons[p["wid"]]
	var li := clampi(int(p["wl"]) - 1, 0, w["levels"].size() - 1)
	var lvl: Dictionary = w["levels"][li]
	var spec: Dictionary = p["spec"]
	var px: float = p["x"]
	var py: float = float(p["y"]) - 9.0
	if spec.is_empty() or str(p["wid"]) != str(spec["w"]):
		p["cd"] = maxi(2, int(round(float(lvl["cooldown"]) * float(p["cdmul"]))))
		for b in lvl["bullets"]:
			var ang := deg_to_rad(float(b["angle"]))
			var sp := float(lvl["speed"]) * 1.25
			bullets.append({"x": px + float(b["dx"]) * 0.86, "y": py, "vx": sin(ang) * sp, "vy": -cos(ang) * sp,
				"dmg": float(lvl["damage"]) * float(p["dmgmul"]), "spr": str(b["sprite"]), "life": 140, "sp": null, "sty": "", "hm": 0})
		p["mzp"] = []
		p["mz"] = 4
		stats["shots"] += 1
		if not test_mode:
			Audio.sfx("shoot_" + str(p["wid"]), 1.0 + rng.randf_range(-0.04, 0.04), -6.0)
		return
	var pats: Array = spec["pat"]
	var pat: Array = pats[clampi(li, 0, pats.size() - 1)]
	var base_cd := float(lvl["cooldown"]) * float(p["cdmul"])
	var cd2 := maxi(2, int(round(base_cd * float(spec["cd"]))))
	p["cd"] = cd2
	p["vc"] = int(p["vc"]) + 1
	var vc: int = p["vc"]
	# toplam hasar butcesi: taban silahin DPS'i x pw (ates hizi farki hasara yansir)
	var total := float(lvl["bullets"].size()) * float(lvl["damage"]) * float(p["dmgmul"]) * float(spec["pw"]) * (float(cd2) / maxf(base_cd, 1.0))
	var wsum := 0.0
	for e in pat:
		wsum += float(e[2]) / float(e[4])
	var sp2 := float(lvl["speed"]) * 1.25 * float(spec["spd"])
	var fired := false
	for e in pat:
		var n: int = e[4]
		if vc % n != 0:
			continue
		fired = true
		var ang := deg_to_rad(float(e[1]))
		var sty: String = e[5] if str(e[5]) != "" else str(spec["sty"])
		var spm := sp2 * (0.85 if sty == "missile" else 1.0)
		bullets.append({"x": px + float(e[0]) * 0.86, "y": py, "vx": sin(ang) * spm, "vy": -cos(ang) * spm,
			"dmg": total * float(e[2]) / wsum, "spr": "", "life": 140, "sp": spec, "sty": sty, "hm": int(e[3])})
	p["mzp"] = pat
	p["mz"] = 4
	if fired:
		stats["shots"] += 1
		if not test_mode:
			Audio.sfx("shoot_" + str(p["wid"]), float(spec["pit"]) + rng.randf_range(-0.04, 0.04), -6.0)

func _use_bomb() -> void:
	if float(p["gauge"]) < 100.0:
		return
	p["gauge"] = 0.0
	_bomb_ready_said = false
	p["inv"] = maxi(int(p["inv"]), 70)
	var pw := int(p["bomb_pow"])
	for e in enemies.duplicate():
		var d: float = 50.0 + 30.0 * pw
		if e["kind"] == "boss":
			d = float(e["maxhp"]) * 0.04 * pw
		_damage_enemy(e, d, true)
	for b in ebullets:
		_spark(b["x"], b["y"], 2)
	ebullets.clear()
	flash = 1.0
	shake = 22.0
	stats["bombs"] += 1
	_addfx({"k": "ring", "x": p["x"], "y": p["y"], "age": 0, "life": 50, "size": 260.0, "col": Color(1, 0.9, 0.6), "wd": 3.0}, true)
	_addfx({"k": "ring", "x": p["x"], "y": p["y"], "age": -6, "life": 44, "size": 200.0, "col": Color(1, 0.6, 0.3), "wd": 2.0}, true)
	if not test_mode:
		Audio.sfx("bomb")
		Settings.vibrate(500, 1.0)

# ---------------- dusmanlar ----------------
func _spawn_step() -> void:
	while ev_i < events.size() and events[ev_i]["t"] <= t:
		var e: Dictionary = events[ev_i]
		ev_i += 1
		_spawn_enemy(e["type"], 20.0 + e["x"] * (W - 40.0), e["mv"])
	if ev_i >= events.size() and boss.is_empty():
		var last: int = events[events.size() - 1]["t"] if events.size() > 0 else 0
		if not warned and t > last + 90:
			warned = true
			warn_t = 0
			banner = I18n.t("warning"); banner_t = 170
			if not test_mode:
				Audio.sfx("warning"); Audio.play_music("boss")
		elif warned and not test_mode and warn_t > 0 and warn_t % 60 == 0 and t < boss_t:
			Audio.sfx("warning")
		if t > last + 270:
			_spawn_enemy(str(lv["boss"]), W / 2, "boss")

func _spawn_enemy(id: String, x: float, mv: String) -> void:
	if not edefs.has(id):
		return
	var d: Dictionary = edefs[id]
	var df: int = Settings.difficulty
	var hp: float = float(d["hp"]) * float(lv.get("hpScale", 1.0)) * DIFF_HP[df]
	var e := {"id": id, "kind": d["kind"], "x": x, "y": -24.0 if d["kind"] != "boss" else -60.0, "x0": x, "age": 0, "hp": hp, "maxhp": hp, "spd": float(d["speed"]),
		"spr": str(d["sprite"]), "mv": mv, "score": int(d["score"]), "fire": d["fire"], "cd": rng.randi_range(40, 100), "hitf": 0, "phase": 0}
	enemies.append(e)
	if d["kind"] == "boss":
		boss = e

func _enemy_radius(e: Dictionary) -> float:
	match e["kind"]:
		"boss": return 24.0          # sprite 80-93 dunya px: yaricap ~yuzde 32-37 (eskiden 22: kanatlardan mermi geciyordu)
		"ground": return 6.9
		_: return 7.2 if e["id"] != "e_bomber" else 10.8

func _enemies_step() -> void:
	var scrollv := float(lv.get("scrollSpeed", 1.0)) * 1.1 * smul
	var emit_smoke := t % 5 == 0
	for e in enemies:
		e["age"] += 1
		if e["hitf"] > 0: e["hitf"] -= 1
		match e["kind"]:
			"ground":
				e["y"] += scrollv
			"boss":
				if e["y"] < 58.0:
					e["y"] += 0.7
				else:
					e["x"] = float(e["x0"]) + sin(float(e["age"]) * 0.018) * 130.0
					e["y"] = 58.0 + sin(float(e["age"]) * 0.031) * 12.0
			_:
				match e["mv"]:
					"sine":
						e["y"] += float(e["spd"]) * 0.9
						e["x"] = float(e["x0"]) + sin(float(e["age"]) * 0.045) * 55.0
					"dive":
						e["y"] += float(e["spd"]) * (0.6 if e["age"] < 70 else 1.9)
						if e["age"] > 70:
							e["x"] += clampf(float(p["x"]) - float(e["x"]), -1.2, 1.2)
					_:
						e["y"] += float(e["spd"])
		# hasarli ucak duman izi
		if emit_smoke and e["kind"] != "ground" and e["y"] > 0.0 and float(e["hp"]) < float(e["maxhp"]) * 0.5:
			var bs := 4.0 if e["kind"] == "boss" else 2.5
			_smoke(float(e["x"]) + frng.randf_range(-4, 4), float(e["y"]) + (-4.0 if e["kind"] == "air" else 0.0), bs, 0.5, 36, 0.25)
		# ates
		var f: Variant = e["fire"]
		if f != null and e["y"] > 4.0 and e["y"] < H - 20.0 and state == "play":
			e["cd"] -= 1
			if e["cd"] <= 0:
				var cdv: float = fire_cooldown(float(f["cooldown"]), float(lv.get("fireScale", 1.0)), Settings.difficulty)
				e["cd"] = maxi(12, int(cdv))
				_enemy_fire(e, f)
	# ekran disina cikanlari yerinde ele (patron haric)
	var j := 0
	for i in enemies.size():
		var e: Dictionary = enemies[i]
		if e["y"] > H + 40.0 and e["kind"] != "boss":
			continue
		enemies[j] = e
		j += 1
	if j != enemies.size():
		enemies.resize(j)

## dusman ates bekleme suresi: fireScale'e bolunur, zorluk carpani (kolay 1.3x, zor 0.8x) TEK kez uygulanir
static func fire_cooldown(base: float, fire_scale: float, difficulty: int) -> float:
	return base / maxf(0.01, fire_scale) * float(DIFF_FIRE[clampi(difficulty, 0, 2)])

func _enemy_fire(e: Dictionary, f: Dictionary) -> void:
	if e["kind"] == "boss":
		_boss_fire(e, f)
		return
	var sp := float(f["speed"]) * 0.9
	var dmg := float(f["damage"])
	var ang := PI / 2.0
	match f["pattern"]:
		"straight":
			_ebullet(e, PI / 2.0, sp, dmg)
		"aimed":
			ang = atan2(float(p["y"]) - e["y"], float(p["x"]) - e["x"])
			_ebullet(e, ang, sp, dmg)
		"spread3":
			ang = atan2(float(p["y"]) - e["y"], float(p["x"]) - e["x"])
			for k in [-0.3, 0.0, 0.3]:
				_ebullet(e, ang + k, sp, dmg)
		"ring":
			var n := 10
			var off := float(e["age"]) * 0.02
			for k in n:
				_ebullet(e, off + TAU * k / n, sp * 0.8, dmg)
	if not test_mode and e["y"] > 0:
		Audio.sfx("enemy_shot", 1.0, -10.0)

## patron atislari: bolume gore degisen desenler (yelpaze / nisanli seri / halka), kirmizi-mor orb mermi
func _boss_fire(e: Dictionary, f: Dictionary) -> void:
	var sp := float(f["speed"]) * 0.9
	var dmg := float(f["damage"])
	e["phase"] = int(e["phase"]) + 1
	var ph: int = e["phase"]
	var aim := atan2(float(p["y"]) - e["y"], float(p["x"]) - e["x"])
	match str(e["id"]):
		"boss1":
			if ph % 3 == 0:
				for k in 10:
					_ebullet(e, float(ph) * 0.13 + TAU * k / 10.0, sp * 0.7, dmg, true)
			else:
				for k in 5:
					_ebullet(e, aim + (k - 2) * 0.17, sp, dmg, true)
		"boss2":
			for k in 3:
				_ebullet(e, aim, sp * (1.0 - 0.15 * k), dmg, true)
			if ph % 2 == 0:
				_ebullet(e, aim + 0.4, sp * 0.9, dmg, true)
				_ebullet(e, aim - 0.4, sp * 0.9, dmg, true)
		_:
			var off := float(e["age"]) * 0.02
			for k in 14:
				_ebullet(e, off + TAU * k / 14.0, sp * 0.8, dmg, true)
			if ph % 2 == 0:
				for k in 14:
					_ebullet(e, off + TAU * (k + 0.5) / 14.0, sp * 0.55, dmg, true)
	if float(e["hp"]) < float(e["maxhp"]) * 0.5:
		_ebullet(e, aim, sp * 1.1, dmg, true)
	_addfx({"k": "ring", "x": e["x"], "y": float(e["y"]) + 8.0, "age": 0, "life": 12, "size": 30.0, "col": Color(1, 0.3, 0.6), "wd": 2.0})
	if not test_mode and e["y"] > 0:
		Audio.sfx("enemy_shot", 0.7, -8.0)

func _ebullet(e: Dictionary, ang: float, sp: float, dmg: float, big := false) -> void:
	if ebullets.size() >= 220:
		return
	ebullets.append({"x": e["x"], "y": float(e["y"]) + 6.0, "vx": cos(ang) * sp, "vy": sin(ang) * sp, "dmg": dmg, "big": big})

# ---------------- mermiler ----------------
func _bullets_step() -> void:
	# yerinde filtreleme (yeni dizi uretmez)
	var j := 0
	for i in bullets.size():
		var b: Dictionary = bullets[i]
		if int(b["hm"]) == 1:
			_home(b)
		b["x"] += b["vx"]; b["y"] += b["vy"]; b["life"] -= 1
		if b["life"] > 0 and b["y"] > -20.0 and b["y"] < H + 20.0 and b["x"] > -20.0 and b["x"] < W + 20.0:
			bullets[j] = b
			j += 1
	if j != bullets.size():
		bullets.resize(j)
	j = 0
	for i in ebullets.size():
		var b: Dictionary = ebullets[i]
		b["x"] += b["vx"]; b["y"] += b["vy"]
		if b["y"] > -20.0 and b["y"] < H + 20.0 and b["x"] > -20.0 and b["x"] < W + 20.0:
			ebullets[j] = b
			j += 1
	if j != ebullets.size():
		ebullets.resize(j)

## gudumlu mermi: en yakin hedefe yumusakca doner (hizi korur)
func _home(b: Dictionary) -> void:
	var best := 150.0 * 150.0
	var tx := 0.0
	var ty := 0.0
	var found := false
	for e in enemies:
		if e["y"] < 0.0 or float(e["hp"]) <= 0.0:
			continue
		var dx: float = e["x"] - b["x"]
		var dy: float = e["y"] - b["y"]
		var d := dx * dx + dy * dy
		if d < best and dy < 10.0:
			best = d; tx = e["x"]; ty = e["y"]; found = true
	if not found:
		return
	var vx: float = b["vx"]
	var vy: float = b["vy"]
	var sp := sqrt(vx * vx + vy * vy)
	var cur := atan2(vy, vx)
	var want := atan2(ty - float(b["y"]), tx - float(b["x"]))
	var dif := wrapf(want - cur, -PI, PI)
	cur += clampf(dif, -0.07, 0.07)
	b["vx"] = cos(cur) * sp
	b["vy"] = sin(cur) * sp

# ---------------- carpisma ----------------
func _collide() -> void:
	var nbul := bullets.size()
	var dead_n := 0
	for i in nbul:
		var b: Dictionary = bullets[i]
		if b["life"] <= 0:
			continue
		for e in enemies:
			if e["kind"] == "boss" and e["y"] < 6.0:
				continue
			if float(e["hp"]) <= 0.0:
				continue
			var r := _enemy_radius(e) + 2.0
			var dx: float = b["x"] - e["x"]
			var dy: float = b["y"] - e["y"]
			if dx * dx + dy * dy < r * r:
				b["life"] = 0           # isaretle, sonra yerinde at
				dead_n += 1
				stats["hits"] += 1
				e["hitf"] = 3
				p["gauge"] = minf(100.0, float(p["gauge"]) + 1.4 + combo * 0.25)
				_damage_enemy(e, float(b["dmg"]), false)
				_spark(b["x"], b["y"], 3)
				if not test_mode:
					Audio.sfx("hit", 1.0 + rng.randf_range(-0.1, 0.1), -12.0)
				break
	if dead_n > 0:
		var j := 0
		for i in bullets.size():
			if bullets[i]["life"] > 0:
				bullets[j] = bullets[i]
				j += 1
		bullets.resize(j)
	_check_bomb_ready()
	if state != "play":
		return
	# dusman mermisi ve govde carpismasi
	var hit_r := 4.5
	var j2 := 0
	var hit_dmg := -1.0
	for i in ebullets.size():
		var b: Dictionary = ebullets[i]
		var dx: float = b["x"] - p["x"]
		var dy: float = b["y"] - p["y"]
		if dx * dx + dy * dy < hit_r * hit_r:
			if hit_dmg < 0.0:
				hit_dmg = float(b["dmg"])      # ilk isabet hasar verir (sonrakiler zaten dokunulmazlikla yutulurdu)
		else:
			ebullets[j2] = b
			j2 += 1
	ebullets.resize(j2)
	if hit_dmg >= 0.0:
		_hurt(hit_dmg)
		if state != "play":
			return                  # olum bu adimda oldu: govde carpismasi artik islenmez
	var ei := enemies.size() - 1
	while ei >= 0:
		if ei < enemies.size():
			var e: Dictionary = enemies[ei]
			if e["kind"] != "ground":
				var r := _enemy_radius(e) * 0.8 + 5.0
				var dx: float = e["x"] - p["x"]
				var dy: float = e["y"] - p["y"]
				if dx * dx + dy * dy < r * r:
					_hurt(10.0)
					if e["kind"] != "boss":
						_damage_enemy(e, 9999.0, false)
		ei -= 1

func _check_bomb_ready() -> void:
	if float(p["gauge"]) >= 100.0 and not _bomb_ready_said:
		_bomb_ready_said = true
		banner = I18n.t("bomb_ready"); banner_t = 70
		if not test_mode:
			Audio.sfx("bomb_ready")

func _hurt(dmg: float) -> void:
	if int(p["inv"]) > 0 or state != "play":
		return
	if int(p["shield"]) > 0:
		p["shield"] = 0
		p["inv"] = 40
		if not test_mode:
			Audio.sfx("hit"); Settings.vibrate(60, 0.3)
		return
	p["hp"] = float(p["hp"]) - dmg * float(p["dmgtaken"])
	p["inv"] = 60
	p["gauge"] = maxf(0.0, float(p["gauge"]) - 20.0)
	_bomb_ready_said = float(p["gauge"]) >= 100.0
	combo = 1.0; combo_t = 0
	hit_taken = true
	shake = maxf(shake, 9.0)
	_explode(float(p["x"]), float(p["y"]), 10.0, false)
	if not test_mode:
		Audio.sfx("hurt"); Settings.vibrate(140, 0.7)
	if float(p["hp"]) <= 0.0:
		_die()

func _die() -> void:
	stats["deaths"] += 1
	_explode(float(p["x"]), float(p["y"]), 26.0, true)
	shake = maxf(shake, 16.0)
	if not test_mode:
		Audio.sfx("explode_l")
	if continues > 0:
		continues -= 1
		p["hp"] = p["maxhp"]; p["inv"] = 160; p["shield"] = 0
		p["wl"] = maxi(1, int(p["wl"]) - 1)
		p["x"] = W / 2; p["y"] = H - 40
		ebullets.clear()
		banner = "x%d" % continues; banner_t = 80
	else:
		state = "over"
		state_t = 0
		if not test_mode:
			Audio.sfx("jingle_over")
		game_over.emit(_info())

func _damage_enemy(e: Dictionary, dmg: float, from_bomb: bool) -> void:
	if float(e["hp"]) <= 0.0 or is_nan(dmg):
		return
	e["hp"] = float(e["hp"]) - dmg
	if float(e["hp"]) > 0.0:
		return
	var k: String = e["kind"]
	kills += 1
	stats["kills"] += 1
	match k:
		"air": air_kills += 1
		"ground": ground_kills += 1
		"boss": boss_kills += 1
	var bonus: int = int(sco.get("killBonus", {}).get(k, 0))
	var pts := int(float(e["score"]) * combo) + bonus
	_add_score(pts)
	if floaters.size() >= 10:
		floaters.pop_front()
	floaters.append({"x": e["x"], "y": e["y"], "txt": str(pts), "age": 0})
	combo = minf(float(sco.get("comboMax", 5)), combo + float(sco.get("comboStep", 0.25)))
	combo_t = int(sco.get("comboWindow", 120))
	if not from_bomb:
		p["gauge"] = minf(100.0, float(p["gauge"]) + 6.0)
	if k == "boss":
		# zincirleme patlamalar (gecikmeli), her biri ses ve sarsinti tetikler
		var _tb := Time.get_ticks_usec()
		for i in 14:
			var dl := i * 5
			_explode(e["x"] + rng.randf_range(-34, 34), e["y"] + rng.randf_range(-22, 22), rng.randf_range(16, 30), i % 3 == 0, dl, i > 9)
			_addfx({"k": "evt", "age": -dl, "life": 1, "shk": 10.0 + (i % 4) * 3.0, "snd": "explode_l" if i % 2 == 0 else "explode_s"}, true)
		_tl("patron olum: 14 patlama olusturma", _tb, 5.0)
		_explode(e["x"], e["y"], 46.0, true, 70)
		_addfx({"k": "evt", "age": -70, "life": 1, "shk": 28.0, "snd": "explode_l"}, true)
		shake = 26.0
		flash = 0.8
		ebullets.clear()
		for i in 3:
			_drop(e["x"] + (i - 1) * 24.0, e["y"], true)
		state = "clear"
		state_t = 0
		var bonus_lvl: int = int(sco.get("levelClearBonus", 0))
		_add_score(bonus_lvl)
		if not hit_taken:
			_add_score(int(sco.get("noHitLevelBonus", 0)))
		banner = I18n.t("stage_clear"); banner_t = 200
		if not test_mode:
			var _ta := Time.get_ticks_usec()
			Audio.sfx("jingle_clear"); Audio.sfx("explode_l")
			_tl("patron olum: jingle+explode sfx", _ta, 5.0)
			_ta = Time.get_ticks_usec()
			Audio.stop_music()
			_tl("patron olum: stop_music", _ta, 5.0)
	else:
		var big: bool = e["id"] == "e_bomber" or k == "ground"
		var sz := 22.0 if e["id"] == "e_bomber" else (17.0 if k == "ground" else (13.0 if e["id"] == "e_jet" else 11.0))
		_explode(e["x"], e["y"], sz, big)
		if big:
			shake = maxf(shake, 5.0)
		if not from_bomb and rng.randf() < 0.13:
			_drop(e["x"], e["y"], false)
		if not test_mode:
			Audio.sfx("explode_s" if not big else "explode_l", 1.0 + rng.randf_range(-0.1, 0.1), -4.0)
	# yerinde cikar (kimlik karsilastirmasi; Dictionary == degeri kiyaslar)
	for i in enemies.size():
		if is_same(enemies[i], e):
			enemies.remove_at(i)
			break

func _add_score(n: int) -> void:
	score += n
	var step := int(sco.get("extraLifeEvery", 50000))
	if step > 0:
		while score >= next_life:
			next_life += step
			continues = mini(9, continues + 1)
			banner = "+1"; banner_t = 80
			if not test_mode:
				Audio.sfx("level_up")

# ---------------- bolum sonu gecis sahnesi ----------------
## patron patlamasi bitince: kontrol disi, ortaya yumusak gelis, sonra hizlanarak yukari kalkis.
func _clear_step() -> void:
	if not ebullets.is_empty():
		ebullets.clear()
	p["inv"] = 999
	p["roll"] = float(p["roll"]) * 0.9
	if p["mz"] > 0: p["mz"] -= 1
	if state_t >= CLEAR_CENTER and state_t < CLEAR_LAUNCH:
		p["x"] = float(p["x"]) + (W / 2.0 - float(p["x"])) * 0.1
		p["y"] = float(p["y"]) + (H * 0.7 - float(p["y"])) * 0.1
		p["roll"] = clampf((W / 2.0 - float(p["x"])) / 40.0, -1.0, 1.0)
	elif state_t >= CLEAR_LAUNCH:
		launch_v += 0.032
		p["x"] = float(p["x"]) + (W / 2.0 - float(p["x"])) * 0.1
		p["y"] = float(p["y"]) - launch_v * (1.0 + float(state_t - CLEAR_LAUNCH) * 0.02)
		flame_k = minf(3.0, flame_k + 0.04)
		zk = minf(1.14, zk + 0.0014)
		if t % 3 == 0:
			_addfx({"k": "wind", "x": float(p["x"]) + frng.randf_range(-3, 3), "y": float(p["y"]) + 14.0, "age": 0, "life": 14, "vy": 3.0 + launch_v}, false)

# ---------------- kutular ----------------
func _drop(x: float, y: float, force: bool) -> void:
	var r := rng.randf()
	var tp := "pw_weapon" if r < 0.5 else ("pw_health" if r < 0.78 else "pw_shield")
	pickups.append({"x": x, "y": y, "type": tp, "age": 0})

func _pickups_step() -> void:
	var j := 0
	for i in pickups.size():
		var k: Dictionary = pickups[i]
		k["age"] += 1
		k["y"] += 0.7
		if state == "clear":
			# gecis sahnesi: oduller ucaga cekilir ve otomatik toplanir (bos gitmez)
			var pull: float = minf(0.5, 0.04 + float(state_t) * 0.003)
			k["x"] = float(k["x"]) + (float(p["x"]) - float(k["x"])) * pull
			k["y"] = float(k["y"]) + (float(p["y"]) - float(k["y"])) * pull
		var dx: float = k["x"] - p["x"]
		var dy: float = k["y"] - p["y"]
		if dx * dx + dy * dy < 14.0 * 14.0 and (state == "play" or state == "clear"):
			_collect(k)
		elif k["y"] < H + 20.0:
			pickups[j] = k
			j += 1
	pickups.resize(j)

func _collect(k: Dictionary) -> void:
	stats["pickups"] += 1
	_add_score(int(sco.get("pickupScore", 100)))
	match k["type"]:
		"pw_health":
			p["hp"] = minf(float(p["maxhp"]), float(p["hp"]) + float(p["maxhp"]) * 0.35)
		"pw_shield":
			p["shield"] = 900
		_:
			var w: Dictionary = weapons[p["wid"]]
			if int(p["wl"]) < w["levels"].size():
				p["wl"] = int(p["wl"]) + 1
			else:
				var ids := Data.weapon_ids()
				p["wid"] = ids[(ids.find(p["wid"]) + 1) % ids.size()]
				p["wl"] = 2
	if not test_mode:
		Audio.sfx("pickup")

# ---------------- efektler ----------------
func _addfx(f: Dictionary, prio := false) -> void:
	if fx.size() < FX_MAX + (60 if prio else 0):
		fx.append(f)

func _spark(x: float, y: float, n: int) -> void:
	for i in n:
		_addfx({"k": "spark", "x": x, "y": y, "vx": frng.randf_range(-1.8, 1.8), "vy": frng.randf_range(-2.2, 0.4), "age": 0, "life": 14})

## yukari suzulen, buyuyen, saydamlasan duman parcacigi
func _smoke(x: float, y: float, r: float, grow: float, life: int, up: float, delay := 0) -> void:
	_addfx({"k": "smoke", "x": x, "y": y, "vx": frng.randf_range(-0.25, 0.25), "vy": -up, "r": r, "gr": grow * 0.08, "age": -delay, "life": life})

## cok katmanli patlama: cekirdek flas + ates topu + duman + enkaz + sok dalgasi
func _explode(x: float, y: float, size_in: float, big: bool, delay := 0, light := false) -> void:
	var size := size_in * 0.8     # gorsel biraz kucuk
	_addfx({"k": "boom", "x": x, "y": y, "age": -delay, "life": int(18.0 + size * 0.8), "size": size}, true)
	if size >= 9.0:
		_addfx({"k": "ring", "x": x, "y": y, "age": -delay, "life": int(14.0 + size * 0.5), "size": size * 2.2, "col": Color(1, 0.85, 0.55), "wd": 2.0 if big else 1.2})
	var ns := 2 + int(size / 8.0) if not light else 1
	var nd := 4 + int(size / 3.0) if not light else 3
	for i in ns:
		_smoke(x + frng.randf_range(-size * 0.4, size * 0.4), y + frng.randf_range(-size * 0.3, size * 0.3), size * 0.35, 0.7 + size * 0.02, 40 + int(size), 0.35, delay + 4 + i * 3)
	for i in nd:
		var a := frng.randf_range(0.0, TAU)
		var sp := frng.randf_range(0.8, 2.2 + size * 0.04)
		_addfx({"k": "debris", "x": x, "y": y, "vx": cos(a) * sp, "vy": sin(a) * sp - 0.8, "age": -delay, "life": 24 + frng.randi_range(0, 16), "s": frng.randf_range(0.8, 1.8)})

func _fx_step() -> void:
	var j := 0
	for i in fx.size():
		var f: Dictionary = fx[i]
		f["age"] += 1
		var a: int = f["age"]
		if a >= 0:
			match f["k"]:
				"spark":
					f["x"] += f["vx"]; f["y"] += f["vy"]; f["vy"] += 0.1
				"debris":
					f["x"] += f["vx"]; f["y"] += f["vy"]; f["vy"] += 0.09; f["vx"] *= 0.985
				"smoke":
					f["x"] += f["vx"]; f["y"] += f["vy"]; f["r"] += f["gr"]
				"wind":
					f["y"] += f["vy"]
				"evt":
					if a == 0:
						shake = maxf(shake, float(f["shk"]))
						if not test_mode:
							Audio.sfx(str(f["snd"]), 1.0 + frng.randf_range(-0.1, 0.1), -5.0)
		if a < int(f["life"]):
			fx[j] = f
			j += 1
	if j != fx.size():
		fx.resize(j)
	j = 0
	for i in floaters.size():
		var fl: Dictionary = floaters[i]
		fl["age"] += 1
		fl["y"] -= 0.4
		if fl["age"] < 50:
			floaters[j] = fl
			j += 1
	if j != floaters.size():
		floaters.resize(j)

# ---------------- cizim ----------------
func _process(_d: float) -> void:
	queue_redraw()

func _spr(name: String, x: float, y: float, k: float = 0.5, flip_v := false, mod := Color.WHITE) -> void:
	var tx := Data.tex(name)
	if tx == null:
		draw_circle(Vector2(x, y), 5.0, Color(1, 0, 1))
		return
	var sz := Vector2(tx.get_width(), tx.get_height()) * k
	if flip_v:
		draw_texture_rect(tx, Rect2(Vector2(x - sz.x / 2, y + sz.y / 2), Vector2(sz.x, -sz.y)), false, mod)
	else:
		draw_texture_rect(tx, Rect2(Vector2(x - sz.x / 2, y - sz.y / 2), sz), false, mod)

## dunya cizimi icin donusum (Z olcegi + kamera yakinlastirma)
func _world_xf(sh: Vector2) -> void:
	draw_set_transform(sh + ZC * (1.0 - zk), 0.0, Vector2(Z * zk, Z * zk))

func _draw() -> void:
	var _t0 := Time.get_ticks_usec()
	_draw_inner()
	_tl("_draw()", _t0)

func _draw_inner() -> void:
	if lv.is_empty():
		return
	var sh := Vector2.ZERO
	if Settings.shake:
		var amp := minf(shake * 0.26, 6.0)              # yumusak sarsinti: sert titreme takilma gibi gorunuyordu
		if warned and boss.is_empty() and state == "play":
			amp += 0.5                                   # patron yaklasirken hafif motor titremesi
		elif not boss.is_empty() and float(boss["y"]) < 58.0 and state == "play":
			amp += 0.6
		if amp > 0.0:
			sh = Vector2(frng.randf_range(-1, 1), frng.randf_range(-1, 1)) * amp
	# zemin (ekran uzayi, 1 piksel = 1 ekran pikseli)
	draw_set_transform(sh, 0.0, Vector2.ONE)
	var tname: String = "tile_" + str(TERRAIN[level_idx % TERRAIN.size()])
	var tt := Data.tex(tname)
	if tt != null:
		var off := fposmod(scroll * Z, 32.0)
		texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
		draw_texture_rect(tt, Rect2(-40, off - 32.0, 1040, 620), true)
	# patron golgesi kaldirildi (gorsel olarak takilma hissi veriyordu)
	_world_xf(sh)
	for e in enemies:
		if e["kind"] == "ground":
			_draw_enemy(e)
	for k in pickups:
		var bob := sin(float(k["age"]) * 0.12) * 1.5
		_spr(k["type"], k["x"], float(k["y"]) + bob, 0.42)
	for b in bullets:
		_draw_pbullet(b)
	for e in enemies:
		if e["kind"] != "ground":
			_draw_enemy(e)
	for b in ebullets:
		if b.get("big", false):
			var bp := Vector2(b["x"], b["y"])
			draw_circle(bp, 5.0, Color(1, 0.2, 0.5, 0.28))
			draw_circle(bp, 3.2, Color(1, 0.35, 0.6))
			draw_circle(bp, 1.6, Color(1, 0.95, 0.95))
		else:
			_spr("e_shot", b["x"], b["y"], 0.42)
	# oyuncu
	if state == "play" or state == "clear":
		_draw_player(sh)
	_world_xf(sh)
	for f in fx:
		_draw_fx(f)
	for fl in floaters:
		draw_string(ThemeDB.fallback_font, Vector2(clampf(float(fl["x"]) - 8.0, 2.0, W - 30.0), fl["y"]), fl["txt"], HORIZONTAL_ALIGNMENT_LEFT, -1, 7, Color(1, 0.95, 0.5, 1.0 - float(fl["age"]) / 50.0))
	# ekran uzayi: hiz cizgileri, uyari vinyeti, ekran isigi
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	if state == "clear" and state_t > CLEAR_CENTER:
		_draw_speed_lines()
	if warned and boss.is_empty() and state == "play":
		_draw_warn_vignette()
	if flash > 0.0:
		draw_rect(Rect2(0, 0, 960, 540), Color(1, 0.95, 0.8, flash * 0.7))
	_draw_hud()

func _draw_enemy(e: Dictionary) -> void:
	var mod := Color(1, 0.6, 0.6) if int(e["hitf"]) > 0 else Color.WHITE
	var k := ENEMY_K
	if e["kind"] == "boss":
		k = BOSS_K
	elif e["kind"] == "ground":
		k = GROUND_K
	_spr(e["spr"], e["x"], e["y"], k, e["kind"] == "air" or e["kind"] == "boss", mod)

## patron golgesi: uyaridan sonra yukaridan buyuyerek belirir; patron girerken altinda kalir
func _draw_boss_shadow(sh: Vector2) -> void:
	var sid := str(lv.get("boss", ""))
	if sid == "" or not edefs.has(sid) or state != "play":
		return
	var tx := Data.tex(str(edefs[sid]["sprite"]))
	if tx == null:
		return
	var sz := Vector2(tx.get_width(), tx.get_height())
	if boss.is_empty():
		var eta := boss_t - t
		if not warned or eta <= 0 or eta > 150:
			return
		var kk := 1.0 - float(eta) / 150.0
		var sc := (0.12 + 0.3 * kk) * BOSS_K
		draw_set_transform(sh + Vector2(W / 2.0, 50.0 + kk * 12.0) * Z, 0.0, Vector2(Z * sc, Z * sc))
		draw_texture_rect(tx, Rect2(-sz.x / 2, -sz.y / 2, sz.x, sz.y), false, Color(0, 0, 0, 0.06 + 0.12 * kk))
	else:
		var by: float = boss["y"]
		var near := clampf((by + 60.0) / 118.0, 0.0, 1.0)
		var sc := BOSS_K * 0.8
		draw_set_transform(sh + Vector2(float(boss["x"]) + 5.0, by + 8.0) * Z, 0.0, Vector2(Z * sc, Z * sc))
		draw_texture_rect(tx, Rect2(-sz.x / 2, -sz.y / 2, sz.x, sz.y), false, Color(0, 0, 0, 0.2 * near))

## oyuncu ucagi: yatis (roll) -> yatay daralma + hafif donus + inen kanatta koyu ton; motor alevi; namlu parlamasi
func _draw_player(sh: Vector2) -> void:
	var tx := Data.tex("p_" + str(air["id"]))
	if tx == null:
		return
	var ax: float = p["x"]
	var ay: float = p["y"]
	var roll: float = clampf(float(p["roll"]), -1.0, 1.0)
	var sx := 1.0 - 0.22 * absf(roll)
	var rot := roll * deg_to_rad(10.0)
	var sz := Vector2(tx.get_width(), tx.get_height()) * PLANE_K
	var half := sz / 2.0
	var base := sh + ZC * (1.0 - zk)
	var blink: bool = int(p["inv"]) > 0 and int(p["inv"]) < 900 and (t / 3) % 2 == 0
	# golge
	draw_set_transform(base + Vector2(ax + 1.5, ay + 4.0) * Z * zk, rot, Vector2(Z * zk * sx, Z * zk))
	draw_texture_rect(tx, Rect2(-half, sz), false, Color(0, 0, 0, 0.32))
	if not blink:
		draw_set_transform(base + Vector2(ax, ay) * Z * zk, rot, Vector2(Z * zk * sx, Z * zk))
		# motor alevi (titreyen, boyu degisken)
		var fl := (1.0 + flame_k) * (0.85 + 0.3 * frng.randf())
		var ft := Data.tex("flame_0" if (t / 2) % 2 == 0 else "flame_1")
		var fy := half.y - 2.0
		if ft != null:
			var fs := Vector2(ft.get_width() * 0.55, ft.get_height() * 0.6 * fl)
			draw_texture_rect(ft, Rect2(-fs.x / 2, fy, fs.x, fs.y), false)
		draw_circle(Vector2(0, fy + 2.0), 3.2 * (1.0 + flame_k * 0.4), Color(1, 0.6, 0.2, 0.28))
		draw_circle(Vector2(0, fy + 1.0), 1.8, Color(1, 0.95, 0.7, 0.6))
		draw_texture_rect(tx, Rect2(-half, sz), false)
		# asagi inen kanat tarafinda koyu ton
		if absf(roll) > 0.05:
			var shade := Color(0, 0.02, 0.08, 0.38 * absf(roll))
			if roll > 0.0:
				draw_texture_rect_region(tx, Rect2(0, -half.y, half.x, sz.y), Rect2(tx.get_width() / 2.0, 0, tx.get_width() / 2.0, tx.get_height()), shade)
			else:
				draw_texture_rect_region(tx, Rect2(-half.x, -half.y, half.x, sz.y), Rect2(0, 0, tx.get_width() / 2.0, tx.get_height()), shade)
		# namlu parlamasi
		if int(p["mz"]) > 0 and state == "play":
			_draw_muzzle()
	if int(p["shield"]) > 0:
		_world_xf(sh)
		var a := 0.35 + 0.2 * sin(float(t) * 0.3)
		draw_arc(Vector2(ax, ay), 17.0, 0.0, TAU, 28, Color(0.4, 0.8, 1.0, a), 1.5)

## namlu parlamasi (ucak yerel uzayinda; ucak olcegine gore konumlanir)
func _draw_muzzle() -> void:
	var spec: Dictionary = p["spec"]
	var col := Color(1, 0.9, 0.5)
	var ms := 3.0
	if not spec.is_empty() and str(p["wid"]) == str(spec["w"]):
		col = spec["mz"]
		ms = float(spec["mzs"])
	var pat: Array = p["mzp"]
	var k := float(p["mz"]) / 4.0
	var jit := 0.75 + 0.5 * frng.randf()
	var y0 := -9.0 - float(Data.tex("p_" + str(air["id"])).get_height()) * PLANE_K / 2.0 + 9.0
	if pat.is_empty():
		_flash_at(Vector2(0, y0), ms * k * jit, col)
		return
	for e in pat:
		if int(e[4]) > 1 and int(p["vc"]) % int(e[4]) != 0:
			continue
		_flash_at(Vector2(float(e[0]) * 0.86, y0 + 1.0), ms * k * jit * (1.4 if str(e[5]) != "" else 1.0) * 0.8, col)

func _flash_at(c: Vector2, r: float, col: Color) -> void:
	draw_circle(c, r * 1.5, Color(col.r, col.g, col.b, 0.25))
	draw_circle(c, r * 0.9, Color(col.r, col.g, col.b, 0.6))
	draw_circle(c, r * 0.45, Color(1, 1, 0.95, 0.95))

## oyuncu mermisi: kucuk parlak cekirdek + glow + iz (sprite yoksa kodla)
func _draw_pbullet(b: Dictionary) -> void:
	var spec: Variant = b["sp"]
	if spec == null:
		_spr(b["spr"], b["x"], b["y"], 0.42)
		return
	var pos := Vector2(b["x"], b["y"])
	var v := Vector2(b["vx"], b["vy"])
	var dir := v.normalized()
	var col: Color = spec["col"]
	var glow: Color = spec["glow"]
	var own: bool = b["sty"] == spec["sty"]
	var wd: float = spec["wd"] if own else (2.0 if b["sty"] == "missile" else 2.2)
	var ln: float = spec["len"] if own else 10.0
	var tr: float = spec["tr"] if own else 8.0
	match str(b["sty"]):
		"tracer":
			draw_line(pos, pos - dir * (ln + tr), Color(glow.r, glow.g, glow.b, 0.45), wd * 2.0)
			draw_line(pos, pos - dir * ln, col, wd)
			draw_circle(pos, wd * 0.9, Color(1, 1, 1))
		"orb":
			draw_line(pos, pos - dir * tr * 1.4, Color(glow.r, glow.g, glow.b, 0.35), wd * 1.4)
			draw_circle(pos, wd * 1.9, Color(glow.r, glow.g, glow.b, 0.3))
			draw_circle(pos, wd, col)
			draw_circle(pos, wd * 0.45, Color(1, 1, 1))
		"missile":
			var back := pos - dir * ln
			var fl := 0.7 + 0.6 * frng.randf()
			draw_line(back, back - dir * (tr * fl), Color(glow.r, glow.g, glow.b, 0.5), wd * 1.6)
			draw_line(back - dir * (tr * fl), back - dir * (tr * 2.0), Color(0.7, 0.7, 0.7, 0.25), wd * 1.3)
			draw_line(pos, back, col, wd)
			draw_circle(pos, wd * 0.7, Color(1, 0.4, 0.3))
			draw_circle(back, wd * 0.9 * fl, Color(1, 0.75, 0.3, 0.8))
		"laser":
			draw_line(pos, pos - dir * ln, Color(glow.r, glow.g, glow.b, 0.4), wd * 3.0)
			draw_line(pos, pos - dir * ln, glow, wd * 1.6)
			draw_line(pos, pos - dir * ln, Color(1, 1, 1), maxf(0.8, wd * 0.7))
		"plasma":
			var pr := wd * (1.0 + 0.12 * sin(float(t) * 0.6 + float(b["x"]) * 0.1))
			draw_line(pos, pos - dir * tr * 1.8, Color(glow.r, glow.g, glow.b, 0.3), pr * 1.4)
			draw_circle(pos, pr * 1.9, Color(glow.r, glow.g, glow.b, 0.22))
			draw_circle(pos, pr * 1.2, Color(glow.r, glow.g, glow.b, 0.6))
			draw_circle(pos, pr * 0.7, col)
			draw_circle(pos, pr * 0.3, Color(1, 1, 1))
		_:
			draw_circle(pos, 1.6, col)

func _draw_fx(f: Dictionary) -> void:
	var a: int = f["age"]
	if a < 0:
		return
	var tt: float = float(a) / float(f["life"])
	match f["k"]:
		"boom":
			var s: float = float(f["size"])
			var pos := Vector2(f["x"], f["y"])
			var inv := 1.0 - tt
			# ates topu: buyuyen kor-kirmizi -> turuncu -> sari katmanlar
			var r := s * (0.35 + tt * 0.85)
			draw_circle(pos, r * 1.15, Color(0.45, 0.08, 0.04, inv * 0.55))
			draw_circle(pos + Vector2(0, -tt * s * 0.25), r, Color(0.85, 0.22, 0.06, inv * 0.85))
			draw_circle(pos, r * 0.78, Color(1.0, 0.5, 0.1, inv))
			draw_circle(pos, r * 0.52, Color(1.0, 0.8, 0.28, minf(1.0, inv * 1.3)))
			# beyaz-sari cekirdek flas (ilk kareler)
			if tt < 0.3:
				var k := 1.0 - tt / 0.3
				draw_circle(pos, s * (0.4 + tt * 1.6), Color(1.0, 0.95, 0.7, k * 0.55))
				draw_circle(pos, s * 0.3 * (0.5 + k), Color(1.0, 1.0, 0.95, k))
		"spark":
			draw_rect(Rect2(f["x"], f["y"], 1.4, 1.4), Color(1, 0.85, 0.4, 1.0 - tt))
		"debris":
			var hot := clampf(1.0 - tt * 1.5, 0.0, 1.0)
			var sz: float = f["s"]
			var c := Color(0.25 + 0.75 * hot, 0.2 + 0.55 * hot, 0.15 + 0.2 * hot, 1.0 - tt * 0.7)
			draw_line(Vector2(f["x"], f["y"]), Vector2(float(f["x"]) - float(f["vx"]) * 2.0, float(f["y"]) - float(f["vy"]) * 2.0), c, sz)
		"smoke":
			var warm := clampf(1.0 - tt * 3.0, 0.0, 1.0)
			var c2 := Color(0.16 + 0.35 * warm, 0.15 + 0.2 * warm, 0.15 + 0.05 * warm, (1.0 - tt) * (0.55 if warm < 0.1 else 0.7))
			draw_circle(Vector2(f["x"], f["y"]), float(f["r"]) * (0.6 + tt * 0.8), c2)
		"ring":
			var col: Color = f.get("col", Color(1, 0.9, 0.6))
			draw_arc(Vector2(f["x"], f["y"]), float(f["size"]) * tt, 0.0, TAU, 40, Color(col.r, col.g, col.b, 1.0 - tt), float(f.get("wd", 3.0)))
		"wind":
			draw_line(Vector2(f["x"], f["y"]), Vector2(f["x"], float(f["y"]) + 10.0), Color(1, 0.8, 0.5, (1.0 - tt) * 0.5), 1.5)

## gecis sahnesi hiz cizgileri (ekran uzayi; kayitsiz, t'den turetilir)
func _draw_speed_lines() -> void:
	var kk := clampf(float(state_t - CLEAR_CENTER) / float(CLEAR_END - CLEAR_CENTER), 0.0, 1.0)
	for i in 26:
		var x := fposmod(float(i) * 37.3 + float(i * i) * 5.1, 960.0)
		var spd := 14.0 + float(i % 5) * 9.0
		var y := fposmod(float(t) * spd * (0.5 + kk) + float(i) * 91.7, 620.0) - 40.0
		var ln := 24.0 + 10.0 * float(i % 4) * (0.5 + kk * 2.0)
		draw_line(Vector2(x, y), Vector2(x, y + ln), Color(1, 1, 1, 0.08 + 0.22 * kk), 1.5)

## patron uyari vinyeti: siren (40 adim bip, 20 adim sessiz) ile senkron kirmizi yanip sonme
func _warn_pulse() -> float:
	var cyc := warn_t % 60
	if cyc < 40:
		return maxf(0.0, 1.0 - fposmod(float(cyc), 13.3) / 13.3)
	return 0.12

func _draw_warn_vignette() -> void:
	var pl := _warn_pulse()
	var fade := clampf(float(warn_t) / 20.0, 0.0, 1.0)
	for i in 3:
		var a := (0.1 + 0.4 * pl) * fade * (1.0 - float(i) / 3.0)
		draw_rect(Rect2(i * 20.0 + 10.0, i * 16.0 + 8.0, 960.0 - i * 40.0 - 20.0, 540.0 - i * 32.0 - 16.0), Color(1, 0.05, 0.05, a), false, 20.0)
	if pl > 0.6:
		draw_rect(Rect2(0, 0, 960, 540), Color(1, 0.1, 0.1, (pl - 0.6) * 0.18 * fade))

# ---------------- HUD ----------------
func _text_w(text: String, size: int) -> float:
	var key := "%d|%s" % [size, text]
	if _tw_cache.has(key):
		return _tw_cache[key]
	if _tw_cache.size() > 120:
		_tw_cache.clear()
	var w := ThemeDB.fallback_font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	_tw_cache[key] = w
	return w

## metin kutusu: hizaya gore (l/r/c) soldaki x hesaplanir ve ekran (0..960) icinde tutulur
func text_rect(text: String, size: int, anchor: String, x: float, y: float) -> Rect2:
	var w := _text_w(text, size)
	var x0 := x
	match anchor:
		"r": x0 = x - w
		"c": x0 = x - w / 2.0
	x0 = clampf(x0, 4.0, maxf(4.0, 956.0 - w))
	return Rect2(x0, y - size, w, size + 4)

func draw_text_l(text: String, size: int, x: float, y: float, col: Color) -> void:
	var r := text_rect(text, size, "l", x, y)
	draw_string(ThemeDB.fallback_font, Vector2(r.position.x, y), text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, col)

func draw_text_r(text: String, size: int, right_x: float, y: float, col: Color) -> void:
	var r := text_rect(text, size, "r", right_x, y)
	draw_string(ThemeDB.fallback_font, Vector2(r.position.x, y), text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, col)

func draw_text_c(text: String, size: int, cx: float, y: float, col: Color) -> void:
	var sz := size
	while sz > 12 and _text_w(text, sz) > 920.0:
		sz -= 2
	var r := text_rect(text, sz, "c", cx, y)
	draw_string(ThemeDB.fallback_font, Vector2(r.position.x, y), text, HORIZONTAL_ALIGNMENT_LEFT, -1, sz, col)

func _hud_score() -> String:
	return "%s %07d" % [I18n.t("score"), score]

func _hud_combo() -> String:
	return "%s %d   x%.2f" % [I18n.t("combo"), int(combo), combo]

func _hud_stage() -> String:
	return "%s %d  %s" % [I18n.t("stage"), level_idx + 1, I18n.t("l%d" % (level_idx + 1))]

func _hud_cont() -> String:
	return "%s %d" % [I18n.t("continues"), continues]

func _hud_wep() -> String:
	return "%s %d" % [str(p["wid"]).to_upper(), int(p["wl"])]

## test icin: tum HUD metin kutulari (gercek cizimle ayni yardimcilar)
func hud_layout() -> Array:
	return [text_rect(_hud_score(), 22, "l", 16, 30), text_rect(_hud_combo(), 14, "l", 16, 52),
		text_rect(_hud_stage(), 16, "r", 944, 30), text_rect(_hud_cont(), 14, "r", 944, 52),
		text_rect(_hud_wep(), 14, "r", 944, 520), text_rect(banner, 40, "c", 480, 230)]

func _draw_hud() -> void:
	draw_text_l(_hud_score(), 22, 16, 30, Color(1, 0.96, 0.7))
	draw_text_l(_hud_combo(), 14, 16, 52, Color(0.7, 0.9, 1.0))
	draw_text_r(_hud_stage(), 16, 944, 30, Color(0.8, 0.9, 1.0))
	draw_text_r(_hud_cont(), 14, 944, 52, Color(1, 0.8, 0.6))
	# can cubugu
	var hpf := clampf(float(p["hp"]) / float(p["maxhp"]), 0.0, 1.0)
	draw_rect(Rect2(16, 504, 244, 16), Color(0, 0, 0, 0.6))
	draw_rect(Rect2(18, 506, 240 * hpf, 12), Color(0.9, 0.25, 0.2).lerp(Color(0.3, 0.85, 0.35), hpf))
	draw_text_l(str(air["label"]) + "  LV" + str(air_level), 12, 20, 500, Color(0.85, 0.9, 1.0))
	# bomba gostergesi
	var g := float(p["gauge"]) / 100.0
	draw_rect(Rect2(280, 504, 244, 16), Color(0, 0, 0, 0.6))
	var gc := Color(0.75, 0.5, 1.0) if g < 1.0 else Color(1.0, 0.8, 0.3)
	if g >= 1.0 and (t / 8) % 2 == 0:
		gc = Color(1, 1, 0.8)
	draw_rect(Rect2(282, 506, 240 * g, 12), gc)
	draw_text_l(I18n.t("bomb") + ("  !" if g >= 1.0 else ""), 12, 284, 500, Color(0.9, 0.85, 1.0))
	draw_text_r(_hud_wep(), 14, 944, 520, Color(1, 0.9, 0.6))
	# patron cubugu
	if not boss.is_empty() and float(boss["hp"]) > 0.0 and state == "play":
		var bf := clampf(float(boss["hp"]) / float(boss["maxhp"]), 0.0, 1.0)
		draw_rect(Rect2(280, 14, 400, 10), Color(0, 0, 0, 0.6))
		draw_rect(Rect2(282, 16, 396 * bf, 6), Color(0.9, 0.2, 0.2))
	if banner_t > 0:
		var alpha := clampf(float(banner_t) / 30.0, 0.0, 1.0)
		draw_text_c(banner, 40, 480, 230, Color(1, 0.95, 0.5, alpha))
