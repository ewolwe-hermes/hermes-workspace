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
	# --- yeni davranislar ---
	await _yeni_testler()
	print("GAME: ", passes, " gecti, ", fails, " kaldi")
	get_tree().quit(0 if fails == 0 else 1)

func _yeni_testler() -> void:
	var I = get_tree().root.get_node("I18n")
	# 1) yatis (roll): isaret ve buyukluk, yumusak gecis, duz giderken sifira doner
	var gr := Game.new(); gr.test_mode = true; gr.setup("f16", 0, {})
	gr.test_vec = Vector2(1, 0)
	gr.step()
	var r1: float = gr.p["roll"]
	for i in 40: gr.step()
	ok(r1 > 0.0 and r1 < 0.5 and float(gr.p["roll"]) > 0.9, "roll saga: yumusak gecis (ilk=%.2f son=%.2f)" % [r1, gr.p["roll"]])
	gr.test_vec = Vector2(-1, 0)
	for i in 60: gr.step()
	ok(float(gr.p["roll"]) < -0.9, "roll sola negatif (%.2f)" % gr.p["roll"])
	gr.test_vec = Vector2.ZERO
	for i in 60: gr.step()
	ok(absf(float(gr.p["roll"])) < 0.05, "duz giderken roll sifira doner (%.3f)" % gr.p["roll"])
	gr.free()
	# 2/3) her ucagin kendine ozgun deseni, hasar butcesi dengeli
	var sigs := {}
	var lo := 9.0
	var hi := 0.0
	for a in Data.aircraft():
		ok(str(a.get("shot", "")) == str(a["id"]) and Game.shots().has(a["id"]), "ucak atis deseni tanimli: " + a["id"])
		for lvl in [1, 2, 3]:
			var g := Game.new(); g.test_mode = true; g.setup(a["id"], 0, {"wl": lvl})
			var dmg := 0.0
			var cds := 0
			var sig := ""
			for v in 60:
				g.p["cd"] = 0
				var n0 := g.bullets.size()
				g._fire_player()
				for bi in range(n0, g.bullets.size()):
					dmg += float(g.bullets[bi]["dmg"])
					if v < 6: sig += "%d/%d/%s;" % [roundi(g.bullets[bi]["vx"] * 10), roundi(g.bullets[bi]["x"] - g.p["x"]), g.bullets[bi]["sty"]]
				cds += int(g.p["cd"])
			var w: Dictionary = Data.weapons()[a["weapon"]]
			var lv_: Dictionary = w["levels"][lvl - 1]
			var base_cd: float = float(lv_["cooldown"]) * float(g.p["cdmul"])
			var base_dps: float = float(lv_["bullets"].size()) * float(lv_["damage"]) * float(g.p["dmgmul"]) / base_cd
			var dps: float = dmg / float(cds)
			var ratio := dps / base_dps
			lo = minf(lo, ratio); hi = maxf(hi, ratio)
			if lvl == 3: sigs[a["id"]] = sig
			if lvl > 1:
				ok(g.bullets.size() > 0, "silah seviyesi %d atis yapar: %s" % [lvl, a["id"]])
			g.free()
	ok(lo > 0.6 and hi < 1.5, "atis DPS'i taban silaha gore dengeli (%.2f..%.2f)" % [lo, hi])
	var uniq := {}
	for k in sigs: uniq[sigs[k]] = true
	ok(uniq.size() == 14, "14 ucagin 14 farkli atis deseni (%d)" % uniq.size())
	# silah seviyesi desenleri guclendirir (mermi sayisi/hasar artar)
	var gl := Game.new(); gl.test_mode = true; gl.setup("p51", 0, {"wl": 1})
	gl.p["cd"] = 0; gl._fire_player(); var n1 := gl.bullets.size()
	gl.bullets.clear(); gl.p["wl"] = 3; gl.p["cd"] = 0; gl._fire_player()
	ok(gl.bullets.size() > n1, "silah seviyesi mermi sayisini artirir (%d -> %d)" % [n1, gl.bullets.size()])
	gl.free()
	# 4) efekt siniri ve parcacik hafifligi
	var gf := Game.new(); gf.test_mode = true; gf.setup("f22", 0, {})
	for i in 60: gf._explode(240.0, 100.0, 30.0, true)
	ok(gf.fx.size() <= Game.FX_MAX + 60, "efekt siniri (%d)" % gf.fx.size())
	for i in 200: gf.step()
	ok(gf.fx.size() < 120, "efektler sonunda temizlenir (%d)" % gf.fx.size())
	var f0 := gf.fx.size()
	gf._explode(100.0, 100.0, 22.0, true)
	ok(gf.fx.size() > f0 + 5, "patlama cok parcali (boom+halka+duman+enkaz)")
	gf.free()
	# 7) ozet sayaclari
	var gk := Game.new(); gk.test_mode = true; gk.setup("zero", 0, {})
	gk._spawn_enemy("e_prop", 100.0, "straight"); gk._spawn_enemy("e_jet", 200.0, "straight"); gk._spawn_enemy("g_tank", 300.0, "straight")
	gk.p["gauge"] = 100.0
	var en: Array = gk.enemies.duplicate()
	for e in en: e["y"] = 80.0
	gk.test_bomb = true; gk.step()
	var inf: Dictionary = gk._info()
	ok(inf["air_kills"] + inf["ground_kills"] + inf["boss_kills"] == inf["kills"] and inf["kills"] >= 2, "ozet sayaclari tutarli (hava %d yer %d patron %d toplam %d)" % [inf["air_kills"], inf["ground_kills"], inf["boss_kills"], inf["kills"]])
	gk._spawn_enemy("g_tank", 300.0, "straight"); gk._damage_enemy(gk.enemies[gk.enemies.size() - 1], 9999.0, false)
	ok(gk._info()["ground_kills"] == inf["ground_kills"] + 1, "yer hedefi sayaci artar")
	gk.free()
	# 5/6) patron uyarisi + bolum sonu gecis sahnesi
	var gb := Game.new(); gb.test_mode = true; gb.setup("f22", 0, {"continues": 3})
	var res := {"cleared": false}
	gb.level_cleared.connect(func(i): res["cleared"] = true; res["info"] = i)
	var saw_warn := false
	var smax := 1.0
	var guard := 0
	while gb.boss.is_empty() and guard < 40000:
		gb.test_vec = Vector2.ZERO; gb.test_fire = false; gb.p["hp"] = gb.p["maxhp"]
		gb.step(); guard += 1
		if gb.warned: saw_warn = true; smax = maxf(smax, gb.smul)
	ok(saw_warn and smax < 1.05, "patron uyarisi: zemin hizi sabit, takilma hissi yok (max x%.2f)" % smax)
	ok(gb._warn_pulse() >= 0.0 and gb.boss_t > 0, "uyari vinyeti nabzi")
	ok(not gb.boss.is_empty(), "patron geldi")
	gb.test_vec = Vector2(1, 0)
	for i in 30: gb.step()
	gb.test_vec = Vector2.ZERO
	gb.boss["hp"] = 1.0; gb.boss["y"] = 58.0
	gb._damage_enemy(gb.boss, 10.0, false)
	ok(gb.state == "clear" and int(gb._info()["boss_kills"]) == 1, "patron oldu -> clear durumu")
	var ys := []
	var xs := []
	var eb_ok := true
	var hp0: float = gb.p["hp"]
	var cleared_at := -1
	for i in 400:
		gb.test_vec = Vector2(-1, 0); gb.test_fire = true     # girdi yok sayilmali
		gb.ebullets.append({"x": float(gb.p["x"]), "y": float(gb.p["y"]), "vx": 0.0, "vy": 0.0, "dmg": 50.0, "big": false})
		gb.step()
		ys.append(float(gb.p["y"])); xs.append(float(gb.p["x"]))
		if gb.state == "clear" and not gb.ebullets.is_empty(): eb_ok = false
		if res["cleared"] and cleared_at < 0:
			cleared_at = i
			break
	var ymin_c := 9999.0
	var y_mid := 0.0
	for i in range(Game.CLEAR_CENTER, Game.CLEAR_LAUNCH):
		y_mid = ys[i]
	ok(absf(y_mid - Game.H * 0.7) < 6.0 and absf(float(xs[Game.CLEAR_LAUNCH - 1]) - Game.W / 2.0) < 6.0, "gecis: ucak ekran ortasina geldi (x=%.1f y=%.1f)" % [xs[Game.CLEAR_LAUNCH - 1], y_mid])
	ok(float(ys[ys.size() - 1]) < Game.H * 0.7 - 80.0 and ys[ys.size() - 1] < ys[Game.CLEAR_LAUNCH + 20], "gecis: ucak hizlanarak yukari gitti (son y=%.1f)" % ys[ys.size() - 1])
	var d1: float = float(ys[Game.CLEAR_LAUNCH + 10]) - float(ys[Game.CLEAR_LAUNCH + 20])
	var d2: float = float(ys[Game.CLEAR_LAUNCH + 70]) - float(ys[Game.CLEAR_LAUNCH + 80])
	ok(d2 > d1 * 1.5, "gecis: yukari hiz artiyor (%.2f -> %.2f)" % [d1, d2])
	ok(res["cleared"] and cleared_at >= Game.CLEAR_END - Game.CLEAR_END and eb_ok and float(gb.p["hp"]) == hp0, "gecis: level_cleared geldi, dusman mermisi/hasar yok (adim %d)" % cleared_at)
	ok(float(gb.smul) > 2.5 and gb.zk > 1.05 and gb.flame_k > 1.0, "gecis: zemin hizi/zoom/alev buyudu (smul %.1f zoom %.2f alev %.1f)" % [gb.smul, gb.zk, gb.flame_k])
	ok(int(res["info"]["boss_kills"]) == 1 and res["info"].has("air_kills") and res["info"].has("ground_kills"), "level_cleared bilgisinde yeni sayaclar")
	gb.free()
	# patron kendi desenleri: orb (big) mermi
	var gp := Game.new(); gp.test_mode = true; gp.setup("f22", 2, {})
	gp._spawn_enemy("boss3", 240.0, "boss"); gp.boss["y"] = 58.0
	gp._boss_fire(gp.boss, gp.edefs["boss3"]["fire"])
	ok(gp.ebullets.size() >= 14 and gp.ebullets[0]["big"] == true, "patron halka deseni (%d mermi)" % gp.ebullets.size())
	gp.free()
	# HUD metinleri 5 dilde ekran icinde (sag-hizali yazi tasmaz)
	var hud_ok := true
	var hud_msg := ""
	for l in I.LANGS:
		I.set_lang(l)
		var gh := Game.new(); gh.test_mode = true; gh.setup("rafale", 5, {}); gh.score = 9999999; gh.combo = 5.0; gh.continues = 9
		for rc in gh.hud_layout():
			if rc.position.x < 0.0 or rc.end.x > 960.0 or rc.position.y < 0.0:
				hud_ok = false; hud_msg += " %s:%s" % [l, rc]
		var lay: Array = gh.hud_layout()
		if lay[0].end.x > lay[2].position.x or lay[1].end.x > lay[3].position.x:
			hud_ok = false; hud_msg += " cakisma " + l
		gh.free()
	I.set_lang("en")
	ok(hud_ok, "HUD yazilari ekran icinde ve cakismiyor (5 dil)" + hud_msg)
	# ses: arka planda uretilen muzik onbellege girer, play_music aninda calar
	var au: Node = get_tree().root.get_node("Audio")
	ok(au.has_method("prebuild_music") and au.has_method("prebuild_all_sfx"), "Audio.prebuild_* var")
	au.prebuild_music("level3"); au.prebuild_all_sfx()
	var wait_n := 0
	while not au.prebuild_done() and wait_n < 2000:
		await get_tree().process_frame
		wait_n += 1
	var t0 := Time.get_ticks_usec()
	au.play_music("level3")
	var dt := float(Time.get_ticks_usec() - t0) / 1000.0
	ok(au.music_cache.has("level3") and au.sfx_cache.size() >= 18 and dt < 30.0, "muzik onbellekten aninda (%.2f ms), sfx onbellek=%d" % [dt, au.sfx_cache.size()])
	au.stop_music()
	await _denetim_testleri()
	await _tur2_testleri()
	await _denge_testleri()

