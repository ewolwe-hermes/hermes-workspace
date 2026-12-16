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
const TERRAIN := ["farm", "desert", "ocean", "arctic", "lava", "city"]
const DIFF_HP := [0.8, 1.0, 1.25]
const DIFF_FIRE := [1.3, 1.0, 0.8]
const DIFF_DMG := [0.7, 1.0, 1.3]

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
var test_mode := false
var test_vec := Vector2.ZERO
var test_fire := false
var test_bomb := false
var stats := {"shots": 0, "hits": 0, "kills": 0, "bombs": 0, "pickups": 0, "deaths": 0, "max_enemies": 0, "max_ebullets": 0}
var rng := RandomNumberGenerator.new()
var _bomb_ready_said := false
var _prev_bomb := false
var _prev_pause := false

# ---------------- kurulum ----------------
func setup(aircraft_id: String, level_index: int, carry: Dictionary = {}) -> void:
	weapons = Data.weapons()
	edefs = Data.enemies()
	sco = Data.scoring()
	air = Data.aircraft_by_id(aircraft_id)
	air_level = Save.level_of(aircraft_id) if not test_mode else int(carry.get("air_level", 1))
	level_idx = clampi(level_index, 0, Data.levels().size() - 1)
	lv = Data.levels()[level_idx]
	rng.seed = 1000 + level_idx * 77
	var df: int = Settings.difficulty
	var lm := 1.0 + 0.03 * (air_level - 1)
	var spd: float = (1.2 + float(air["speed"]) * 0.28) * lm
	var maxhp: float = float(air["armor"]) * (1.0 + 0.06 * (air_level - 1))
	p = {
		"x": W / 2, "y": H - 40, "spd": spd, "hp": maxhp, "maxhp": maxhp, "cd": 0, "inv": 90, "shield": 0,
		"wid": str(air["weapon"]), "wl": int(carry.get("wl", 1)), "gauge": float(carry.get("gauge", 0.0)),
		"dmgmul": float(air["damage"]) / 8.0 * (1.0 + 0.05 * (air_level - 1)), "cdmul": 8.0 / float(air["fire"]), "bomb_pow": int(air["bomb"]),
		"dmgtaken": DIFF_DMG[df],
	}
	score = int(carry.get("score", 0))
	continues = int(carry.get("continues", 3))
	next_life = (score / int(sco.get("extraLifeEvery", 50000)) + 1) * int(sco.get("extraLifeEvery", 50000))
	bullets.clear(); ebullets.clear(); enemies.clear(); pickups.clear(); fx.clear(); floaters.clear()
	events = _expand_waves(lv["waves"])
	ev_i = 0; t = 0; scroll = 0.0; combo = 1.0; combo_t = 0; kills = 0; hit_taken = false
	boss = {}; state = "play"; state_t = 0; shake = 0.0; flash = 0.0; warned = false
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
	return test_vec if test_mode else Settings.move_vector()

func _fire_held() -> bool:
	return test_fire if test_mode else Input.is_action_pressed("fire")

func _bomb_pressed() -> bool:
	var cur := test_bomb if test_mode else Input.is_action_pressed("bomb")
	var edge := cur and not _prev_bomb
	_prev_bomb = cur
	return edge

# ---------------- ana adim ----------------
func step() -> void:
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
	scroll += float(lv.get("scrollSpeed", 1.0)) * 1.1
	if state == "play":
		_player_step()
		_spawn_step()
	_enemies_step()
	_bullets_step()
	_pickups_step()
	_collide()
	_fx_step()
	if state == "clear" and state_t > 240:
		state = "over"
		level_cleared.emit(_info())
	stats["max_enemies"] = maxi(stats["max_enemies"], enemies.size())
	stats["max_ebullets"] = maxi(stats["max_ebullets"], ebullets.size())

func _info() -> Dictionary:
	return {"score": score, "kills": kills, "no_hit": not hit_taken, "level": level_idx + 1, "continues": continues, "wl": p["wl"], "gauge": p["gauge"], "time": t}

func _player_step() -> void:
	var v := _move_vec()
	p["x"] = clampf(float(p["x"]) + v.x * float(p["spd"]), 12.0, W - 12.0)
	p["y"] = clampf(float(p["y"]) + v.y * float(p["spd"]), 20.0, H - 16.0)
	if p["inv"] > 0: p["inv"] -= 1
	if p["shield"] > 0: p["shield"] -= 1
	if p["cd"] > 0: p["cd"] -= 1
	if combo_t > 0:
		combo_t -= 1
		if combo_t == 0:
			combo = 1.0
	if _fire_held() and p["cd"] <= 0:
		_fire_player()
	if _bomb_pressed():
		_use_bomb()

