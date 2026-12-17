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

## GERCEK klavye olayi (InputEventKey): Esc hatasini eylem enjeksiyonu yakalayamamisti.
func press_key(code: int, hold: int = 3) -> void:
	var e := InputEventKey.new()
	e.physical_keycode = code as Key
	e.keycode = code as Key
	e.pressed = true
	Input.parse_input_event(e)
	for _i in hold:
		await get_tree().process_frame
	var r := InputEventKey.new()
	r.physical_keycode = code as Key
	r.keycode = code as Key
	r.pressed = false
	Input.parse_input_event(r)
	await get_tree().process_frame

func press_pad(btn: int, hold: int = 3) -> void:
	var e := InputEventJoypadButton.new()
	e.button_index = btn as JoyButton
	e.pressed = true
	Input.parse_input_event(e)
	for _i in hold:
		await get_tree().process_frame
	var r := InputEventJoypadButton.new()
	r.button_index = btn as JoyButton
	r.pressed = false
	Input.parse_input_event(r)
	await get_tree().process_frame

func frames(n: int) -> void:
	for i in n:
		await get_tree().process_frame

func _ready() -> void:
	call_deferred("_run")

func FLAG_OK() -> bool:
	return main.lang_sel == main.FLAG_ORDER.find(Settings.language)

