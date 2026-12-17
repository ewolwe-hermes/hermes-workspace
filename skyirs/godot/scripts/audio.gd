extends Node
## Kodla uretilen chiptune ses: efektler (kare/ucgen dalga + gurultu) ve bolum muzikleri. Dosya yok.
## Veriyolu: Master > Music, SFX. Ayarlar Settings'ten.

const RATE := 22050
const MUSIC_RATE := 16000
const POOL := 14

var sfx_cache := {}
var music_cache := {}
var players: Array[AudioStreamPlayer] = []
var music_player: AudioStreamPlayer
var rr := 0
var current_music := ""
var played := 0
var sync_fallback := false   # true: onbellekte olmayan sesi senkron uret (yalniz testler)
var dropped := 0
var _mutex := Mutex.new()
var _jobs := {}          # ad -> WorkerThreadPool gorev kimligi (muzik / sfx)
var _want_music := ""    # uretim bitince calinacak muzik

const SFX_NAMES := ["shoot_twin", "shoot_spread", "shoot_missile", "shoot_laser", "enemy_shot", "hit", "explode_s", "explode_l", "hurt", "pickup", "bomb", "bomb_ready", "level_up", "menu_move", "menu_ok", "menu_back", "warning", "jingle_clear", "jingle_over"]

func _ready() -> void:
	for n in ["Music", "SFX"]:
		if AudioServer.get_bus_index(n) < 0:
			AudioServer.add_bus()
			var i := AudioServer.bus_count - 1
			AudioServer.set_bus_name(i, n)
			AudioServer.set_bus_send(i, "Master")
	for i in POOL:
		var p := AudioStreamPlayer.new()
		p.bus = "SFX"
		add_child(p)
		players.append(p)
	music_player = AudioStreamPlayer.new()
	music_player.bus = "Music"
	add_child(music_player)
	# tum efektleri acilista arka planda uret (oyun icinde ilk calista donma olmasin)
	prebuild_all_sfx()

func apply_volumes() -> void:
	var s: Node = get_node_or_null("/root/Settings")
	if s == null:
		return
	AudioServer.set_bus_volume_db(0, linear_to_db(maxf(0.0001, s.master)))
	AudioServer.set_bus_mute(0, s.muted)
	var mi := AudioServer.get_bus_index("Music")
	var si := AudioServer.get_bus_index("SFX")
	if mi >= 0:
		AudioServer.set_bus_volume_db(mi, linear_to_db(maxf(0.0001, s.music)))
		AudioServer.set_bus_mute(mi, not s.music_on)
	if si >= 0:
		AudioServer.set_bus_volume_db(si, linear_to_db(maxf(0.0001, s.sfx)))

# ---------------- sentez yardimcilari ----------------
func _wav(samples: PackedFloat32Array, rate: int, loop := false) -> AudioStreamWAV:
	var w := AudioStreamWAV.new()
	w.format = AudioStreamWAV.FORMAT_16_BITS
	w.mix_rate = rate
	w.stereo = false
	var b := PackedByteArray()
	b.resize(samples.size() * 2)
	for i in samples.size():
		b.encode_s16(i * 2, int(clampf(samples[i], -1.0, 1.0) * 30000.0))
	w.data = b
	if loop:
		w.loop_mode = AudioStreamWAV.LOOP_FORWARD
		w.loop_begin = 0
		w.loop_end = samples.size()
	return w

func _tone(f0: float, f1: float, dur: float, kind := "square", vol := 0.5, decay := 4.0, duty := 0.5, rate := RATE) -> PackedFloat32Array:
	var n := int(dur * rate)
	var out := PackedFloat32Array()
	out.resize(n)
	var ph := 0.0
	for i in n:
		var t := float(i) / n
		var f := lerpf(f0, f1, t)
		ph += f / rate
		ph -= floorf(ph)
		var v := 0.0
		match kind:
			"square": v = 1.0 if ph < duty else -1.0
			"tri": v = 4.0 * absf(ph - 0.5) - 1.0
			"saw": v = 2.0 * ph - 1.0
			_: v = sin(ph * TAU)
		var env := exp(-decay * t) * minf(1.0, float(i) / 60.0)
		out[i] = v * vol * env
	return out

func _noise(dur: float, vol := 0.5, decay := 5.0, lp := 0.35, sweep := 0.0, rate := RATE) -> PackedFloat32Array:
	var n := int(dur * rate)
	var out := PackedFloat32Array()
	out.resize(n)
	var rng := RandomNumberGenerator.new()
	rng.seed = 1234 + n
	var y := 0.0
	for i in n:
		var t := float(i) / n
		var a := clampf(lp + sweep * t, 0.02, 1.0)
		y += (rng.randf_range(-1.0, 1.0) - y) * a
		out[i] = y * vol * exp(-decay * t)
	return out