func _fire_player() -> void:
	var w: Dictionary = weapons[p["wid"]]
	var lvl: Dictionary = w["levels"][clampi(int(p["wl"]) - 1, 0, w["levels"].size() - 1)]
	p["cd"] = maxi(2, int(round(float(lvl["cooldown"]) * float(p["cdmul"]))))
	for b in lvl["bullets"]:
		var ang := deg_to_rad(float(b["angle"]))
		var sp := float(lvl["speed"]) * 1.25
		bullets.append({"x": float(p["x"]) + float(b["dx"]) * 1.2, "y": float(p["y"]) - 12.0, "vx": sin(ang) * sp, "vy": -cos(ang) * sp,
			"dmg": float(lvl["damage"]) * float(p["dmgmul"]), "spr": str(b["sprite"]), "life": 140})
	stats["shots"] += 1
	if not test_mode:
		Audio.sfx("shoot_" + str(p["wid"]), 1.0 + rng.randf_range(-0.04, 0.04), -6.0)

func _use_bomb() -> void:
	if float(p["gauge"]) < 100.0:
		return
	p["gauge"] = 0.0
	_bomb_ready_said = false
	p["inv"] = maxi(int(p["inv"]), 70)
	var pw := int(p["bomb_pow"])
	for e in enemies:
		var d: float = 50.0 + 30.0 * pw
		if e["kind"] == "boss":
			d = float(e["maxhp"]) * 0.04 * pw
		_damage_enemy(e, d, true)
	for b in ebullets:
		_spark(b["x"], b["y"], 3)
	ebullets.clear()
	flash = 1.0
	shake = 22.0
	stats["bombs"] += 1
	fx.append({"k": "ring", "x": p["x"], "y": p["y"], "age": 0, "life": 50, "size": 260.0})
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
			banner = I18n.t("warning"); banner_t = 170
			if not test_mode:
				Audio.sfx("warning"); Audio.play_music("boss")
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
		"boss": return 26.0
		"ground": return 9.0
		_: return 10.0 if e["id"] != "e_bomber" else 15.0

func _enemies_step() -> void:
	var scrollv := float(lv.get("scrollSpeed", 1.0)) * 1.1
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
		# ates
		var f: Variant = e["fire"]
		if f != null and e["y"] > 4.0 and e["y"] < H - 20.0 and state == "play":
			e["cd"] -= 1
			if e["cd"] <= 0:
				var cdv: float = float(f["cooldown"]) / (float(lv.get("fireScale", 1.0)) * (2.0 - float(DIFF_FIRE[Settings.difficulty])) ) * float(DIFF_FIRE[Settings.difficulty])
				e["cd"] = maxi(12, int(cdv))
				_enemy_fire(e, f)
	var keep := []
	for e in enemies:
		if e["y"] > H + 40.0:
			if e["kind"] == "boss":
				keep.append(e)
			continue
		keep.append(e)
	enemies = keep

func _enemy_fire(e: Dictionary, f: Dictionary) -> void:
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
			var n := 10 if e["kind"] != "boss" else 14
			var off := float(e["age"]) * 0.02
			for k in n:
				_ebullet(e, off + TAU * k / n, sp * 0.8, dmg)
	if e["kind"] == "boss" and float(e["hp"]) < float(e["maxhp"]) * 0.5:
		ang = atan2(float(p["y"]) - e["y"], float(p["x"]) - e["x"])
		_ebullet(e, ang, sp * 1.1, dmg)
	if not test_mode and e["y"] > 0:
		Audio.sfx("enemy_shot", 1.0, -10.0)

func _ebullet(e: Dictionary, ang: float, sp: float, dmg: float) -> void:
	if ebullets.size() >= 220:
		return
	ebullets.append({"x": e["x"], "y": float(e["y"]) + 8.0, "vx": cos(ang) * sp, "vy": sin(ang) * sp, "dmg": dmg})

# ---------------- mermiler ----------------
func _bullets_step() -> void:
	var kb := []
	for b in bullets:
		b["x"] += b["vx"]; b["y"] += b["vy"]; b["life"] -= 1
		if b["life"] > 0 and b["y"] > -20.0 and b["y"] < H + 20.0 and b["x"] > -20.0 and b["x"] < W + 20.0:
			kb.append(b)
	bullets = kb
	var ke := []
	for b in ebullets:
		b["x"] += b["vx"]; b["y"] += b["vy"]
		if b["y"] > -20.0 and b["y"] < H + 20.0 and b["x"] > -20.0 and b["x"] < W + 20.0:
			ke.append(b)
	ebullets = ke

