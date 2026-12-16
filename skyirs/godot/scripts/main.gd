extends Node2D
## Oyun akisi: sinematik -> ana menu -> hangar -> bolum -> ozet -> hangar ... ; duraklatma ve Options her yerden.
## Hepsi kodla cizilir. Giris: menu_* eylemleri (kol, klavye).

const W := 960.0
const H := 540.0
const FINAL_LEVEL := 6
const FONT_BIG := 44
const INTRO_SEC := [5.0, 5.0, 5.0, 5.5, 5.5, 6.0]

var state := "intro"            # intro | title | hangar | play | pause | summary | over | options | confirm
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
var options_rows := []
var opt_sel := 0
var opt_scroll := 0
var rebind_target := ""
var confirm_yes := false
var options_return := "title"
var message := ""
var message_t := 0.0
var auto_log := []

func _ready() -> void:
	var cl := CanvasLayer.new()
	cl.layer = 100
	add_child(cl)
	var ov := Node2D.new()
	ov.set_script(load("res://scripts/overlay.gd"))
	cl.add_child(ov)
	Audio.apply_volumes()
	hangar_sel = _index_of(Save.selected)
	go("intro")

func _index_of(id: String) -> int:
	var arr := Data.aircraft()
	for i in arr.size():
		if arr[i]["id"] == id:
			return i
	return 0

# ---------------- durum gecisleri ----------------
func go(s: String) -> void:
	prev_state = state
	state = s
	t = 0.0
	menu_sel = 0
	match s:
		"intro":
			intro_i = 0; intro_t = 0.0
			Audio.play_music("menu")
		"title":
			Audio.play_music("menu")
		"hangar":
			Audio.play_music("hangar")
			hangar_sel = _index_of(Save.selected)
		"options":
			opt_sel = 0; opt_scroll = 0; rebind_target = ""
			_build_options()
		"over":
			Audio.stop_music()
	if game != null and s not in ["play", "pause"]:
		game.queue_free()
		game = null

func start_level(idx: int) -> void:
	cur_level = clampi(idx, 0, FINAL_LEVEL - 1)
	level_start_carry = carry.duplicate()
	if game != null:
		game.queue_free()
	game = Game.new()
	add_child(game)
	game.z_index = 0
	game.setup(Save.selected, cur_level, carry)
	game.level_cleared.connect(_on_level_cleared)
	game.game_over.connect(_on_game_over)
	game.pause_requested.connect(func(): if state == "play": go("pause"))
	state = "play"
	t = 0.0

func _on_level_cleared(info: Dictionary) -> void:
	var lvl: int = int(info["level"])
	var xp := 60 + int(info["kills"] * 0.6) + (40 if info["no_hit"] else 0)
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
	summary = {"info": info, "xp": xp, "levelup": up, "new_air": new_air, "medal": medal, "new_hi": new_hi, "final": lvl >= FINAL_LEVEL}
	if not new_air.is_empty() or up > 0:
		Audio.sfx("level_up")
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
	if state == "options" and rebind_target != "":
		if ev is InputEventKey and ev.pressed and not ev.echo:
			get_viewport().set_input_as_handled()
			if ev.physical_keycode == KEY_ESCAPE:
				rebind_target = ""
				return
			_apply_rebind(true, int(ev.physical_keycode))
		elif ev is InputEventJoypadButton and ev.pressed:
			get_viewport().set_input_as_handled()
			_apply_rebind(false, int(ev.button_index))

func _apply_rebind(is_key: bool, code: int) -> void:
	match rebind_target:
		"fire":
			if is_key: Settings.key_fire = code
			else: Settings.pad_fire = code
		"bomb":
			if is_key: Settings.key_bomb = code
			else: Settings.pad_bomb = code
		"pause":
			if is_key: Settings.key_pause = code
			else: Settings.pad_pause = code
	Settings.rebind()
	Settings.save_cfg()
	rebind_target = ""
	Audio.sfx("menu_ok")

func _process(delta: float) -> void:
	frame += 1
	t += delta
	if message_t > 0.0:
		message_t -= delta
	match state:
		"play":
			if _pressed("pause"):
				Audio.sfx("menu_back")
				go("pause")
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
		game.step()