func _mixin(a: PackedFloat32Array, b: PackedFloat32Array, offset := 0) -> PackedFloat32Array:
	var n := maxi(a.size(), b.size() + offset)
	var out := PackedFloat32Array()
	out.resize(n)
	for i in a.size():
		out[i] = a[i]
	for i in b.size():
		out[i + offset] += b[i]
	return out

func _seq(parts: Array) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	for p in parts:
		out.append_array(p)
	return out

func _build(name: String) -> AudioStreamWAV:
	match name:
		"shoot_twin": return _wav(_tone(1500, 700, 0.07, "square", 0.22, 6.0, 0.25), RATE)
		"shoot_spread": return _wav(_mixin(_tone(900, 400, 0.1, "square", 0.2, 5.0, 0.5), _noise(0.08, 0.12, 6.0, 0.5)), RATE)
		"shoot_missile": return _wav(_mixin(_tone(220, 520, 0.22, "saw", 0.22, 3.0), _noise(0.22, 0.18, 3.0, 0.2, 0.3)), RATE)
		"shoot_laser": return _wav(_tone(2400, 600, 0.09, "saw", 0.16, 6.0), RATE)
		"enemy_shot": return _wav(_tone(520, 300, 0.1, "square", 0.14, 5.0, 0.4), RATE)
		"hit": return _wav(_mixin(_noise(0.06, 0.3, 8.0, 0.6), _tone(300, 120, 0.06, "square", 0.15, 8.0)), RATE)
		"explode_s": return _wav(_mixin(_noise(0.28, 0.5, 4.0, 0.25, 0.1), _tone(160, 50, 0.28, "tri", 0.3, 4.0)), RATE)
		"explode_l": return _wav(_mixin(_noise(0.7, 0.62, 2.5, 0.18, 0.05), _tone(110, 32, 0.7, "tri", 0.45, 2.5)), RATE)
		"hurt": return _wav(_mixin(_noise(0.22, 0.5, 5.0, 0.4), _tone(260, 70, 0.22, "square", 0.3, 5.0, 0.3)), RATE)
		"pickup": return _wav(_seq([_tone(660, 660, 0.05, "square", 0.22, 2.0), _tone(880, 880, 0.05, "square", 0.22, 2.0), _tone(1320, 1320, 0.09, "square", 0.22, 3.0)]), RATE)
		"bomb": return _wav(_mixin(_mixin(_noise(1.1, 0.75, 2.0, 0.12), _tone(90, 24, 1.1, "tri", 0.6, 1.8)), _tone(900, 80, 0.5, "saw", 0.2, 4.0)), RATE)
		"bomb_ready": return _wav(_seq([_tone(523, 523, 0.07, "square", 0.2, 1.5), _tone(784, 784, 0.07, "square", 0.2, 1.5), _tone(1047, 1047, 0.16, "square", 0.22, 2.5)]), RATE)
		"level_up": return _wav(_seq([_tone(523, 523, 0.09, "square", 0.22, 1.5), _tone(659, 659, 0.09, "square", 0.22, 1.5), _tone(784, 784, 0.09, "square", 0.22, 1.5), _tone(1047, 1047, 0.32, "square", 0.24, 2.0)]), RATE)
		"menu_move": return _wav(_tone(880, 880, 0.04, "square", 0.14, 3.0), RATE)
		"menu_ok": return _wav(_seq([_tone(660, 660, 0.05, "square", 0.18, 2.0), _tone(990, 990, 0.08, "square", 0.18, 3.0)]), RATE)
		"menu_back": return _wav(_seq([_tone(660, 660, 0.05, "square", 0.16, 2.0), _tone(440, 440, 0.08, "square", 0.16, 3.0)]), RATE)
		"warning": return _wav(_seq([_tone(880, 660, 0.22, "square", 0.22, 1.0), _tone(880, 660, 0.22, "square", 0.22, 1.0), _tone(880, 660, 0.22, "square", 0.22, 1.0)]), RATE)
		"jingle_clear": return _wav(_seq([_tone(523, 523, 0.12, "square", 0.22, 1.2), _tone(659, 659, 0.12, "square", 0.22, 1.2), _tone(784, 784, 0.12, "square", 0.22, 1.2), _tone(1047, 1047, 0.12, "square", 0.22, 1.2), _tone(784, 784, 0.1, "square", 0.2, 1.2), _tone(1047, 1047, 0.5, "square", 0.24, 1.6)]), RATE)
		"jingle_over": return _wav(_seq([_tone(392, 392, 0.2, "tri", 0.3, 1.5), _tone(330, 330, 0.2, "tri", 0.3, 1.5), _tone(262, 262, 0.2, "tri", 0.3, 1.5), _tone(196, 196, 0.7, "tri", 0.32, 1.8)]), RATE)
	return null

