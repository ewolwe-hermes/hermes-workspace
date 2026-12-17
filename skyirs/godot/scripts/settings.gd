extends Node
## Ayarlar: ses, grafik, kol, dil, zorluk, tus atamasi. user://settings.cfg dosyasina kaydedilir.

signal changed

const CFG := "user://settings.cfg"
const ACTIONS := ["fire", "bomb", "pause"]

var master := 0.8
var music := 0.6
var sfx := 0.8
var music_on := true
var muted := false
var fullscreen := false
var vsync := true
var shake := true
var scanlines := false
var brightness := 1.0
var rumble := true
var rumble_strength := 0.6
var deadzone := 0.25
var language := "en"
var difficulty := 1            # 0 kolay, 1 orta, 2 zor
var key_fire := KEY_SPACE
var key_bomb := KEY_B
var key_pause := KEY_ESCAPE
var pad_fire := JOY_BUTTON_A
var pad_bomb := JOY_BUTTON_B
var pad_pause := JOY_BUTTON_START
var cfg_override := ""

func _ready() -> void:
	load_cfg()
	setup_input()
	apply()

func _file() -> String:
	return cfg_override if cfg_override != "" else CFG

## cfg degerleri el ile bozulmus / eski surumden kalmis olabilir: hicbir tur hatasi script'i durdurmamali.
func _num(v: Variant, d: float) -> float:
	if v is int or v is float:
		var f := float(v)
		return f if is_finite(f) else d
	if v is String and (v as String).is_valid_float():
		var g := (v as String).to_float()
		return g if is_finite(g) else d
	return d

func _bool(v: Variant, d: bool) -> bool:
	if v is bool:
		return v
	if v is int or v is float:
		return float(v) != 0.0
	if v is String:
		var s := (v as String).strip_edges().to_lower()
		if s in ["true", "1", "yes", "on"]:
			return true
		if s in ["false", "0", "no", "off"]:
			return false
	return d

func _key_code(v: Variant, d: int) -> int:
	var n := _num(v, -1.0)
	return int(n) if n > 0.0 and n <= 8388607.0 else d

func _pad_code(v: Variant, d: int) -> int:
	var n := _num(v, -1.0)
	return int(n) if n >= 0.0 and n < float(JOY_BUTTON_MAX) else d

func _all_distinct(a: int, b: int, c: int) -> bool:
	return a != b and b != c and a != c

func load_cfg() -> void:
	var c := ConfigFile.new()
	if c.load(_file()) != OK:
		language = _guess_lang()
		return
	master = clampf(_num(c.get_value("audio", "master", master), master), 0.0, 1.0)
	music = clampf(_num(c.get_value("audio", "music", music), music), 0.0, 1.0)
	sfx = clampf(_num(c.get_value("audio", "sfx", sfx), sfx), 0.0, 1.0)
	music_on = _bool(c.get_value("audio", "music_on", music_on), music_on)
	muted = _bool(c.get_value("audio", "muted", muted), muted)
	fullscreen = _bool(c.get_value("gfx", "fullscreen", fullscreen), fullscreen)
	vsync = _bool(c.get_value("gfx", "vsync", vsync), vsync)
	shake = _bool(c.get_value("gfx", "shake", shake), shake)
	scanlines = _bool(c.get_value("gfx", "scanlines", scanlines), scanlines)
	brightness = clampf(_num(c.get_value("gfx", "brightness", brightness), brightness), 0.6, 1.4)
	rumble = _bool(c.get_value("pad", "rumble", rumble), rumble)
	rumble_strength = clampf(_num(c.get_value("pad", "rumble_strength", rumble_strength), rumble_strength), 0.0, 1.0)
	deadzone = clampf(_num(c.get_value("pad", "deadzone", deadzone), deadzone), 0.05, 0.6)
	var lg: Variant = c.get_value("game", "language", "")
	language = lg if lg is String and I18n.LANGS.has(lg) else _guess_lang()
	difficulty = clampi(int(_num(c.get_value("game", "difficulty", difficulty), difficulty)), 0, 2)
	key_fire = _key_code(c.get_value("keys", "fire", key_fire), KEY_SPACE)
	key_bomb = _key_code(c.get_value("keys", "bomb", key_bomb), KEY_B)
	key_pause = _key_code(c.get_value("keys", "pause", key_pause), KEY_ESCAPE)
	pad_fire = _pad_code(c.get_value("keys", "pad_fire", pad_fire), JOY_BUTTON_A)
	pad_bomb = _pad_code(c.get_value("keys", "pad_bomb", pad_bomb), JOY_BUTTON_B)
	pad_pause = _pad_code(c.get_value("keys", "pad_pause", pad_pause), JOY_BUTTON_START)
	# ayni tus birden fazla eyleme atanmissa (elle duzenleme) varsayilana don
	if not _all_distinct(key_fire, key_bomb, key_pause):
		key_fire = KEY_SPACE; key_bomb = KEY_B; key_pause = KEY_ESCAPE
	if not _all_distinct(pad_fire, pad_bomb, pad_pause):
		pad_fire = JOY_BUTTON_A; pad_bomb = JOY_BUTTON_B; pad_pause = JOY_BUTTON_START

