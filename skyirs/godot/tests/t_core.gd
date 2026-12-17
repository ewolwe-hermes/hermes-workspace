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
	await _ses_denetimi(audio)
	# --- acilista efektler arka planda hazirlanir; oyunu dondurmaz ---
	var waited := 0
	while audio.sfx_cache.size() < audio.SFX_NAMES.size() and waited < 600:
		await get_tree().process_frame
		waited += 1
	ok(audio.sfx_cache.size() == audio.SFX_NAMES.size(), "tum efektler acilista onbellekte (%d kare bekledi)" % waited)
	audio.sfx_cache.erase("explode_l")
	var t1 := Time.get_ticks_usec()
	var r: bool = audio.sfx("explode_l")
	var dt := (Time.get_ticks_usec() - t1) / 1000.0
	ok(not r and dt < 5.0, "onbellekte olmayan efekt oyunu dondurmaz (%.2f ms, atlandi)" % dt)
	var w2 := 0
	while not audio.sfx_cache.has("explode_l") and w2 < 600:
		await get_tree().process_frame
		w2 += 1
	ok(audio.sfx_cache.has("explode_l") and audio.sfx("explode_l"), "atlanan efekt arka planda uretilir ve sonra calar")
	print("CORE: ", passes, " gecti, ", fails, " kaldi")
	get_tree().quit(0 if fails == 0 else 1)

## betiklerdeki literal ses/muzik adlari, kirpilma, muzik dongusu, es zamanli erisim
func _ses_denetimi(audio: Node) -> void:
	var names := {}
	var tracks := {}
	var re_s := RegEx.create_from_string("Audio\\.sfx\\(\"([a-z_]+)\"")
	var re_m := RegEx.create_from_string("Audio\\.play_music\\(\"([a-z0-9_]+)\"")
	for f in ["game", "main", "settings", "overlay", "save", "i18n"]:
		var fa := FileAccess.open("res://scripts/%s.gd" % f, FileAccess.READ)
		if fa == null:
			continue
		var src := fa.get_as_text()
		for m in re_s.search_all(src):
			if not m.get_string(1).ends_with("_"):
				names[m.get_string(1)] = f
		for m in re_m.search_all(src):
			tracks[m.get_string(1)] = f
	ok(names.size() >= 8, "betiklerde sfx cagrisi bulundu (%d)" % names.size())
	for n in names:
		ok(audio._build(n) != null and n in audio.SFX_NAMES, "sfx adi _build ve SFX_NAMES ile eslesir: %s (%s)" % [n, names[n]])
	for wid in ["twin", "spread", "missile", "laser"]:
		ok(audio._build("shoot_" + wid) != null, "silah sesi var: shoot_" + wid)
	for n in audio.SFX_NAMES:
		ok(audio._build(n) != null, "SFX_NAMES girdisi uretilir: " + n)
	for n in tracks:
		ok(audio.TRACKS.has(n), "muzik adi TRACKS'te: %s (%s)" % [n, tracks[n]])
	for i in range(1, 7):
		ok(audio.TRACKS.has("level%d" % i), "bolum muzigi level%d" % i)
	# kirpilma: hicbir ornek tam olcege (+-30000) dayanmamali
	var clipped := []
	for n in audio.SFX_NAMES:
		var pk := _peak(audio._build(n))
		if pk >= 29900:
			clipped.append("%s=%d" % [n, pk])
	ok(clipped.is_empty(), "sfx kirpilmiyor (tepe < 29900): " + str(clipped))
	var mclip := []
	for n in ["level1", "level4", "boss", "menu"]:
		var mw: AudioStreamWAV = audio._build_music(n)
		if _peak(mw) >= 29900:
			mclip.append(n)
		# dongu sinirinda sureksizlik: son ornek ile ilk ornek yakin olmali
		var d: PackedByteArray = mw.data
		var last := d.decode_s16(d.size() - 2)
		var first := d.decode_s16(0)
		ok(absi(last - first) < 1200, "muzik dongusu sureksiz degil %s (son=%d ilk=%d)" % [n, last, first])
		ok(mw.loop_end == d.size() / 2, "dongu sonu = kare sayisi " + n)
	ok(mclip.is_empty(), "muzik kirpilmiyor: " + str(mclip))
	# davul her 4. adimda calmali (lead notasi atlanan adimlarda da): vurus pencerelerinin RMS'i
	var mm: AudioStreamWAV = audio._build_music("level1")
	var stp: float = 60.0 / 132.0 / 2.0
	var rms_min := 9.0
	var rms_dbg := []
	for s_i in range(0, 64, 4):
		var o: int = int(s_i * stp * audio.MUSIC_RATE)
		var acc := 0.0
		for j in range(0, 400):
			var v := float(mm.data.decode_s16((o + j) * 2)) / 30000.0
			acc += v * v
		var r := sqrt(acc / 400.0)
		rms_min = minf(rms_min, r)
		rms_dbg.append(snappedf(r, 0.01))
	print("kick RMS: ", rms_dbg)
	ok(rms_min > 0.15, "muzik: her 4. adimda davul vurusu var (min RMS %.3f)" % rms_min)
	# es zamanli: arka planda uretim surerken ana is parcaciginda sfx/play_music/okuma
	audio.sfx_cache.clear(); audio.music_cache.clear()
	audio.prebuild_all_music(); audio.prebuild_all_sfx()
	var spins := 0
	var names_l: Array = audio.TRACKS.keys()
	while not audio.prebuild_done() and spins < 4000:
		audio.sfx(audio.SFX_NAMES[spins % audio.SFX_NAMES.size()])
		audio.play_music(names_l[spins % names_l.size()])
		await get_tree().process_frame
		spins += 1
	ok(audio.prebuild_done(), "es zamanli uretim bitti (%d tur)" % spins)
	ok(audio.music_cache.size() == audio.TRACKS.size() and audio.sfx_cache.size() >= audio.SFX_NAMES.size(), "onbellekler tam (muzik %d/%d sfx %d)" % [audio.music_cache.size(), audio.TRACKS.size(), audio.sfx_cache.size()])
	audio.stop_music()

func _peak(w: AudioStreamWAV) -> int:
	var d := w.data
	var pk := 0
	for i in range(0, d.size() - 1, 2):
		pk = maxi(pk, absi(d.decode_s16(i)))
	return pk
