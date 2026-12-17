extends Node
## Arayuz denetim testi: durum makinesi bosluklari, kol girdisi, ceviri taramasi, bozuk cfg/save, tam ekran.

var fails := 0
var passes := 0
var main: Node2D

func ok(cond: bool, msg: String) -> void:
	if cond:
		passes += 1
	else:
		fails += 1
		print("[FAIL] ", msg)

func frames(n: int) -> void:
	for i in n:
		await get_tree().process_frame

func _ev_pad(btn: int, pressed: bool) -> void:
	var e := InputEventJoypadButton.new()
	e.button_index = btn as JoyButton
	e.pressed = pressed
	Input.parse_input_event(e)

func press_pad(btn: int, hold: int = 3) -> void:
	_ev_pad(btn, true)
	await frames(hold)
	_ev_pad(btn, false)
	await frames(1)

func press_key(code: int, hold: int = 3) -> void:
	for pr in [true, false]:
		var e := InputEventKey.new()
		e.physical_keycode = code as Key
		e.keycode = code as Key
		e.pressed = pr
		Input.parse_input_event(e)
		if pr:
			await frames(hold)
	await frames(1)

func press(action: String, strength := 1.0, hold: int = 3) -> void:
	var e := InputEventAction.new()
	e.action = action
	e.pressed = true
	e.strength = strength
	Input.parse_input_event(e)
	await frames(hold)
	var r := InputEventAction.new()
	r.action = action
	r.pressed = false
	Input.parse_input_event(r)
	await frames(1)

func _ready() -> void:
	call_deferred("_run")

func _write_cfg(path: String, sections: Dictionary) -> void:
	var c := ConfigFile.new()
	for s in sections:
		for k in sections[s]:
			c.set_value(s, k, sections[s][k])
	c.save(path)