func _nav() -> Vector2i:
	var v := Vector2i.ZERO
	if _pressed("menu_left"): v.x = -1
	if _pressed("menu_right"): v.x = 1
	if _pressed("menu_up"): v.y = -1
	if _pressed("menu_down"): v.y = 1
	return v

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
			message = I18n.tf("unlock_at", int(a["unlock"])); message_t = 2.0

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
		Audio.sfx("menu_back")
		state = "play"
		return
	if _pressed("menu_ok"):
		Audio.sfx("menu_ok")
		match items[menu_sel]["id"]:
			"resume":
				state = "play"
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

# ---------------- ozet / oyun sonu ----------------
func _summary_update() -> void:
	if t > 1.0 and (_pressed("menu_ok") or _pressed("fire")):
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
func _row_slider(label: String, getter: Callable, setter: Callable, lo := 0.0, hi := 1.0, step := 0.1) -> Dictionary:
	return {"k": "slider", "label": label, "get": getter, "set": setter, "lo": lo, "hi": hi, "step": step}

func _row_toggle(label: String, getter: Callable, setter: Callable) -> Dictionary:
	return {"k": "toggle", "label": label, "get": getter, "set": setter}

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

func _build_options() -> void:
	var S := Settings
	options_rows = [
		{"k": "head", "label": I18n.t("audio")},
		_row_slider(I18n.t("master"), func(): return S.master, func(v): S.master = v),
		_row_slider(I18n.t("music"), func(): return S.music, func(v): S.music = v),
		_row_slider(I18n.t("sfx"), func(): return S.sfx, func(v): S.sfx = v),
		_row_toggle(I18n.t("music_on"), func(): return S.music_on, func(v): S.music_on = v),
		_row_toggle(I18n.t("mute"), func(): return S.muted, func(v): S.muted = v),
		{"k": "head", "label": I18n.t("graphics")},
		_row_toggle(I18n.t("fullscreen"), func(): return S.fullscreen, func(v): S.fullscreen = v),
		_row_toggle(I18n.t("vsync"), func(): return S.vsync, func(v): S.vsync = v),
		_row_toggle(I18n.t("shake"), func(): return S.shake, func(v): S.shake = v),
		_row_toggle(I18n.t("scanlines"), func(): return S.scanlines, func(v): S.scanlines = v),
		_row_slider(I18n.t("brightness"), func(): return S.brightness, func(v): S.brightness = v, 0.6, 1.4, 0.1),
		{"k": "head", "label": I18n.t("gamepad")},
		_row_toggle(I18n.t("vibration"), func(): return S.rumble, func(v): S.rumble = v),
		_row_slider(I18n.t("vib_strength"), func(): return S.rumble_strength, func(v): S.rumble_strength = v),
		_row_slider(I18n.t("deadzone"), func(): return S.deadzone, func(v): S.deadzone = v, 0.05, 0.6, 0.05),
		{"k": "bind", "label": I18n.t("act_fire"), "act": "fire"},
		{"k": "bind", "label": I18n.t("act_bomb"), "act": "bomb"},
		{"k": "bind", "label": I18n.t("act_pause"), "act": "pause"},
		{"k": "action", "label": I18n.t("reset_keys"), "id": "reset_keys"},
		{"k": "head", "label": I18n.t("general")},
		{"k": "choice", "label": I18n.t("language"), "id": "lang"},
		{"k": "choice", "label": I18n.t("difficulty"), "id": "diff"},
		{"k": "action", "label": I18n.t("back"), "id": "back"},
	]

func _selectable(i: int) -> bool:
	return options_rows[i]["k"] != "head"

func _options_update() -> void:
	if rebind_target != "":
		return
	var n := _nav()
	if n.y != 0:
		var i := opt_sel
		for _k in options_rows.size():
			i = (i + n.y + options_rows.size()) % options_rows.size()
			if _selectable(i):
				break
		opt_sel = i
		Audio.sfx("menu_move")
		_scroll_fix()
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
				rebind_target = row["act"]; Audio.sfx("menu_ok")
			"choice":
				_change_choice(row["id"], 1)
			"action":
				Audio.sfx("menu_ok")
				if row["id"] == "back":
					_close_options()
				elif row["id"] == "reset_keys":
					Settings.reset_bindings(); Settings.save_cfg()
	if _pressed("menu_back"):
		Audio.sfx("menu_back")
		_close_options()