func _guess_lang() -> String:
	var l := OS.get_locale_language()
	return l if I18n.LANGS.has(l) else "en"

func save_cfg() -> void:
	var c := ConfigFile.new()
	c.set_value("audio", "master", master); c.set_value("audio", "music", music); c.set_value("audio", "sfx", sfx)
	c.set_value("audio", "music_on", music_on); c.set_value("audio", "muted", muted)
	c.set_value("gfx", "fullscreen", fullscreen); c.set_value("gfx", "vsync", vsync); c.set_value("gfx", "shake", shake)
	c.set_value("gfx", "scanlines", scanlines); c.set_value("gfx", "brightness", brightness)
	c.set_value("pad", "rumble", rumble); c.set_value("pad", "rumble_strength", rumble_strength); c.set_value("pad", "deadzone", deadzone)
	c.set_value("game", "language", language); c.set_value("game", "difficulty", difficulty)
	c.set_value("keys", "fire", key_fire); c.set_value("keys", "bomb", key_bomb); c.set_value("keys", "pause", key_pause)
	c.set_value("keys", "pad_fire", pad_fire); c.set_value("keys", "pad_bomb", pad_bomb); c.set_value("keys", "pad_pause", pad_pause)
	c.save(_file())

var _applied_fs := false
var _applied_vsync := true
var _applied_once := false

func apply() -> void:
	I18n.set_lang(language)
	if DisplayServer.get_name() != "headless":
		# yalniz degisince uygula (kaydirgac cekerken pencere modu tekrar tekrar kurulmasin)
		if not _applied_once or fullscreen != _applied_fs:
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN if fullscreen else DisplayServer.WINDOW_MODE_WINDOWED)
		if not _applied_once or vsync != _applied_vsync:
			DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED if vsync else DisplayServer.VSYNC_DISABLED)
		_applied_once = true
		_applied_fs = fullscreen
		_applied_vsync = vsync
	_apply_deadzones()
	Audio.apply_volumes()
	changed.emit()

## Hareket eylemleri kullanicinin olu bolgesini kullanir. Menu eylemleri en az 0.5: cubuk esikte titrerken
## menude hizli tekrar / ayri eksenin ayni anda tetiklenmesi olmasin.
func _apply_deadzones() -> void:
	for a in ["move_left", "move_right", "move_up", "move_down"]:
		if InputMap.has_action(a):
			InputMap.action_set_deadzone(a, deadzone)
	for a in ["menu_left", "menu_right", "menu_up", "menu_down"]:
		if InputMap.has_action(a):
			InputMap.action_set_deadzone(a, maxf(0.5, deadzone))

func toggle_fullscreen() -> void:
	fullscreen = not fullscreen
	apply()
	save_cfg()

func _add_event(action: String, ev: InputEvent) -> void:
	InputMap.action_add_event(action, ev)

func _key(code: int) -> InputEventKey:
	var e := InputEventKey.new()
	e.physical_keycode = code as Key
	return e

func _btn(b: int) -> InputEventJoypadButton:
	var e := InputEventJoypadButton.new()
	e.button_index = b as JoyButton
	return e

func _axis(a: int, v: float) -> InputEventJoypadMotion:
	var e := InputEventJoypadMotion.new()
	e.axis = a as JoyAxis
	e.axis_value = v
	return e

