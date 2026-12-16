extends Node
## Oyun testi: botla 6 bolum x birkac ucak, bomba, puanlama, olum/devam, sinirlar, NaN.

var fails := 0
var passes := 0

func ok(cond: bool, msg: String) -> void:
	if cond:
		passes += 1
	else:
		fails += 1
		print("[FAIL] ", msg)

func _ready() -> void:
	call_deferred("_run")

func bot(g: Game, immortal: bool) -> void:
	var tx: float = g.p["x"]
	var best := 99999.0
	for e in g.enemies:
		if e["kind"] == "ground":
			continue
		var d: float = absf(float(e["x"]) - float(g.p["x"])) + maxf(0.0, 70.0 - float(e["y"]))
		if float(e["y"]) > 0.0 and d < best:
			best = d
			tx = e["x"]
	var dx := tx - float(g.p["x"])
	g.test_vec = Vector2(clampf(dx / 14.0, -1.0, 1.0), clampf((200.0 - float(g.p["y"])) / 20.0, -1.0, 1.0))
	g.test_fire = true
	g.test_bomb = float(g.p["gauge"]) >= 100.0 and (g.enemies.size() >= 2 or not g.boss.is_empty())
	if immortal:
		g.p["hp"] = g.p["maxhp"]

func run_level(aircraft: String, lvl: int, immortal: bool, max_steps: int, diff := 1) -> Dictionary:
	get_tree().root.get_node("Settings").difficulty = diff
	var g := Game.new()
	g.test_mode = true
	g.setup(aircraft, lvl, {"continues": 3})
	var res := {"cleared": false, "over": false, "info": {}}
	g.level_cleared.connect(func(i): res["cleared"] = true; res["info"] = i)
	g.game_over.connect(func(i): res["over"] = true; res["info"] = i)
	var nan := false
	var steps := 0
	while steps < max_steps and not res["cleared"] and not res["over"]:
		bot(g, immortal)
		g.step()
		steps += 1
		if is_nan(float(g.p["x"])) or is_nan(float(g.p["y"])) or is_nan(float(g.p["hp"])):
			nan = true
			break
	res["steps"] = steps
	res["nan"] = nan
	res["g"] = g
	return res