func _scroll_fix() -> void:
	if opt_sel < opt_scroll + 1:
		opt_scroll = maxi(0, opt_sel - 1)
	if opt_sel > opt_scroll + 11:
		opt_scroll = opt_sel - 11

func _change_choice(id: String, d: int) -> void:
	if id == "lang":
		var i := (I18n.LANGS.find(Settings.language) + d + I18n.LANGS.size()) % I18n.LANGS.size()
		Settings.language = I18n.LANGS[i]
		Settings.apply(); Settings.save_cfg()
		_build_options()
	elif id == "diff":
		Settings.difficulty = (Settings.difficulty + d + 3) % 3
		Settings.save_cfg()
	Audio.sfx("menu_move")

func _options_changed() -> void:
	Settings.apply()
	Settings.save_cfg()

func _close_options() -> void:
	Settings.save_cfg()
	var r := options_return
	if r == "pause":
		state = "pause"
		t = 0.0
	else:
		go(r)

# ---------------- cizim yardimcilari ----------------
func txt(s: String, pos: Vector2, size: int, col := Color.WHITE, align := HORIZONTAL_ALIGNMENT_LEFT, width := -1.0) -> void:
	var f := ThemeDB.fallback_font
	draw_string(f, pos + Vector2(2, 2), s, align, width, size, Color(0, 0, 0, 0.75))
	draw_string(f, pos, s, align, width, size, col)

func panel(r: Rect2, a := 0.88) -> void:
	draw_rect(r, Color(0.06, 0.08, 0.12, a))
	draw_rect(Rect2(r.position, Vector2(r.size.x, 2)), Color(0.5, 0.6, 0.8))
	draw_rect(Rect2(r.position + Vector2(0, r.size.y - 2), Vector2(r.size.x, 2)), Color(0.2, 0.25, 0.35))
	draw_rect(Rect2(r.position, Vector2(2, r.size.y)), Color(0.4, 0.5, 0.7))
	draw_rect(Rect2(r.position + Vector2(r.size.x - 2, 0), Vector2(2, r.size.y)), Color(0.2, 0.25, 0.35))

func menu_list(items: Array, top: float, size := 30, gap := 48.0) -> void:
	for i in items.size():
		var sel := i == menu_sel
		var c := Color(1, 0.92, 0.45) if sel else Color(0.78, 0.82, 0.9)
		var tt: String = items[i]["t"]
		if sel:
			txt("►", Vector2(W / 2 - 150, top + i * gap), size, Color(1, 0.8, 0.3), HORIZONTAL_ALIGNMENT_LEFT)
		txt(tt, Vector2(0, top + i * gap), size, c, HORIZONTAL_ALIGNMENT_CENTER, W)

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

# ---------------- cizim ----------------
func _draw() -> void:
	match state:
		"intro": _draw_intro()
		"title", "confirm": _draw_title()
		"hangar": _draw_hangar()
		"pause": _draw_pause()
		"summary": _draw_summary()
		"over": _draw_over()
		"options": _draw_options()
	if state == "confirm":
		panel(Rect2(W / 2 - 260, 190, 520, 150))
		txt(I18n.t("confirm_reset"), Vector2(0, 240), 30, Color.WHITE, HORIZONTAL_ALIGNMENT_CENTER, W)
		txt(I18n.t("yes"), Vector2(W / 2 - 140, 305), 30, Color(1, 0.9, 0.4) if confirm_yes else Color(0.6, 0.65, 0.75))
		txt(I18n.t("no"), Vector2(W / 2 + 60, 305), 30, Color(0.6, 0.65, 0.75) if confirm_yes else Color(1, 0.9, 0.4))
	if message_t > 0.0:
		panel(Rect2(W / 2 - 300, 440, 600, 50))
		txt(message, Vector2(0, 475), 22, Color(1, 0.75, 0.55), HORIZONTAL_ALIGNMENT_CENTER, W)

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
		var n := mini(line.length(), int(intro_t * 38.0))
		txt(line.substr(0, n), Vector2(0, H - 20), 24, Color(1, 0.97, 0.85), HORIZONTAL_ALIGNMENT_CENTER, W)
	txt(I18n.t("skip") + "  ►", Vector2(W - 20, 34), 16, Color(0.8, 0.85, 0.95, 0.8), HORIZONTAL_ALIGNMENT_RIGHT)

