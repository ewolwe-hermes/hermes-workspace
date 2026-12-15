# Running the games on Xbox / Xbox'ta çalıştırma

> **Not tested on real hardware yet.** These steps describe the intended path; the games have only been tested with simulated controllers. *Gerçek Xbox'ta henüz denenmedi.*

## Path 1 – Play in the Xbox browser (easiest, no install)

All games are single-file HTML5 and use the standard **Gamepad API**, which Microsoft Edge on Xbox is expected to support (**not verified**).

1. The repository must be served over HTTPS, e.g. **GitHub Pages** (Settings → Pages → Branch `main`, folder `/ (root)`). On the free GitHub plan Pages needs a public repository (check current plan limits).
2. On the Xbox open **Microsoft Edge**, enter the address: `https://<user>.github.io/hermes-workspace/skyirs/`
3. Press a controller button once (browsers unlock audio and the gamepad on the first input).
4. Optional: use Edge's full-screen option (exact menu path **not verified**) or add the page to favourites.

Troubleshooting
- No sound: press any button first; audio starts after the first input.
- Controller not detected: wiggle a stick / press A once so the browser reports the pad.
- Slow or stuttering: close other apps; the games render at 1920x1080 and are light.

## Path 2 – Installed app via Dev Mode (for testing)

1. Register a Microsoft Partner Center developer account and enable **Xbox Dev Mode** on the console (one-time activation).
2. Package the web game as an app, for example with **PWABuilder** (`.msix`) or a WebView2/UWP wrapper (**not verified** for Xbox Dev Mode).
3. Install through the **Xbox Device Portal**.

This is for personal testing. It does not publish the game.

## Path 3 – Store release (planned)

The official publishing route is **ID@Xbox** / the **Xbox Creators Program** ([xbox.com/publish](https://www.xbox.com/en-US/publish)). Official requirements: you must be 18+ (or a parent/guardian opens the account), sign an NDA, and be in a country Microsoft can do business with. A console release needs a native **GDK** build (Microsoft's page lists Unity, Unreal Engine, Godot and supported middleware), not the HTML5 version. Business details (company, tax information) may be required; check the current ID@Xbox onboarding documents. The HTML5 games are the design prototypes.

Checklist
- [ ] Partner Center account (identity, tax details) and ID@Xbox / Creators Program application
- [ ] Engine port (Unity + GDK) of the finished game design
- [ ] Controller disconnect → pause, suspend/resume, 4K/60 fps, TV safe area
- [ ] Accessibility (colour contrast, subtitles/sound cues, one-hand play where possible)
- [ ] Age rating questionnaire (IARC)
- [ ] Privacy: no accounts, no ads, no in-app purchases, no data collection (important for the kids' game: KVKK/COPPA)
- [ ] Store page: name, descriptions (TR/EN), screenshots, trailer, icon, price
- [ ] Rights: all art, music and sound are original; keep it that way

## Games

| Game | Audience | Folder |
|---|---|---|
| Skyirs | arcade shoot'em up | `skyirs/` |
| Yıldız Avcısı | 5-year-old, very easy | `yildiz-avcisi/` |
| Meyve Bahçesi | 5-year-old, emoji prototype | `meyve-bahcesi/` |
