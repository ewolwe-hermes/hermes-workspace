#!/usr/bin/env python3
"""Skyirs veri tutarlilik denetimi (saf Python). Hata varsa cikis kodu 1."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
errors = []


def err(msg):
    errors.append(msg)


def load(name):
    path = os.path.join(DATA, name)
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:  # noqa
        err("%s okunamadi: %s" % (name, e))
        return None


def need(obj, keys, where):
    if not isinstance(obj, dict):
        err("%s: nesne degil" % where)
        return False
    ok = True
    for k in keys:
        if k not in obj:
            err("%s: zorunlu alan eksik '%s'" % (where, k))
            ok = False
    return ok


def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


SPRITES = set(
    "p_spitfire p_p51 p_f86 p_f16 p_f35 p_rafale p_typhoon "
    "e_prop e_jet e_bomber g_tank g_aa g_turret boss1 boss2 boss3 "
    "b_twin b_spread b_missile b_laser e_shot e_missile "
    "pw_weapon pw_health pw_shield ex1 ex2 ex3 "
    "tile_grass tile_sand tile_sea tile_snow".split()
)
TILES = {"tile_grass", "tile_sand", "tile_sea", "tile_snow"}
PATTERNS = {"aimed", "straight", "ring", "spread3"}
MOVES = {"straight", "sine", "dive"}
KINDS = {"air", "ground", "boss"}
WEAPON_IDS = {"twin", "spread", "missile", "laser"}
ENEMY_IDS = {"e_prop", "e_jet", "e_bomber", "g_tank", "g_aa", "g_turret", "boss1", "boss2", "boss3"}

weapons = load("weapons.json")
aircraft = load("aircraft.json")
enemies = load("enemies.json")
levels = load("levels.json")
scoring = load("scoring.json")

# weapons
wids = set()
if isinstance(weapons, list):
    for w in weapons:
        if not need(w, ["id", "name_tr", "levels"], "weapon"):
            continue
        wid = w["id"]
        if wid in wids:
            err("weapon: yinelenen id %s" % wid)
        wids.add(wid)
        lv = w["levels"]
        if not isinstance(lv, list) or len(lv) != 3:
            err("weapon %s: tam 3 seviye olmali" % wid)
            continue
        for i, l in enumerate(lv):
            where = "weapon %s seviye %d" % (wid, i + 1)
            if not need(l, ["cooldown", "damage", "speed", "bullets"], where):
                continue
            for k in ("cooldown", "damage", "speed"):
                if not num(l[k]) or l[k] <= 0:
                    err("%s: %s pozitif sayi olmali" % (where, k))
            if not isinstance(l["bullets"], list) or not l["bullets"]:
                err("%s: bullets bos" % where)
                continue
            for b in l["bullets"]:
                if need(b, ["dx", "angle", "sprite"], where + " bullet"):
                    if not num(b["dx"]) or not num(b["angle"]):
                        err("%s: dx/angle sayi olmali" % where)
                    if b["sprite"] not in SPRITES:
                        err("%s: bilinmeyen sprite %s" % (where, b["sprite"]))
    if wids != WEAPON_IDS:
        err("weapons id kumesi beklenenden farkli: %s" % sorted(wids))
elif weapons is not None:
    err("weapons.json liste olmali")

# aircraft
if isinstance(aircraft, list):
    if len(aircraft) != 7:
        err("aircraft: 7 ucak bekleniyor, %d var" % len(aircraft))
    seen = set()
    for a in aircraft:
        if not need(a, ["id", "name", "era", "year", "country", "speed", "hp", "weapon", "sprite", "desc_tr"], "aircraft"):
            continue
        aid = a["id"]
        if aid in seen:
            err("aircraft: yinelenen id %s" % aid)
        seen.add(aid)
        if a["era"] not in ("eski", "gunumuz"):
            err("aircraft %s: era gecersiz" % aid)
        if not num(a["speed"]) or not 1 <= a["speed"] <= 5:
            err("aircraft %s: speed 1-5 olmali" % aid)
        elif not 3 <= a["speed"] <= 5:
            err("aircraft %s: speed 3-5 araligi disinda" % aid)
        if not num(a["hp"]) or not 80 <= a["hp"] <= 140:
            err("aircraft %s: hp 80-140 olmali" % aid)
        if a["weapon"] not in wids:
            err("aircraft %s: weapon '%s' weapons.json'da yok" % (aid, a["weapon"]))
        if a["sprite"] not in SPRITES:
            err("aircraft %s: bilinmeyen sprite %s" % (aid, a["sprite"]))
        if a["sprite"] != "p_" + aid:
            err("aircraft %s: sprite p_<id> olmali" % aid)
elif aircraft is not None:
    err("aircraft.json liste olmali")

# enemies
eids = set()
if isinstance(enemies, list):
    for e in enemies:
        if not need(e, ["id", "kind", "name_tr", "hp", "speed", "score", "sprite", "fire"], "enemy"):
            continue
        eid = e["id"]
        if eid in eids:
            err("enemy: yinelenen id %s" % eid)
        eids.add(eid)
        if e["kind"] not in KINDS:
            err("enemy %s: kind gecersiz" % eid)
        if e["sprite"] not in SPRITES:
            err("enemy %s: bilinmeyen sprite %s" % (eid, e["sprite"]))
        for k in ("hp", "speed", "score"):
            if not num(e[k]) or e[k] < 0:
                err("enemy %s: %s gecersiz" % (eid, k))
        f = e["fire"]
        if f is None:
            continue
        if need(f, ["cooldown", "speed", "pattern", "damage"], "enemy %s fire" % eid):
            if f["pattern"] not in PATTERNS:
                err("enemy %s: pattern gecersiz %s" % (eid, f["pattern"]))
            for k in ("cooldown", "speed", "damage"):
                if not num(f[k]) or f[k] <= 0:
                    err("enemy %s fire: %s pozitif olmali" % (eid, k))
        if e["kind"] == "ground" and f is None:
            err("enemy %s: yer dusmani ates etmeli" % eid)
    if eids != ENEMY_IDS:
        err("enemies id kumesi beklenenden farkli: %s" % sorted(eids))
elif enemies is not None:
    err("enemies.json liste olmali")

kinds = {e["id"]: e.get("kind") for e in (enemies or []) if isinstance(e, dict) and "id" in e}

# levels
if isinstance(levels, list):
    if len(levels) < 5:
        err("levels: en az 5 bolum gerekli")
    prev_hp = prev_fire = 0
    lids = set()
    for L in levels:
        if not need(L, ["id", "name_tr", "tile", "scrollSpeed", "hpScale", "fireScale", "waves", "boss"], "level"):
            continue
        lid = L["id"]
        if lid in lids:
            err("level: yinelenen id %s" % lid)
        lids.add(lid)
        if L["tile"] not in TILES:
            err("level %s: bilinmeyen tile %s" % (lid, L["tile"]))
        if L["boss"] not in eids or kinds.get(L["boss"]) != "boss":
            err("level %s: boss '%s' gecerli bir boss degil" % (lid, L["boss"]))
        if L["hpScale"] < prev_hp or L["fireScale"] < prev_fire:
            err("level %s: hpScale/fireScale azalmamali" % lid)
        prev_hp, prev_fire = L["hpScale"], L["fireScale"]
        if not isinstance(L["waves"], list) or not L["waves"]:
            err("level %s: waves bos" % lid)
            continue
        last_t = -1
        for i, w in enumerate(L["waves"]):
            where = "level %s dalga %d" % (lid, i)
            if not need(w, ["t", "type", "x", "count", "gap", "movement"], where):
                continue
            if w["type"] not in eids:
                err("%s: bilinmeyen type %s" % (where, w["type"]))
            elif kinds.get(w["type"]) == "boss":
                err("%s: boss dalgada olamaz" % where)
            if w["movement"] not in MOVES:
                err("%s: movement gecersiz %s" % (where, w["movement"]))
            if not num(w["x"]) or not 0 <= w["x"] <= 1:
                err("%s: x 0..1 olmali" % where)
            if not num(w["count"]) or w["count"] < 1:
                err("%s: count >= 1 olmali" % where)
            if not num(w["gap"]) or w["gap"] < 0:
                err("%s: gap >= 0 olmali" % where)
            if not num(w["t"]) or w["t"] < last_t:
                err("%s: t sirali ve sayi olmali" % where)
            else:
                last_t = w["t"]
            if kinds.get(w["type"]) == "ground" and w["movement"] != "straight":
                err("%s: yer dusmani 'straight' olmali" % where)
elif levels is not None:
    err("levels.json liste olmali")

# scoring
if isinstance(scoring, dict):
    need(scoring, ["comboWindow", "comboMax", "comboStep", "killBonus", "noHitLevelBonus",
                   "levelClearBonus", "pickupScore", "medals", "extraLifeEvery"], "scoring")
    kb = scoring.get("killBonus")
    if need(kb, ["air", "ground", "boss"], "scoring.killBonus") is False:
        pass
    ms = scoring.get("medals")
    if not isinstance(ms, list) or len(ms) != 3:
        err("scoring.medals: 3 madalya gerekli")
    else:
        last = -1
        for m in ms:
            if need(m, ["id", "name_tr", "minScore"], "medal"):
                if m["minScore"] <= last:
                    err("medals minScore artan olmali")
                last = m["minScore"]
elif scoring is not None:
    err("scoring.json nesne olmali")

if errors:
    print("HATA: %d sorun bulundu" % len(errors))
    for e in errors:
        print(" -", e)
    sys.exit(1)
print("OK: tum veri tutarli (%d silah, %d ucak, %d dusman, %d bolum)" % (
    len(weapons), len(aircraft), len(enemies), len(levels)))
sys.exit(0)
