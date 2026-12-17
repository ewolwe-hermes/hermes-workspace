extends Node2D
## Oyun akisi: dil secimi -> sinematik -> ana menu -> hangar -> bolum -> ozet -> hangar ... ; duraklatma ve Options her yerden.
## Hepsi kodla cizilir. Giris: menu_* eylemleri (kol, klavye).

const W := 960.0
const H := 540.0
const MARGIN := 4.0
const FINAL_LEVEL := 6
const FONT_BIG := 44
const INTRO_SEC := [5.0, 5.0, 5.0, 5.5, 5.5, 6.0]
const TABS := ["audio", "graphics", "gamepad", "general"]
const FLAG_ORDER := ["tr", "en", "de", "fr", "es"]

var state := "lang"             # lang | intro | title | hangar | play | pause | summary | over | options | confirm
var prev_state := "title"
var t := 0.0
var frame := 0
var game: Game = null
var carry := {"score": 0, "continues": 3, "wl": 1, "gauge": 0.0}
var level_start_carry := {}
var cur_level := 0              # 0 tabanli
var menu_sel := 0
var hangar_sel := 0
var summary := {}
var intro_i := 0
var intro_t := 0.0
var lang_sel := 1
var opt_tab := 0
var options_rows := []          # secili sekmenin satirlari
var opt_sel := -1               # -1 = sekme cubugu
var rebind_target := ""
var rebind_is_key := true
var confirm_yes := false
var options_return := "title"
var message := ""               # (eski) duz metin; message_key bossa bu cizilir
var message_key := ""           # I18n anahtari: dil degisince cizimde yeniden cevrilir
var message_arg: Variant = null # bicim argumani
var message_arg_key := ""       # doluysa arguman da I18n anahtaridir (ornek: act_bomb)
var _msg_cached := ""
var audio_paused := false       # Audio.set_paused son verilen deger
var bomb_guard := false         # duraklatmadan donuste kol B (bomba) kazara tetiklenmesin
var message_t := 0.0
var auto_log := []
var warm: Node2D = null
var guard_frame := -1           # gecis karesinde ayni tusun ikinci kez islenmesini engeller
var prebuild_queue := []
var prebuild_wait := 0
var sum_plan := {}
var sum_flags := {}
var layout_log_on := false      # testler: her metnin gercek olculerini kaydet
var layout_log := []
var draw_count := 0

func _ready() -> void:
	var cl := CanvasLayer.new()
	cl.layer = 100
	add_child(cl)
	var ov := Node2D.new()
	ov.set_script(load("res://scripts/overlay.gd"))
	cl.add_child(ov)
	# isinma: ilk-kullanim masraflarini (doku, yazi glifi, cizim durumu) acilista gorunmez cizimle ode
	var wcl := CanvasLayer.new()
	wcl.layer = 99
	add_child(wcl)
	warm = Node2D.new()
	warm.set_script(load("res://scripts/warmup.gd"))
	wcl.add_child(warm)
	Audio.apply_volumes()
	if Audio.has_method("prebuild_music"):
		for mn in ["menu", "hangar", "level1", "boss"]:
			Audio.prebuild_music(mn)
	hangar_sel = _index_of(Save.selected)
	go("lang")
	# hata ayiklama: godot ... -- --boss [bolum] [ucak]  -> dogrudan patron savasi (normal akisi etkilemez)
	var ua := OS.get_cmdline_user_args()
	if ua.has("--boss"):
		var bi := ua.find("--boss")
		var lvl := int(ua[bi + 1]) - 1 if ua.size() > bi + 1 and ua[bi + 1].is_valid_int() else 0
		if ua.size() > bi + 2 and Data.aircraft_by_id(ua[bi + 2]).get("id", "") == ua[bi + 2]:
			Save.selected = ua[bi + 2]
		if ua.has("--quiet"):     # yalniz bu calistirma: ses kapali, sarsinti kapali (ayar dosyasina yazilmaz)
			Settings.muted = true
			Settings.shake = false
			Audio.apply_volumes()
		await get_tree().create_timer(1.6).timeout     # isinma bitsin
		carry = {"score": 0, "continues": 3, "wl": 3, "gauge": 100.0}
		start_level(lvl)
		game.ev_i = game.events.size()
		game.t = int(game.events[game.events.size() - 1]["t"]) + 100

func _index_of(id: String) -> int:
	var arr := Data.aircraft()
	for i in arr.size():
		if arr[i]["id"] == id:
			return i
	return 0

func _mark() -> void:
	guard_frame = Engine.get_process_frames()

func _guard() -> bool:
	return guard_frame == Engine.get_process_frames()

# ---------------- durum gecisleri ----------------
func go(s: String) -> void:
	prev_state = state
	state = s
	_sync_audio_pause(s == "pause" or (s == "options" and options_return == "pause"))
	t = 0.0
	menu_sel = 0
	_mark()
	match s:
		"lang":
			lang_sel = maxi(0, FLAG_ORDER.find(Settings.language))
			I18n.set_lang(Settings.language)
			# muzikleri onceden uret (bolum baslangicinda donma olmasin)
			_queue_prebuild(["menu", "hangar", "level1", "level2", "level3", "level4", "level5", "level6", "boss"])
			prebuild_wait = 40
		"intro":
			intro_i = 0; intro_t = 0.0
			Audio.play_music("menu")
		"title":
			Audio.play_music("menu")
		"hangar":
			Audio.play_music("hangar")
			hangar_sel = _index_of(Save.selected)
			_queue_prebuild(["level%d" % (next_level_index() + 1)], true)
		"options":
			opt_sel = -1; rebind_target = ""
			_build_options()
		"over":
			Audio.stop_music()
	# Options pause'dan acildiysa oyun korunur (geri donunce DEVAM calissin)
	var keep := s in ["play", "pause"] or (s == "options" and options_return == "pause")
	if game != null and not keep:
		game.queue_free()
		game = null

func _queue_prebuild(names: Array, front := false) -> void:
	if not Audio.has_method("prebuild_music"):
		return
	for n in names:
		if prebuild_queue.has(n):
			continue
		if front:
			prebuild_queue.push_front(n)
		else:
			prebuild_queue.append(n)

func _prebuild_tick() -> void:
	if prebuild_queue.is_empty() or state == "play" or state == "summary":
		return
	if prebuild_wait > 0:
		prebuild_wait -= 1
		return
	var n: String = prebuild_queue.pop_front()
	Audio.prebuild_music(n)
	prebuild_wait = 20

func start_level(idx: int) -> void:
	cur_level = clampi(idx, 0, FINAL_LEVEL - 1)
	level_start_carry = carry.duplicate()
	if Audio.has_method("prebuild_music"):
		Audio.prebuild_music("level%d" % (cur_level + 1))
		Audio.prebuild_music("boss")
	if game != null:
		game.queue_free()
	game = Game.new()
	add_child(game)
	game.z_index = -1   # oyun cizimi menulerin (main) altinda kalsin; yoksa pause menusu ortulur
	game.setup(Save.selected, cur_level, carry)
	_sync_audio_pause(false)
	game.level_cleared.connect(_on_level_cleared)
	game.game_over.connect(_on_game_over)
	game.pause_requested.connect(func(): if state == "play": _open_pause())
	state = "play"
	t = 0.0
	_mark()

func _sync_audio_pause(on: bool) -> void:
	if on == audio_paused:
		return
	audio_paused = on
	if Audio.has_method("set_paused"):
		Audio.set_paused(on)

func show_message(key: String, arg: Variant = null, arg_key := "", secs := 2.0) -> void:
	message_key = key; message_arg = arg; message_arg_key = arg_key
	message = _message_text()
	_msg_cached = message
	message_t = secs

func _message_text() -> String:
	if message_key == "" or message != _msg_cached:
		return message            # dogrudan atanan duz metin
	var a: Variant = message_arg
	if message_arg_key != "":
		a = I18n.t(message_arg_key)
	return I18n.tf(message_key, a)

func _open_pause() -> void:
	Audio.sfx("menu_back")
	go("pause")

func _resume() -> void:
	Audio.sfx("menu_back")
	state = "play"
	bomb_guard = true
	_sync_audio_pause(false)
	_mark()

