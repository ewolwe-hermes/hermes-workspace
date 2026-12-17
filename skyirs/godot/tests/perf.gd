extends Node2D
## Gercek pencerede kare suresi olcumu (headless degil): bot 1. bolumde patrona atlar ve savasir.
## Kullanim: godot --path . res://tests/perf.tscn -- [ucak] [bolum]   -> user://perf.txt

var g: Game
var last_us := 0
var frames := []         # [kare_ms, adim_ms, fx, ebullets, enemies, bullets, durum]
var step_ms := 0.0
var t_start := 0
var phase := "level"
var aircraft := "spitfire"
var level := 0
var phase_t := 0.0

func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0: aircraft = args[0]
	if args.size() > 1: level = int(args[1])
	Audio.sync_fallback = false
	g = Game.new()
	add_child(g)
	g.z_index = -1
	g.test_mode = true
	g.setup(aircraft, level, {"continues": 9})
	t_start = Time.get_ticks_msec()
	last_us = Time.get_ticks_usec()

func _bot() -> void:
	var tx: float = g.p["x"]
	if not g.boss.is_empty():
		tx = float(g.boss["x"]) + sin(float(g.t) * 0.05) * 60.0
	else:
		for e in g.enemies:
			if e["kind"] != "ground" and float(e["y"]) > 0.0:
				tx = e["x"]; break
	var dx := tx - float(g.p["x"])
	g.test_vec = Vector2(clampf(dx / 10.0, -1, 1), clampf((200.0 - float(g.p["y"])) / 20.0, -1, 1))
	g.test_fire = true
	g.test_bomb = float(g.p["gauge"]) >= 100.0 and not g.boss.is_empty()
	g.p["hp"] = g.p["maxhp"]

func _physics_process(_d: float) -> void:
	if g == null or g.state == "over":
		return
	_bot()
	var a := Time.get_ticks_usec()
	g.step()
	step_ms = (Time.get_ticks_usec() - a) / 1000.0
	# patrona atla: kalan dalgalari atla
	if phase == "level" and Time.get_ticks_msec() - t_start > 3000:
		g.ev_i = g.events.size()
		var last: int = g.events[g.events.size() - 1]["t"]
		g.t = last + 100
		phase = "boss"
		phase_t = 0.0
	if phase == "boss" or g.state == "clear":
		# audio da calsin: gercek sfx tetikle (test_mode sesi kapatiyor, patlamada elle)
		pass

func _process(_d: float) -> void:
	var now := Time.get_ticks_usec()
	var ms := (now - last_us) / 1000.0
	last_us = now
	frames.append([ms, step_ms, g.fx.size(), g.ebullets.size(), g.enemies.size(), g.bullets.size(), g.state, phase])
	var secs := (Time.get_ticks_msec() - t_start) / 1000.0
	if g.state == "over" or secs > 100.0:
		_report()

func _report() -> void:
	set_process(false)
	set_physics_process(false)
	var f := FileAccess.open("user://perf.txt", FileAccess.WRITE)
	var n := 0
	var sum := 0.0
	var mx := 0.0
	var over20 := 0
	var over33 := 0
	var worst := []
	var by_phase := {}
	for r in frames:
		if frames.find(r) < 30:
			continue
		n += 1
		sum += r[0]
		mx = maxf(mx, r[0])
		if r[0] > 20.0: over20 += 1
		if r[0] > 33.0: over33 += 1
		worst.append(r)
		var k: String = str(r[7]) + "/" + str(r[6])
		if not by_phase.has(k): by_phase[k] = [0, 0.0, 0.0, 0.0]
		by_phase[k][0] += 1; by_phase[k][1] += r[0]; by_phase[k][2] = maxf(by_phase[k][2], r[0]); by_phase[k][3] = maxf(by_phase[k][3], r[2])
	worst.sort_custom(func(a, b): return a[0] > b[0])
	var out := "KARE: %d  ort=%.2f ms  max=%.1f ms  >20ms=%d  >33ms=%d  (GPU: %s)\n" % [n, sum / maxf(1, n), mx, over20, over33, RenderingServer.get_video_adapter_name()]
	for k in by_phase:
		var v: Array = by_phase[k]
		out += "  %s: kare=%d ort=%.2f max=%.1f max_fx=%d\n" % [k, v[0], v[1] / v[0], v[2], v[3]]
	out += "EN KOTU 12 KARE (kare_ms, adim_ms, fx, dusmanmermi, dusman, mermi, durum, faz):\n"
	for i in mini(12, worst.size()):
		out += "  " + str(worst[i]) + "\n"
	f.store_string(out)
	f.close()
	print(out)
	get_tree().quit()