func _run() -> void:
	var s: Node = get_tree().root.get_node("Settings")
	s.language = "en"
	var data_ok := Data.aircraft().size() == 14 and Data.levels().size() == 6 and Data.weapons().size() == 4 and Data.enemies().size() == 9
	ok(data_ok, "veri yuklendi (14 ucak, 6 bolum, 4 silah, 9 dusman)")
	# varlik dosyalari
	var missing := []
	for a in Data.aircraft():
		if Data.tex("p_" + a["id"]) == null:
			missing.append("p_" + a["id"])
	for n in ["tile_farm", "tile_desert", "tile_ocean", "tile_arctic", "tile_lava", "tile_city", "b_twin", "b_spread", "b_missile", "b_laser", "e_shot", "flame_0", "flame_1", "pw_weapon", "pw_health", "pw_shield", "boss1", "boss2", "boss3", "e_prop", "e_jet", "e_bomber", "g_tank", "g_aa", "g_turret", "hangar_bg", "intro_1", "intro_6"]:
		if Data.tex(n) == null:
			missing.append(n)
	ok(missing.is_empty(), "gorseller yuklendi, eksik=" + str(missing))
	# aircraft_v2 tutarliligi
	var unl := {}
	for a in Data.aircraft():
		unl[int(a["unlock"])] = int(unl.get(int(a["unlock"]), 0)) + 1
		ok(Data.weapons().has(a["weapon"]), "ucak silahi var: " + a["id"])
	ok(int(unl.get(0, 0)) == 4, "baslangicta 4 ucak acik")
	# 6 bolum x olumsuz bot
	for li in range(6):
		var r := run_level("f16", li, true, 40000)
		var g: Game = r["g"]
		ok(r["cleared"], "bolum %d bitti (f16, olumsuz) adim=%d puan=%d oldurme=%d bomba=%d" % [li + 1, r["steps"], g.score, g.stats["kills"], g.stats["bombs"]])
		ok(not r["nan"], "NaN yok bolum %d" % (li + 1))
		ok(g.stats["max_ebullets"] <= 220, "dusman mermisi siniri bolum %d (%d)" % [li + 1, g.stats["max_ebullets"]])
		ok(g.stats["max_enemies"] < 60, "dusman sayisi makul bolum %d (%d)" % [li + 1, g.stats["max_enemies"]])
		ok(g.boss.is_empty() or float(g.boss["hp"]) <= 0.0, "patron oldu bolum %d" % (li + 1))
		g.free()
	# 14 ucak, 1. ve 6. bolum
	for a in Data.aircraft():
		for li in [0, 5]:
			var r2 := run_level(a["id"], li, true, 60000)
			ok(r2["cleared"] and not r2["nan"], "%s bolum %d bitti (adim %d)" % [a["id"], li + 1, r2["steps"]])
			r2["g"].free()
	# olumlu bot: devam hakki, game over
	var r3 := run_level("zero", 5, false, 80000, 2)
	var g3: Game = r3["g"]
	ok(r3["cleared"] or r3["over"], "olumlu bot: bolum bitti ya da oyun bitti (cleared=%s over=%s, olum=%d)" % [r3["cleared"], r3["over"], g3.stats["deaths"]])
	g3.free()
	# hareketsiz + ateşsiz oyuncu -> game over
	get_tree().root.get_node("Settings").difficulty = 1
	var g4 := Game.new(); g4.test_mode = true; g4.setup("spitfire", 2, {"continues": 2})
	var ov := {"v": false}
	g4.game_over.connect(func(_i): ov["v"] = true)
	for i in 30000:
		g4.test_vec = Vector2.ZERO; g4.test_fire = false; g4.test_bomb = false
		g4.step()
		if ov["v"]: break
	var over: bool = ov["v"]
	ok(over, "pasif oyuncu game over (olum=%d, devam=%d)" % [g4.stats["deaths"], g4.continues])
	g4.free()
	# bomba mekanigi
	var g5 := Game.new(); g5.test_mode = true; g5.setup("mosquito", 1, {})
	g5.p["gauge"] = 100.0
	for i in 400:
		g5.test_vec = Vector2.ZERO; g5.test_fire = false
		g5.step()
	g5._spawn_enemy("e_jet", 240.0, "straight"); g5._spawn_enemy("e_jet", 120.0, "straight")
	g5.ebullets.append({"x": 100.0, "y": 100.0, "vx": 0.0, "vy": 1.0, "dmg": 5.0})
	var n_before := g5.enemies.size()
	g5.test_bomb = true; g5.step()
	ok(g5.enemies.size() < n_before and g5.ebullets.is_empty() and float(g5.p["gauge"]) == 0.0 and g5.stats["bombs"] == 1, "bomba: dusman ve mermi temizler, gosterge sifirlanir")
	g5.test_bomb = false; g5.step()
	g5.test_bomb = true; g5.step()
	ok(g5.stats["bombs"] == 1, "bomba: gosterge bos iken atilmaz")
	g5.free()
	# bomba gostergesi vurusla dolar
	var g6 := Game.new(); g6.test_mode = true; g6.setup("p51", 0, {})
	var g0 := float(g6.p["gauge"])
	for i in 900:
		bot(g6, true); g6.step()
	ok(float(g6.p["gauge"]) > g0 or g6.stats["bombs"] > 0, "vurus bomba gostergesini doldurur (gosterge=%.0f bomba=%d)" % [g6.p["gauge"], g6.stats["bombs"]])
	g6.free()
	# puanlama: kombo ve ekstra hak
	var g7 := Game.new(); g7.test_mode = true; g7.setup("f86", 0, {"score": 49900, "continues": 3})
	g7._add_score(200)
	ok(g7.continues == 4, "ekstra hak her 50000 puanda (devam=%d)" % g7.continues)
	g7.combo = 1.0
	g7._spawn_enemy("e_prop", 200.0, "straight")
	var s0 := g7.score
	g7._damage_enemy(g7.enemies[0], 9999.0, false)
	ok(g7.score > s0 and g7.combo > 1.0, "oldurme puan ve kombo artirir")
	g7.free()
	# 5 dilde afis metinleri (Game kullanir)
	var I = get_tree().root.get_node("I18n")
	for l in I.LANGS:
		I.set_lang(l)
		var gg := Game.new(); gg.test_mode = true; gg.setup("zero", 0, {})
		ok(gg.banner.contains("1"), "bolum metni " + l)
		gg.free()
	I.set_lang("en")
	print("GAME: ", passes, " gecti, ", fails, " kaldi")
	get_tree().quit(0 if fails == 0 else 1)