func _draw_title() -> void:
	var tx := Data.tex("intro_6")
	if tx != null:
		draw_texture_rect(tx, Rect2(0, 0, W, H), false)
	draw_rect(Rect2(0, 330, W, 210), Color(0, 0, 0, 0.35))
	menu_list(_title_items(), 372, 30, 46.0)
	txt("%s %07d" % [I18n.t("hi"), Save.hi_score], Vector2(0, 520), 16, Color(0.8, 0.9, 1.0), HORIZONTAL_ALIGNMENT_CENTER, W)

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
		txt("🔒", Vector2(0, 232), 60, Color(0.95, 0.8, 0.3), HORIZONTAL_ALIGNMENT_LEFT, 600)
		txt(I18n.t("locked"), Vector2(0, 300), 34, Color(1, 0.5, 0.4), HORIZONTAL_ALIGNMENT_CENTER, 600)
	txt(I18n.t("hangar"), Vector2(20, 44), 40, Color(1, 0.95, 0.65))
	txt("%s %d/%d" % [I18n.t("aircraft"), _unlocked_count(), arr.size()], Vector2(W - 20, 30), 18, Color(0.7, 0.85, 1.0), HORIZONTAL_ALIGNMENT_RIGHT)
	txt("%s %d" % [I18n.t("stage"), next_level_index() + 1], Vector2(W - 20, 54), 18, Color(1, 0.85, 0.5), HORIZONTAL_ALIGNMENT_RIGHT)
	# panel
	var pr := Rect2(592, 80, 352, 284)
	panel(pr)
	txt(str(a["label"]), Vector2(pr.position.x + 16, pr.position.y + 36), 30, Color(1, 0.9, 0.45))
	txt("%d  %s  %s" % [int(a["year"]), a["country"], str(a["era"]).to_upper()], Vector2(pr.position.x + 16, pr.position.y + 62), 16, Color(0.65, 0.8, 0.95))
	var rows := [[I18n.t("speed"), a["speed"], 10, Color(0.35, 0.8, 1.0)], [I18n.t("armor"), a["armor"], 160, Color(0.45, 0.88, 0.45)],
		[I18n.t("fire_rate"), a["fire"], 10, Color(1, 0.82, 0.3)], [I18n.t("damage"), a["damage"], 14, Color(1, 0.45, 0.35)], [I18n.t("bomb"), a["bomb"], 5, Color(0.85, 0.5, 1.0)]]
	for i in rows.size():
		var y := pr.position.y + 98 + i * 30
		txt(str(rows[i][0]), Vector2(pr.position.x + 16, y + 11), 15, Color(0.85, 0.9, 1.0))
		bars(Vector2(pr.position.x + 140, y), float(rows[i][1]), float(rows[i][2]), rows[i][3])
	var lvl := Save.level_of(a["id"]) if unlocked else 0
	txt(I18n.t("level"), Vector2(pr.position.x + 16, pr.position.y + 266), 16, Color(0.85, 0.9, 1.0))
	for k in 5:
		var on := k < lvl
		draw_circle(Vector2(pr.position.x + 110 + k * 26, pr.position.y + 260), 8.0, Color(0.98, 0.82, 0.28) if on else Color(0.24, 0.26, 0.32))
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
			txt("🔒", Vector2(x0 + 52, 440), 30, Color(0.9, 0.75, 0.3))
		draw_rect(Rect2(x0 + 4, 482, 136, 20), Color(0.03, 0.04, 0.07, 0.9))
		txt(str(d["label"]).substr(0, 12), Vector2(x0 + 72, 497), 13, Color(0.55, 0.6, 0.68) if lk else Color(0.85, 0.9, 1.0), HORIZONTAL_ALIGNMENT_CENTER, 136)
		if i == hangar_sel:
			var fc := Color(1, 0.9, 0.35)
			draw_rect(Rect2(x0 + 2, 376, 140, 3), fc); draw_rect(Rect2(x0 + 2, 500, 140, 3), fc)
			draw_rect(Rect2(x0 + 2, 376, 3, 127), fc); draw_rect(Rect2(x0 + 139, 376, 3, 127), fc)
	if start > 0:
		txt("◄", Vector2(4, 446), 30, Color(1, 0.9, 0.4))
	if start + 6 < arr.size():
		txt("►", Vector2(W - 28, 446), 30, Color(1, 0.9, 0.4))
	txt(I18n.t("hint_hangar") + "    " + I18n.t("options") + ": MENU", Vector2(0, 528), 14, Color(0.75, 0.8, 0.9), HORIZONTAL_ALIGNMENT_CENTER, W)