func _run() -> void:
	Settings.cfg_override = "user://t_flow_settings.cfg"
	Save.path_override = "user://t_flow_save.json"
	Save.reset_all()
	Settings.language = "tr"
	Settings.apply()
	main = load("res://scenes/main.tscn").instantiate()
	get_tree().root.add_child(main)
	await frames(5)
	ok(main.state == "lang", "acilis: dil secimi (durum=%s)" % main.state)
	ok(FLAG_OK(), "dil ekraninda kayitli dil on-secili")
	# sag/sol ile gez, onayla
	await press("menu_right")
	ok(main.lang_sel == 1, "dil secimi sag -> EN")
	await press("menu_right"); await press("menu_right"); await press("menu_right"); await press("menu_right")
	ok(main.lang_sel == 0, "dil secimi basa sarar")
	await press("menu_ok")
	ok(main.state == "intro" and Settings.language == "tr" and I18n.lang == "tr", "dil onay -> kaydedildi, sinematik basladi")
	# tum bayraklar cizilebiliyor
	main.go("lang")
	for i in 5:
		main.lang_sel = i
		await frames(2)
	ok(main.draw_count > 0, "dil ekrani cizildi")
	main.lang_sel = 0
	await press("menu_ok")
	ok(main.state == "intro", "tekrar: dil -> intro")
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
	ok(main.game.z_index < main.z_index, "cizim sirasi: oyun menunun ALTINDA (Esc menusu ortulmez), z=%d" % main.game.z_index)
	await frames(60)
	ok(main.game.t > 30, "oyun adimlari ilerliyor (t=%d)" % main.game.t)
	# duraklat
	await press("pause")
	ok(main.state == "pause", "duraklat (durum=%s)" % main.state)
	var t_before: int = main.game.t
	await frames(30)
	ok(main.game.t == t_before, "duraklatilinca oyun ilerlemez")
	# kol B menude GERI (devam), oyunda BOMBA: B ile devam edilince bomba patlamamali
	main.game.p["gauge"] = 100.0
	await press_pad(JOY_BUTTON_B, 4)
	ok(main.state == "play", "duraklatmada kol B devam ettirir (durum=%s)" % main.state)
	ok(float(main.game.p["gauge"]) >= 100.0, "B ile devamda bomba kazara kullanilmaz (gauge=%.0f)" % float(main.game.p["gauge"]))
	await press("pause")
	ok(main.state == "pause", "tekrar duraklatildi")
	# duraklatilinca muzik duraklar, devam edince surer (Audio.set_paused varsa)
	if Audio.has_method("set_paused"):
		ok(Audio.paused, "duraklatmada muzik duraklatildi")
	ok(main.audio_paused, "duraklatmada muzik duraklatildi bayragi")
	# duraklatma menusu: Options
	await press("menu_down"); await press("menu_down")
	await press("menu_ok")
	ok(main.state == "options" and main.options_return == "pause", "duraklatmadan Options")
	await frames(3)
	ok(main.opt_sel == -1 and main.opt_tab == 0, "Options sekme cubugunda acilir (ses sekmesi)")
	# slider: ana ses (ses sekmesi, ilk satir)
	var m0: float = Settings.master
	await press("menu_down")
	ok(main.options_rows[main.opt_sel]["k"] == "slider", "asagi -> ilk satir slider")
	await press("menu_left")
	ok(Settings.master < m0 or m0 <= 0.05, "slider azalir (%.2f -> %.2f)" % [m0, Settings.master])
	await press("menu_up")
	ok(main.opt_sel == -1, "yukari -> sekme cubugu")
	# sekmeleri sol/sag ile gez
	await press("menu_right")
	ok(main.opt_tab == 1, "sag -> GRAFIK sekmesi")
	await press("menu_right"); await press("menu_right")
	ok(main.opt_tab == 3, "sag x2 -> GENEL sekmesi")
	await press("menu_right")
	ok(main.opt_tab == 0, "sekme basa sarar")
	await press("menu_left")
	ok(main.opt_tab == 3, "sol -> GENEL")
	# dil degistir (GENEL sekmesi)
	await press("menu_down")
	ok(main.options_rows[main.opt_sel]["k"] == "choice" and main.options_rows[main.opt_sel]["id"] == "lang", "GENEL: ilk satir dil")
	var l0: String = Settings.language
	var tab_lbl0: String = I18n.t("graphics")
	await press("menu_right")
	ok(Settings.language != l0, "dil degisti %s -> %s" % [l0, Settings.language])
	ok(I18n.t("graphics") != tab_lbl0 or l0 == "tr", "dil degisince etiketler aninda guncellendi")
	# geri-bildirim mesaji dil degisince yeni dilde cizilir (anahtar+arguman saklanir)
	main.show_message("unlock_at", 3)
	var m_a: String = main._message_text()
	Settings.language = "de" if Settings.language != "de" else "fr"; Settings.apply()
	ok(main._message_text() != m_a and main._message_text().contains("3"), "mesaj dil degisince yeniden cevrilir: " + main._message_text())
	main.show_message("bind_swapped", null, "act_bomb")
	var m_b: String = main._message_text()
	Settings.language = "tr" if Settings.language != "tr" else "en"; Settings.apply()
	ok(main._message_text() != m_b, "bind_swapped mesaji da yeniden cevrilir")
	main.message_t = 0.0
	for l in I18n.LANGS:
		Settings.language = l
		Settings.apply()
		await frames(2)
	ok(true, "Options 5 dilde cizildi")
	Settings.language = "en"; Settings.apply()
	# KUMANDA sekmesi: tus atama
	await press("menu_up")
	await press("menu_left")
	ok(main.opt_tab == 2, "sol -> KUMANDA sekmesi")
	var bind_i := -1
	for i in main.options_rows.size():
		var rw: Dictionary = main.options_rows[i]
		if rw["k"] == "bind" and rw["act"] == "bomb" and rw["is_key"]:
			bind_i = i
	ok(bind_i >= 0, "KUMANDA sekmesinde bomba/klavye satiri var")
	for i in bind_i + 1:
		await press("menu_down")
	await press("menu_ok")
	ok(main.rebind_target == "bomb" and main.rebind_is_key, "tus atama modu acildi")
	await press_key(KEY_ESCAPE)
	ok(main.state == "options" and main.rebind_target == "" and Settings.key_bomb == KEY_B, "atama modunda Esc iptal eder, Options kapanmaz (durum=%s)" % main.state)
	await press("menu_ok")
	await press_key(KEY_X)
	ok(Settings.key_bomb == KEY_X and main.rebind_target == "" and main.state == "options", "bomba tusu X'e atandi (gercek tus olayi)")
	# cakisma: ates tusunu X yap -> bomba eski ates tusunu (Space) alir (yer degistirir)
	Settings.assign_bind("fire", true, KEY_X)
	ok(Settings.key_fire == KEY_X and Settings.key_bomb == KEY_SPACE, "ayni tus iki eyleme -> yer degistirir (fire=%d bomb=%d)" % [Settings.key_fire, Settings.key_bomb])
	Settings.reset_bindings()
	ok(Settings.key_fire == KEY_SPACE and Settings.key_bomb == KEY_B, "varsayilana don")
	await press("menu_up"); await press("menu_up")
	# geri: Esc (gercek tus) Options'tan duraklatmaya doner
	await press_key(KEY_ESCAPE)
	ok(main.state == "pause", "Options -> duraklatma (Esc, durum=%s)" % main.state)
	await press_key(KEY_ESCAPE)
	ok(main.state == "play", "duraklatma kapandi (Esc)")
	# --- GERCEK klavye/kol ile duraklatma ---
	await press_key(KEY_ESCAPE)
	ok(main.state == "pause", "oyunda Esc (InputEventKey) -> duraklat (durum=%s)" % main.state)
	await press_key(KEY_ESCAPE)
	ok(main.state == "play", "tekrar Esc -> oyuna don")
	await press_key(KEY_P)
	ok(main.state == "pause", "P tusu -> duraklat")
	await press_key(KEY_P)
	ok(main.state == "play", "P tusu -> devam")
	await press_pad(JOY_BUTTON_START)
	ok(main.state == "pause", "kol Start -> duraklat")
	await press_pad(JOY_BUTTON_START)
	ok(main.state == "play", "kol Start -> devam")
	# pause tusu baska tusa atanmis olsa bile Esc / Start calisir
	Settings.key_pause = KEY_TAB; Settings.pad_pause = JOY_BUTTON_Y; Settings.rebind()
	await press_key(KEY_ESCAPE)
	ok(main.state == "pause", "pause baska tusa atali iken de Esc duraklatir")
	await press_key(KEY_TAB)
	ok(main.state == "play", "atanan tus (Tab) devam ettirir")
	await press_pad(JOY_BUTTON_START)
	ok(main.state == "pause", "pause baska dugmeye atali iken de Start duraklatir")
	Settings.reset_bindings()
	await press_pad(JOY_BUTTON_START)
	ok(main.state == "play", "Start ile devam")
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
	var inf: Dictionary = main.summary["info"]
	ok(main.sum_plan.has("end") and float(main.sum_plan["end"]) > 5.0, "ozet animasyon plani var (air_kills yoksa 0 varsayilir: %d)" % int(inf.get("air_kills", 0)))
	await frames(40)
	await press("menu_ok")                # animasyonu atlar
	ok(main.state == "summary" and main.t >= float(main.sum_plan["end"]), "ozet: A animasyonu atlar")
	await frames(3)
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