func _on_level_cleared(info: Dictionary) -> void:
	var lvl: int = int(info["level"])
	var xp := 60 + int(info["kills"] * 0.6) + (40 if info["no_hit"] else 0)
	var xp_before := Save.xp_of(Save.selected)
	var lv_before := Save.level_of(Save.selected)
	var up := Save.add_xp(Save.selected, xp)
	var new_air := []
	if lvl > Save.cleared_level:
		Save.cleared_level = lvl
		for a in Data.aircraft():
			if int(a["unlock"]) == lvl:
				new_air.append(a["id"])
	var medal := ""
	for m in Data.scoring().get("medals", []):
		if int(info["score"]) >= int(m["minScore"]):
			medal = str(m["id"])
	var new_hi: bool = int(info["score"]) > Save.hi_score
	Save.hi_score = maxi(Save.hi_score, int(info["score"]))
	Save.save_data()
	carry = {"score": info["score"], "continues": info["continues"], "wl": info["wl"], "gauge": 0.0}
	summary = {"info": info, "xp": xp, "levelup": up, "new_air": new_air, "medal": medal, "new_hi": new_hi, "final": lvl >= FINAL_LEVEL,
		"aircraft": Save.selected, "xp_before": xp_before, "xp_after": xp_before + xp, "lv_before": lv_before}
	_plan_summary()
	go("summary")

func _on_game_over(info: Dictionary) -> void:
	Save.hi_score = maxi(Save.hi_score, int(info["score"]))
	Save.save_data()
	summary = {"info": info}
	go("over")

func next_level_index() -> int:
	return mini(Save.cleared_level, FINAL_LEVEL - 1)

# ---------------- girdi ----------------
func _pressed(a: String) -> bool:
	return Input.is_action_just_pressed(a)

func _any_button() -> bool:
	return _pressed("menu_ok") or _pressed("menu_back") or _pressed("fire") or _pressed("pause") or _pressed("bomb")

func _input(ev: InputEvent) -> void:
	# tus atama modu: gelen ilk tus/dugme atanir, Esc iptal eder
	if state == "options" and rebind_target != "":
		if ev is InputEventKey and ev.pressed and not ev.echo:
			get_viewport().set_input_as_handled()
			_mark()
			if ev.physical_keycode == KEY_ESCAPE or ev.keycode == KEY_ESCAPE:
				rebind_target = ""
				return
			if rebind_is_key:
				_apply_rebind(int(ev.physical_keycode if ev.physical_keycode != KEY_NONE else ev.keycode))
		elif ev is InputEventJoypadButton and ev.pressed:
			get_viewport().set_input_as_handled()
			_mark()
			if not rebind_is_key:
				_apply_rebind(int(ev.button_index))
			else:
				rebind_target = ""            # klavye atamasi beklerken kol B/Start/... iptal eder (klavyesiz kullanici kilitlenmesin)
		return
	if not ev.is_pressed() or ev.is_echo():
		return
	# tam ekran: F11 / Alt+Enter her durumda
	if ev is InputEventKey and (ev.physical_keycode == KEY_F11 or (ev.alt_pressed and ev.physical_keycode == KEY_ENTER)):
		Settings.toggle_fullscreen()
		get_viewport().set_input_as_handled()
		return
	# duraklatma: Esc / P / kol Start (olay tabanli; kare sayacina bagli degil).
	# Oyunda menu_back ile duraklatilmaz: kol B varsayilan BOMBA dugmesidir.
	if state == "play" and ev.is_action("pause"):
		if not _guard():
			_open_pause()
		get_viewport().set_input_as_handled()
	elif state == "pause" and (ev.is_action("pause") or ev.is_action("menu_back")):
		if not _guard():
			_resume()
		get_viewport().set_input_as_handled()
	elif state == "options" and rebind_target == "":
		var d := 0
		if ev is InputEventKey:
			if ev.physical_keycode in [KEY_Q, KEY_PAGEUP]: d = -1
			elif ev.physical_keycode in [KEY_E, KEY_PAGEDOWN]: d = 1
		elif ev is InputEventJoypadButton:
			if ev.button_index == JOY_BUTTON_LEFT_SHOULDER: d = -1
			elif ev.button_index == JOY_BUTTON_RIGHT_SHOULDER: d = 1
		if d != 0:
			_switch_tab(d)

func _apply_rebind(code: int) -> void:
	var other := Settings.assign_bind(rebind_target, rebind_is_key, code)
	Settings.save_cfg()
	rebind_target = ""
	Audio.sfx("menu_ok")
	if other != "":
		show_message("bind_swapped", null, "act_" + other, 2.5)

func _process(delta: float) -> void:
	frame += 1
	t += delta
	if message_t > 0.0:
		message_t -= delta
	_prebuild_tick()
	if not _guard():
		match state:
			"play":
				if _pressed("pause"):
					_open_pause()
			"lang": _lang_update()
			"intro": _intro_update(delta)
			"title": _title_update()
			"hangar": _hangar_update()
			"pause": _pause_update()
			"summary": _summary_update()
			"over": _over_update()
			"options": _options_update()
			"confirm": _confirm_update()
	queue_redraw()

func _physics_process(_d: float) -> void:
	if state == "play" and game != null:
		if bomb_guard:
			bomb_guard = false
			game._prev_bomb = Input.is_action_pressed("bomb")   # basili tutulan B yeni basis sayilmasin
		game.step()

func _nav() -> Vector2i:
	var v := Vector2i.ZERO
	if _pressed("menu_left"): v.x = -1
	if _pressed("menu_right"): v.x = 1
	if _pressed("menu_up"): v.y = -1
	if _pressed("menu_down"): v.y = 1
	# capraz analog cubuk: tek adimda yalniz baskin eksen (yoksa satir degisirken yeni satirin degeri de degisir)
	if v.x != 0 and v.y != 0:
		var sx := maxf(Input.get_action_strength("menu_left"), Input.get_action_strength("menu_right"))
		var sy := maxf(Input.get_action_strength("menu_up"), Input.get_action_strength("menu_down"))
		if sy >= sx:
			v.x = 0
		else:
			v.y = 0
	return v

# ---------------- dil secimi ----------------
func _lang_update() -> void:
	var n := _nav()
	if n.x != 0:
		lang_sel = (lang_sel + n.x + FLAG_ORDER.size()) % FLAG_ORDER.size()
		I18n.set_lang(FLAG_ORDER[lang_sel])      # ipucu metni secili dilde onizlensin
		Audio.sfx("menu_move")
	if _pressed("menu_ok"):
		Settings.language = FLAG_ORDER[lang_sel]
		Settings.apply()
		Settings.save_cfg()
		Audio.sfx("menu_ok")
		go("intro")

# ---------------- sinematik ----------------
func _intro_update(delta: float) -> void:
	intro_t += delta
	if _any_button():
		_end_intro()
		return
	if intro_t >= float(INTRO_SEC[intro_i]):
		intro_i += 1
		intro_t = 0.0
		if intro_i >= INTRO_SEC.size():
			_end_intro()

func _end_intro() -> void:
	Audio.sfx("menu_ok")
	go("title")

# ---------------- ana menu ----------------
func _title_items() -> Array:
	var items := []
	if Save.cleared_level > 0 or Save.aircraft_xp.size() > 0:
		items.append({"id": "continue", "t": I18n.t("continue")})
		items.append({"id": "new", "t": I18n.t("new_game")})
	else:
		items.append({"id": "continue", "t": I18n.t("play")})
	items.append({"id": "options", "t": I18n.t("options")})
	items.append({"id": "quit", "t": I18n.t("quit")})
	return items

func _title_update() -> void:
	var items := _title_items()
	var n := _nav()
	if n.y != 0:
		menu_sel = (menu_sel + n.y + items.size()) % items.size()
		Audio.sfx("menu_move")
	if _pressed("menu_ok"):
		Audio.sfx("menu_ok")
		match items[menu_sel]["id"]:
			"continue":
				carry = {"score": 0, "continues": 3, "wl": 1, "gauge": 0.0}
				go("hangar")
			"new":
				confirm_yes = false
				options_return = "title"
				go("confirm")
			"options":
				options_return = "title"
				go("options")
			"quit":
				get_tree().quit()