func _unlocked_count() -> int:
	var n := 0
	for a in Data.aircraft():
		if Save.is_unlocked(a):
			n += 1
	return n

func _draw_pause() -> void:
	draw_rect(Rect2(0, 0, W, H), Color(0, 0, 0, 0.55))
	panel(Rect2(W / 2 - 240, 120, 480, 340))
	txt(I18n.t("paused"), Vector2(0, 176), 40, Color(1, 0.95, 0.6), HORIZONTAL_ALIGNMENT_CENTER, W)
	menu_list(_pause_items(), 236, 28, 44.0)

func _draw_summary() -> void:
	var info: Dictionary = summary["info"]
	draw_rect(Rect2(0, 0, W, H), Color(0.03, 0.04, 0.08, 0.92))
	txt(I18n.t("stage_clear"), Vector2(0, 90), FONT_BIG, Color(1, 0.92, 0.4), HORIZONTAL_ALIGNMENT_CENTER, W)
	txt("%s %d  -  %s" % [I18n.t("stage"), int(info["level"]), I18n.t("l%d" % int(info["level"]))], Vector2(0, 126), 20, Color(0.7, 0.85, 1.0), HORIZONTAL_ALIGNMENT_CENTER, W)
	panel(Rect2(W / 2 - 330, 150, 660, 250))
	var y := 196.0
	txt(I18n.t("score"), Vector2(W / 2 - 300, y), 24, Color(0.85, 0.9, 1.0))
	txt("%07d" % int(info["score"]), Vector2(W / 2 + 300, y), 28, Color(1, 0.95, 0.6), HORIZONTAL_ALIGNMENT_RIGHT)
	txt("%s" % (I18n.t("hi") + (" !" if summary.get("new_hi", false) else "")), Vector2(W / 2 - 300, y + 36), 20, Color(0.8, 0.85, 0.95))
	txt("%07d" % Save.hi_score, Vector2(W / 2 + 300, y + 36), 22, Color(0.8, 0.9, 1.0), HORIZONTAL_ALIGNMENT_RIGHT)
	txt("x%d" % int(info["kills"]), Vector2(W / 2 + 300, y + 72), 22, Color(1, 0.7, 0.6), HORIZONTAL_ALIGNMENT_RIGHT)
	txt(I18n.t("damage") + " / KO", Vector2(W / 2 - 300, y + 72), 20, Color(0.8, 0.85, 0.95))
	var medal := str(summary.get("medal", ""))
	if medal != "":
		var mc := {"bronz": Color(0.8, 0.5, 0.25), "gumus": Color(0.8, 0.85, 0.9), "altin": Color(1, 0.85, 0.25)}.get(medal, Color.WHITE) as Color
		draw_circle(Vector2(W / 2 - 250, y + 130), 22.0, mc)
		draw_circle(Vector2(W / 2 - 250, y + 130), 15.0, mc.darkened(0.25))
		txt(medal.to_upper(), Vector2(W / 2 - 215, y + 138), 22, mc)
	txt("+%d XP" % int(summary["xp"]), Vector2(W / 2 + 300, y + 138), 24, Color(0.6, 0.95, 0.7), HORIZONTAL_ALIGNMENT_RIGHT)
	var yy := 420.0
	if int(summary.get("levelup", 0)) > 0:
		txt(I18n.t("level_up"), Vector2(0, yy), 24, Color(0.6, 0.95, 0.7), HORIZONTAL_ALIGNMENT_CENTER, W)
		yy += 32
	for id in summary.get("new_air", []):
		var a := Data.aircraft_by_id(id)
		txt("%s  %s" % [I18n.t("new_aircraft"), a["label"]], Vector2(0, yy), 24, Color(1, 0.85, 0.4), HORIZONTAL_ALIGNMENT_CENTER, W)
		tex_at("p_" + id, Vector2(W / 2 + 330, yy - 12), 1.0)
		yy += 32
	if t > 1.0:
		txt("A  ►  " + I18n.t("next"), Vector2(0, 520), 18, Color(0.85, 0.9, 1.0, 0.6 + 0.4 * sin(t * 4.0)), HORIZONTAL_ALIGNMENT_CENTER, W)

