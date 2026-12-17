extends Node
## Denge olcumu (headless): 14 ucak x 6 bolum, olumlu (hasar alan) bot, sinirsiz devam.
## Kullanim: $G --headless --path . res://tests/balance.tscn   (cikti: "BAL ..." satirlari)
## Metrikler: bolum suresi (adim), alinan toplam hasar (hp), olum sayisi, isabet orani, puan.
## Bot basit (en yakin hedefe hizalanir, kacinmaz) -> mutlak degil, ucaklar arasi GORECELI karsilastirma icindir.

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
	# basit kacinma: yakin dusman mermisi varsa yana
	var dodge := 0.0
	for b in g.ebullets:
		var dy: float = float(g.p["y"]) - float(b["y"])
		var dx: float = float(g.p["x"]) - float(b["x"])
		if dy > 0.0 and dy < 60.0 and absf(dx) < 14.0:
			dodge += signf(dx) if dx != 0.0 else 1.0
	var mx := clampf((tx - float(g.p["x"])) / 14.0, -1.0, 1.0)
	if dodge != 0.0:
		mx = clampf(signf(dodge), -1.0, 1.0)
	g.test_vec = Vector2(mx, clampf((200.0 - float(g.p["y"])) / 20.0, -1.0, 1.0))
	g.test_fire = true
	g.test_bomb = float(g.p["gauge"]) >= 100.0 and (g.enemies.size() >= 3 or not g.boss.is_empty())

func _run() -> void:
	var diff := 1
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--diff="):
			diff = int(a.substr(7))
	get_tree().root.get_node("Settings").difficulty = diff
	var rows := {}
	for a in Data.aircraft():
		var line := "BAL %-9s" % a["id"]
		var tot_steps := 0
		var tot_dmg := 0.0
		var tot_deaths := 0
		var tot_hits := 0
		var tot_shots := 0
		var fails := 0
		for li in 6:
			var g := Game.new()
			g.test_mode = true
			g.setup(a["id"], li, {"continues": 99})
			var done := {"c": false}
			g.level_cleared.connect(func(_i): done["c"] = true)
			var hp_prev: float = g.p["hp"]
			var dmg := 0.0
			var n := 0
			while n < 40000 and not done["c"]:
				bot(g)
				g.step()
				var hp: float = g.p["hp"]
				if hp < hp_prev:
					dmg += hp_prev - hp
				hp_prev = hp
				n += 1
			if not done["c"]:
				fails += 1
			line += " L%d:%dd/%dh" % [li + 1, g.stats["deaths"], int(dmg / maxf(1.0, float(g.p["maxhp"])) * 100.0)]
			tot_steps += n; tot_dmg += dmg / float(g.p["maxhp"]); tot_deaths += g.stats["deaths"]
			tot_hits += g.stats["hits"]; tot_shots += g.stats["shots"]
			g.free()
		rows[a["id"]] = [tot_deaths, tot_dmg, tot_steps]
		print(line, "  | olum=%d hasar(maxhp kati)=%.2f sure=%d adim tamamlanamayan=%d" % [tot_deaths, tot_dmg, tot_steps, fails])
	var ds := []
	var ts := []
	for k in rows:
		ds.append(rows[k][1]); ts.append(rows[k][2])
	ds.sort(); ts.sort()
	print("BAL ozet zorluk=%d: hasar min=%.2f med=%.2f max=%.2f | sure min=%d med=%d max=%d" % [diff, ds[0], ds[ds.size() / 2], ds[ds.size() - 1], ts[0], ts[ts.size() / 2], ts[ts.size() - 1]])
	get_tree().quit(0)