## kontrol turu 1: durum makinesi, NaN, hitbox/sprite, veri butunlugu
func _denetim_testleri() -> void:
	var sett: Node = get_tree().root.get_node("Settings")
	sett.difficulty = 1
	# NaN/sonsuz girdi konumu bozmaz
	var gn := Game.new(); gn.test_mode = true; gn.setup("f16", 0, {})
	gn.test_vec = Vector2(NAN, INF); gn.test_fire = true
	for i in 5: gn.step()
	ok(is_finite(float(gn.p["x"])) and is_finite(float(gn.p["y"])) and is_finite(float(gn.p["roll"])), "NaN girdi konum/roll'u bozmaz (x=%s roll=%s)" % [gn.p["x"], gn.p["roll"]])
	gn.test_vec = Vector2.ZERO
	gn.free()
	# NaN hasar oldurulmeyi kilitlemez ve sayac bozmaz
	var gd := Game.new(); gd.test_mode = true; gd.setup("zero", 0, {})
	gd._spawn_enemy("e_prop", 200.0, "straight")
	var ep: Dictionary = gd.enemies[0]
	gd._damage_enemy(ep, NAN, false)
	ok(is_finite(float(ep["hp"])), "NaN hasar hp'yi bozmaz")
	gd._spawn_enemy("e_prop", 300.0, "straight")
	ep = gd.enemies[1]
	# olu dusmana ikinci hasar: tek oldurme, tek puan
	gd._damage_enemy(ep, 9999.0, false)
	var k1: int = gd.kills; var s1: int = gd.score
	gd._damage_enemy(ep, 9999.0, false)
	ok(gd.kills == k1 and gd.score == s1 and gd.stats["kills"] == k1, "olu dusmana ikinci hasar sayilmaz")
	gd.free()
	# bomba hazir uyarisi yeni kurulumda sifirlanir
	var gbr := Game.new(); gbr.test_mode = true; gbr.setup("zero", 0, {"gauge": 100.0})
	gbr.step()
	ok(gbr.banner == get_tree().root.get_node("I18n").t("bomb_ready") or gbr._bomb_ready_said, "bomba hazir bayragi dogru")
	gbr.setup("zero", 1, {"gauge": 100.0})
	gbr.banner = ""; gbr.banner_t = 0
	gbr.step()
	ok(gbr.banner == get_tree().root.get_node("I18n").t("bomb_ready"), "yeniden kurulumda 'bomba hazir' tekrar bildirilir (banner=%s)" % gbr.banner)
	gbr.free()
	# level_cleared TAM BIR KEZ; sonrasinda step etkisiz; game_over gelmez
	var gc := Game.new(); gc.test_mode = true; gc.setup("f22", 0, {"continues": 3})
	var cnt := {"c": 0, "o": 0}
	gc.level_cleared.connect(func(_i): cnt["c"] += 1)
	gc.game_over.connect(func(_i): cnt["o"] += 1)
	var guard := 0
	while gc.boss.is_empty() and guard < 40000:
		gc.p["hp"] = gc.p["maxhp"]; gc.step(); guard += 1
	gc.boss["y"] = 58.0
	gc._damage_enemy(gc.boss, 99999.0, false)
	var sc_clear: int = gc.score
	var en0 := gc.enemies.size()
	var ev0: int = gc.ev_i
	# gecis sirasinda: bomba, olum girdisi, pickup, spawn
	gc.p["gauge"] = 100.0
	gc.pickups.append({"x": float(gc.p["x"]), "y": float(gc.p["y"]), "type": "pw_health", "age": 0})
	gc.p["hp"] = 1.0
	for i in 400:
		gc.test_bomb = true; gc.test_fire = true
		gc.step()
	ok(cnt["c"] == 1 and cnt["o"] == 0, "level_cleared tam bir kez, game_over yok (c=%d o=%d)" % [cnt["c"], cnt["o"]])
	ok(gc.state == "over" and gc.stats["bombs"] == 0 and float(gc.p["gauge"]) == 100.0, "gecis sirasinda bomba atilmaz")
	ok(gc.stats["deaths"] == 0 and float(gc.p["hp"]) >= 1.0, "gecis sirasinda hasar/olum yok")
	ok(gc.ev_i == ev0, "gecis sirasinda yeni dalga/spawn yok")
	var tt: int = gc.t
	gc.step()
	ok(gc.t == tt and cnt["c"] == 1, "over durumunda step etkisiz")
	gc.free()
	# game_over tam bir kez, sonrasinda step etkisiz
	var go := Game.new(); go.test_mode = true; go.setup("zero", 2, {"continues": 0})
	var c2 := {"o": 0, "c": 0}
	go.game_over.connect(func(_i): c2["o"] += 1)
	go.level_cleared.connect(func(_i): c2["c"] += 1)
	go.p["hp"] = 1.0; go.p["inv"] = 0
	go.ebullets.append({"x": float(go.p["x"]), "y": float(go.p["y"]), "vx": 0.0, "vy": 0.0, "dmg": 50.0, "big": false})
	go._spawn_enemy("e_prop", float(go.p["x"]), "straight"); go.enemies[0]["y"] = float(go.p["y"])
	go.step()
	ok(go.state == "over" and c2["o"] == 1, "olum -> game_over bir kez")
	var kills_over: int = go.kills
	for i in 50: go.step()
	ok(c2["o"] == 1 and c2["c"] == 0 and go.kills == kills_over, "game_over sonrasi step: sinyal/oldurme yok")
	go.free()
	# game over ayni adimda carpisan dusman puan/oldurme eklemez
	var go2 := Game.new(); go2.test_mode = true; go2.setup("zero", 2, {"continues": 0})
	go2.p["hp"] = 1.0; go2.p["inv"] = 0
	go2.ebullets.append({"x": float(go2.p["x"]), "y": float(go2.p["y"]), "vx": 0.0, "vy": 0.0, "dmg": 50.0, "big": false})
	go2._spawn_enemy("e_prop", float(go2.p["x"]), "straight"); go2.enemies[0]["y"] = float(go2.p["y"])
	go2.step()
	ok(go2.state == "over" and go2.kills == 0, "game over adiminda carpisan dusman oldurulmus sayilmaz (kills=%d)" % go2.kills)
	go2.free()
	# hitbox / sprite uyumu: yaricap sprite boyutuyla orantili
	var gh := Game.new(); gh.test_mode = true; gh.setup("zero", 0, {})
	var hb_bad := []
	for id in gh.edefs:
		var d: Dictionary = gh.edefs[id]
		var tx := Data.tex(str(d["sprite"]))
		if tx == null:
			hb_bad.append(id + ":tex")
			continue
		var kk: float = Game.BOSS_K if d["kind"] == "boss" else (Game.GROUND_K if d["kind"] == "ground" else Game.ENEMY_K)
		var mn: float = minf(tx.get_width(), tx.get_height()) * kk
		var mxs: float = maxf(tx.get_width(), tx.get_height()) * kk
		gh._spawn_enemy(id, 200.0, "straight")
		var dia: float = gh._enemy_radius(gh.enemies[gh.enemies.size() - 1]) * 2.0
		if dia < mn * 0.6 or dia > mxs * 1.05:
			hb_bad.append("%s r*2=%.0f sprite=%.0f..%.0f" % [id, dia, mn, mxs])
	ok(hb_bad.is_empty(), "dusman hitbox sprite boyutuyla uyumlu: " + str(hb_bad))
	gh.free()
	# veri butunlugu: her dalga turu/hareket/sprite ve bolum patronu gecerli, Data.tex null donmez
	var dbad := []
	var edefs := Data.enemies()
	var mvs := ["straight", "sine", "dive", "boss"]
	for l in Data.levels():
		if not edefs.has(str(l["boss"])) or edefs[str(l["boss"])]["kind"] != "boss":
			dbad.append("boss " + str(l["boss"]))
		for w in l["waves"]:
			if not edefs.has(str(w["type"])): dbad.append("tur " + str(w["type"]))
			if not (str(w.get("movement", "straight")) in mvs): dbad.append("hareket " + str(w.get("movement")))
			if float(w["x"]) < 0.0 or float(w["x"]) > 1.0: dbad.append("x " + str(w["x"]))
			if int(w.get("count", 1)) < 1 or int(w["t"]) < 0: dbad.append("t/count")
	for id in edefs:
		if Data.tex(str(edefs[id]["sprite"])) == null: dbad.append("sprite " + id)
		if float(edefs[id]["hp"]) <= 0.0: dbad.append("hp " + id)
	for wid in Data.weapons():
		for lvl in Data.weapons()[wid]["levels"]:
			for b in lvl["bullets"]:
				if Data.tex(str(b["sprite"])) == null: dbad.append("mermi " + str(b["sprite"]))
	for a in Data.aircraft():
		for key in ["speed", "armor", "damage", "fire", "bomb"]:
			if float(a[key]) <= 0.0: dbad.append(a["id"] + "." + key)
	ok(dbad.is_empty(), "veri butunlugu: " + str(dbad))
	ok(Data.tex("yok_boyle_gorsel") == null, "Data.tex bilinmeyen ad null doner (cokmez)")
	# _spr yedegi: bos sprite adi ciz-dostu (null tex ise daire ciziyor), kod yolu cokmez
	# sonsuz/NaN zoom ve alev sinirli
	var gz := Game.new(); gz.test_mode = true; gz.setup("f22", 0, {})
	gz.state = "clear"; gz.state_t = Game.CLEAR_LAUNCH
	for i in 3000:
		gz.state_t = Game.CLEAR_LAUNCH + 1 + (i % 100)
		gz._clear_step()
	ok(gz.zk <= 1.14 + 0.001 and gz.flame_k <= 3.0 + 0.001 and is_finite(float(gz.p["y"])), "zoom/alev sinirli (zk=%.3f flame=%.2f)" % [gz.zk, gz.flame_k])
	gz.free()