func _confirm_update() -> void:
	var n := _nav()
	if n.x != 0:
		confirm_yes = not confirm_yes
		Audio.sfx("menu_move")
	if _pressed("menu_back"):
		Audio.sfx("menu_back")
		go("title")
	elif _pressed("menu_ok"):
		if confirm_yes:
			Save.reset_all()
			carry = {"score": 0, "continues": 3, "wl": 1, "gauge": 0.0}
			Audio.sfx("menu_ok")
			go("hangar")
		else:
			Audio.sfx("menu_back")
			go("title")

# ---------------- hangar ----------------
func _hangar_update() -> void:
	var arr := Data.aircraft()
	var n := _nav()
	if n.x != 0:
		hangar_sel = (hangar_sel + n.x + arr.size()) % arr.size()
		Audio.sfx("menu_move")
	if _pressed("menu_back"):
		Audio.sfx("menu_back")
		go("title")
	elif _pressed("pause"):
		options_return = "hangar"
		go("options")
	elif _pressed("menu_ok"):
		var a: Dictionary = arr[hangar_sel]
		if Save.is_unlocked(a):
			Save.selected = a["id"]
			Save.save_data()
			Audio.sfx("menu_ok")
			start_level(next_level_index())
		else:
			Audio.sfx("hurt", 1.0, -8.0)
			show_message("unlock_at", int(a["unlock"]), "", 2.0)

# ---------------- duraklatma ----------------
func _pause_items() -> Array:
	return [
		{"id": "resume", "t": I18n.t("resume")}, {"id": "restart", "t": I18n.t("restart")},
		{"id": "options", "t": I18n.t("options")}, {"id": "menu", "t": I18n.t("to_menu")}, {"id": "quit", "t": I18n.t("quit")}]

func _pause_update() -> void:
	var items := _pause_items()
	var n := _nav()
	if n.y != 0:
		menu_sel = (menu_sel + n.y + items.size()) % items.size()
		Audio.sfx("menu_move")
	if _pressed("pause") or _pressed("menu_back"):
		_resume()
		return
	if _pressed("menu_ok"):
		Audio.sfx("menu_ok")
		match items[menu_sel]["id"]:
			"resume":
				state = "play"
				bomb_guard = true
				_sync_audio_pause(false)
				_mark()
			"restart":
				carry = level_start_carry.duplicate()
				start_level(cur_level)
			"options":
				options_return = "pause"
				go("options")
			"menu":
				go("title")
			"quit":
				get_tree().quit()

# ---------------- bolum sonu ozeti ----------------
func _xp_level(v: int) -> int:
	var lv := 1
	for i in Save.XP_STEP.size():
		if v >= int(Save.XP_STEP[i]):
			lv = i + 1
	return lv

## Zaman cizelgesi: sayaclar sirayla yukselir, sonra XP cubugu, seviye atlama, yeni ucak.
func _plan_summary() -> void:
	var p := {"air": 0.5, "ground": 1.6, "score": 2.7, "hi": 3.9, "xp": 4.5, "xp_dur": 1.6}
	var xb: int = int(summary["xp_before"]); var xa: int = int(summary["xp_after"])
	var lvl_t := -1.0
	var lv_b := _xp_level(xb)
	if _xp_level(xa) > lv_b:
		var thr: float = float(Save.XP_STEP[lv_b])
		lvl_t = p["xp"] + p["xp_dur"] * clampf((thr - xb) / maxf(1.0, float(xa - xb)), 0.0, 1.0)
	p["lvl"] = lvl_t
	var end := float(p["xp"]) + float(p["xp_dur"]) + 0.4
	if lvl_t >= 0.0:
		end = maxf(end, lvl_t + 1.6)
	p["new"] = end if not (summary.get("new_air", []) as Array).is_empty() else -1.0
	if float(p["new"]) >= 0.0:
		end += 1.2
	p["end"] = end
	sum_plan = p
	sum_flags = {}

func _cnt(target: int, start: float, dur: float) -> int:
	var p := clampf((t - start) / dur, 0.0, 1.0)
	return int(round(float(target) * (1.0 - pow(1.0 - p, 3.0))))

func _summary_update() -> void:
	if sum_plan.is_empty():
		_plan_summary()
	var lt: float = sum_plan["lvl"]
	if lt >= 0.0 and t >= lt and not sum_flags.has("lvl"):
		sum_flags["lvl"] = true
		Audio.sfx("level_up")
	var nt: float = sum_plan["new"]
	if nt >= 0.0 and t >= nt and not sum_flags.has("new"):
		sum_flags["new"] = true
		Audio.sfx("level_up")
	if t > 0.6 and (_pressed("menu_ok") or _pressed("fire")):
		if t < float(sum_plan["end"]):
			t = float(sum_plan["end"])       # animasyonu atla
			return
		Audio.sfx("menu_ok")
		if summary.get("final", false):
			carry = {"score": 0, "continues": 3, "wl": 1, "gauge": 0.0}
			go("title")
		else:
			go("hangar")

func _over_update() -> void:
	var n := _nav()
	if n.y != 0 or n.x != 0:
		menu_sel = 1 - menu_sel
		Audio.sfx("menu_move")
	if t > 1.0 and _pressed("menu_ok"):
		Audio.sfx("menu_ok")
		if menu_sel == 0:
			carry = level_start_carry.duplicate()
			carry["continues"] = 3
			start_level(cur_level)
		else:
			carry = {"score": 0, "continues": 3, "wl": 1, "gauge": 0.0}
			go("title")

# ---------------- Options ----------------
func _row_slider(key: String, getter: Callable, setter: Callable, lo := 0.0, hi := 1.0, step := 0.1) -> Dictionary:
	return {"k": "slider", "key": key, "get": getter, "set": setter, "lo": lo, "hi": hi, "step": step}

func _row_toggle(key: String, getter: Callable, setter: Callable) -> Dictionary:
	return {"k": "toggle", "key": key, "get": getter, "set": setter}

func _key_name(code: int) -> String:
	return OS.get_keycode_string(code as Key)

func _pad_name(b: int) -> String:
	match b:
		JOY_BUTTON_A: return "A"
		JOY_BUTTON_B: return "B"
		JOY_BUTTON_X: return "X"
		JOY_BUTTON_Y: return "Y"
		JOY_BUTTON_START: return "MENU"
		JOY_BUTTON_BACK: return "VIEW"
		JOY_BUTTON_LEFT_SHOULDER: return "LB"
		JOY_BUTTON_RIGHT_SHOULDER: return "RB"
	return "BTN" + str(b)

func _rows_for_tab(tab: int) -> Array:
	var S := Settings
	match TABS[tab]:
		"audio":
			return [
				_row_slider("master", func(): return S.master, func(v): S.master = v),
				_row_slider("music", func(): return S.music, func(v): S.music = v),
				_row_slider("sfx", func(): return S.sfx, func(v): S.sfx = v),
				_row_toggle("music_on", func(): return S.music_on, func(v): S.music_on = v),
				_row_toggle("mute", func(): return S.muted, func(v): S.muted = v)]
		"graphics":
			return [
				_row_toggle("fullscreen", func(): return S.fullscreen, func(v): S.fullscreen = v),
				_row_toggle("vsync", func(): return S.vsync, func(v): S.vsync = v),
				_row_toggle("shake", func(): return S.shake, func(v): S.shake = v),
				_row_toggle("scanlines", func(): return S.scanlines, func(v): S.scanlines = v),
				_row_slider("brightness", func(): return S.brightness, func(v): S.brightness = v, 0.6, 1.4, 0.1)]
		"gamepad":
			var rows := [
				_row_toggle("vibration", func(): return S.rumble, func(v): S.rumble = v),
				_row_slider("vib_strength", func(): return S.rumble_strength, func(v): S.rumble_strength = v),
				_row_slider("deadzone", func(): return S.deadzone, func(v): S.deadzone = v, 0.05, 0.6, 0.05)]
			for a in ["fire", "bomb", "pause"]:
				rows.append({"k": "bind", "key": "act_" + a, "act": a, "dev": "keyboard", "is_key": true})
				rows.append({"k": "bind", "key": "act_" + a, "act": a, "dev": "pad_lbl", "is_key": false})
			rows.append({"k": "action", "key": "reset_keys", "id": "reset_keys"})
			return rows
		_:
			return [
				{"k": "choice", "key": "language", "id": "lang"},
				{"k": "choice", "key": "difficulty", "id": "diff"}]