func _run() -> void:
	Settings.cfg_override = "user://t_ui_settings.cfg"
	Save.path_override = "user://t_ui_save.json"
	Save.reset_all()
	Settings.language = "en"
	Settings.reset_bindings()
	Settings.apply()
	main = load("res://scenes/main.tscn").instantiate()
	get_tree().root.add_child(main)
	await frames(5)
	main.go("hangar")
	await frames(2)
	main.hangar_sel = 0
	await press("menu_ok")
	ok(main.state == "play" and main.game != null, "ucak secildi, bolum basladi")
	await frames(10)

	# --- (1) bomba dugmesi (B) varsayilan olarak menu_back ile ayni: oyunda DURAKLATMAMALI ---
	await press_pad(JOY_BUTTON_B)
	ok(main.state == "play", "oyunda kol B (bomba) duraklatmaz (durum=%s)" % main.state)
	await press_key(KEY_B)
	ok(main.state == "play", "oyunda B tusu (bomba) duraklatmaz (durum=%s)" % main.state)

	# --- (2) duraklat -> Options -> geri: oyun nesnesi kaybolmamali, devam calismali ---
	await press("pause")
	ok(main.state == "pause", "duraklat")
	var g0: Game = main.game
	await press("menu_down"); await press("menu_down")
	await press("menu_ok")
	ok(main.state == "options" and main.options_return == "pause", "pause -> Options")
	ok(main.game != null and main.game == g0, "Options acikken oyun nesnesi korunur")
	await press("menu_back")
	ok(main.state == "pause", "Options -> pause (durum=%s)" % main.state)
	ok(main.game != null, "Options'tan donunce oyun hala var")
	await press("menu_ok")                      # DEVAM
	ok(main.state == "play" and main.game != null, "pause -> Options -> pause -> DEVAM: oyuna doner")
	var tg: int = main.game.t
	await frames(20)
	ok(main.game.t > tg, "devam sonrasi oyun ilerliyor")

	# --- (3) Options'ta capraz analog: yukari/asagi + sag ayni anda -> yalniz satir degisir, deger degismez ---
	await press("pause")
	await press("menu_down"); await press("menu_down")
	await press("menu_ok")
	main.opt_tab = 0; main._build_options(); main.opt_sel = 0
	var m0: float = Settings.master
	var e1 := InputEventAction.new(); e1.action = "menu_down"; e1.pressed = true; e1.strength = 1.0
	var e2 := InputEventAction.new(); e2.action = "menu_right"; e2.pressed = true; e2.strength = 0.6
	Input.parse_input_event(e1); Input.parse_input_event(e2)
	await frames(3)
	ok(is_equal_approx(Settings.master, m0), "capraz girdi: slider degeri degismedi (%.2f -> %.2f)" % [m0, Settings.master])
	for a in ["menu_down", "menu_right"]:
		var r := InputEventAction.new(); r.action = a; r.pressed = false; Input.parse_input_event(r)
	await frames(2)

	# --- (4) kol olu bolgesi menu eylemlerine uygulanir ---
	Settings.deadzone = 0.5; Settings.apply()
	ok(InputMap.action_get_deadzone("move_left") >= 0.5 - 0.001, "move_left deadzone ayara uyar (%.2f)" % InputMap.action_get_deadzone("move_left"))
	ok(InputMap.action_get_deadzone("menu_left") >= 0.5 - 0.001, "menu_left deadzone >= ayar (%.2f)" % InputMap.action_get_deadzone("menu_left"))
	Settings.deadzone = 0.1; Settings.apply()
	ok(InputMap.action_get_deadzone("menu_left") >= 0.4, "menu deadzone en az 0.4 (cubuk titremesi) (%.2f)" % InputMap.action_get_deadzone("menu_left"))
	Settings.deadzone = 0.25; Settings.apply()

	# --- (5) tus atama: kol B/Start klavye atamasini iptal eder; gecersiz kod atanmaz ---
	main.opt_tab = 2; main._build_options()
	var bi := -1
	for i in main.options_rows.size():
		var rw: Dictionary = main.options_rows[i]
		if rw["k"] == "bind" and rw["act"] == "bomb" and rw["is_key"]:
			bi = i
	main.opt_sel = bi
	await press("menu_ok")
	ok(main.rebind_target == "bomb", "atama modu acildi")
	await press_pad(JOY_BUTTON_B)
	ok(main.rebind_target == "" and main.state == "options" and Settings.key_bomb == KEY_B, "klavye atamasi beklerken kol B iptal eder (hedef=%s)" % main.rebind_target)
	main.rebind_target = "bomb"; main.rebind_is_key = true
	main._apply_rebind(0)
	ok(Settings.key_bomb == KEY_B, "gecersiz tus kodu (0) atanmaz (%d)" % Settings.key_bomb)
	main.rebind_target = "bomb"; main.rebind_is_key = true
	main._apply_rebind(-5)
	ok(Settings.key_bomb == KEY_B, "negatif tus kodu atanmaz")
	# P'yi atese atarsan P hem ates hem duraklat olmamali
	Settings.reset_bindings()
	Settings.assign_bind("fire", true, KEY_P)
	var pause_has_p := false
	for ev in InputMap.action_get_events("pause"):
		if ev is InputEventKey and (ev as InputEventKey).physical_keycode == KEY_P:
			pause_has_p = true
	ok(not pause_has_p, "P ates tusuna atanirsa duraklat'tan cikar")
	Settings.reset_bindings()
	Settings.assign_bind("fire", false, JOY_BUTTON_START)
	var pause_has_start := false
	for ev in InputMap.action_get_events("pause"):
		if ev is InputEventJoypadButton and (ev as InputEventJoypadButton).button_index == JOY_BUTTON_START:
			pause_has_start = true
	ok(not pause_has_start, "Start ates dugmesine atanirsa duraklat'tan cikar")
	Settings.reset_bindings()
	main.go("title"); await frames(2)

	# --- (6) hangardan Options'a girip cik ---
	main.go("hangar"); await frames(2)
	await press("pause")
	ok(main.state == "options" and main.options_return == "hangar", "hangar + pause -> Options")
	await press("menu_back")
	ok(main.state == "hangar", "Options -> hangar (Esc/B)")
	# --- title'dan Options'a girip cik ---
	main.go("title"); await frames(2)
	await press("menu_down")
	await press("menu_ok")
	ok(main.state == "options" and main.options_return == "title", "title -> Options")
	await press("menu_back")
	ok(main.state == "title", "Options -> title")

	# --- (7) tam ekran kisayolu F11 ---
	var fs0: bool = Settings.fullscreen
	await press_key(KEY_F11)
	ok(Settings.fullscreen != fs0, "F11 tam ekrani degistirir")
	await press_key(KEY_F11)
	ok(Settings.fullscreen == fs0, "F11 tekrar geri alir")

	# --- (8) bozuk / eksik / eski cfg ---
	var p := "user://t_ui_bad.cfg"
	Settings.cfg_override = p
	_write_cfg(p, {"audio": {"master": [1, 2], "music": "abc", "sfx": 99.0, "music_on": "false", "muted": 5},
		"gfx": {"brightness": NAN, "fullscreen": {}, "vsync": null},
		"pad": {"deadzone": -4.0, "rumble_strength": INF},
		"game": {"language": 5, "difficulty": "zor"},
		"keys": {"fire": -3, "bomb": 0, "pause": "x", "pad_fire": 9999, "pad_bomb": -1, "pad_pause": [1]}})
	Settings.load_cfg()
	ok(Settings.master >= 0.0 and Settings.master <= 1.0, "bozuk master -> aralikta (%s)" % str(Settings.master))
	ok(Settings.sfx <= 1.0, "sfx 99 -> 1'e kirpilir")
	ok(is_finite(Settings.brightness) and Settings.brightness >= 0.6 and Settings.brightness <= 1.4, "NaN parlaklik -> gecerli (%s)" % str(Settings.brightness))
	ok(is_finite(Settings.rumble_strength) and Settings.rumble_strength <= 1.0, "INF titresim -> gecerli (%s)" % str(Settings.rumble_strength))
	ok(Settings.deadzone >= 0.05, "negatif deadzone -> 0.05")
	ok(I18n.LANGS.has(Settings.language), "sayi olan dil -> gecerli dil (%s)" % Settings.language)
	ok(Settings.difficulty >= 0 and Settings.difficulty <= 2, "bozuk zorluk -> 0..2")
	ok(Settings.key_fire > 0 and Settings.key_bomb > 0 and Settings.key_pause > 0, "gecersiz tus kodlari varsayilana doner (%d %d %d)" % [Settings.key_fire, Settings.key_bomb, Settings.key_pause])
	ok(Settings.pad_fire >= 0 and Settings.pad_fire < JOY_BUTTON_MAX and Settings.pad_bomb >= 0 and Settings.pad_pause >= 0, "gecersiz kol dugmeleri varsayilana doner")
	ok(Settings.music_on == true or Settings.music_on == false, "music_on bool")
	# cakisan atama (ayni tus iki eyleme): cfg'den gelirse duzeltilir
	_write_cfg(p, {"keys": {"fire": KEY_X, "bomb": KEY_X, "pause": KEY_X}})
	Settings.load_cfg()
	ok(Settings.key_fire != Settings.key_bomb and Settings.key_bomb != Settings.key_pause and Settings.key_fire != Settings.key_pause, "cfg'de cakisan atamalar ayristirilir (%d %d %d)" % [Settings.key_fire, Settings.key_bomb, Settings.key_pause])
	# bos dosya / cop dosya
	var f := FileAccess.open(p, FileAccess.WRITE); f.store_string("\u0000\u0001 {{ not a cfg"); f = null
	Settings.language = "tr"
	Settings.load_cfg()
	ok(I18n.LANGS.has(Settings.language), "cop cfg: dil gecerli")
	# eski cfg: yalniz [audio] var
	_write_cfg(p, {"audio": {"master": 0.3}})
	Settings.load_cfg()
	ok(is_equal_approx(Settings.master, 0.3) and I18n.LANGS.has(Settings.language) and Settings.key_fire == KEY_SPACE, "eski cfg (yalniz audio): eksikler varsayilan")
	Settings.cfg_override = "user://t_ui_settings.cfg"
	Settings.reset_bindings()

	# --- (9) bozuk save ---
	var sp := "user://t_ui_save_bad.json"
	Save.path_override = sp
	for txt in ['{"cleared_level": [1], "hi_score": "abc", "selected": 7, "aircraft_xp": {"spitfire": "x", "bf109": [1]}}',
			'{"cleared_level": 99, "hi_score": -50, "selected": "yok_boyle_ucak", "aircraft_xp": {"spitfire": -20}}',
			'{"cleared_level": ', '[]', '', 'null']:
		var sf := FileAccess.open(sp, FileAccess.WRITE); sf.store_string(txt); sf = null
		Save.cleared_level = 0; Save.hi_score = 0; Save.selected = "spitfire"; Save.aircraft_xp = {}
		Save.load_data()
		ok(Save.cleared_level >= 0 and Save.cleared_level <= 6, "save '%s': cleared_level aralikta (%d)" % [txt.substr(0, 24), Save.cleared_level])
		ok(Save.hi_score >= 0, "save: hi_score >= 0 (%d)" % Save.hi_score)
		ok(not Data.aircraft_by_id(Save.selected).is_empty(), "save: secili ucak gecerli (%s)" % Save.selected)
		for k in Save.aircraft_xp:
			ok(typeof(Save.aircraft_xp[k]) == TYPE_INT and int(Save.aircraft_xp[k]) >= 0, "save: xp tamsayi ve >=0 (%s)" % str(Save.aircraft_xp[k]))
		ok(Save.level_of("spitfire") >= 1, "save: level_of calisir")
	Save.path_override = "user://t_ui_save.json"
	Save.reset_all()

	# --- (10) ceviri taramasi ---
	var font := ThemeDB.fallback_font
	var bad_chars := {}
	var empty_cells := []
	for key in I18n.T:
		var row: Array = I18n.T[key]
		ok(row.size() == I18n.LANGS.size(), "ceviri satiri 5 dil: " + key)
		for i in row.size():
			var s: String = row[i]
			if s == "" and not key.begins_with("intro6"):
				empty_cells.append("%s[%s]" % [key, I18n.LANGS[i]])
			for ch in s:
				if not font.has_char(ch.unicode_at(0)):
					bad_chars["%s U+%04X" % [ch, ch.unicode_at(0)]] = key + "[" + I18n.LANGS[i] + "]"
	ok(empty_cells.is_empty(), "bos ceviri hucresi yok: " + str(empty_cells))
	for nm in I18n.LANG_NAMES.values():
		for ch in str(nm):
			if not font.has_char(ch.unicode_at(0)):
				bad_chars["%s U+%04X" % [ch, ch.unicode_at(0)]] = "LANG_NAMES"
	ok(bad_chars.is_empty(), "fallback fontta olmayan karakter yok: " + str(bad_chars))
	# kodda gecen I18n.t("...") anahtarlari tabloda var mi
	var used := {}
	var rx := RegEx.new()
	rx.compile("I18n\\.tf?\\(\\s*\"([a-z0-9_]+)\"")
	for fn in ["main.gd", "game.gd"]:
		var src := FileAccess.get_file_as_string("res://scripts/" + fn)
		for m in rx.search_all(src):
			used[m.get_string(1)] = fn
	for k in used:
		if k.ends_with("_"):
			continue            # dinamik onek (act_ + eylem): asagida ayrica denenir
		ok(I18n.T.has(k), "kodda kullanilan ceviri anahtari tabloda: %s (%s)" % [k, used[k]])
	for k in main.TABS:
		ok(I18n.T.has(k), "sekme anahtari: " + k)
	for k in ["easy", "normal", "hard", "keyboard", "pad_lbl", "act_fire", "act_bomb", "act_pause", "l1", "l2", "l3", "l4", "l5", "l6", "intro1", "intro2", "intro3", "intro4", "intro5"]:
		ok(I18n.T.has(k), "dolayli anahtar: " + k)
	# Satirdaki her Options anahtari
	for tab in 4:
		for r in main._rows_for_tab(tab):
			ok(I18n.T.has(str(r["key"])), "Options satir anahtari: " + str(r["key"]))
			if r.has("dev"):
				ok(I18n.T.has(str(r["dev"])), "Options aygit anahtari: " + str(r["dev"]))
	# Turkce buyuk harf: BUYUK HARFLI metinlerde kucuk 'i' / buyuk 'I' (noktali olmasi gerekirken) olmamali
	var mixed := ["intro1", "intro2", "intro3", "intro4", "intro5", "l1", "l2", "l3", "l4", "l5", "l6", "lang_title"]
	for key in I18n.T:
		if key in mixed:
			continue
		if key.begins_with("hint_") or key.begins_with("lang_"):
			continue            # ipucu satirlari "^ v" gibi simgeler icerir
		var s: String = I18n.T[key][0].replace("%d", "").replace("%s", "")
		ok(s == _tr_upper(s), "TR buyuk harf kurali: %s -> '%s'" % [key, s])
		ok(not s.contains("i"), "TR buyuk harfli metinde kucuk i yok: " + key)
	# bicim: %d / %s sayilari dillerde ayni
	for key in I18n.T:
		var row: Array = I18n.T[key]
		var n0: int = row[1].count("%")
		for i in row.size():
			ok(str(row[i]).count("%") == n0, "format belirteci sayisi tum dillerde ayni: " + key)
	# tf: her dilde biçim calisir
	for l in I18n.LANGS:
		I18n.set_lang(l)
		ok(I18n.tf("unlock_at", 3).contains("3"), "tf unlock_at " + l)
		ok(I18n.tf("bind_swapped", "X").contains("X"), "tf bind_swapped " + l)
	ok(I18n.t("olmayan_anahtar") == "olmayan_anahtar", "eksik anahtar -> anahtarin kendisi")
	I18n.set_lang("xx")
	ok(I18n.lang != "xx", "gecersiz dil reddedilir")
	I18n.set_lang(Settings.language)

	# --- (11) dil degisince acik menu guncellenir ---
	main.go("title"); await frames(2)
	Settings.language = "de"; Settings.apply()
	ok(main._title_items()[-1]["t"] == I18n.t("quit") and I18n.t("quit") == "BEENDEN", "dil degisince ana menu hemen guncellenir")
	Settings.language = "en"; Settings.apply()

	# --- (12) cikis: her durumda cikis yolu var ---
	main.go("lang"); await frames(2)
	await press("menu_ok")
	ok(main.state == "intro", "lang -> intro")
	await press("menu_back")
	ok(main.state == "title", "intro Esc ile atlanir")

	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://t_ui_settings.cfg"))
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://t_ui_bad.cfg"))
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://t_ui_save.json"))
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://t_ui_save_bad.json"))
	print("UI: ", passes, " gecti, ", fails, " kaldi")
	get_tree().quit(0 if fails == 0 else 1)

func _tr_upper(s: String) -> String:
	var out := ""
	for ch in s:
		match ch:
			"i": out += "İ"
			"ı": out += "I"
			_: out += ch.to_upper()
	return out
