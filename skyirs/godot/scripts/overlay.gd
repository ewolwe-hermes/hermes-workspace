extends Node2D
## Her seyin ustunde: parlaklik ve eski ekran cizgileri (Options'tan).

func _process(_d: float) -> void:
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
