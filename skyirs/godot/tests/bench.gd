extends Node
## Adim suresi olcumu (headless): 14 ucak x 6 bolum, olumsuz bot. Kullanim:
##   $G --headless --path . res://tests/bench.tscn      (cikti: "BENCH ..." satirlari)
## Not: yalniz simulasyon (step) olculur; cizim (_draw) dummy renderer'da olculemez.

func _ready() -> void:
	call_deferred("_run")

func bot(g: Game) -> void:
	var tx: float = g.p["x"]
	var best := 99999.0
	for e in g.enemies:
		if e["kind"] == "ground":
			continue
		var d: float = absf(float(e["x"]) - float(g.p["x"])) + maxf(0.0, 70.0 - float(e["y"]))
		if float(e["y"]) > 0.0 and d < best:
			best = d
			tx = e["x"]
	g.test_vec = Vector2(clampf((tx - float(g.p["x"])) / 14.0, -1.0, 1.0), clampf((200.0 - float(g.p["y"])) / 20.0, -1.0, 1.0))
	g.test_fire = true
	g.test_bomb = float(g.p["gauge"]) >= 100.0 and (g.enemies.size() >= 2 or not g.boss.is_empty())
	g.p["hp"] = g.p["maxhp"]

func _run() -> void:
	var all_max := 0.0
	var all_sum := 0.0
	var all_n := 0
	var worst := ""
	var max_fx := 0
	var max_b := 0
	var fails := 0
	for a in Data.aircraft():
		var line := "BENCH %-9s" % a["id"]
		var amax := 0.0
		for li in 6:
			var g := Game.new()
			g.test_mode = true
			g.setup(a["id"], li, {"continues": 3})
			var done := {"c": false}
			g.level_cleared.connect(func(_i): done["c"] = true)
			var mx := 0.0
			var sm := 0.0
			var n := 0
			while n < 60000 and not done["c"]:
				bot(g)
				var t0 := Time.get_ticks_usec()
				g.step()
				var dt := float(Time.get_ticks_usec() - t0) / 1000.0
				mx = maxf(mx, dt); sm += dt; n += 1
				max_fx = maxi(max_fx, g.fx.size()); max_b = maxi(max_b, g.bullets.size())
			if not done["c"]: fails += 1
			line += " L%d:%.2f/%.3f" % [li + 1, mx, sm / maxf(1.0, n)]
			amax = maxf(amax, mx)
			all_sum += sm; all_n += n
			if mx > all_max:
				all_max = mx; worst = "%s L%d" % [a["id"], li + 1]
			g.free()
		print(line)
	print("BENCH ozet: adim=%d ort=%.4f ms max=%.2f ms (%s) max_fx=%d max_oyuncu_mermi=%d tamamlanamayan=%d" % [all_n, all_sum / all_n, all_max, worst, max_fx, max_b, fails])
	get_tree().quit(0)
