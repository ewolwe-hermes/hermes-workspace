extends Node
## Yerlesim testi (ekran yok -> SAYISAL): main.txt() her metnin gercek olculerini (font.get_string_size) kaydeder.
## 5 dil x tum ekranlar: hicbir metin ekran disina ya da kendi kutusunun disina tasmamali, font >= 10 olmali.

const W := 960.0
const H := 540.0
const MIN_SIZE := 10

var fails := 0
var passes := 0
var main: Node2D
var checked := 0
var shrunk := 0
var worst := {}

func ok(cond: bool, msg: String) -> void:
	if cond:
		passes += 1
	else:
		fails += 1
		print("[FAIL] ", msg)

func frames(n: int) -> void:
	for i in n:
		await get_tree().process_frame

func _ready() -> void:
	call_deferred("_run")

## Mevcut ekrani 2 kare cizdir, kaydedilen her metni dogrula.
func check(tag: String) -> void:
	main.layout_log.clear()
	var d0: int = main.draw_count
	await frames(3)
	ok(main.draw_count > d0, tag + ": ekran cizildi")
	var log: Array = main.layout_log.duplicate()
	ok(log.size() > 0, tag + ": metin kaydi var")
	for e in log:
		checked += 1
		var s: String = e["s"]
		var x: float = e["x"]; var w: float = e["w"]
		var tg := "%s '%s' (x=%.1f w=%.1f sz=%d kutu=%.0f..%.0f)" % [tag, s.substr(0, 40), x, w, e["size"], e["bx0"], e["bx1"]]
		ok(x >= main.MARGIN - 0.5 and x + w <= W - main.MARGIN + 0.5, "ekrana sigmiyor: " + tg)
		ok(x >= float(e["bx0"]) - 0.5 and x + w <= float(e["bx1"]) + 0.5, "kutuya sigmiyor: " + tg)
		ok(int(e["size"]) >= MIN_SIZE, "font cok kucuk: " + tg)
		ok(float(e["y"]) - float(e["asc"]) >= -1.0 and float(e["y"]) + float(e["desc"]) + 2.0 <= H + 1.0, "dikey tasma: " + tg)
		if int(e["size"]) < int(e["want"]):
			shrunk += 1
			var ratio := float(e["size"]) / float(e["want"])
			if not worst.has("r") or ratio < float(worst["r"]):
				worst = {"r": ratio, "tag": tg, "want": e["want"]}

func fake_summary() -> void:
	main.summary = {"info": {"level": 3, "score": 123456, "kills": 40, "air_kills": 25, "ground_kills": 15, "no_hit": true, "time": 3000},
		"xp": 140, "levelup": 1, "new_air": ["gripen", "rafale"], "medal": "altin", "new_hi": true, "final": false,
		"aircraft": "spitfire", "xp_before": 90, "xp_after": 230, "lv_before": 1}
	main._plan_summary()

