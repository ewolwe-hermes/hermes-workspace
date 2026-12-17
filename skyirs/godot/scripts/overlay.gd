extends Node2D
## Her seyin ustunde: parlaklik, eski ekran cizgileri ve olcum (F3: FPS paneli; yavas kareler user://slow.log).

var show_perf := false
var frame_ms := 16.7
var worst_ms := 0.0
var worst_t := 0.0
var last_us := 0
var slow_lines := 0
var played_prev := 0
var pending_eng := false

func _ready() -> void:
	last_us = Time.get_ticks_usec()

func _unhandled_input(ev: InputEvent) -> void:
	if ev is InputEventKey and ev.pressed and not ev.echo and ev.physical_keycode == KEY_F3:
		show_perf = not show_perf

func _main() -> Node:
	var cl := get_parent()
	return cl.get_parent() if cl != null else null

func _process(_d: float) -> void:
	var now := Time.get_ticks_usec()
	frame_ms = (now - last_us) / 1000.0
	last_us = now
	worst_t += frame_ms
	worst_ms = maxf(worst_ms, frame_ms)
	if worst_t > 1000.0:
		worst_t = 0.0
		worst_ms = frame_ms
	# yavas kare: baglamla birlikte user://slow.log'a yaz (en cok 300 satir)
	if frame_ms > 28.0 and slow_lines < 300 and Engine.get_frames_drawn() > 120:
		var m := _main()
		var g: Variant = m.get("game") if m != null else null
		var ctx := "durum=?"
		if m != null:
			ctx = "durum=%s" % str(m.get("state"))
		if g != null and is_instance_valid(g):
			ctx += " fx=%d dmermi=%d dusman=%d mermi=%d sarsinti=%.0f patron=%s ses=%d" % [g.fx.size(), g.ebullets.size(), g.enemies.size(), g.bullets.size(), g.shake, str(not g.boss.is_empty()), Audio.played - played_prev]
		var f := FileAccess.open("user://slow.log", FileAccess.READ_WRITE if FileAccess.file_exists("user://slow.log") else FileAccess.WRITE)
		if f != null:
			f.seek_end()
			f.store_line("%.1f ms  %s" % [frame_ms, ctx])
			f.close()
		slow_lines += 1
		pending_eng = true
	elif pending_eng:
		pending_eng = false
		var f2 := FileAccess.open("user://slow.log", FileAccess.READ_WRITE)
		if f2 != null:
			f2.seek_end()
			f2.store_line("  [motor] script=%.1f ms fizik=%.1f ms cizim_cagrisi=%d nesne=%d bellek=%.0f MB" % [Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0, Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0, int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)), int(Performance.get_monitor(Performance.OBJECT_COUNT)), Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0])
			f2.close()
	played_prev = Audio.played
	queue_redraw()

func _draw() -> void:
	var b: float = Settings.brightness
	if b < 1.0:
		draw_rect(Rect2(0, 0, 960, 540), Color(0, 0, 0, (1.0 - b) * 0.8))
	elif b > 1.0:
		draw_rect(Rect2(0, 0, 960, 540), Color(1, 1, 1, (b - 1.0) * 0.35))
	if Settings.scanlines:
		for y in range(0, 540, 4):
			draw_rect(Rect2(0, y, 960, 1), Color(0, 0, 0, 0.18))
	if show_perf:
		var fps := 1000.0 / maxf(0.1, frame_ms)
		draw_rect(Rect2(8, 8, 250, 56), Color(0, 0, 0, 0.7))
		var voices := 0
		for pl in Audio.players:
			if pl.playing:
				voices += 1
		draw_string(ThemeDB.fallback_font, Vector2(14, 58), "ses: %d aktif  gecikme %.0f ms  muzik %s" % [voices, AudioServer.get_output_latency() * 1000.0, "ON" if Audio.music_player.playing else "-"], HORIZONTAL_ALIGNMENT_LEFT, -1, 11, Color(0.7, 0.85, 1))
		var col := Color(0.5, 1, 0.5) if worst_ms < 22.0 else (Color(1, 0.85, 0.3) if worst_ms < 34.0 else Color(1, 0.4, 0.3))
		draw_string(ThemeDB.fallback_font, Vector2(14, 26), "FPS %d   kare %.1f ms" % [int(round(fps)), frame_ms], HORIZONTAL_ALIGNMENT_LEFT, -1, 14, col)
		draw_string(ThemeDB.fallback_font, Vector2(14, 42), "en kotu (1 sn): %.1f ms" % worst_ms, HORIZONTAL_ALIGNMENT_LEFT, -1, 12, col)
