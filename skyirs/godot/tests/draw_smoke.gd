extends Node
## _draw yolunu (tum ucak/efekt/gecis/uyari) calistirir; headless dummy renderer'da cizim komutlari uretilir, hatalar yakalanir.
func _ready() -> void:
	call_deferred("_run")
func _run() -> void:
	var frames := 0
	var dsum := 0.0
	var dmax := 0.0
	var dn := 0
	var drawn := 0
	for a in Data.aircraft():
		for li in [0, 5]:
			var g := Game.new()
			g.test_mode = true
			g.setup(a["id"], li, {"wl": 1 + (li % 3)})
			add_child(g)
			
			var _fn := func(): g.notification(CanvasItem.NOTIFICATION_DRAW)
			g.p["hp"] = g.p["maxhp"] * 0.4
			for i in 700:
				g.test_vec = Vector2(sin(float(i) * 0.05), 0.0); g.test_fire = true
				g.p["inv"] = 100
				if i == 200: g._spawn_enemy("e_bomber", 240.0, "straight")
				if i == 260: g.p["gauge"] = 100.0; g.test_bomb = true
				if i == 261: g.test_bomb = false
				g.step()
				if i % 3 == 0:
					await get_tree().process_frame
					var t0 := Time.get_ticks_usec()
					g.notification(CanvasItem.NOTIFICATION_DRAW)
					var dd := float(Time.get_ticks_usec() - t0) / 1000.0
					dsum += dd; dn += 1; dmax = maxf(dmax, dd)
					frames += 1
			if li == 5:
				g.warned = true; g.warn_t = 30
				g._spawn_enemy("boss2", 240.0, "boss"); g.boss["y"] = 58.0
				g._boss_fire(g.boss, g.edefs["boss2"]["fire"])
				await get_tree().process_frame
				g.notification(CanvasItem.NOTIFICATION_DRAW)
				g._damage_enemy(g.boss, 99999.0, false)
				for i in 260:
					g.step()
					if i % 4 == 0:
						await get_tree().process_frame
						g.notification(CanvasItem.NOTIFICATION_DRAW)
			if g._tw_cache.size() > 0: drawn += 1
			g.queue_free()
	print("DRAWSMOKE _draw komut kaydi ort=%.3f ms max=%.2f ms (n=%d)" % [dsum / maxf(1.0, dn), dmax, dn], " frames=", frames, " _draw_calisan_oyun=", drawn)
	get_tree().quit(0)