## tum efektleri arka plan is parcaciklariyla onbellekler (oyun acilisinda bir kez cagrilir)
func prebuild_all_sfx() -> void:
	for n in SFX_NAMES:
		_prebuild_sfx(n)

func _prebuild_sfx(name: String) -> void:
	_mutex.lock()
	var skip: bool = sfx_cache.has(name) or _jobs.has("s:" + name)
	if not skip:
		_jobs["s:" + name] = WorkerThreadPool.add_task(_job_sfx.bind(name))
	_mutex.unlock()

func _job_sfx(name: String) -> void:
	var w := _build(name)
	_mutex.lock()
	if w != null:
		sfx_cache[name] = w
	_jobs.erase("s:" + name)
	_mutex.unlock()

## muzigi arka planda uretir; play_music onbellekteyse aninda calar
func prebuild_music(name: String) -> void:
	_mutex.lock()
	var skip: bool = music_cache.has(name) or _jobs.has("m:" + name)
	if not skip:
		_jobs["m:" + name] = WorkerThreadPool.add_task(_job_music.bind(name))
	_mutex.unlock()

func _job_music(name: String) -> void:
	var w := _build_music(name)
	_mutex.lock()
	music_cache[name] = w
	_jobs.erase("m:" + name)
	_mutex.unlock()

func prebuild_all_music() -> void:
	for n in TRACKS.keys():
		prebuild_music(n)

## hazir mi (test/yukleme ekrani icin)
func prebuild_done() -> bool:
	_mutex.lock()
	var d := _jobs.is_empty()
	_mutex.unlock()
	return d

func _exit_tree() -> void:
	# acik is parcaciklari bitmeden cikma
	var ids := []
	_mutex.lock()
	for k in _jobs.keys():
		ids.append(_jobs[k])
	_mutex.unlock()
	for id in ids:
		WorkerThreadPool.wait_for_task_completion(id)

func _process(_d: float) -> void:
	# arka planda uretilen muzik hazir olunca cal
	if _want_music != "":
		var n := _want_music
		_mutex.lock()
		var w: AudioStreamWAV = music_cache.get(n, null)      # sozluk okuma da kilit altinda (is parcacigi yaziyor)
		_mutex.unlock()
		var ready: bool = w != null
		if ready and current_music == n:
			_want_music = ""
			music_player.stream = w
			music_player.play()
			music_player.stream_paused = paused     # pause sirasinda hazir olduysa duraklatilmis baslasin
		elif ready:
			_want_music = ""

const THROTTLE_MS := {"hit": 55, "shoot_twin": 45, "shoot_spread": 60, "shoot_missile": 70, "shoot_laser": 50, "enemy_shot": 70, "explode_s": 45, "pickup": 80}
var _last_ms := {}

func sfx(name: String, pitch := 1.0, vol_db := 0.0) -> bool:
	var gap: int = int(THROTTLE_MS.get(name, 0))
	if gap > 0:
		var now := Time.get_ticks_msec()
		if now - int(_last_ms.get(name, -1000)) < gap:
			return false
		_last_ms[name] = now
	_mutex.lock()
	var have: bool = sfx_cache.has(name)
	_mutex.unlock()
	if not have:
		if not sync_fallback:
			# hazir degil: oyunu DONDURMA, arka planda uret ve bu seferlik atla
			if name in SFX_NAMES:
				_prebuild_sfx(name)
			return false
		var w := _build(name)      # testlerde senkron uret
		if w == null:
			return false
		_mutex.lock()
		sfx_cache[name] = w
		_mutex.unlock()
	var p := players[rr % POOL]
	rr += 1
	_mutex.lock()
	p.stream = sfx_cache[name]
	_mutex.unlock()
	p.pitch_scale = pitch
	p.volume_db = vol_db
	p.stream_paused = false      # duraklatma sirasinda da (menu sesi) calsin
	p.play()
	played += 1
	return true