func _run() -> void:
	Settings.cfg_override = "user://t_layout_settings.cfg"
	Save.path_override = "user://t_layout_save.json"
	Save.reset_all()
	main = load("res://scenes/main.tscn").instantiate()
	get_tree().root.add_child(main)
	main.layout_log_on = true
	await frames(3)
	# --- olcum yardimcisi calisiyor mu ---
	var f := ThemeDB.fallback_font
	ok(f.get_string_size("HELLO", HORIZONTAL_ALIGNMENT_LEFT, -1, 20).x > 20.0, "font olcumu calisiyor")
	ok(main.fit_size("W".repeat(80), 200.0, 30) == MIN_SIZE, "fit_size: cok uzun metin min boyuta iner")
	ok(main.fit_size("OK", 200.0, 30) == 30, "fit_size: kisa metin kuculmez")
	var mid: int = main.fit_size("ABCDEFGHIJKLMNOP", 150.0, 30)
	ok(mid < 30 and f.get_string_size("ABCDEFGHIJKLMNOP", HORIZONTAL_ALIGNMENT_LEFT, -1, mid).x <= 150.0, "fit_size: sigan en buyuk boyut (%d)" % mid)
	# bolum 3'e kadar acik: hem acik hem kilitli ucak gorunsun
	Save.cleared_level = 3
	Save.aircraft_xp = {"spitfire": 150}
	for l in I18n.LANGS:
		Settings.language = l
		Settings.apply()
		var L: String = "[" + l + "] "
		# dil ekrani (her bayrak secili)
		main.go("lang")
		for i in 5:
			main.lang_sel = i
			await check(L + "lang sel=%d" % i)
		# sinematik: tam metin gorunur halde
		main.go("intro")
		for i in 5:
			main.intro_i = i
			main.intro_t = 4.4
			await check(L + "intro%d" % (i + 1))
		# ana menu: ilerleme var (4 oge) ve yok (3 oge)
		main.go("title")
		await check(L + "title (devam)")
		Save.cleared_level = 0; Save.aircraft_xp = {}
		await check(L + "title (ilk)")
		Save.cleared_level = 3; Save.aircraft_xp = {"spitfire": 150}
		main.go("confirm")
		await check(L + "confirm")
		# hangar: tum ucaklar (kilitli + acik)
		main.go("hangar")
		for i in Data.aircraft().size():
			main.hangar_sel = i
			await check(L + "hangar %d" % i)
		main.message = I18n.tf("unlock_at", 14); main.message_t = 100.0
		await check(L + "hangar mesaj")
		main.message_t = 0.0
		# duraklatma menusu
		main.state = "pause"; main.menu_sel = 1
		await check(L + "pause")
		# Options: 4 sekme, her satir secili, atama beklerken
		main.go("options")
		for tab in 4:
			main.opt_tab = tab
			main._build_options()
			for row in range(-1, main.options_rows.size()):
				main.opt_sel = row
				await check(L + "options tab=%d row=%d" % [tab, row])
		main.opt_tab = 2; main._build_options()
		for i in main.options_rows.size():
			if main.options_rows[i]["k"] == "bind":
				main.opt_sel = i
				main.rebind_target = main.options_rows[i]["act"]; main.rebind_is_key = main.options_rows[i]["is_key"]
				await check(L + "options atama bekliyor row=%d" % i)
		main.rebind_target = ""
		main.message = I18n.tf("bind_swapped", I18n.t("act_bomb")); main.message_t = 100.0
		await check(L + "options mesaj")
		main.message_t = 0.0
		# bolum sonu ozeti: animasyonun her asamasi + son hali
		main.go("summary")
		fake_summary()
		for tt in [0.6, 2.0, 3.0, 4.2, 5.2, 6.2, 8.0, 100.0]:
			main.t = tt
			await check(L + "summary t=%.1f" % tt)
			main.state = "summary"
		# ozet varyantlari: madalyasiz, yeni ucaksiz, sifir olu, XP tavani (MAX), rekor yok
		main.go("summary")
		main.summary = {"info": {"level": 6, "score": 0, "kills": 0, "air_kills": 0, "ground_kills": 0, "no_hit": false, "time": 1},
			"xp": 60, "levelup": 0, "new_air": [], "medal": "", "new_hi": false, "final": true,
			"aircraft": "spitfire", "xp_before": 900, "xp_after": 960, "lv_before": 5}
		main._plan_summary()
		for tt in [0.6, 3.0, 5.0, 100.0]:
			main.t = tt
			await check(L + "summary(son bolum, MAX) t=%.1f" % tt)
			main.state = "summary"
		main.summary = {"info": {"level": 1, "score": 9999999, "kills": 999, "air_kills": 9999, "ground_kills": 9999, "no_hit": true, "time": 99999},
			"xp": 9999, "levelup": 4, "new_air": ["gripen", "rafale", "spitfire"], "medal": "bronz", "new_hi": true, "final": false,
			"aircraft": "spitfire", "xp_before": 0, "xp_after": 800, "lv_before": 1}
		main._plan_summary()
		for tt in [3.0, 5.5, 100.0]:
			main.t = tt
			await check(L + "summary(buyuk sayilar, 3 yeni ucak) t=%.1f" % tt)
			main.state = "summary"
		# Options: en uzun tus adlari (atama satirlari) ve her pad dugmesi
		main.go("options")
		main.opt_tab = 2; main._build_options()
		var saved_k := [Settings.key_fire, Settings.key_bomb, Settings.key_pause, Settings.pad_fire, Settings.pad_bomb, Settings.pad_pause]
		Settings.key_fire = KEY_PAGEDOWN; Settings.key_bomb = KEY_KP_MULTIPLY; Settings.key_pause = KEY_BRACKETRIGHT
		Settings.pad_fire = JOY_BUTTON_RIGHT_SHOULDER; Settings.pad_bomb = JOY_BUTTON_TOUCHPAD; Settings.pad_pause = JOY_BUTTON_MISC1
		for row in range(-1, main.options_rows.size()):
			main.opt_sel = row
			await check(L + "options uzun tus adlari row=%d" % row)
		Settings.key_fire = saved_k[0]; Settings.key_bomb = saved_k[1]; Settings.key_pause = saved_k[2]
		Settings.pad_fire = saved_k[3]; Settings.pad_bomb = saved_k[4]; Settings.pad_pause = saved_k[5]
		Settings.rebind()
		# Options: kuculme/buyume uc degerleri (slider %, zor/kolay)
		main.opt_tab = 1; main._build_options()
		Settings.brightness = 1.4
		main.opt_sel = 4
		await check(L + "options parlaklik %140")
		Settings.brightness = 1.0
		# Options: Genel sekmesi, her zorluk
		main.opt_tab = 3; main._build_options()
		for dd in 3:
			Settings.difficulty = dd
			main.opt_sel = 1
			await check(L + "options zorluk=%d" % dd)
		Settings.difficulty = 1
		# duraklatma menusu: her satir secili
		for ms in 5:
			main.state = "pause"; main.menu_sel = ms
			await check(L + "pause sel=%d" % ms)
		# oyun bitti
		main.go("over")
		main.menu_sel = 0
		await check(L + "over")

	# --- hizalama dogrulugu: ayni ekranlari tekrar cizdirip x konumlarini kontrol et ---
	Settings.language = "de"; Settings.apply()
	main.go("hangar")
	main.hangar_sel = 0
	main.layout_log.clear()
	await frames(3)
	var strip := 0
	var right_ok := false
	for e in main.layout_log:
		if is_equal_approx(float(e["y"]), 497.0):
			strip += 1
			var box_c: float = (float(e["bx0"]) + float(e["bx1"])) / 2.0
			ok(absf(float(e["x"]) + float(e["w"]) / 2.0 - box_c) < 1.5, "hangar seridi ad kutunun ortasinda: " + str(e["s"]))
			ok(is_equal_approx(float(e["bx1"]) - float(e["bx0"]), 136.0), "hangar seridi kutusu 136 genislikte")
		if is_equal_approx(float(e["y"]), 30.0) and str(e["s"]).contains("/"):
			right_ok = absf(float(e["x"]) + float(e["w"]) - (W - 20.0)) < 0.5
	ok(strip > 0 and strip % 6 == 0, "hangar seridinde 6 ucak adi (%d)" % strip)
	ok(right_ok, "sag hizali metin: sag kenari tam W-20 (sag ustte yarim gorunme hatasi)")
	print("LAYOUT: %d metin olculdu, %d tanesi sigmak icin kucultuldu" % [checked, shrunk])
	if worst.has("r"):
		print("  en cok kuculen: %s hedef=%d oran=%.2f" % [worst["tag"], worst["want"], worst["r"]])
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://t_layout_settings.cfg"))
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://t_layout_save.json"))
	print("LAYOUT: ", passes, " gecti, ", fails, " kaldi")
	get_tree().quit(0 if fails == 0 else 1)