func _build_options() -> void:
	options_rows = _rows_for_tab(opt_tab)
	opt_sel = clampi(opt_sel, -1, options_rows.size() - 1)

func _switch_tab(d: int) -> void:
	opt_tab = (opt_tab + d + TABS.size()) % TABS.size()
	rebind_target = ""
	_build_options()
	Audio.sfx("menu_move")

func _options_update() -> void:
	if rebind_target != "":
		return
	var n := _nav()
	if n.y != 0:
		opt_sel += n.y
		if opt_sel > options_rows.size() - 1:
			opt_sel = -1                  # en alttan sekme cubuguna don
		elif opt_sel < -1:
			opt_sel = options_rows.size() - 1
		Audio.sfx("menu_move")
	if opt_sel < 0:
		if n.x != 0:
			_switch_tab(n.x)
		if _pressed("menu_back"):
			Audio.sfx("menu_back")
			_close_options()
		return
	var row: Dictionary = options_rows[opt_sel]
	if n.x != 0:
		match row["k"]:
			"slider":
				var v: float = row["get"].call()
				v = clampf(snappedf(v + n.x * float(row["step"]), 0.05), float(row["lo"]), float(row["hi"]))
				row["set"].call(v)
				_options_changed(); Audio.sfx("menu_move")
			"toggle":
				row["set"].call(not row["get"].call())
				_options_changed(); Audio.sfx("menu_move")
			"choice":
				_change_choice(row["id"], n.x)
	if _pressed("menu_ok"):
		match row["k"]:
			"toggle":
				row["set"].call(not row["get"].call())
				_options_changed(); Audio.sfx("menu_ok")
			"bind":
				rebind_target = row["act"]; rebind_is_key = row["is_key"]; Audio.sfx("menu_ok")
			"choice":
				_change_choice(row["id"], 1)
			"action":
				Audio.sfx("menu_ok")
				if row["id"] == "reset_keys":
					Settings.reset_bindings(); Settings.save_cfg()
	if _pressed("menu_back"):
		Audio.sfx("menu_back")
		_close_options()

func _change_choice(id: String, d: int) -> void:
	if id == "lang":
		var i := (I18n.LANGS.find(Settings.language) + d + I18n.LANGS.size()) % I18n.LANGS.size()
		Settings.language = I18n.LANGS[i]
		Settings.apply(); Settings.save_cfg()     # etiketler cizim aninda I18n'den okunur -> aninda guncellenir
	elif id == "diff":
		Settings.difficulty = (Settings.difficulty + d + 3) % 3
		Settings.save_cfg()
	Audio.sfx("menu_move")

func _options_changed() -> void:
	Settings.apply()
	Settings.save_cfg()

func _close_options() -> void:
	Settings.save_cfg()
	rebind_target = ""
	var r := options_return
	if r == "pause":
		state = "pause"
		t = 0.0
		_mark()
	else:
		go(r)

# ---------------- cizim yardimcilari ----------------
## En buyuk sigan font boyutu (min 10).
func fit_size(s: String, maxw: float, size: int, min_size := 10) -> int:
	var f := ThemeDB.fallback_font
	var sz := size
	while sz > min_size and f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, sz).x > maxw:
		sz -= 1
	return sz

func fit_text(s: String, maxw: float, size: int) -> int:
	return fit_size(s, maxw, size)

## Metin cizer. Hizalama KENDIMIZ yapilir (Godot'ta width=-1 iken hizalama yok sayilir).
## width>0: [pos.x, pos.x+width] kutusu icinde hizala. width<0: pos.x capa; maxw verilirse kutu o kadar genis.
## Kutu ekran kenarina (MARGIN) kirpilir; sigmazsa font kuculur.
func txt(s: String, pos: Vector2, size: int, col := Color.WHITE, align := HORIZONTAL_ALIGNMENT_LEFT, width := -1.0, maxw := -1.0) -> void:
	var f := ThemeDB.fallback_font
	var bx0: float
	var bx1: float
	if width > 0.0:
		bx0 = pos.x
		bx1 = pos.x + width
	else:
		match align:
			HORIZONTAL_ALIGNMENT_RIGHT:
				bx1 = pos.x
				bx0 = pos.x - (maxw if maxw > 0.0 else W)
			HORIZONTAL_ALIGNMENT_CENTER:
				var hw := minf(pos.x - MARGIN, W - MARGIN - pos.x)
				if maxw > 0.0:
					hw = minf(hw, maxw * 0.5)
				bx0 = pos.x - hw
				bx1 = pos.x + hw
			_:
				bx0 = pos.x
				bx1 = pos.x + (maxw if maxw > 0.0 else W)
	bx0 = maxf(bx0, MARGIN)
	bx1 = minf(bx1, W - MARGIN)
	var lim := maxf(1.0, bx1 - bx0)
	var sz := fit_size(s, lim, size)
	var w := f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, sz).x
	var x := bx0
	if align == HORIZONTAL_ALIGNMENT_CENTER:
		x = bx0 + (lim - w) * 0.5
	elif align == HORIZONTAL_ALIGNMENT_RIGHT:
		x = bx1 - w
	x = clampf(x, bx0, maxf(bx0, bx1 - w))
	draw_string(f, Vector2(x + 2, pos.y + 2), s, HORIZONTAL_ALIGNMENT_LEFT, -1, sz, Color(0, 0, 0, 0.75))
	draw_string(f, Vector2(x, pos.y), s, HORIZONTAL_ALIGNMENT_LEFT, -1, sz, col)
	if layout_log_on:
		layout_log.append({"s": s, "x": x, "y": pos.y, "w": w, "size": sz, "want": size, "bx0": bx0, "bx1": bx1,
			"asc": f.get_ascent(sz), "desc": f.get_descent(sz), "state": state})

func panel(r: Rect2, a := 0.88) -> void:
	draw_rect(r, Color(0.06, 0.08, 0.12, a))
	draw_rect(Rect2(r.position, Vector2(r.size.x, 2)), Color(0.5, 0.6, 0.8))
	draw_rect(Rect2(r.position + Vector2(0, r.size.y - 2), Vector2(r.size.x, 2)), Color(0.2, 0.25, 0.35))
	draw_rect(Rect2(r.position, Vector2(2, r.size.y)), Color(0.4, 0.5, 0.7))
	draw_rect(Rect2(r.position + Vector2(r.size.x - 2, 0), Vector2(2, r.size.y)), Color(0.2, 0.25, 0.35))

## Yazi tipine bagli olmayan ok (font ◄ ► glifleri icermiyor). dir: -1 sol, 1 sag, 0 yukari
func arrow(c: Vector2, dir: int, r: float, col: Color) -> void:
	var pts: PackedVector2Array
	if dir > 0:
		pts = PackedVector2Array([c + Vector2(-r * 0.6, -r), c + Vector2(r * 0.8, 0), c + Vector2(-r * 0.6, r)])
	elif dir < 0:
		pts = PackedVector2Array([c + Vector2(r * 0.6, -r), c + Vector2(-r * 0.8, 0), c + Vector2(r * 0.6, r)])
	else:
		pts = PackedVector2Array([c + Vector2(-r, r * 0.6), c + Vector2(0, -r * 0.8), c + Vector2(r, r * 0.6)])
	draw_colored_polygon(pts, col)

func lock_icon(c: Vector2, s: float, col: Color) -> void:
	draw_rect(Rect2(c + Vector2(-s * 0.5, -s * 0.1), Vector2(s, s * 0.7)), col)
	draw_arc(c + Vector2(0, -s * 0.1), s * 0.32, PI, TAU, 14, col, maxf(2.0, s * 0.12))
	draw_rect(Rect2(c + Vector2(-s * 0.06, s * 0.15), Vector2(s * 0.12, s * 0.25)), Color(0.1, 0.1, 0.12))

