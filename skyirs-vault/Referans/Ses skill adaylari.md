---
etiketler: [referans, ses, skill, guvenlik]
tarih: 2026-12-17
---
# Ses skill adayları (kurulmadı, yalnızca rapor)

Son karar kullanıcıya aittir. Bağlantılı: [[04 Ses]]. Tarih: 2026-12-17. Yükleme sayıları [skills.sh](https://www.skills.sh/) sayfalarından okundu; denetimler (Gen Agent Trust Hub / Socket / Snyk) skills.sh'de gösterilen sonuçlardır, kodu kendim satır satır okumadım.

| # | Aday | Yükleme | Kaynak / lisans | Denetim |
|---|---|---|---|---|
| 1 | [game-audio](https://www.skills.sh/playableintelligence/game-creator/game-audio) (playableintelligence/game-creator) | **1,7K** | 404★; README MIT diyor ama repoda LICENSE dosyası yok | 3 denetim Pass |
| 2 | [audiocraft-audio-generation](https://www.skills.sh/nousresearch/hermes-agent/audiocraft-audio-generation) (NousResearch/hermes-agent) | 25 | resmi repo 273K★, MIT (Orchestra Research) | 3 Pass |
| 3 | [elevenlabs-sound-design](https://www.skills.sh/nousresearch/hermes-official-plugins/elevenlabs-sound-design) (NousResearch/hermes-official-plugins) | 3 | resmi, 909★ | 3 Pass |
| 4 | [hermes-plugin-gameforge](https://github.com/DECRUX9812/hermes-plugin-gameforge) | yok (skills.sh'de listeli değil) | üçüncü taraf, MIT, 9 commit, Ekim 2026'da oluşturulmuş | denetim yok |
| 5 | [game-audio-engineer](https://www.skills.sh/tcvdog/agency-agents-hermes/game-audio-engineer) | belirtilmemiş | 3★ | 3 Pass |

## Ayrıntılar
1. **game-audio**: Web Audio API ile müzik dizgisi + SFX; Strudel.cc ile arka plan müziği ([CorpusIQ özeti](https://docs.corpusiq.io/docs/hermes/skills/catalog/game-creator-setup)). Kurulum: `npx skills add playableintelligence/game-creator` (tüm paket 31 skill). Sorun: **tarayıcı/Phaser odaklı, Godot ile doğrudan uyumlu değil**. Paketin diğer parçası game-3d-assets'e Socket ve Snyk "Warn" verilmiş (kurulmayacaksa önemsiz, ama `npx` tüm paketi çeker). Ağ: `npx` indirmesi, Strudel için çalışma anında web.
2. **audiocraft**: MusicGen/AudioGen; `pip install audiocraft torch transformers`, model ağırlıkları Hugging Face'ten iner (GB boyutu), GPU/CPU yükü yüksek. Ücretsiz, anahtar gerekmez. Müzik + SFX üretir.
3. **elevenlabs-sound-design**: `hermes plugins install elevenlabs-sound-effects`; tek araç `elevenlabs_sound_effect`; `ELEVENLABS_API_KEY` ister, her üretim **ücretli** ve metni ElevenLabs API'sine gönderir (tek dış ağ hedefi). Yerel `sfx_tool.py` yalnızca standart kütüphane + ffmpeg ile kırpma/normalize/ogg dönüşümü/paketleme yapar ([README](https://github.com/NousResearch/hermes-official-plugins/tree/main/elevenlabs-sound-effects)). Godot için ogg/wav çıktı veriyor. Müzik değil, SFX/loop.
4. **gameforge**: `forge_sfx` (sfxr benzeri çevrimdışı sentez), `forge_music` (loop WAV+MIDI). Çevrimdışı çalışır, ama yeni, tek geliştiricili, çok yönlü eklenti (Blender, Unity, dışa aktarma, Ghidra komutları vb.) → **geniş kod yüzeyi, denetimsiz**. Kurmadan önce kaynak incelemesi şart.
5. **game-audio-engineer**: Sadece kişilik/rehber metni (FMOD/Wwise odaklı); çalıştırılan komut yok ama Godot'a doğrudan faydası düşük.

## Şüpheli komut/ağ işaretleri
- Hiçbir adayda zararlı komut bulunmadı; ancak skills.sh sayfaları SKILL.md'nin yalnızca başını gösteriyor, tamamını okumadım.
- Dikkat: #1 `npx` ile 31 skill'lik paket; #2 büyük model indirmesi; #3 ücretli dış API; #4 denetimsiz geniş eklenti.
- Hepsi için kurulumdan önce `skill_view` ya da repo kaynağı okunmalı.

## Öneri
- **SFX için: #3 elevenlabs-sound-design** (resmi Nous reposu, 3 bağımsız denetim Pass, tek bilinen dış ağ hedefi ElevenLabs, yerel işlem standart kütüphane+ffmpeg). Yükleme sayısı düşük çünkü yeni (9 Kas 2026); en çok yüklenen **#1 ise Godot'a uymuyor** ve geniş paket çekiyor. Maliyet: API ücreti, anahtarı kullanıcı sağlar.
- **Müzik için (opsiyonel): #2 audiocraft** (resmi, MIT, ücretsiz) — ağır kurulum nedeniyle ayrı karar.
- Hızlı ve bedava alternatif: skill kurmadan Godot'ta sfxr/Bfxr tarzı üretim ya da CC0 ses paketleri.
