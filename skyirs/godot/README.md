# Skyirs - Godot 4.8 (GDScript)

Dikey kaydirmali indie ucak savas oyunu. Ozgun cizim, ses ve muzik (hepsi kodla uretilir).

## Calistirma
1. Godot 4.8 ile `godot/project.godot` dosyasini ac, F5.
2. Windows: `D:\Godot\Godot_v4.8-stable_win64.exe --path D:\Projects\hermes-workspace\skyirs\godot`

## Akis
Sinematik -> ana menu -> **hangar** (4 ucak acik) -> bolum -> ozet -> hangar (yeni ucaklar acilir, ucak degistirilir).

## Kontroller
- Hareket: sol cubuk / D-pad / WASD / oklar. Ates: A / Bosluk. Bomba: B / `B` tusu. Duraklat: MENU / Esc.
- Tuslar Options'tan degistirilebilir. Titresim, olu bolge, ses, dil (TR/EN/DE/FR/ES) Options'ta.

## Testler
`GODOT=/yol/godot ./run_tests.sh` (cekirdek, oyun botu 6 bolum x 14 ucak, menu/akis).

## Veri
`data/*.json` (ucaklar, silahlar, dusmanlar, bolumler, puan). Varliklar: `python3 ../tools/export_godot.py`.