func star(c: Vector2, r: float, col: Color, rot := -PI / 2.0, pts_n := 5, inner := 0.42) -> void:
	var pts := PackedVector2Array()
	for i in pts_n * 2:
		var rr := r if i % 2 == 0 else r * inner
		var a := rot + PI * float(i) / float(pts_n)
		pts.append(c + Vector2(cos(a), sin(a)) * rr)
	draw_colored_polygon(pts, col)

func menu_list(items: Array, top: float, size := 30, gap := 48.0) -> void:
	for i in items.size():
		var sel := i == menu_sel
		var c := Color(1, 0.92, 0.45) if sel else Color(0.78, 0.82, 0.9)
		var tt: String = items[i]["t"]
		txt(tt, Vector2(W / 2, top + i * gap), size, c, HORIZONTAL_ALIGNMENT_CENTER, -1.0, 560.0)
		if sel:
			var sz := fit_size(tt, 560.0, size)
			var tw := ThemeDB.fallback_font.get_string_size(tt, HORIZONTAL_ALIGNMENT_LEFT, -1, sz).x
			arrow(Vector2(W / 2 - tw / 2 - 26, top + i * gap - size * 0.32), 1, size * 0.32, Color(1, 0.8, 0.3))

func bars(pos: Vector2, v: float, vmax: float, col: Color, segs := 10) -> void:
	var n := int(round(v / vmax * segs))
	for i in segs:
		var c := col if i < n else Color(0.14, 0.16, 0.2)
		draw_rect(Rect2(pos + Vector2(i * 20, 0), Vector2(17, 12)), c)
		if i < n:
			draw_rect(Rect2(pos + Vector2(i * 20, 0), Vector2(17, 3)), col.lightened(0.35))

func tex_at(name: String, center: Vector2, scale: float, mod := Color.WHITE, rot := 0.0) -> void:
	var tx := Data.tex(name)
	if tx == null:
		return
	var sz := Vector2(tx.get_width(), tx.get_height()) * scale
	draw_set_transform(center, rot, Vector2.ONE)
	draw_texture_rect(tx, Rect2(-sz / 2, sz), false, mod)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

# ---------------- bayraklar (ozgun vektor cizim) ----------------
func _diag(r: Rect2, flip: bool, thick: float, col: Color) -> void:
	var p0 := r.position if not flip else Vector2(r.end.x, r.position.y)
	var p1 := r.end if not flip else Vector2(r.position.x, r.end.y)
	var d := (p1 - p0).normalized()
	var nrm := Vector2(-d.y, d.x) * thick * 0.5
	var strip := PackedVector2Array([p0 - d * 20 + nrm, p1 + d * 20 + nrm, p1 + d * 20 - nrm, p0 - d * 20 - nrm])
	var box := PackedVector2Array([r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)])
	for poly in Geometry2D.intersect_polygons(strip, box):
		draw_colored_polygon(poly, col)

func draw_flag(code: String, r: Rect2) -> void:
	var w := r.size.x
	var h := r.size.y
	var p := r.position
	match code:
		"tr":
			draw_rect(r, Color(0.89, 0.09, 0.14))
			var c := p + Vector2(w * 0.36, h * 0.5)
			draw_circle(c, h * 0.25, Color.WHITE)
			draw_circle(c + Vector2(h * 0.065, 0), h * 0.2, Color(0.89, 0.09, 0.14))
			star(p + Vector2(w * 0.55, h * 0.5), h * 0.13, Color.WHITE, 0.0)
		"en":
			draw_rect(r, Color(0.0, 0.14, 0.45))
			_diag(r, false, h * 0.22, Color.WHITE)
			_diag(r, true, h * 0.22, Color.WHITE)
			_diag(r, false, h * 0.08, Color(0.78, 0.07, 0.17))
			_diag(r, true, h * 0.08, Color(0.78, 0.07, 0.17))
			draw_rect(Rect2(p.x, p.y + h * 0.5 - h * 0.17, w, h * 0.34), Color.WHITE)
			draw_rect(Rect2(p.x + w * 0.5 - w * 0.1, p.y, w * 0.2, h), Color.WHITE)
			draw_rect(Rect2(p.x, p.y + h * 0.5 - h * 0.1, w, h * 0.2), Color(0.78, 0.07, 0.17))
			draw_rect(Rect2(p.x + w * 0.5 - w * 0.06, p.y, w * 0.12, h), Color(0.78, 0.07, 0.17))
		"de":
			draw_rect(Rect2(p, Vector2(w, h / 3.0)), Color(0.05, 0.05, 0.05))
			draw_rect(Rect2(p + Vector2(0, h / 3.0), Vector2(w, h / 3.0)), Color(0.87, 0.0, 0.0))
			draw_rect(Rect2(p + Vector2(0, h * 2.0 / 3.0), Vector2(w, h / 3.0)), Color(1.0, 0.81, 0.0))
		"fr":
			draw_rect(Rect2(p, Vector2(w / 3.0, h)), Color(0.0, 0.15, 0.58))
			draw_rect(Rect2(p + Vector2(w / 3.0, 0), Vector2(w / 3.0, h)), Color.WHITE)
			draw_rect(Rect2(p + Vector2(w * 2.0 / 3.0, 0), Vector2(w / 3.0, h)), Color(0.93, 0.16, 0.22))
		"es":
			draw_rect(Rect2(p, Vector2(w, h * 0.25)), Color(0.78, 0.04, 0.1))
			draw_rect(Rect2(p + Vector2(0, h * 0.25), Vector2(w, h * 0.5)), Color(1.0, 0.77, 0.0))
			draw_rect(Rect2(p + Vector2(0, h * 0.75), Vector2(w, h * 0.25)), Color(0.78, 0.04, 0.1))
	draw_rect(r, Color(1, 1, 1, 0.55), false, 1.5)

# ---------------- cizim ----------------
func _draw() -> void:
	draw_count += 1
	match state:
		"lang": _draw_lang()
		"intro": _draw_intro()
		"title", "confirm": _draw_title()
		"hangar": _draw_hangar()
		"pause": _draw_pause()
		"summary": _draw_summary()
		"over": _draw_over()
		"options": _draw_options()
	if state == "confirm":
		panel(Rect2(W / 2 - 260, 190, 520, 150))
		txt(I18n.t("confirm_reset"), Vector2(W / 2, 240), 30, Color.WHITE, HORIZONTAL_ALIGNMENT_CENTER, -1.0, 480.0)
		txt(I18n.t("yes"), Vector2(W / 2 - 140, 305), 30, Color(1, 0.9, 0.4) if confirm_yes else Color(0.6, 0.65, 0.75), HORIZONTAL_ALIGNMENT_LEFT, -1.0, 120.0)
		txt(I18n.t("no"), Vector2(W / 2 + 60, 305), 30, Color(0.6, 0.65, 0.75) if confirm_yes else Color(1, 0.9, 0.4), HORIZONTAL_ALIGNMENT_LEFT, -1.0, 120.0)
	if message_t > 0.0:
		panel(Rect2(W / 2 - 300, 440, 600, 50))
		txt(_message_text(), Vector2(W / 2, 472), 22, Color(1, 0.75, 0.55), HORIZONTAL_ALIGNMENT_CENTER, -1.0, 570.0)

