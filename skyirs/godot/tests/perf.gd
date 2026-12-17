extends Node2D
## Gercek pencerede kare suresi olcumu (headless degil): bot 1. bolumde patrona atlar ve savasir.
## Kullanim: godot --path . res://tests/perf.tscn -- [ucak] [bolum]   -> user://perf.txt

var g: Game
var main: Node2D
var ready_ok := false
var reported := false
var phys_count := 0
var phys_prev := 0
var steps_hist := {}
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
	# GERCEK akis: main.tscn + ses + klavye eylemleri (test_mode KAPALI)
	Save.selected = aircraft
	main = load("res://scenes/main.tscn").instantiate()
	add_child(main)
	await get_tree().process_frame
	main.carry = {"score": 0, "continues": 9, "wl": 1, "gauge": 0.0}
	main.start_level(level)
	g = main.game
	t_start = Time.get_ticks_msec()
	last_us = Time.get_ticks_usec()
	ready_ok = true

func _bot() -> void:
	var tx: float = g.p["x"]
	if not g.boss.is_empty():
		tx = float(g.boss["x"]) + sin(float(g.t) * 0.05) * 60.0
	else:
		for e in g.enemies:
			if e["kind"] != "ground" and float(e["y"]) > 0.0:
				tx = e["x"]; break
	var dx := tx - float(g.p["x"])
	var vy := clampf((200.0 - float(g.p["y"])) / 20.0, -1, 1)
	_act("move_left", dx < -6.0); _act("move_right", dx > 6.0)
	_act("move_up", vy < -0.3); _act("move_down", vy > 0.3)
	_act("fire", true)
	_act("bomb", float(g.p["gauge"]) >= 100.0 and not g.boss.is_empty())
	g.p["hp"] = g.p["maxhp"]

func _act(a: String, on: bool) -> void:
	if on and not Input.is_action_pressed(a):
		Input.action_press(a)
	elif not on and Input.is_action_pressed(a):
		Input.action_release(a)

func _physics_process(_d: float) -> void:
	if not ready_ok or g == null or not is_instance_valid(g) or g.state == "over":
		return
	phys_count += 1
	_bot()
	step_ms = 0.0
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
	if not ready_ok:
		return
	if g == null or not is_instance_valid(g):
		_report()
		return
	var now := Time.get_ticks_usec()
	var ms := (now - last_us) / 1000.0
	last_us = now
	var ns := phys_count - phys_prev
	phys_prev = phys_count
	if frames.size() > 30:
		steps_hist[ns] = int(steps_hist.get(ns, 0)) + 1
	frames.append([ms, step_ms, g.fx.size(), g.ebullets.size(), g.enemies.size(), g.bullets.size(), g.state, phase])
	var secs := (Time.get_ticks_msec() - t_start) / 1000.0
	if g.state == "over" or main.state != "play" or secs > 100.0:
		_report()

func _report() -> void:
	if reported:
		return
	reported = true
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
	out += "FIZIK ADIMI / KARE dagilimi (1 olmali): %s\n" % str(steps_hist)
	out += "EN KOTU 12 KARE (kare_ms, adim_ms, fx, dusmanmermi, dusman, mermi, durum, faz):\n"
	for i in mini(12, worst.size()):
		out += "  " + str(worst[i]) + "\n"
	f.store_string(out)
	f.close()
	print(out)
	get_tree().quit()
