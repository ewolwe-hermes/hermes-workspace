extends Node
## Cekirdek testi: otomatik yuklenenler, 5 dil, kayit, ayarlar, ses sentezi.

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

func _run() -> void:
	var root_n := get_tree().root
	var settings := root_n.get_node_or_null("Settings")
	var i18n := root_n.get_node_or_null("I18n")
	var save := root_n.get_node_or_null("Save")
	var audio := root_n.get_node_or_null("Audio")
	ok(settings != null and i18n != null and save != null and audio != null, "autoload'lar yuklendi")
	if settings == null or i18n == null or save == null or audio == null:
		print("CORE: ", passes, " gecti, ", fails, " kaldi")
		get_tree().quit(1)
		return
	# --- 5 dil ---
	ok(i18n.LANGS.size() == 5, "5 dil var")
	ok(i18n.missing().is_empty(), "her anahtarda 5 dil: eksik=" + str(i18n.missing()))
	var empty_keys := []
	for k in i18n.T:
		for li in range(5):
			if str(i18n.T[k][li]) == "" and k != "intro6":
				empty_keys.append(k + "/" + i18n.LANGS[li])
	ok(empty_keys.is_empty(), "bos ceviri yok: " + str(empty_keys))
	for l in i18n.LANGS:
		i18n.set_lang(l)
		ok(i18n.t("play") != "", "t() " + l)
	i18n.set_lang("tr")
	ok(i18n.t("quit") == "ÇIKIŞ", "Turkce karakterler")
	ok(i18n.tf("unlock_at", 3).contains("3"), "format %d")
	i18n.set_lang("en")
	ok(i18n.t("yok_boyle_anahtar") == "yok_boyle_anahtar", "eksik anahtar geri donusu")
	# --- kayit ---
	save.path_override = "user://test_save.json"
	save.reset_all()
	ok(save.cleared_level == 0 and save.level_of("zero") == 1, "kayit sifir")
	var up: int = save.add_xp("zero", 120)
	ok(up == 1 and save.level_of("zero") == 2, "xp -> seviye 2")
	save.cleared_level = 3
	save.hi_score = 4242
	save.selected = "p51"
	save.save_data()
	save.cleared_level = 0; save.hi_score = 0; save.selected = "x"; save.aircraft_xp = {}
	save.load_data()
	ok(save.cleared_level == 3 and save.hi_score == 4242 and save.selected == "p51" and save.level_of("zero") == 2, "kayit yukle")
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://test_save.json"))
	# --- ayarlar ---
	settings.cfg_override = "user://test_settings.cfg"
	settings.master = 0.3; settings.language = "de"; settings.difficulty = 2; settings.key_bomb = KEY_X
	settings.save_cfg()
	settings.master = 0.9; settings.language = "en"; settings.difficulty = 0; settings.key_bomb = KEY_B
	settings.load_cfg()
	ok(is_equal_approx(settings.master, 0.3) and settings.language == "de" and settings.difficulty == 2 and settings.key_bomb == KEY_X, "ayar kaydet/yukle")
	settings.rebind()
	ok(InputMap.has_action("fire") and InputMap.has_action("bomb") and InputMap.has_action("pause"), "tus eylemleri")
	var has_x := false
	for e in InputMap.action_get_events("bomb"):
		if e is InputEventKey and e.physical_keycode == KEY_X:
			has_x = true
	ok(has_x, "bomba tusu yeniden atandi")
	settings.reset_bindings()
	ok(settings.key_bomb == KEY_B, "tuslar varsayilana")
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://test_settings.cfg"))
	settings.cfg_override = ""
	settings.language = "en"
	# --- ses ---
	for n in ["shoot_twin", "shoot_spread", "shoot_missile", "shoot_laser", "enemy_shot", "hit", "explode_s", "explode_l", "hurt", "pickup", "bomb", "bomb_ready", "level_up", "menu_move", "menu_ok", "menu_back", "warning", "jingle_clear", "jingle_over"]:
		var w: AudioStreamWAV = audio._build(n)
		ok(w != null and w.data.size() > 200, "sfx uretildi " + n)
	var t0 := Time.get_ticks_msec()
	var m: AudioStreamWAV = audio._build_music("level1")
	ok(m != null and m.data.size() > 100000 and m.loop_mode == AudioStreamWAV.LOOP_FORWARD, "muzik uretildi (level1)")
	print("muzik uretim suresi ms: ", Time.get_ticks_msec() - t0, " bayt: ", m.data.size())
	for tr in audio.TRACKS:
		ok(audio.TRACKS[tr].size() == 4, "parca tanimi " + tr)
	ok(audio.sfx("menu_ok") or DisplayServer.get_name() == "headless", "sfx oynat")
	print("CORE: ", passes, " gecti, ", fails, " kaldi")
	get_tree().quit(0 if fails == 0 else 1)