func _draw_lang() -> void:
	var tx := Data.tex("intro_6")
	if tx != null:
		draw_texture_rect(tx, Rect2(0, 0, W, H), false)
	draw_rect(Rect2(0, 0, W, H), Color(0.02, 0.03, 0.07, 0.82))
	txt(I18n.t("lang_title"), Vector2(W / 2, 96), 34, Color(1, 0.95, 0.65), HORIZONTAL_ALIGNMENT_CENTER, -1.0, 900.0)
	var gap := 148.0
	var x0 := W / 2 - gap * 2.0
	for i in FLAG_ORDER.size():
		var code: String = FLAG_ORDER[i]
		var sel := i == lang_sel
		var cx := x0 + gap * i
		var pulse := 0.5 + 0.5 * sin(t * 6.0)
		var sc := 1.28 if sel else 1.0
		var fw := 112.0 * sc
		var fh := 74.0 * sc
		var r := Rect2(cx - fw / 2, 250 - fh / 2, fw, fh)
		if sel:
			for k in 4:
				draw_rect(r.grow(4.0 + k * 3.0), Color(1, 0.85, 0.3, (0.28 - k * 0.06) * (0.6 + 0.4 * pulse)))
		draw_flag(code, r)
		if not sel:
			draw_rect(r, Color(0, 0, 0, 0.42))
		else:
			draw_rect(r.grow(2.0), Color(1, 0.9, 0.4, 0.9), false, 3.0)
		var nm: String = I18n.LANG_NAMES[code]
		txt(nm, Vector2(cx, 340), 22 if sel else 17, Color(1, 0.92, 0.45) if sel else Color(0.7, 0.75, 0.85), HORIZONTAL_ALIGNMENT_CENTER, -1.0, gap - 8.0)
	txt(I18n.t("lang_hint"), Vector2(W / 2, 450), 18, Color(0.85, 0.9, 1.0, 0.7 + 0.3 * sin(t * 4.0)), HORIZONTAL_ALIGNMENT_CENTER, -1.0, 880.0)

func _draw_intro() -> void:
	var dur := float(INTRO_SEC[mini(intro_i, INTRO_SEC.size() - 1)])
	var p := clampf(intro_t / dur, 0.0, 1.0)
	var tx := Data.tex("intro_%d" % (intro_i + 1))
	if tx != null:
		var z := 1.0 + 0.07 * p
		var sz := Vector2(W, H) * z
		var off := Vector2(-sz.x * 0.0, 0.0)
		var pan := (p - 0.5) * 40.0 * (1.0 if intro_i % 2 == 0 else -1.0)
		draw_texture_rect(tx, Rect2(Vector2((W - sz.x) / 2 + pan, (H - sz.y) / 2) + off, sz), false)
	var fade := minf(minf(intro_t / 0.6, (dur - intro_t) / 0.6), 1.0)
	draw_rect(Rect2(0, 0, W, H), Color(0, 0, 0, 1.0 - clampf(fade, 0.0, 1.0)))
	# sinema bantlari
	draw_rect(Rect2(0, 0, W, 54), Color.BLACK)
	draw_rect(Rect2(0, H - 54, W, 54), Color.BLACK)
	var line := I18n.t("intro%d" % (intro_i + 1))
	if line != "":
		# yazi daktilo gibi belirir ama yerlesim TAM metne gore sabit (kayma olmaz)
		var sz2 := fit_size(line, 900.0, 24)
		var fw := ThemeDB.fallback_font.get_string_size(line, HORIZONTAL_ALIGNMENT_LEFT, -1, sz2).x
		var n := mini(line.length(), int(intro_t * 38.0))
		txt(line.substr(0, n), Vector2((W - fw) / 2.0, H - 20), sz2, Color(1, 0.97, 0.85), HORIZONTAL_ALIGNMENT_LEFT, -1.0, fw + 8.0)
	var skip := I18n.t("skip")
	txt(skip, Vector2(W - 40, 34), 16, Color(0.8, 0.85, 0.95, 0.8), HORIZONTAL_ALIGNMENT_RIGHT, -1.0, 200.0)
	arrow(Vector2(W - 26, 29), 1, 7.0, Color(0.8, 0.85, 0.95, 0.8))

func _draw_title() -> void:
	var tx := Data.tex("intro_6")
	if tx != null:
		draw_texture_rect(tx, Rect2(0, 0, W, H), false)
	draw_rect(Rect2(0, 330, W, 210), Color(0, 0, 0, 0.35))
	menu_list(_title_items(), 372, 30, 46.0)
	txt("%s %07d" % [I18n.t("hi"), Save.hi_score], Vector2(W / 2, 524), 16, Color(0.8, 0.9, 1.0), HORIZONTAL_ALIGNMENT_CENTER, -1.0, 600.0)

func _draw_hangar() -> void:
	var bg := Data.tex("hangar_bg")
	if bg != null:
		draw_texture_rect(bg, Rect2(0, 0, W, H), false)
	var arr := Data.aircraft()
	var a: Dictionary = arr[hangar_sel]
	var unlocked := Save.is_unlocked(a)
	var cen := Vector2(300, 216)
	# donen platformda ucak
	var rot := sin(t * 0.9) * 0.18
	if unlocked:
		tex_at("p_" + a["id"], cen + Vector2(10, 14), 4.0, Color(0, 0, 0, 0.35), rot)
		tex_at("p_" + a["id"], cen, 4.0, Color.WHITE, rot)
	else:
		tex_at("p_" + a["id"], cen, 4.0, Color(0.09, 0.1, 0.13), rot)
		lock_icon(Vector2(300, 190), 64.0, Color(0.95, 0.8, 0.3))
		txt(I18n.t("locked"), Vector2(300, 300), 34, Color(1, 0.5, 0.4), HORIZONTAL_ALIGNMENT_CENTER, -1.0, 480.0)
	txt(I18n.t("hangar"), Vector2(20, 44), 40, Color(1, 0.95, 0.65), HORIZONTAL_ALIGNMENT_LEFT, -1.0, 300.0)
	txt("%s %d/%d" % [I18n.t("aircraft"), _unlocked_count(), arr.size()], Vector2(W - 20, 30), 18, Color(0.7, 0.85, 1.0), HORIZONTAL_ALIGNMENT_RIGHT, -1.0, 340.0)
	txt("%s %d" % [I18n.t("stage"), next_level_index() + 1], Vector2(W - 20, 54), 18, Color(1, 0.85, 0.5), HORIZONTAL_ALIGNMENT_RIGHT, -1.0, 340.0)
	# panel
	var pr := Rect2(592, 80, 352, 284)
	panel(pr)
	var inx := pr.position.x + 16
	var inw := pr.size.x - 32
	txt(str(a["label"]), Vector2(inx, pr.position.y + 36), 30, Color(1, 0.9, 0.45), HORIZONTAL_ALIGNMENT_LEFT, -1.0, inw)
	txt("%d  %s  %s" % [int(a["year"]), a["country"], str(a["era"]).to_upper()], Vector2(inx, pr.position.y + 62), 16, Color(0.65, 0.8, 0.95), HORIZONTAL_ALIGNMENT_LEFT, -1.0, inw)
	var rows := [[I18n.t("speed"), a["speed"], 10, Color(0.35, 0.8, 1.0)], [I18n.t("armor"), a["armor"], 160, Color(0.45, 0.88, 0.45)],
		[I18n.t("fire_rate"), a["fire"], 10, Color(1, 0.82, 0.3)], [I18n.t("damage"), a["damage"], 14, Color(1, 0.45, 0.35)], [I18n.t("bomb"), a["bomb"], 5, Color(0.85, 0.5, 1.0)]]
	for i in rows.size():
		var y := pr.position.y + 98 + i * 30
		txt(str(rows[i][0]), Vector2(inx, y + 11), 15, Color(0.85, 0.9, 1.0), HORIZONTAL_ALIGNMENT_LEFT, -1.0, 118.0)
		bars(Vector2(pr.position.x + 140, y), float(rows[i][1]), float(rows[i][2]), rows[i][3])
	var lvl := Save.level_of(a["id"]) if unlocked else 0
	txt(I18n.t("level"), Vector2(inx, pr.position.y + 266), 16, Color(0.85, 0.9, 1.0), HORIZONTAL_ALIGNMENT_LEFT, -1.0, 90.0)
	for k in 5:
		var on := k < lvl
		draw_circle(Vector2(pr.position.x + 126 + k * 26, pr.position.y + 260), 8.0, Color(0.98, 0.82, 0.28) if on else Color(0.24, 0.26, 0.32))
	# serit
	draw_rect(Rect2(0, 372, W, 136), Color(0.04, 0.05, 0.08, 0.6))
	var start := maxi(0, mini(arr.size() - 6, hangar_sel - 2))
	for k in 6:
		var i := start + k
		var d: Dictionary = arr[i]
		var x0 := 12.0 + k * 152.0
		var lk := not Save.is_unlocked(d)
		draw_rect(Rect2(x0 + 4, 378, 136, 124), Color(0.08, 0.1, 0.15, 0.85))
		tex_at("p_" + d["id"], Vector2(x0 + 72, 432), 1.5, Color(0.12, 0.13, 0.17) if lk else Color.WHITE)
		if lk:
			lock_icon(Vector2(x0 + 72, 432), 30.0, Color(0.9, 0.75, 0.3))
		draw_rect(Rect2(x0 + 4, 482, 136, 20), Color(0.03, 0.04, 0.07, 0.9))
		# ad, 136px'lik kutunun ORTASINDA (x0+4 .. x0+140) ve sigacak sekilde kucultulur
		txt(str(d["label"]), Vector2(x0 + 4, 497), 13, Color(0.55, 0.6, 0.68) if lk else Color(0.85, 0.9, 1.0), HORIZONTAL_ALIGNMENT_CENTER, 136.0)
		if i == hangar_sel:
			var fc := Color(1, 0.9, 0.35)
			draw_rect(Rect2(x0 + 2, 376, 140, 3), fc); draw_rect(Rect2(x0 + 2, 500, 140, 3), fc)
			draw_rect(Rect2(x0 + 2, 376, 3, 127), fc); draw_rect(Rect2(x0 + 139, 376, 3, 127), fc)
	if start > 0:
		arrow(Vector2(12, 446), -1, 9.0, Color(1, 0.9, 0.4))
	if start + 6 < arr.size():
		arrow(Vector2(W - 12, 446), 1, 9.0, Color(1, 0.9, 0.4))
	txt(I18n.t("hint_hangar") + "    " + I18n.t("options") + ": MENU", Vector2(W / 2, 528), 14, Color(0.75, 0.8, 0.9), HORIZONTAL_ALIGNMENT_CENTER, -1.0, 920.0)