# ---------------- carpisma ----------------
func _collide() -> void:
	var dead_b := {}
	for i in bullets.size():
		var b: Dictionary = bullets[i]
		for e in enemies:
			if e["kind"] == "boss" and e["y"] < 6.0:
				continue
			var r := _enemy_radius(e) + 2.0
			var dx: float = b["x"] - e["x"]
			var dy: float = b["y"] - e["y"]
			if dx * dx + dy * dy < r * r:
				dead_b[i] = true
				stats["hits"] += 1
				e["hitf"] = 3
				p["gauge"] = minf(100.0, float(p["gauge"]) + 1.4 + combo * 0.25)
				_damage_enemy(e, float(b["dmg"]), false)
				_spark(b["x"], b["y"], 2)
				if not test_mode:
					Audio.sfx("hit", 1.0 + rng.randf_range(-0.1, 0.1), -12.0)
				break
	if not dead_b.is_empty():
		var nb := []
		for i in bullets.size():
			if not dead_b.has(i):
				nb.append(bullets[i])
		bullets = nb
	_check_bomb_ready()
	if state != "play":
		return
	# dusman mermisi ve govde carpismasi
	var hit_r := 4.5
	var nb2 := []
	for b in ebullets:
		var dx: float = b["x"] - p["x"]
		var dy: float = b["y"] - p["y"]
		if dx * dx + dy * dy < hit_r * hit_r:
			_hurt(float(b["dmg"]))
		else:
			nb2.append(b)
	ebullets = nb2
	for e in enemies:
		if e["kind"] == "ground":
			continue
		var r := _enemy_radius(e) * 0.8 + 5.0
		var dx: float = e["x"] - p["x"]
		var dy: float = e["y"] - p["y"]
		if dx * dx + dy * dy < r * r:
			_hurt(10.0)
			if e["kind"] != "boss":
				_damage_enemy(e, 9999.0, false)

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
	fx.append({"k": "boom", "x": p["x"], "y": p["y"], "age": 0, "life": 20, "size": 10.0})
	if not test_mode:
		Audio.sfx("hurt"); Settings.vibrate(140, 0.7)
	if float(p["hp"]) <= 0.0:
		_die()

func _die() -> void:
	stats["deaths"] += 1
	fx.append({"k": "boom", "x": p["x"], "y": p["y"], "age": 0, "life": 40, "size": 26.0})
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
	if float(e["hp"]) <= 0.0:
		return
	e["hp"] = float(e["hp"]) - dmg
	if float(e["hp"]) > 0.0:
		return
	var k: String = e["kind"]
	kills += 1
	stats["kills"] += 1
	var bonus: int = int(sco.get("killBonus", {}).get(k, 0))
	var pts := int(float(e["score"]) * combo) + bonus
	_add_score(pts)
	floaters.append({"x": e["x"], "y": e["y"], "txt": str(pts), "age": 0})
	combo = minf(float(sco.get("comboMax", 5)), combo + float(sco.get("comboStep", 0.25)))
	combo_t = int(sco.get("comboWindow", 120))
	if not from_bomb:
		p["gauge"] = minf(100.0, float(p["gauge"]) + 6.0)
	if k == "boss":
		for i in 10:
			fx.append({"k": "boom", "x": e["x"] + rng.randf_range(-30, 30), "y": e["y"] + rng.randf_range(-20, 20), "age": -i * 6, "life": 36, "size": rng.randf_range(14, 28)})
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
			Audio.sfx("jingle_clear"); Audio.sfx("explode_l")
			Audio.stop_music()
	else:
		var sz := 12.0 if e["id"] == "e_bomber" or k == "ground" else 9.0
		fx.append({"k": "boom", "x": e["x"], "y": e["y"], "age": 0, "life": 26, "size": sz})
		if not from_bomb and rng.randf() < 0.13:
			_drop(e["x"], e["y"], false)
		if not test_mode:
			Audio.sfx("explode_s" if sz < 11.0 else "explode_l", 1.0 + rng.randf_range(-0.1, 0.1), -4.0)
	e["dead"] = true
	var alive := []
	for o in enemies:
		if not o.get("dead", false):
			alive.append(o)
	enemies = alive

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

