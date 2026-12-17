extends Node
## Patron olme ani ve diger buyuk olaylarin maliyeti (ms). Kullanim: godot --headless --path . res://tests/killtime.tscn

func _ready() -> void:
	call_deferred("_run")

func _t(label: String, c: Callable) -> void:
	var a := Time.get_ticks_usec()
	c.call()
	print("%-34s %.2f ms" % [label, (Time.get_ticks_usec() - a) / 1000.0])

func _run() -> void:
	Audio.sync_fallback = false
	for li in [0, 2, 5]:
		var g := Game.new()
		add_child(g)
		g.test_mode = false
		g.setup("spitfire", li, {"continues": 3})
		g.ev_i = g.events.size()
		g._spawn_enemy(str(g.lv["boss"]), 240.0, "boss")
		g.boss["y"] = 58.0
		for i in 30:
			g.step()
		print("--- bolum ", li + 1)
		_t("patron oldur (_damage_enemy)", func(): g._damage_enemy(g.boss, 999999.0, false))
		print("fx sayisi: ", g.fx.size())
		_t("1. adim sonrasi", func(): g.step())
		var worst := 0.0
		for i in 400:
			var a := Time.get_ticks_usec()
			g.step()
			worst = maxf(worst, (Time.get_ticks_usec() - a) / 1000.0)
		print("sonraki 400 adimin en kotusu: %.2f ms  state=%s" % [worst, g.state])
		g.queue_free()
		await get_tree().process_frame
	get_tree().quit()