func _unlocked_count() -> int:
	var n := 0
	for a in Data.aircraft():
		if Save.is_unlocked(a):
			n += 1
	return n

func _draw_pause() -> void:
	draw_rect(Rect2(0, 0, W, H), Color(0, 0, 0, 0.55))
	panel(Rect2(W / 2 - 240, 120, 480, 340))
	txt(I18n.t("paused"), Vector2(W / 2, 176), 40, Color(1, 0.95, 0.6), HORIZONTAL_ALIGNMENT_CENTER, -1.0, 440.0)
	menu_list(_pause_items(), 236, 28, 44.0)

func _draw_summary() -> void:
	var info: Dictionary = summary["info"]
	if sum_plan.is_empty():
		_plan_summary()
	draw_rect(Rect2(0, 0, W, H), Color(0.03, 0.04, 0.08, 0.92))
	txt(I18n.t("stage_clear"), Vector2(W / 2, 66), FONT_BIG, Color(1, 0.92, 0.4), HORIZONTAL_ALIGNMENT_CENTER, -1.0, 900.0)
	txt("%s %d  -  %s" % [I18n.t("stage"), int(info["level"]), I18n.t("l%d" % int(info["level"]))], Vector2(W / 2, 96), 20, Color(0.7, 0.85, 1.0), HORIZONTAL_ALIGNMENT_CENTER, -1.0, 800.0)
	var pr := Rect2(110, 112, 740, 280)
	panel(pr)
	var lx := pr.position.x + 30
	var rx := pr.end.x - 30
	var P: Dictionary = sum_plan
	var air := _cnt(int(info.get("air_kills", 0)), P["air"], 0.9)
	var gnd := _cnt(int(info.get("ground_kills", 0)), P["ground"], 0.9)
	var sc := _cnt(int(info["score"]), P["score"], 1.1)
	var rows := [[I18n.t("air_kills_lbl"), t >= float(P["air"]), "x%d" % air, Color(1, 0.7, 0.6)],
		[I18n.t("ground_kills_lbl"), t >= float(P["ground"]), "x%d" % gnd, Color(1, 0.8, 0.5)],
		[I18n.t("score"), t >= float(P["score"]), "%07d" % sc, Color(1, 0.95, 0.6)]]
	for i in rows.size():
		var y := pr.position.y + 36 + i * 36
		if rows[i][1]:
			txt(str(rows[i][0]), Vector2(lx, y), 22, Color(0.85, 0.9, 1.0), HORIZONTAL_ALIGNMENT_LEFT, -1.0, 440.0)
			txt(str(rows[i][2]), Vector2(rx, y), 26, rows[i][3], HORIZONTAL_ALIGNMENT_RIGHT, -1.0, 200.0)
	if t >= float(P["hi"]):
		var y2 := pr.position.y + 36 + 3 * 36
		txt(I18n.t("hi") + (" !" if summary.get("new_hi", false) else ""), Vector2(lx, y2), 20, Color(0.8, 0.85, 0.95), HORIZONTAL_ALIGNMENT_LEFT, -1.0, 440.0)
		txt("%07d" % Save.hi_score, Vector2(rx, y2), 22, Color(0.8, 0.9, 1.0), HORIZONTAL_ALIGNMENT_RIGHT, -1.0, 200.0)
	# madalya
	var medal := str(summary.get("medal", ""))
	if medal != "" and t >= float(P["hi"]):
		var mc := {"bronz": Color(0.8, 0.5, 0.25), "gumus": Color(0.8, 0.85, 0.9), "altin": Color(1, 0.85, 0.25)}.get(medal, Color.WHITE) as Color
		draw_circle(Vector2(905, 170), 24.0, mc)
		draw_circle(Vector2(905, 170), 16.0, mc.darkened(0.25))
		txt(medal.to_upper(), Vector2(905, 214), 16, mc, HORIZONTAL_ALIGNMENT_CENTER, -1.0, 90.0)
	# XP cubugu
	var xs := pr.position.y + 176
	draw_rect(Rect2(lx, xs - 22, pr.size.x - 60, 1), Color(0.3, 0.4, 0.6))
	if t >= float(P["xp"]):
		var aid: String = str(summary.get("aircraft", Save.selected))
		var ad := Data.aircraft_by_id(aid)
		var xb: int = int(summary["xp_before"]); var xa: int = int(summary["xp_after"])
		var pp := clampf((t - float(P["xp"])) / float(P["xp_dur"]), 0.0, 1.0)
		var v := lerpf(float(xb), float(xa), pp)
		var lv := _xp_level(int(v))
		tex_at("p_" + aid, Vector2(lx + 32, xs + 36), 1.0)
		txt("%s  -  %s %d" % [str(ad["label"]), I18n.t("level"), lv], Vector2(lx + 80, xs + 10), 20, Color(1, 0.9, 0.5), HORIZONTAL_ALIGNMENT_LEFT, -1.0, 400.0)
		txt("+%d %s" % [int(summary["xp"]), "XP"], Vector2(rx, xs + 10), 22, Color(0.6, 0.95, 0.7), HORIZONTAL_ALIGNMENT_RIGHT, -1.0, 200.0)
		var bx := lx + 80
		var bw := rx - bx
		draw_rect(Rect2(bx, xs + 24, bw, 16), Color(0.1, 0.12, 0.18))
		var lo := float(Save.XP_STEP[lv - 1])
		var frac := 1.0
		var info_txt := "MAX"
		if lv < Save.XP_STEP.size():
			var hi := float(Save.XP_STEP[lv])
			frac = clampf((v - lo) / (hi - lo), 0.0, 1.0)
			info_txt = "%d / %d" % [int(v), int(hi)]
		draw_rect(Rect2(bx, xs + 24, bw * frac, 16), Color(0.4, 0.85, 0.5))
		draw_rect(Rect2(bx, xs + 24, bw * frac, 4), Color(0.75, 1.0, 0.8))
		draw_rect(Rect2(bx, xs + 24, bw, 16), Color(0.5, 0.6, 0.8, 0.8), false, 1.5)
		txt(info_txt, Vector2(rx, xs + 58), 14, Color(0.75, 0.85, 0.95), HORIZONTAL_ALIGNMENT_RIGHT, -1.0, 200.0)
		txt(I18n.t("xp_lbl"), Vector2(bx, xs + 58), 14, Color(0.75, 0.85, 0.95), HORIZONTAL_ALIGNMENT_LEFT, -1.0, 300.0)
	# seviye atladi efekti
	var lt: float = P["lvl"]
	if lt >= 0.0 and t >= lt:
		var e := t - lt
		var cy := 440.0
		for i in 14:
			var ang := TAU * float(i) / 14.0 + 0.3
			var dist := minf(e, 1.6) * 150.0 * (0.6 + 0.4 * fmod(float(i) * 0.37, 1.0))
			var al := clampf(1.4 - e * 0.5, 0.25, 1.0)
			star(Vector2(W / 2, cy - 10) + Vector2(cos(ang) * dist * 1.9, sin(ang) * dist * 0.35), 7.0 + (i % 3) * 3.0, Color(1, 0.9, 0.35, al), ang + e * 3.0, 4, 0.35)
		var big := 30 + int(6.0 * absf(sin(e * 5.0)) * clampf(2.0 - e, 0.0, 1.0))
		txt(I18n.t("level_up_big"), Vector2(W / 2, cy), big, Color(1, 0.9, 0.3), HORIZONTAL_ALIGNMENT_CENTER, -1.0, 800.0)
	# yeni ucak
	var nt: float = P["new"]
	var na: Array = summary.get("new_air", [])
	if nt >= 0.0 and t >= nt and not na.is_empty():
		txt(I18n.t("unlocked_new"), Vector2(W / 2, 470), 16, Color(1, 0.85, 0.4), HORIZONTAL_ALIGNMENT_CENTER, -1.0, 600.0)
		for i in na.size():
			var cx := W / 2 + (float(i) - (na.size() - 1) / 2.0) * 420.0
			var a := Data.aircraft_by_id(na[i])
			var bounce := 1.0 + 0.12 * sin((t - nt) * 6.0)
			tex_at("p_" + str(na[i]), Vector2(cx - 110, 500), 0.8 * bounce)
			txt(str(a["label"]), Vector2(cx - 70, 506), 22, Color(1, 0.9, 0.5), HORIZONTAL_ALIGNMENT_LEFT, -1.0, 190.0)
	if t >= float(P["end"]):
		txt(I18n.t("to_hangar"), Vector2(W / 2, 530), 18, Color(0.85, 0.9, 1.0, 0.6 + 0.4 * sin(t * 4.0)), HORIZONTAL_ALIGNMENT_CENTER, -1.0, 500.0)