# ---------------- kutular ----------------
func _drop(x: float, y: float, force: bool) -> void:
	var r := rng.randf()
	var tp := "pw_weapon" if r < 0.5 else ("pw_health" if r < 0.78 else "pw_shield")
	pickups.append({"x": x, "y": y, "type": tp, "age": 0})

func _pickups_step() -> void:
	var keep := []
	for k in pickups:
		k["age"] += 1
		k["y"] += 0.7
		var dx: float = k["x"] - p["x"]
		var dy: float = k["y"] - p["y"]
		if dx * dx + dy * dy < 16.0 * 16.0 and state == "play":
			_collect(k)
		elif k["y"] < H + 20.0:
			keep.append(k)
	pickups = keep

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
func _spark(x: float, y: float, n: int) -> void:
	for i in n:
		fx.append({"k": "spark", "x": x, "y": y, "vx": rng.randf_range(-1.6, 1.6), "vy": rng.randf_range(-2.0, 0.4), "age": 0, "life": 14})

func _fx_step() -> void:
	var keep := []
	for f in fx:
		f["age"] += 1
		if f["k"] == "spark":
			f["x"] += f["vx"]; f["y"] += f["vy"]; f["vy"] += 0.1
		if f["age"] < f["life"]:
			keep.append(f)
	fx = keep
	var kf := []
	for fl in floaters:
		fl["age"] += 1
		fl["y"] -= 0.4
		if fl["age"] < 50:
			kf.append(fl)
	floaters = kf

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

func _draw() -> void:
	if lv.is_empty():
		return
	var sh := Vector2.ZERO
	if Settings.shake and shake > 0.0:
		sh = Vector2(rng.randf_range(-1, 1), rng.randf_range(-1, 1)) * shake * 0.5
	# zemin (ekran uzayi, 1 piksel = 1 ekran pikseli)
	draw_set_transform(sh, 0.0, Vector2.ONE)
	var tname: String = "tile_" + str(TERRAIN[level_idx % TERRAIN.size()])
	var tt := Data.tex(tname)
	if tt != null:
		var off := fposmod(scroll * Z, 32.0)
		texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
		draw_texture_rect(tt, Rect2(-40, off - 32.0, 1040, 620), true)
	draw_set_transform(sh, 0.0, Vector2(Z, Z))
	for e in enemies:
		if e["kind"] == "ground":
			_draw_enemy(e)
	for k in pickups:
		var bob := sin(float(k["age"]) * 0.12) * 1.5
		_spr(k["type"], k["x"], float(k["y"]) + bob, 0.5)
	for b in bullets:
		_spr(b["spr"], b["x"], b["y"], 0.5)
	for e in enemies:
		if e["kind"] != "ground":
			_draw_enemy(e)
	for b in ebullets:
		_spr("e_shot", b["x"], b["y"], 0.5)
	# oyuncu
	if state == "play" or state == "clear":
		var blink: bool = int(p["inv"]) > 0 and (t / 3) % 2 == 0
		var ax: float = p["x"]
		var ay: float = p["y"]
		draw_set_transform(sh + Vector2(2, 5) * Z, 0.0, Vector2(Z, Z))
		_spr("p_" + str(air["id"]), ax, ay, 0.5, false, Color(0, 0, 0, 0.35))
		draw_set_transform(sh, 0.0, Vector2(Z, Z))
		if not blink:
			_spr("flame_0" if (t / 3) % 2 == 0 else "flame_1", ax, ay + 18.0, 0.5)
			_spr("p_" + str(air["id"]), ax, ay, 0.5)
		if int(p["shield"]) > 0:
			var a := 0.35 + 0.2 * sin(float(t) * 0.3)
			draw_arc(Vector2(ax, ay), 20.0, 0.0, TAU, 28, Color(0.4, 0.8, 1.0, a), 2.0)
	for f in fx:
		_draw_fx(f)
	for fl in floaters:
		draw_string(ThemeDB.fallback_font, Vector2(fl["x"] - 8, fl["y"]), fl["txt"], HORIZONTAL_ALIGNMENT_LEFT, -1, 7, Color(1, 0.95, 0.5, 1.0 - float(fl["age"]) / 50.0))
	# ekran isigi
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	if flash > 0.0:
		draw_rect(Rect2(0, 0, 960, 540), Color(1, 0.95, 0.8, flash * 0.7))
	_draw_hud()

func _draw_enemy(e: Dictionary) -> void:
	var mod := Color(1, 0.6, 0.6) if int(e["hitf"]) > 0 else Color.WHITE
	var k := 0.5 if e["kind"] != "boss" else 1.0
	_spr(e["spr"], e["x"], e["y"], k, e["kind"] == "air" or e["kind"] == "boss", mod)

