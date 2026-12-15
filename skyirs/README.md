<div align="center">

<img src="docs/banner.svg" alt="Skyirs" width="100%">

# Skyirs

**A vertical-scrolling arcade shoot'em up with hand-drawn pixel art and chiptune sound, built for gamepad and Xbox.**
*Dikey kaydırmalı, elle çizilmiş piksel sanatlı ve chiptune sesli arcade uçak oyunu. Xbox kolu için yapıldı.*

`HTML5 Canvas` · `single file` · `no dependencies` · `Gamepad API` · `WebAudio`

</div>

> **Status / Durum:** v0.1 playable prototype. Logic is covered by an automated test suite (215 checks). Visuals, audio and real Xbox controller/rumble have **not** been tested on real hardware yet.
> *v0.1 oynanabilir prototip. Mantık otomatik testlerle doğrulandı. Görüntü, ses ve gerçek Xbox kolu henüz gerçek cihazda denenmedi.*

---

## Features / Özellikler

- **7 real-world aircraft** from WWII to today, each with its own speed, armour and starting weapon
- **4 weapon types**, 3 upgrade levels each: Twin, Spread, Missile, Laser
- **Ground and air enemies**: tanks, AA guns and turrets fire from the ground and scroll with the terrain; fighters and bombers attack from the sky
- **3 bosses** with different fire patterns, **6 levels** with a rising difficulty curve
- **Score system**: combo multiplier (up to x5), no-hit bonus, level-clear bonus, bronze/silver/gold medals, extra continue every 50,000 points, local high score
- **Procedural chiptune audio**: every weapon has its own sound, plus explosions, boss siren and a different music loop per level. No audio files, everything is synthesised with WebAudio
- **Gamepad first**: Xbox controller, keyboard and touch. Pauses automatically when the controller disconnects or the window loses focus
- **Medium difficulty with a gentle start**, health bar, 3 continues

## Aircraft / Uçaklar

<img src="docs/aircraft.svg" alt="Aircraft roster" width="100%">

| Aircraft | Era | Year | Speed | HP | Weapon |
|---|---|---|---|---|---|
| Spitfire | vintage | 1938 | 3 | 100 | Twin |
| P-51 Mustang | vintage | 1940 | 4 | 90 | Spread |
| F-86 Sabre | vintage | 1947 | 3 | 120 | Missile |
| F-16 Fighting Falcon | modern | 1978 | 5 | 80 | Laser |
| F-35 Lightning II | modern | 2006 | 3 | 140 | Missile |
| Rafale | modern | 2001 | 4 | 110 | Spread |
| Eurofighter Typhoon | modern | 2003 | 4 | 100 | Twin |

Speed and armour trade off: the fastest jet (F-16) is the most fragile, the tankiest (F-35) is among the slowest.
All sprites are original drawings; only the aircraft *names* are real.

## Weapons & pickups / Silahlar ve kutular

<img src="docs/weapons.svg" alt="Weapons and pickups" width="100%">

| Weapon | Behaviour | Level 1 → 3 |
|---|---|---|
| Twin | reliable, narrow | 2 → 4 → 5 barrels |
| Spread | wide cone, low damage | 3 → 5 → 7 shots |
| Missile | slow, heavy hits | 1 → 2 → 3 missiles |
| Laser | very fast fire rate | 1 → 2 → 3 beams |

Destroyed enemies can drop a **weapon upgrade** (most common: +1 level; at level 3 it switches you to the next weapon type at level 2), a **repair** (+35% HP) or a **shield** (absorbs the first hit, lasts at most 15 seconds).

## Enemies & bosses / Düşmanlar

<img src="docs/enemies.svg" alt="Enemies" width="100%">
<img src="docs/bosses.svg" alt="Bosses" width="100%">

Ground units (tank, AA gun, turret) do not move; they shoot at you from the terrain. The three bosses (Iron Eagle, Steel Tiger, Storm Fortress) appear at the end of each level and repeat, stronger, in levels 4-6.

## Levels / Bölümler

<img src="docs/levels.svg" alt="Levels" width="100%">

Enemy health and fire rate scale up with every level, from a gentle start to a hard finale:

| Level | Terrain | Enemy HP | Fire rate |
|---|---|---|---|
| 1 Green Valley | grass | x0.6 | x0.5 |
| 2 Red Desert | sand | x0.8 | x0.7 |
| 3 Blue Strait | sea | x1.1 | x0.95 |
| 4 Glacier Pass | snow | x1.5 | x1.25 |
| 5 Stormy Plains | grass | x1.9 | x1.55 |
| 6 Last Fortress | snow | x2.3 | x1.8 |

## Controls / Kontroller

| Action | Xbox controller | Keyboard | Touch |
|---|---|---|---|
| Move | Left stick / D-pad | Arrow keys / WASD | Drag |
| Fire | A / RT | Space | Hold |
| Pause | Start | P / Esc | |
| Music on/off | View | M | |
| Pick aircraft (menu) | LB / RB or left/right | Left/Right | |

The analog stick is proportional: a light push moves slowly, a full push moves at full speed.

## Scoring / Puanlama

Each kill scores the enemy's value x combo multiplier, plus a kill bonus (air 50, ground 75, boss 2,000). The combo rises by 0.25 per kill (max x5) and resets if no kill happens within 2 seconds or a hit lands on your hull (a hit absorbed by the shield does not reset it). Level clear +2,000, no-hit level +5,000, boss +2,000, pickup +100. Medals at 30,000 / 90,000 / 200,000. Extra continue every 50,000 points. The high score is stored in your browser (`localStorage`, key `skyirs_hi`), nothing is sent anywhere.

## Run it / Çalıştırma

No install and no build needed to play:

```bash
# open the file directly
xdg-open index.html            # or just double-click index.html

# or serve it locally
python3 -m http.server --bind 127.0.0.1 8080     # then open http://127.0.0.1:8080/
```

Running on an Xbox console: see [`../docs/XBOX.md`](../docs/XBOX.md).

## Development / Geliştirme

`index.html` is **generated**. Edit the template and the data files, then rebuild:

```bash
python3 -I tools/check_data.py        # validate data/*.json (ids, sprites, fields)
python3 -I tools/build.py --strict    # data/*.json + index.template.html -> index.html
node tests/run_all.js                 # automated tests (needs Node.js)
```

```
skyirs/
├─ index.template.html   game engine (single file, no dependencies)
├─ index.html            generated build (this is what you open)
├─ data/
│  ├─ aircraft.json      7 aircraft: speed, hp, weapon
│  ├─ weapons.json       4 weapons x 3 levels
│  ├─ enemies.json       air / ground / boss definitions
│  ├─ levels.json        6 levels: waves, scaling, boss
│  ├─ scoring.json       combo, bonuses, medals
│  └─ sprites.json       hand-drawn pixel sprites (16-colour palette)
├─ tools/                build.py, check_data.py, make_sprites.py, smoke_dev.js
├─ tests/                Node test suite (levels, game over, scoring, input, robustness)
├─ docs/                 README images (generated by ../tools/gen_assets.py)
├─ CONTRACT.md           data schema contract
└─ GDD.md                game design document
```

Tuning the game (difficulty, weapons, waves) only needs edits in `data/*.json`.

## Testing / Test

`node tests/run_all.js` runs six suites with fake browser objects: every aircraft through all 6 levels with a bot, game-over and continues, scoring and medals, gamepad/keyboard/touch and pause handling, and a long-run check for NaN values, sound limits and object leaks.
**Not covered:** how it looks, how it sounds, real controller feel and rumble, real touchscreen, browser performance.

## Roadmap

- [ ] Play-test on a real Xbox (Edge) and tune difficulty from real feedback
- [ ] A distinct weapon for every aircraft, mid-level mini-boss, homing missiles
- [ ] Better Rafale / Typhoon sprites, more enemy types
- [ ] Unity / GDK port for a Microsoft Store release (see the store checklist in `../docs/XBOX.md`)

## Credits & rights

All code, pixel art, sound design and level design are original work created for this project. Real aircraft names (Spitfire, F-16, ...) are used descriptively. **All rights reserved** for now; no open-source licence has been chosen. Aircraft names are used descriptively; there is no affiliation with or endorsement by any aircraft maker. Xbox is a trademark of Microsoft; this project is not affiliated with Microsoft.