# ---------------- muzik ----------------
const SCALES := {
	"minor": [0, 2, 3, 5, 7, 8, 10],
	"dorian": [0, 2, 3, 5, 7, 9, 10],
	"phrygian": [0, 1, 3, 5, 7, 8, 10],
	"major": [0, 2, 4, 5, 7, 9, 11],
}
# ad: [kok nota (MIDI), gam, tempo (bpm), tohum]
const TRACKS := {
	"menu": [57, "minor", 96, 11],
	"hangar": [53, "dorian", 88, 12],
	"level1": [57, "dorian", 132, 21],
	"level2": [52, "phrygian", 138, 22],
	"level3": [55, "minor", 144, 23],
	"level4": [50, "dorian", 140, 24],
	"level5": [48, "phrygian", 152, 25],
	"level6": [53, "minor", 160, 26],
	"boss": [45, "phrygian", 168, 27],
}

func _mtof(m: float) -> float:
	return 440.0 * pow(2.0, (m - 69.0) / 12.0)

func _build_music(name: String) -> AudioStreamWAV:
	var info: Array = TRACKS.get(name, TRACKS["level1"])
	var root: int = info[0]
	var scale: Array = SCALES[info[1]]
	var bpm: float = info[2]
	var rng := RandomNumberGenerator.new()
	rng.seed = info[3]
	var step := 60.0 / bpm / 2.0                  # 8'lik nota
	var steps := 64                                 # 4 olcu
	var n := int(step * steps * MUSIC_RATE)
	var buf := PackedFloat32Array()
	buf.resize(n)
	var prog := [0, 5, 3, 4]
	var lead_deg := 4
	for s in steps:
		var bar := s / 16
		var t0 := int(s * step * MUSIC_RATE)
		var degree: int = prog[bar % 4]
		# bas (her 2 adimda)
		if s % 2 == 0:
			var bn: int = root - 12 + int(scale[degree % 7])
			var b := _tone(_mtof(bn), _mtof(bn), step * 1.9, "tri", 0.26, 1.2, 0.5, MUSIC_RATE)
			for i in b.size():
				buf[(t0 + i) % n] += b[i]       # son notalarin kuyrugu basa sarar (kesintisiz dongu)
		# arpej / ana sesler
		if s % 4 != 3:
			lead_deg = clampi(lead_deg + rng.randi_range(-2, 2), 0, 9)
			var o := 12 * (lead_deg / 7)
			var ln: int = root + 12 + int(scale[lead_deg % 7])  + o
			var rest: bool = rng.randf() < 0.18      # es: bu adimda lead calmaz (davul yine de calmali)
			var l := PackedFloat32Array() if rest else _tone(_mtof(ln), _mtof(ln), step * 0.9, "square", 0.12, 2.2, 0.25, MUSIC_RATE)
			for i in l.size():
				buf[(t0 + i) % n] += l[i]       # son notalarin kuyrugu basa sarar (kesintisiz dongu)
		# davul benzeri
		if s % 4 == 0:
			var k := _tone(140, 40, step * 0.8, "tri", 0.34, 6.0, 0.5, MUSIC_RATE)
			for i in k.size():
				buf[(t0 + i) % n] += k[i]       # son notalarin kuyrugu basa sarar (kesintisiz dongu)
		if s % 4 == 2:
			var h := _noise(step * 0.5, 0.16, 7.0, 0.7, 0.0, MUSIC_RATE)
			for i in h.size():
				buf[(t0 + i) % n] += h[i]       # son notalarin kuyrugu basa sarar (kesintisiz dongu)
	return _wav(buf, MUSIC_RATE, true)

func play_music(name: String) -> void:
	if current_music == name and music_player.playing:
		return
	current_music = name
	_mutex.lock()
	var have: bool = music_cache.has(name)
	var building: bool = _jobs.has("m:" + name)
	_mutex.unlock()
	if not have and not building and not sync_fallback:
		prebuild_music(name)         # donmamak icin arka planda uret
		building = true
	if not have and building:
		_want_music = name          # arka plan gorevi bitince _process caldirir
		music_player.stop()
		return
	if not have:
		var w := _build_music(name)  # onbellekte ve uretimde degil: senkron
		_mutex.lock()
		music_cache[name] = w
		_mutex.unlock()
	_want_music = ""
	_mutex.lock()
	var mw: AudioStreamWAV = music_cache[name]
	_mutex.unlock()
	music_player.stream = mw
	music_player.play()
	music_player.stream_paused = paused

## oyun duraklatilinca muzik ve calan efektler durur; sonra kaldigi yerden devam eder.
## Duraklatma sirasinda cagrilan sfx (menu sesleri) yine calar.
var paused := false

func set_paused(on: bool) -> void:
	paused = on
	music_player.stream_paused = on
	for p in players:
		p.stream_paused = on

func stop_music() -> void:
	current_music = ""
	_want_music = ""
	music_player.stop()
	music_player.stream_paused = paused