func _draw_over() -> void:
	var info: Dictionary = summary["info"]
	draw_rect(Rect2(0, 0, W, H), Color(0.08, 0.02, 0.03, 0.88))
	txt(I18n.t("game_over"), Vector2(W / 2, 170), 56, Color(1, 0.4, 0.35), HORIZONTAL_ALIGNMENT_CENTER, -1.0, 900.0)
	txt("%s %07d" % [I18n.t("score"), int(info["score"])], Vector2(W / 2, 230), 28, Color(1, 0.95, 0.7), HORIZONTAL_ALIGNMENT_CENTER, -1.0, 700.0)
	txt("%s %07d" % [I18n.t("hi"), Save.hi_score], Vector2(W / 2, 268), 20, Color(0.8, 0.9, 1.0), HORIZONTAL_ALIGNMENT_CENTER, -1.0, 700.0)
	menu_list([{"t": I18n.t("restart")}, {"t": I18n.t("to_menu")}], 340, 30, 50.0)

func _opt_value_text(r: Dictionary) -> String:
	if r["k"] != "bind":
		return ""
	if rebind_target == r["act"] and rebind_is_key == r["is_key"]:
		return I18n.t("press_key")
	var act: String = r["act"]
	if r["is_key"]:
		return _key_name(Settings.get_bind(act, true))
	return _pad_name(Settings.get_bind(act, false))

func _draw_options() -> void:
	var tx := Data.tex("intro_6")
	if options_return == "title" and tx != null:
		draw_texture_rect(tx, Rect2(0, 0, W, H), false)
	draw_rect(Rect2(0, 0, W, H), Color(0, 0, 0, 0.72))
	txt(I18n.t("options"), Vector2(W / 2, 58), 38, Color(1, 0.95, 0.6), HORIZONTAL_ALIGNMENT_CENTER, -1.0, 800.0)
	# sekmeler
	var tw := 190.0
	var tx0 := W / 2 - tw * 2.0
	for i in TABS.size():
		var sel := i == opt_tab
		var r := Rect2(tx0 + i * tw, 76, tw - 4, 34)
		draw_rect(r, Color(0.2, 0.3, 0.5, 0.95) if sel else Color(0.08, 0.1, 0.16, 0.9))
		if sel:
			draw_rect(Rect2(r.position, Vector2(r.size.x, 3)), Color(1, 0.85, 0.35) if opt_sel < 0 else Color(0.5, 0.6, 0.8))
		txt(I18n.t(TABS[i]), Vector2(r.position.x + r.size.x / 2, r.position.y + 24), 18, Color(1, 0.92, 0.45) if sel else Color(0.65, 0.7, 0.8), HORIZONTAL_ALIGNMENT_CENTER, -1.0, tw - 20.0)
	if opt_sel < 0:
		arrow(Vector2(tx0 - 14, 93), -1, 8.0, Color(1, 0.85, 0.35))
		arrow(Vector2(tx0 + tw * 4.0 + 10, 93), 1, 8.0, Color(1, 0.85, 0.35))
	var pr := Rect2(tx0, 110, tw * 4.0 - 4.0, 370)
	panel(pr, 0.9)
	var y := 150.0
	for i in options_rows.size():
		var r: Dictionary = options_rows[i]
		var sel := i == opt_sel
		var c := Color(1, 0.92, 0.45) if sel else Color(0.85, 0.88, 0.95)
		if sel:
			draw_rect(Rect2(pr.position.x + 10, y - 22, pr.size.x - 20, 30), Color(0.2, 0.28, 0.45, 0.6))
		var label := I18n.t(str(r["key"]))
		if r["k"] == "bind":
			label += " - " + I18n.t(str(r["dev"]))
		var lx := pr.position.x + 30
		var rx := pr.end.x - 30
		txt(label, Vector2(lx, y), 20, c, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 330.0)
		match r["k"]:
			"slider":
				var v: float = r["get"].call()
				var f := (v - float(r["lo"])) / (float(r["hi"]) - float(r["lo"]))
				var bx := rx - 330.0
				draw_rect(Rect2(bx, y - 12, 220, 12), Color(0.12, 0.14, 0.2))
				draw_rect(Rect2(bx, y - 12, 220 * f, 12), Color(0.4, 0.75, 1.0))
				txt("%d%%" % int(round(v * 100.0)), Vector2(rx, y), 16, c, HORIZONTAL_ALIGNMENT_RIGHT, -1.0, 90.0)
			"toggle":
				var on: bool = r["get"].call()
				txt(I18n.t("on") if on else I18n.t("off"), Vector2(rx, y), 20, Color(0.5, 0.95, 0.55) if on else Color(0.7, 0.7, 0.75), HORIZONTAL_ALIGNMENT_RIGHT, -1.0, 200.0)
			"bind":
				var waiting: bool = rebind_target == r["act"] and rebind_is_key == r["is_key"]
				txt(_opt_value_text(r), Vector2(rx, y), 18, Color(1, 0.85, 0.4) if waiting else c, HORIZONTAL_ALIGNMENT_RIGHT, -1.0, 300.0)
			"choice":
				var s := ""
				if r["id"] == "lang":
					s = str(I18n.LANG_NAMES[Settings.language])
				else:
					s = I18n.t(["easy", "normal", "hard"][Settings.difficulty])
				txt(s, Vector2(rx - 22, y), 20, c, HORIZONTAL_ALIGNMENT_RIGHT, -1.0, 250.0)
				var sz := fit_size(s, 250.0, 20)
				var sw := ThemeDB.fallback_font.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, sz).x
				arrow(Vector2(rx - 22 - sw - 14, y - 7), -1, 7.0, c)
				arrow(Vector2(rx - 8, y - 7), 1, 7.0, c)
		y += 32.0
	txt(I18n.t("hint_options"), Vector2(W / 2, 512), 14, Color(0.75, 0.8, 0.9), HORIZONTAL_ALIGNMENT_CENTER, -1.0, 900.0)