func setup_input() -> void:
	for a in ["move_left", "move_right", "move_up", "move_down", "fire", "bomb", "pause", "menu_left", "menu_right", "menu_up", "menu_down", "menu_ok", "menu_back"]:
		if InputMap.has_action(a):
			InputMap.erase_action(a)
		InputMap.add_action(a, 0.2)
	_add_event("move_left", _key(KEY_LEFT)); _add_event("move_left", _key(KEY_A)); _add_event("move_left", _btn(JOY_BUTTON_DPAD_LEFT)); _add_event("move_left", _axis(JOY_AXIS_LEFT_X, -1.0))
	_add_event("move_right", _key(KEY_RIGHT)); _add_event("move_right", _key(KEY_D)); _add_event("move_right", _btn(JOY_BUTTON_DPAD_RIGHT)); _add_event("move_right", _axis(JOY_AXIS_LEFT_X, 1.0))
	_add_event("move_up", _key(KEY_UP)); _add_event("move_up", _key(KEY_W)); _add_event("move_up", _btn(JOY_BUTTON_DPAD_UP)); _add_event("move_up", _axis(JOY_AXIS_LEFT_Y, -1.0))
	_add_event("move_down", _key(KEY_DOWN)); _add_event("move_down", _key(KEY_S)); _add_event("move_down", _btn(JOY_BUTTON_DPAD_DOWN)); _add_event("move_down", _axis(JOY_AXIS_LEFT_Y, 1.0))
	for a: String in ["menu_left", "menu_right", "menu_up", "menu_down"]:
		var src: String = "move_" + a.substr(5)
		for ev in InputMap.action_get_events(src):
			_add_event(a, ev)
	_add_event("menu_ok", _key(KEY_ENTER)); _add_event("menu_ok", _key(KEY_SPACE)); _add_event("menu_ok", _btn(JOY_BUTTON_A))
	_add_event("menu_back", _key(KEY_ESCAPE)); _add_event("menu_back", _btn(JOY_BUTTON_B))
	rebind()

func rebind() -> void:
	for a in ACTIONS:
		InputMap.action_erase_events(a)
	_add_event("fire", _key(key_fire)); _add_event("fire", _btn(pad_fire)); _add_event("fire", _axis(JOY_AXIS_TRIGGER_RIGHT, 1.0))
	_add_event("bomb", _key(key_bomb)); _add_event("bomb", _key(KEY_SHIFT)); _add_event("bomb", _btn(pad_bomb)); _add_event("bomb", _axis(JOY_AXIS_TRIGGER_LEFT, 1.0))
	# Esc, P ve kol Start her zaman duraklatir (atama degisse bile) - ama kullanici o tusu ates/bombaya atadiysa atladigi tus oradadir
	_add_event("pause", _key(key_pause))
	for k in [KEY_P, KEY_ESCAPE]:
		if k != key_fire and k != key_bomb:
			_add_event("pause", _key(k))
	_add_event("pause", _btn(pad_pause))
	if JOY_BUTTON_START != pad_fire and JOY_BUTTON_START != pad_bomb:
		_add_event("pause", _btn(JOY_BUTTON_START))

func get_bind(act: String, is_key: bool) -> int:
	return int(get(("key_" if is_key else "pad_") + act))

func set_bind(act: String, is_key: bool, code: int) -> void:
	set(("key_" if is_key else "pad_") + act, code)

## Ayni tus baska eyleme atliysa YER DEGISTIRIR (eskisi bos kalmaz). Degisen eylemi dondurur, yoksa "".
func assign_bind(act: String, is_key: bool, code: int) -> String:
	if (is_key and code <= 0) or (not is_key and (code < 0 or code >= JOY_BUTTON_MAX)):
		return ""            # gecersiz kod: hicbir sey degismez
	var other := ""
	for a in ACTIONS:
		if a != act and get_bind(a, is_key) == code:
			other = a
	if other != "":
		set_bind(other, is_key, get_bind(act, is_key))
	set_bind(act, is_key, code)
	rebind()
	return other

func reset_bindings() -> void:
	key_fire = KEY_SPACE; key_bomb = KEY_B; key_pause = KEY_ESCAPE
	pad_fire = JOY_BUTTON_A; pad_bomb = JOY_BUTTON_B; pad_pause = JOY_BUTTON_START
	rebind()

func move_vector() -> Vector2:
	var v := Vector2(Input.get_axis("move_left", "move_right"), Input.get_axis("move_up", "move_down"))
	# analog cubuk: olu bolge disinda kademeli hiz
	for p in Input.get_connected_joypads():
		var a := Vector2(Input.get_joy_axis(p, JOY_AXIS_LEFT_X), Input.get_joy_axis(p, JOY_AXIS_LEFT_Y))
		if a.length() > deadzone:
			v = a
			break
	return v.limit_length(1.0)

func vibrate(ms: float, strength: float = 0.5) -> void:
	if not rumble:
		return
	for p in Input.get_connected_joypads():
		Input.start_joy_vibration(p, strength * rumble_strength, strength * rumble_strength, ms / 1000.0)
