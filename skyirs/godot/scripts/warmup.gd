extends Node2D
## Isinma: ilk kullanimda olusan masrafi (doku yukleme, yazi glifi uretimi, cizim durumu) acilista, gorunmez cizimle oder.
## Yoksa "STAGE CLEAR", hangar, patlama gibi ilk gorulen seylerde 50-250 ms donma olur (Intel iGPU).

const CHARS := "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 .,:;!?/+-<>^()%x#&'\"_=*ÇĞİÖŞÜçğıöşüÄäßÉéÈèÊêÀàÂâÎîÔôÛûÑñÁáÍíÓóÚú¿¡"
const SIZE_MIN := 7
const SIZE_MAX := 60

var frame := 0
var tex_names: Array[String] = []
var done := false
var sizes_done := 0

func _ready() -> void:
	tex_names = _list_textures()

func _list_textures() -> Array[String]:
	var out: Array[String] = []
	for f in DirAccess.get_files_at("res://assets"):
		var n := f
		if n.ends_with(".import"):
			n = n.trim_suffix(".import")
		if n.ends_with(".png") and not out.has(n.trim_suffix(".png")):
			out.append(n.trim_suffix(".png"))
	return out

func _process(_d: float) -> void:
	if done:
		return
	frame += 1
	queue_redraw()
	if frame > (SIZE_MAX - SIZE_MIN) + 8:
		done = true
		visible = false
		queue_redraw()

func is_done() -> bool:
	return done

func _draw() -> void:
	if done:
		return
	var a := 0.01
	var font := ThemeDB.fallback_font
	# 1) dokular: 4 karede dagitarak yukle ve ciz (VRAM'e yuklenir)
	var per := int(ceil(float(tex_names.size()) / 4.0))
	if frame >= 1 and frame <= 4:
		var lo := (frame - 1) * per
		for i in range(lo, mini(tex_names.size(), lo + per)):
			var t := Data.tex(tex_names[i])
			if t != null:
				draw_texture_rect(t, Rect2(20 + (i % 20) * 6, 20 + (i / 20) * 6, 5, 5), false, Color(1, 1, 1, a))
	texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	var tile := Data.tex("tile_farm")
	if tile != null and frame < 6:
		draw_texture_rect(tile, Rect2(20, 120, 40, 40), true, Color(1, 1, 1, a))
	# ters cevrilmis (negatif boyut) doku ve donuk doku
	var tf := Data.tex("e_jet")
	if tf != null and frame < 6:
		draw_texture_rect(tf, Rect2(80, 140, 10, -10), false, Color(1, 0, 0, a))
		draw_set_transform(Vector2(100, 130), 0.2, Vector2(1.1, 0.9))
		draw_texture_rect(tf, Rect2(-5, -5, 10, 10), false, Color(1, 1, 1, a))
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	# 2) cizim ilkelleri (oyundaki patlama / halka / vinyet / cizgi turleri)
	if frame < 8:
		for i in 3:
			draw_circle(Vector2(200 + i * 14, 150), 5.0 + i, Color(1, 0.5, 0.1, a))
		draw_arc(Vector2(260, 150), 12.0, 0.0, TAU, 40, Color(1, 0.9, 0.6, a), 3.0)
		draw_arc(Vector2(300, 150), 8.0, 0.0, TAU, 28, Color(0.4, 0.8, 1.0, a), 2.0)
		draw_line(Vector2(320, 140), Vector2(340, 160), Color(1, 1, 1, a), 1.5)
		draw_line(Vector2(345, 140), Vector2(365, 160), Color(1, 0.8, 0.4, a), 3.0)
		draw_rect(Rect2(370, 140, 20, 20), Color(1, 0, 0, a))
		draw_rect(Rect2(395, 140, 20, 20), Color(1, 0, 0, a), false, 10.0)
		draw_rect(Rect2(420, 140, 20, 20), Color(1, 1, 1, a), false, 1.0)
	# 3) yazi: her karede bir boyut, tum karakterler (glif onbellegi dolar)
	var sz := SIZE_MIN + frame - 1
	if sz <= SIZE_MAX:
		draw_string(font, Vector2(10, 10 + sz), CHARS, HORIZONTAL_ALIGNMENT_LEFT, -1, sz, Color(1, 1, 1, a))
		sizes_done += 1