func _draw_over() -> void:
	var info: Dictionary = summary["info"]
	draw_rect(Rect2(0, 0, W, H), Color(0.08, 0.02, 0.03, 0.88))
	txt(I18n.t("game_over"), Vector2(0, 170), 56, Color(1, 0.4, 0.35), HORIZONTAL_ALIGNMENT_CENTER, W)
	txt("%s %07d" % [I18n.t("score"), int(info["score"])], Vector2(0, 230), 28, Color(1, 0.95, 0.7), HORIZONTAL_ALIGNMENT_CENTER, W)
	txt("%s %07d" % [I18n.t("hi"), Save.hi_score], Vector2(0, 268), 20, Color(0.8, 0.9, 1.0), HORIZONTAL_ALIGNMENT_CENTER, W)
	menu_list([{"t": I18n.t("restart")}, {"t": I18n.t("to_menu")}], 340, 30, 50.0)

func _draw_options() -> void:
	var tx := Data.tex("intro_6")
	if options_return == "title" and tx != null:
		draw_texture_rect(tx, Rect2(0, 0, W, H), false)
	draw_rect(Rect2(0, 0, W, H), Color(0, 0, 0, 0.72))
	txt(I18n.t("options"), Vector2(0, 62), 42, Color(1, 0.95, 0.6), HORIZONTAL_ALIGNMENT_CENTER, W)
	panel(Rect2(130, 86, 700, 400), 0.9)
	var y := 124.0
	var shown := 0
	for i in range(opt_scroll, options_rows.size()):
		if shown >= 12:
			break
		var r: Dictionary = options_rows[i]
		var sel := i == opt_sel
		if r["k"] == "head":
			txt(str(r["label"]), Vector2(160, y), 18, Color(0.5, 0.75, 1.0))
			draw_rect(Rect2(160, y + 6, 640, 1), Color(0.3, 0.4, 0.6))
		else:
			var c := Color(1, 0.92, 0.45) if sel else Color(0.85, 0.88, 0.95)
			if sel:
				draw_rect(Rect2(150, y - 22, 660, 30), Color(0.2, 0.28, 0.45, 0.6))
			txt(str(r["label"]), Vector2(170, y), 20, c)
			match r["k"]:
				"slider":
					var v: float = r["get"].call()
					var f := (v - float(r["lo"])) / (float(r["hi"]) - float(r["lo"]))
					draw_rect(Rect2(520, y - 12, 220, 12), Color(0.12, 0.14, 0.2))
					draw_rect(Rect2(520, y - 12, 220 * f, 12), Color(0.4, 0.75, 1.0))
					txt("%d%%" % int(round(v * 100.0)), Vector2(800, y), 16, c, HORIZONTAL_ALIGNMENT_RIGHT)
				"toggle":
					txt(I18n.t("on") if r["get"].call() else I18n.t("off"), Vector2(800, y), 20, Color(0.5, 0.95, 0.55) if r["get"].call() else Color(0.7, 0.7, 0.75), HORIZONTAL_ALIGNMENT_RIGHT)
				"bind":
					var label := ""
					if rebind_target == r["act"]:
						label = I18n.t("press_key")
					else:
						match r["act"]:
							"fire": label = "%s / %s" % [_key_name(Settings.key_fire), _pad_name(Settings.pad_fire)]
							"bomb": label = "%s / %s" % [_key_name(Settings.key_bomb), _pad_name(Settings.pad_bomb)]
							"pause": label = "%s / %s" % [_key_name(Settings.key_pause), _pad_name(Settings.pad_pause)]
					txt(label, Vector2(800, y), 18, Color(1, 0.85, 0.4) if rebind_target == r["act"] else c, HORIZONTAL_ALIGNMENT_RIGHT)
				"choice":
					var s := ""
					if r["id"] == "lang":
						s = "◄ " + str(I18n.LANG_NAMES[Settings.language]) + " ►"
					else:
						s = "◄ " + I18n.t(["easy", "normal", "hard"][Settings.difficulty]) + " ►"
					txt(s, Vector2(800, y), 20, c, HORIZONTAL_ALIGNMENT_RIGHT)
		y += 32
		shown += 1
	txt(I18n.t("hint_hangar"), Vector2(0, 520), 14, Color(0.75, 0.8, 0.9), HORIZONTAL_ALIGNMENT_CENTER, W)
