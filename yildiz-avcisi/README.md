# Yıldız Avcısı (Star Hunter)

<img src="../assets/card-yildiz-avcisi.svg" alt="Yıldız Avcısı" width="560">

A gentle Commodore 64-style space game made for a 5-year-old, playable with an Xbox controller.
*5 yaşındaki bir çocuk için yapılmış, Xbox koluyla oynanan nazik C64 tarzı uzay oyunu.*

## How it plays / Nasıl oynanır

- Fly the rocket with the left stick and collect the stars coming from the right (+1 each)
- Press **A** to blow bubbles and pop the friendly aliens (+1 and sparkles)
- Every collected star is counted **aloud in Turkish** (number learning)
- Every 10 stars: new level, new colours, flashing rainbow border and a spoken "Aferin!"

## Designed for small hands

- **No lives, no timer, no game over.** Aliens only nudge the rocket.
- Every pickup is rewarded with sound, sparkles and a light rumble
- Difficulty ramps very slowly and is capped
- Large, simple art; almost no text

## Controls / Kontroller

| Action | Xbox controller | Keyboard | Touch |
|---|---|---|---|
| Move | Left stick / D-pad | Arrow keys / WASD | Drag |
| Bubble | A / B / X / Y / RB / RT | Space / Z / Enter | automatic |
| Pause | Menu (Start) | P / Esc | |
| Music on/off | View | M | |

It pauses automatically when the tab is hidden. Numbers are spoken with the browser's Turkish voice; this needs a Turkish speech voice on the device (not verified on Xbox).

## Build

`index.html` is generated from `index.template.html` + `sprites.json` (hand-drawn pixel sprites, C64 palette):

```bash
python3 tools/build.py            # rebuild index.html
python3 tools/build.py --png preview.png   # also write a sprite preview
```

See [`GDD.md`](GDD.md) for the design and [`STORE-CHECKLIST.md`](STORE-CHECKLIST.md) for the store plan.

## Status

v0.1. Logic checked with a simulated controller. Look, sound and the real Xbox controller have not been tested on real hardware yet.