func _draw_fx(f: Dictionary) -> void:
	var a: int = f["age"]
	if a < 0:
		return
	var tt: float = float(a) / float(f["life"])
	match f["k"]:
		"boom":
			var s: float = float(f["size"])
			var pos := Vector2(f["x"], f["y"])
			draw_circle(pos + Vector2(0, -tt * s * 0.6), s * (0.5 + tt * 0.9), Color(0.25, 0.22, 0.22, (1.0 - tt) * 0.7))
			draw_circle(pos, s * (0.35 + tt * 0.8), Color(0.93, 0.42, 0.12, (1.0 - tt)))
			draw_circle(pos, s * (0.25 + tt * 0.5), Color(1.0, 0.8, 0.25, (1.0 - tt)))
			draw_circle(pos, s * 0.25 * (1.0 - tt), Color(1.0, 0.97, 0.8, 1.0 - tt))
		"spark":
			draw_rect(Rect2(f["x"], f["y"], 1.4, 1.4), Color(1, 0.85, 0.4, 1.0 - tt))
		"ring":
			draw_arc(Vector2(f["x"], f["y"]), float(f["size"]) * tt, 0.0, TAU, 48, Color(1, 0.9, 0.6, 1.0 - tt), 3.0)

func _draw_hud() -> void:
	var font := ThemeDB.fallback_font
	var col := Color(1, 0.96, 0.7)
	draw_string(font, Vector2(16, 30), "%s %07d" % [I18n.t("score"), score], HORIZONTAL_ALIGNMENT_LEFT, -1, 22, col)
	draw_string(font, Vector2(16, 52), "%s %d   x%.2f" % [I18n.t("combo"), int(combo * 100) if false else int(combo), combo], HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color(0.7, 0.9, 1.0))
	draw_string(font, Vector2(944, 30), "%s %d  %s" % [I18n.t("stage"), level_idx + 1, I18n.t("l%d" % (level_idx + 1))], HORIZONTAL_ALIGNMENT_RIGHT, -1, 16, Color(0.8, 0.9, 1.0))
	draw_string(font, Vector2(944, 52), "%s %d" % [I18n.t("continues"), continues], HORIZONTAL_ALIGNMENT_RIGHT, -1, 14, Color(1, 0.8, 0.6))
	# can cubugu
	var hpf := clampf(float(p["hp"]) / float(p["maxhp"]), 0.0, 1.0)
	draw_rect(Rect2(16, 504, 244, 16), Color(0, 0, 0, 0.6))
	draw_rect(Rect2(18, 506, 240 * hpf, 12), Color(0.9, 0.25, 0.2).lerp(Color(0.3, 0.85, 0.35), hpf))
	draw_string(font, Vector2(20, 500), str(air["label"]) + "  LV" + str(air_level), HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color(0.85, 0.9, 1.0))
	# bomba gostergesi
	var g := float(p["gauge"]) / 100.0
	draw_rect(Rect2(280, 504, 244, 16), Color(0, 0, 0, 0.6))
	var gc := Color(0.75, 0.5, 1.0) if g < 1.0 else Color(1.0, 0.8, 0.3)
	if g >= 1.0 and (t / 8) % 2 == 0:
		gc = Color(1, 1, 0.8)
	draw_rect(Rect2(282, 506, 240 * g, 12), gc)
	draw_string(font, Vector2(284, 500), I18n.t("bomb") + ("  !" if g >= 1.0 else ""), HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color(0.9, 0.85, 1.0))
	draw_string(font, Vector2(944, 520), "%s %d" % [str(p["wid"]).to_upper(), int(p["wl"])], HORIZONTAL_ALIGNMENT_RIGHT, -1, 14, Color(1, 0.9, 0.6))
	# patron cubugu
	if not boss.is_empty() and float(boss["hp"]) > 0.0 and state == "play":
		var bf := clampf(float(boss["hp"]) / float(boss["maxhp"]), 0.0, 1.0)
		draw_rect(Rect2(280, 14, 400, 10), Color(0, 0, 0, 0.6))
		draw_rect(Rect2(282, 16, 396 * bf, 6), Color(0.9, 0.2, 0.2))
	if banner_t > 0:
		var alpha := clampf(float(banner_t) / 30.0, 0.0, 1.0)
		draw_string(font, Vector2(0, 230), banner, HORIZONTAL_ALIGNMENT_CENTER, 960, 40, Color(1, 0.95, 0.5, alpha))
