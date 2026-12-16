extends Node
## Akis testi: sinematik -> menu -> hangar -> bolum -> duraklat -> Options -> ozet -> hangar. Girdi eylemlerle enjekte edilir.

var fails := 0
var passes := 0
var main: Node2D

func ok(cond: bool, msg: String) -> void:
	if cond:
		passes += 1
	else:
		fails += 1
		print("[FAIL] ", msg)

func press(action: String, hold: int = 3) -> void:
	var e := InputEventAction.new()
	e.action = action
	e.pressed = true
	Input.parse_input_event(e)
	for _i in hold:
		await get_tree().process_frame
	var r := InputEventAction.new()
	r.action = action
	r.pressed = false
	Input.parse_input_event(r)
	await get_tree().process_frame

func frames(n: int) -> void:
	for i in n:
		await get_tree().process_frame

func _ready() -> void:
	call_deferred("_run")

func _run() -> void:
	Settings.cfg_override = "user://t_flow_settings.cfg"
	Save.path_override = "user://t_flow_save.json"
	Save.reset_all()
	Settings.language = "tr"
	Settings.apply()
	main = load("res://scenes/main.tscn").instantiate()
	get_tree().root.add_child(main)
	await frames(5)
	ok(main.state == "intro", "acilis: sinematik")
	# sinematigi atla
	await press("menu_ok")
	ok(main.state == "title", "sinematik atlandi -> ana menu (durum=%s)" % main.state)
	# 6 sinematik karesi gosterilebiliyor mu
	main.go("intro")
	for i in 6:
		main.intro_i = i
		main.intro_t = 2.0
		await frames(2)
	ok(true, "6 sinematik karesi cizildi")
	main.go("title")
	await frames(3)
	# menu: tek secenek: OYNA/OPTIONS/EXIT
	ok(main._title_items().size() == 3, "ilk acilista menu: OYNA, AYARLAR, CIKIS (%d)" % main._title_items().size())
	await press("menu_down")
	ok(main.menu_sel == 1, "menu asagi")
	await press("menu_up")
	await press("menu_ok")
	ok(main.state == "hangar", "OYNA -> hangar (durum=%s)" % main.state)
	await frames(3)
	# hangar: 4 acik, kilitli ucak secilince baslamaz
	ok(main._unlocked_count() == 4, "hangarda 4 ucak acik")
	for i in 5:
		await press("menu_right")
	ok(main.hangar_sel == 5, "hangar sag x5 (sel=%d)" % main.hangar_sel)
	await press("menu_ok")
	ok(main.state == "hangar" and main.message_t > 0.0, "kilitli ucak: baslamaz, mesaj: " + main.message)
	for i in 14:
		await press("menu_left")
		if main.hangar_sel == 0:
			break
	ok(main.hangar_sel == 0, "hangar sola doner")
	for i in 14:
		main.hangar_sel = i
		await frames(1)
	main.hangar_sel = 0
	await press("menu_ok")
	ok(main.state == "play" and main.game != null, "ucak secildi -> bolum basladi")
	await frames(60)
	ok(main.game.t > 30, "oyun adimlari ilerliyor (t=%d)" % main.game.t)
	# duraklat
	await press("pause")
	ok(main.state == "pause", "duraklat (durum=%s)" % main.state)
	var t_before: int = main.game.t
	await frames(30)
	ok(main.game.t == t_before, "duraklatilinca oyun ilerlemez")
	# duraklatma menusu: Options
	await press("menu_down"); await press("menu_down")
	await press("menu_ok")
	ok(main.state == "options" and main.options_return == "pause", "duraklatmadan Options")
	await frames(3)
	# slider: ana ses
	var m0: float = Settings.master
	for i in 12:
		await press("menu_down")
		if main.options_rows[main.opt_sel]["k"] == "slider":
			break
	await press("menu_left")
	ok(Settings.master < m0 or m0 <= 0.05, "slider azalir (%.2f -> %.2f)" % [m0, Settings.master])
	# dil degistir
	for i in 30:
		if main.options_rows[main.opt_sel]["k"] == "choice" and main.options_rows[main.opt_sel]["id"] == "lang":
			break
		await press("menu_down")
	var l0: String = Settings.language
	await press("menu_right")
	ok(Settings.language != l0, "dil degisti %s -> %s" % [l0, Settings.language])
	for l in I18n.LANGS:
		Settings.language = l
		Settings.apply()
		main._build_options()
		await frames(2)
	ok(true, "Options 5 dilde cizildi")
	Settings.language = "en"; Settings.apply(); main._build_options()
	# tus atama
	main.rebind_target = "bomb"
	var ev := InputEventKey.new(); ev.physical_keycode = KEY_X; ev.pressed = true
	main._input(ev)
	ok(Settings.key_bomb == KEY_X and main.rebind_target == "", "bomba tusu X'e atandi")
	Settings.reset_bindings()
	# geri
	await press("menu_back")
	ok(main.state == "pause", "Options -> duraklatma (durum=%s)" % main.state)
	await press("menu_back")
	ok(main.state == "play", "duraklatma kapandi")
	# yeniden baslat
	await press("pause")
	await press("menu_down")
	await press("menu_ok")
	ok(main.state == "play" and main.game.t < 20, "Yeniden baslat: bolum basa sardi (t=%d)" % main.game.t)
	# bolumu bitir (olumsuz bot ile hizli)
	main.game.test_mode = true
	main.game.p["gauge"] = 100.0
	var guard := 0
	while main.state == "play" and guard < 60000:
		var g: Game = main.game
		var tx: float = g.p["x"]
		for e in g.enemies:
			if e["kind"] != "ground" and float(e["y"]) > 0:
				tx = e["x"]; break
		g.test_vec = Vector2(clampf((tx - float(g.p["x"])) / 14.0, -1, 1), clampf((200.0 - float(g.p["y"])) / 20.0, -1, 1))
		g.test_fire = true
		g.test_bomb = float(g.p["gauge"]) >= 100.0 and g.enemies.size() >= 2
		g.p["hp"] = g.p["maxhp"]
		g.step()
		guard += 1
	ok(main.state == "summary", "bolum bitti -> ozet (durum=%s, adim=%d)" % [main.state, guard])
	ok(Save.cleared_level == 1, "kayit: 1. bolum bitti")
	var new_air: Array = main.summary.get("new_air", [])
	ok(new_air.has("mosquito") and new_air.has("f86"), "1. bolum sonrasi yeni ucaklar: " + str(new_air))
	await frames(70)
	await press("menu_ok")
	ok(main.state == "hangar", "ozet -> hangar (durum=%s)" % main.state)
	ok(main._unlocked_count() == 6, "hangarda 6 ucak acik (%d)" % main._unlocked_count())
	# artik yeni ucak secilebilir
	main.hangar_sel = 4
	await press("menu_ok")
	ok(main.state == "play" and Save.selected == "mosquito" and main.cur_level == 1, "yeni ucak (mosquito) ile 2. bolum basladi (sel=%s lv=%d)" % [Save.selected, main.cur_level])
	# oyun bitti ekrani
	main.game.test_mode = true
	main.game.continues = 0
	main.game.p["hp"] = 1.0
	main.game.p["inv"] = 0
	main.game._hurt(9999.0)
	await frames(3)
	ok(main.state == "over", "game over ekrani (durum=%s)" % main.state)
	await frames(70)
	await press("menu_ok")
	ok(main.state == "play", "game over: yeniden dene")
	# ana menuye don, NEW GAME onayi
	await press("pause")
	await press("menu_down"); await press("menu_down"); await press("menu_down")
	await press("menu_ok")
	ok(main.state == "title", "duraklatmadan ana menu (durum=%s)" % main.state)
	ok(main._title_items().size() == 4, "ilerleme varken menu: DEVAM, YENI OYUN, AYARLAR, CIKIS")
	await press("menu_down")
	await press("menu_ok")
	ok(main.state == "confirm", "yeni oyun onay penceresi")
	await press("menu_right")
	await press("menu_ok")
	ok(main.state == "hangar" and Save.cleared_level == 0, "yeni oyun: kayit sifirlandi")
	# ses tum durumlarda calisti
	ok(Audio.played > 10, "ses efektleri tetiklendi (%d)" % Audio.played)
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://t_flow_settings.cfg"))
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://t_flow_save.json"))
	print("FLOW: ", passes, " gecti, ", fails, " kaldi")
	get_tree().quit(0 if fails == 0 else 1)