## kontrol turu 2 (capraz): duraklatma, ates carpani, patron odulleri
func _tur2_testleri() -> void:
	var sett: Node = get_tree().root.get_node("Settings")
	var au: Node = get_tree().root.get_node("Audio")
	# (1) Audio.set_paused
	ok(au.has_method("set_paused"), "Audio.set_paused var")
	if au.has_method("set_paused"):
		au.sync_fallback = true
		au.play_music("menu")
		au.sync_fallback = false
		au.sfx("hit")
		au.set_paused(true)
		var sp := false
		for p in au.players:
			sp = sp or p.stream_paused
		ok(au.music_player.stream_paused and sp, "set_paused(true): muzik ve calan sfx durur")
		au.sfx("menu_ok")
		var pl: AudioStreamPlayer = au.players[(au.rr - 1) % au.POOL]
		ok(not pl.stream_paused, "duraklatmada menu sesi yine de calar")
		au.set_paused(false)
		var any: bool = au.music_player.stream_paused
		for p in au.players:
			any = any or p.stream_paused
		ok(not any, "set_paused(false): hepsi devam eder")
		au.stop_music()
	# (2) dusman ates bekleme carpani tek kez uygulanir (kolay 1.3x, zor 0.8x)
	var gm := Game.new()
	ok(gm.has_method("fire_cooldown"), "Game.fire_cooldown var")
	gm.free()
	if true:
		ok(is_equal_approx(Game.fire_cooldown(100.0, 1.0, 0), 130.0), "kolay: 1.3x (%s)" % Game.fire_cooldown(100.0, 1.0, 0))
		ok(is_equal_approx(Game.fire_cooldown(100.0, 1.0, 1), 100.0), "normal: 1.0x")
		ok(is_equal_approx(Game.fire_cooldown(100.0, 1.0, 2), 80.0), "zor: 0.8x (%s)" % Game.fire_cooldown(100.0, 1.0, 2))
		ok(is_equal_approx(Game.fire_cooldown(100.0, 2.0, 1), 50.0), "fireScale bolen")
	# (3) patron odulleri gecis sahnesinde otomatik toplanir
	sett.difficulty = 1
	var gb := Game.new(); gb.test_mode = true; gb.setup("f22", 0, {"continues": 3})
	var gu := 0
	while gb.boss.is_empty() and gu < 40000:
		gb.p["hp"] = gb.p["maxhp"]; gb.step(); gu += 1
	gb.boss["y"] = 58.0
	var pk0: int = gb.stats["pickups"]
	gb._damage_enemy(gb.boss, 99999.0, false)
	ok(gb.pickups.size() == 3, "patron 3 odul birakir")
	var cn := {"c": 0}
	gb.level_cleared.connect(func(_i): cn["c"] += 1)
	var safe := 0
	while gb.state != "over" and safe < 1000:
		gb.step(); safe += 1
	ok(gb.pickups.is_empty() and int(gb.stats["pickups"]) - pk0 == 3 and cn["c"] == 1, "3 patron odulu toplandi (%d), kalan=%d" % [int(gb.stats["pickups"]) - pk0, gb.pickups.size()])
	gb.free()

