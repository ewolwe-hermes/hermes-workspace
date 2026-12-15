<div align="center">

<img src="assets/banner.svg" alt="Game Lab" width="100%">

# hermes-workspace

**Small indie games with hand-drawn pixel art, built for gamepad and Xbox.**
*Elle çizilmiş piksel sanatlı, kol ve Xbox için yapılmış küçük bağımsız oyunlar.*

</div>

---

## Games / Oyunlar

<table>
<tr>
<td width="50%" valign="top">
<a href="skyirs/"><img src="assets/card-skyirs.svg" alt="Skyirs"></a>

**[Skyirs](skyirs/)**: vertical shoot'em up. 7 real aircraft, 4 weapons, ground and air enemies, 3 bosses, 6 levels with a rising difficulty curve, combo scoring and chiptune sound.
*Dikey uçak savaş oyunu, 7 uçak, 6 bölüm, kademeli zorluk.*
</td>
<td width="50%" valign="top">
<a href="yildiz-avcisi/"><img src="assets/card-yildiz-avcisi.svg" alt="Yıldız Avcısı"></a>

**[Yıldız Avcısı](yildiz-avcisi/)**: a gentle C64-style space game for a 5-year-old. No lives, no timer, counts numbers aloud in Turkish.
*5 yaş için kolay C64 tarzı uzay oyunu.*
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="meyve-bahcesi/"><img src="assets/card-meyve-bahcesi.svg" alt="Meyve Bahçesi"></a>

**[Meyve Bahçesi](meyve-bahcesi/)**: the first prototype. Collect falling fruit with a cute animal. Emoji art, prototype only.
*İlk prototip, emoji grafikli.*
</td>
<td width="50%" valign="top">

### Quick start

```bash
git clone https://github.com/ewolwe-hermes/hermes-workspace.git
cd hermes-workspace
python3 -m http.server --bind 127.0.0.1 8080
# open http://127.0.0.1:8080/
```

Every game is a single HTML file, no install needed. Play with an Xbox controller, keyboard or touch.
</td>
</tr>
</table>

## Status / Durum

| Game | Version | Automated tests | Real-device test |
|---|---|---|---|
| Skyirs | v0.1 | 215 checks passing | not yet |
| Yıldız Avcısı | v0.1 | simulated 20,000-frame run (not in repo) | not yet |
| Meyve Bahçesi | v0.1 | simulated 20,000-frame run (not in repo) | not yet |

Visuals, audio and the real Xbox controller (including rumble) are **not verified on real hardware** yet.

## Xbox

How to play on an Xbox console (Edge browser), test with Dev Mode and the plan for a store release: **[docs/XBOX.md](docs/XBOX.md)**.

## Repository layout

```
hermes-workspace/
├─ skyirs/            shoot'em up (data-driven: data/*.json + engine template)
├─ yildiz-avcisi/     kids' space game (sprites.json + template, built by tools/build.py)
├─ meyve-bahcesi/     first prototype (plan + index.html)
├─ profile-readme/    animated GitHub profile SVGs
├─ assets/            repository banner, game cards, social preview
├─ docs/              Xbox guide
├─ tools/             gen_assets.py, gen_cards.py (generate README images from the game sprites)
└─ index.html         game picker page (for GitHub Pages)
```

## Principles

- **Original work**: Skyirs and Yıldız Avcısı use original hand-drawn pixel sprites, sound and levels. Meyve Bahçesi is an emoji prototype.
- **Kids first** (Yıldız Avcısı, Meyve Bahçesi): no game over, no timers, no accounts, no ads, no data collection.
- **Gamepad first**: every game is playable with a controller alone.
- **No dependencies**: plain HTML5 Canvas, WebAudio and the Gamepad API.

## Rights

All rights reserved for now. No open-source licence has been chosen yet. Xbox is a trademark of Microsoft; this project is not affiliated with Microsoft.