## denge: en zayif ucaklar 6. bolumu bitirebilmeli (olumlu bot, sinirsiz devam, normal zorluk)
func _denge_testleri() -> void:
	get_tree().root.get_node("Settings").difficulty = 1
	for id in ["mosquito", "f86"]:
		var g := Game.new(); g.test_mode = true
		g.setup(id, 5, {"continues": 99})
		var done := {"c": false}
		g.level_cleared.connect(func(_i): done["c"] = true)
		var n := 0
		while n < 40000 and not done["c"]:
			bot_dodge(g); g.step(); n += 1
		ok(done["c"], "%s 6. bolumu 40000 adimda bitirir (adim=%d olum=%d)" % [id, n, g.stats["deaths"]])
		ok(g.stats["deaths"] <= 12, "%s 6. bolum olum sayisi makul (%d)" % [id, g.stats["deaths"]])
		g.free()

## balance.gd botu: en yakin hedefe hizalanir + yakin dusman mermisinden yana kacar
func bot_dodge(g: Game) -> void:
	bot(g, false)
	var dodge := 0.0
	for b in g.ebullets:
		var dy: float = float(g.p["y"]) - float(b["y"])
		var dx: float = float(g.p["x"]) - float(b["x"])
		if dy > 0.0 and dy < 60.0 and absf(dx) < 14.0:
			dodge += signf(dx) if dx != 0.0 else 1.0
	if dodge != 0.0:
		g.test_vec = Vector2(clampf(signf(dodge), -1.0, 1.0), g.test_vec.y)
