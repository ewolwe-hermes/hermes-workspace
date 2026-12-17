extends Node
## 5 dilli metinler: tr, en, de, fr, es. Eksik anahtar -> Ingilizce -> anahtarin kendisi.

const LANGS := ["tr", "en", "de", "fr", "es"]
const LANG_NAMES := {"tr": "Türkçe", "en": "English", "de": "Deutsch", "fr": "Français", "es": "Español"}

var lang := "en"

# her satir: anahtar -> [tr, en, de, fr, es]
const T := {
	"play": ["OYNA", "PLAY", "SPIELEN", "JOUER", "JUGAR"],
	"continue": ["DEVAM ET", "CONTINUE", "WEITER", "CONTINUER", "CONTINUAR"],
	"new_game": ["YENİ OYUN", "NEW GAME", "NEUES SPIEL", "NOUVELLE PARTIE", "NUEVA PARTIDA"],
	"options": ["AYARLAR", "OPTIONS", "OPTIONEN", "OPTIONS", "OPCIONES"],
	"quit": ["ÇIKIŞ", "EXIT", "BEENDEN", "QUITTER", "SALIR"],
	"resume": ["DEVAM", "RESUME", "FORTSETZEN", "REPRENDRE", "REANUDAR"],
	"restart": ["YENİDEN BAŞLAT", "RESTART", "NEU STARTEN", "RECOMMENCER", "REINICIAR"],
	"to_menu": ["ANA MENÜ", "MAIN MENU", "HAUPTMENÜ", "MENU PRINCIPAL", "MENÚ PRINCIPAL"],
	"paused": ["DURAKLATILDI", "PAUSED", "PAUSE", "PAUSE", "PAUSA"],
	"press_start": ["BAŞLAMAK İÇİN BİR TUŞA BAS", "PRESS ANY BUTTON", "TASTE DRÜCKEN", "APPUYEZ SUR UN BOUTON", "PULSA UN BOTÓN"],
	"skip": ["GEÇ", "SKIP", "ÜBERSPRINGEN", "PASSER", "OMITIR"],
	"back": ["GERİ", "BACK", "ZURÜCK", "RETOUR", "ATRÁS"],
	"confirm": ["ONAY", "CONFIRM", "BESTÄTIGEN", "CONFIRMER", "CONFIRMAR"],
	"select": ["SEÇ", "SELECT", "WÄHLEN", "CHOISIR", "ELEGIR"],
	"hangar": ["HANGAR", "HANGAR", "HANGAR", "HANGAR", "HANGAR"],
	"locked": ["KİLİTLİ", "LOCKED", "GESPERRT", "VERROUILLÉ", "BLOQUEADO"],
	"unlock_at": ["BÖLÜM %d SONRASI AÇILIR", "UNLOCKS AFTER LEVEL %d", "NACH LEVEL %d FREI", "DÉBLOQUÉ APRÈS LE NIVEAU %d", "SE DESBLOQUEA TRAS EL NIVEL %d"],
	"aircraft": ["UÇAK", "AIRCRAFT", "FLUGZEUG", "AVION", "AVIÓN"],
	"level": ["SEVİYE", "LEVEL", "STUFE", "NIVEAU", "NIVEL"],
	"stage": ["BÖLÜM", "STAGE", "MISSION", "MISSION", "MISIÓN"],
	"speed": ["HIZ", "SPEED", "TEMPO", "VITESSE", "VELOCIDAD"],
	"armor": ["ZIRH", "ARMOR", "PANZERUNG", "BLINDAGE", "BLINDAJE"],
	"fire_rate": ["ATEŞ HIZI", "FIRE RATE", "FEUERRATE", "CADENCE", "CADENCIA"],
	"damage": ["HASAR", "DAMAGE", "SCHADEN", "DÉGÂTS", "DAÑO"],
	"bomb": ["BOMBA", "BOMB", "BOMBE", "BOMBE", "BOMBA"],
	"audio": ["SES", "AUDIO", "AUDIO", "AUDIO", "AUDIO"],
	"graphics": ["GRAFİK", "GRAPHICS", "GRAFIK", "GRAPHISMES", "GRÁFICOS"],
	"gamepad": ["KUMANDA", "CONTROLLERS", "STEUERUNG", "COMMANDES", "CONTROLES"],
	"general": ["GENEL", "GENERAL", "ALLGEMEIN", "GÉNÉRAL", "GENERAL"],
	"master": ["ANA SES", "MASTER VOLUME", "GESAMTLAUTSTÄRKE", "VOLUME GÉNÉRAL", "VOLUMEN GENERAL"],
	"music": ["MÜZİK", "MUSIC", "MUSIK", "MUSIQUE", "MÚSICA"],
	"sfx": ["EFEKTLER", "SOUND EFFECTS", "EFFEKTE", "EFFETS SONORES", "EFECTOS"],
	"music_on": ["MÜZİK AÇIK", "MUSIC ON", "MUSIK AN", "MUSIQUE ACTIVÉE", "MÚSICA ACTIVADA"],
	"mute": ["SESSİZ", "MUTE ALL", "STUMM", "SOURDINE", "SILENCIAR"],
	"fullscreen": ["TAM EKRAN", "FULLSCREEN", "VOLLBILD", "PLEIN ÉCRAN", "PANTALLA COMPLETA"],
	"vsync": ["DİKEY SENKRON", "VSYNC", "VSYNC", "VSYNC", "VSYNC"],
	"shake": ["EKRAN SARSINTISI", "SCREEN SHAKE", "BILDSCHIRMWACKELN", "TREMBLEMENT", "VIBRACIÓN DE PANTALLA"],
	"scanlines": ["ESKİ EKRAN ÇİZGİLERİ", "RETRO SCANLINES", "RETRO-ZEILEN", "LIGNES RÉTRO", "LÍNEAS RETRO"],
	"brightness": ["PARLAKLIK", "BRIGHTNESS", "HELLIGKEIT", "LUMINOSITÉ", "BRILLO"],
	"vibration": ["TİTREŞİM", "VIBRATION", "VIBRATION", "VIBRATION", "VIBRACIÓN"],
	"vib_strength": ["TİTREŞİM ŞİDDETİ", "VIBRATION STRENGTH", "VIBRATIONSSTÄRKE", "FORCE DE VIBRATION", "FUERZA DE VIBRACIÓN"],
	"deadzone": ["ÇUBUK ÖLÜ BÖLGESİ", "STICK DEADZONE", "STICK-TOTZONE", "ZONE MORTE", "ZONA MUERTA"],
	"bindings": ["TUŞ ATAMASI", "BUTTON MAPPING", "TASTENBELEGUNG", "TOUCHES", "ASIGNACIÓN"],
	"act_fire": ["ATEŞ", "FIRE", "FEUER", "TIR", "DISPARO"],
	"act_bomb": ["BOMBA", "BOMB", "BOMBE", "BOMBE", "BOMBA"],
	"act_pause": ["DURAKLAT", "PAUSE", "PAUSE", "PAUSE", "PAUSA"],
	"press_key": ["BİR TUŞA BAS...", "PRESS A KEY...", "TASTE DRÜCKEN...", "APPUYEZ SUR UNE TOUCHE...", "PULSA UNA TECLA..."],
	"reset_keys": ["VARSAYILANA DÖN", "RESET DEFAULTS", "STANDARD", "PAR DÉFAUT", "RESTABLECER"],
	"language": ["DİL", "LANGUAGE", "SPRACHE", "LANGUE", "IDIOMA"],
	"difficulty": ["ZORLUK", "DIFFICULTY", "SCHWIERIGKEIT", "DIFFICULTÉ", "DIFICULTAD"],
	"easy": ["KOLAY", "EASY", "LEICHT", "FACILE", "FÁCIL"],
	"normal": ["ORTA", "NORMAL", "NORMAL", "NORMAL", "NORMAL"],
	"hard": ["ZOR", "HARD", "SCHWER", "DIFFICILE", "DIFÍCIL"],
	"on": ["AÇIK", "ON", "AN", "OUI", "SÍ"],
	"off": ["KAPALI", "OFF", "AUS", "NON", "NO"],
	"score": ["PUAN", "SCORE", "PUNKTE", "SCORE", "PUNTOS"],
	"hi": ["REKOR", "HI", "REKORD", "RECORD", "RÉCORD"],
	"combo": ["KOMBO", "COMBO", "KOMBO", "COMBO", "COMBO"],
	"continues": ["HAK", "LIVES", "LEBEN", "VIES", "VIDAS"],
	"stage_clear": ["BÖLÜM TAMAM!", "STAGE CLEAR!", "MISSION ERFOLGREICH!", "MISSION RÉUSSIE !", "¡MISIÓN CUMPLIDA!"],
	"game_over": ["OYUN BİTTİ", "GAME OVER", "SPIEL VORBEI", "PARTIE TERMINÉE", "FIN DEL JUEGO"],
	"new_aircraft": ["YENİ UÇAK AÇILDI!", "NEW AIRCRAFT UNLOCKED!", "NEUES FLUGZEUG FREIGESCHALTET!", "NOUVEL AVION DÉBLOQUÉ !", "¡NUEVO AVIÓN DESBLOQUEADO!"],
	"level_up": ["UÇAK SEVİYE ATLADI!", "AIRCRAFT LEVEL UP!", "FLUGZEUG STUFE AUF!", "AVION : NIVEAU SUPÉRIEUR !", "¡EL AVIÓN SUBE DE NIVEL!"],
	"bomb_ready": ["BOMBA HAZIR!", "BOMB READY!", "BOMBE BEREIT!", "BOMBE PRÊTE !", "¡BOMBA LISTA!"],
	"warning": ["DİKKAT! PATRON YAKLAŞIYOR", "WARNING! BOSS APPROACHING", "ACHTUNG! BOSS NÄHERT SICH", "ATTENTION ! BOSS EN APPROCHE", "¡ATENCIÓN! SE ACERCA EL JEFE"],
	"next": ["SONRAKİ: HANGAR", "NEXT: HANGAR", "WEITER: HANGAR", "SUITE : HANGAR", "SIGUIENTE: HANGAR"],
	"hint_hangar": ["< > SEÇ    A ONAY    B GERİ", "< > SELECT    A CONFIRM    B BACK", "< > WÄHLEN    A OK    B ZURÜCK", "< > CHOISIR    A OK    B RETOUR", "< > ELEGIR    A OK    B ATRÁS"],
	"confirm_reset": ["KAYIT SİLİNSİN Mİ?", "DELETE SAVE?", "SPIELSTAND LÖSCHEN?", "SUPPRIMER LA SAUVEGARDE ?", "¿BORRAR PARTIDA?"],
	"yes": ["EVET", "YES", "JA", "OUI", "SÍ"],
	"no": ["HAYIR", "NO", "NEIN", "NON", "NO"],
	"intro1": ["Şafak, 1919. Kuzey İttifakı'nın hava filosu göreve hazır.", "Dawn, 1919. The air wing of the Northern Alliance stands ready.", "Morgengrauen, 1919. Das Fliegerkorps der Nordallianz steht bereit.", "L'aube, 1919. L'escadre de l'Alliance du Nord est prête.", "Amanecer, 1919. El ala aérea de la Alianza del Norte está lista."],
	"intro2": ["Filo, göreve çağrıya uyup havalanıyor.", "The squadron takes off to answer the call.", "Die Staffel hebt ab, um dem Ruf zu folgen.", "L'escadrille décolle pour répondre à l'appel.", "La escuadrilla despega para responder al llamado."],
	"intro3": ["Görev: düşmanın ikmal hattını kesmek.", "Their mission: cut the enemy supply line.", "Ihr Auftrag: die feindliche Nachschublinie kappen.", "Leur mission : couper la ligne de ravitaillement ennemie.", "Su misión: cortar la línea de suministro enemiga."],
	"intro4": ["Hedefler: depo, yakıt tankları ve köprü.", "The targets: the depot, the fuel tanks and the bridge.", "Die Ziele: das Depot, die Treibstofftanks und die Brücke.", "Les cibles : le dépôt, les réservoirs et le pont.", "Los objetivos: el depósito, los tanques y el puente."],
	"intro5": ["İkmal hattı kesildi. Ama savaş daha yeni başlıyor.", "The supply line is cut. But the war has only just begun.", "Die Nachschublinie ist gekappt. Doch der Krieg hat gerade erst begonnen.", "La ligne est coupée. Mais la guerre ne fait que commencer.", "La línea de suministro está cortada. Pero la guerra apenas empieza."],
	"intro6": ["", "", "", "", ""],
	"lang_title": ["Dil / Language / Sprache / Langue / Idioma", "Dil / Language / Sprache / Langue / Idioma", "Dil / Language / Sprache / Langue / Idioma", "Dil / Language / Sprache / Langue / Idioma", "Dil / Language / Sprache / Langue / Idioma"],
	"lang_hint": ["< > SEÇ    A ONAY", "< > SELECT    A CONFIRM", "< > WÄHLEN    A OK", "< > CHOISIR    A OK", "< > ELEGIR    A OK"],
	"hint_options": ["< > SEKME    ^ v SATIR    A SEÇ    B GERİ", "< > TAB    ^ v ROW    A SELECT    B BACK", "< > REITER    ^ v ZEILE    A OK    B ZURÜCK", "< > ONGLET    ^ v LIGNE    A OK    B RETOUR", "< > PESTAÑA    ^ v FILA    A OK    B ATRÁS"],
	"hint_menu": ["^ v SEÇ    A ONAY", "^ v SELECT    A CONFIRM", "^ v WÄHLEN    A OK", "^ v CHOISIR    A OK", "^ v ELEGIR    A OK"],
	"air_kills_lbl": ["DÜŞÜRÜLEN UÇAK", "AIRCRAFT SHOT DOWN", "ABGESCHOSSENE FLUGZEUGE", "AVIONS ABATTUS", "AVIONES DERRIBADOS"],
	"ground_kills_lbl": ["YOK EDİLEN YER HEDEFİ", "GROUND TARGETS DESTROYED", "BODENZIELE ZERSTÖRT", "CIBLES AU SOL DÉTRUITES", "OBJETIVOS TERRESTRES DESTRUIDOS"],
	"xp_lbl": ["DENEYİM", "EXPERIENCE", "ERFAHRUNG", "EXPÉRIENCE", "EXPERIENCIA"],
	"aircraft_lv": ["UÇAK SEVİYESİ", "AIRCRAFT LEVEL", "FLUGZEUGSTUFE", "NIVEAU DE L'AVION", "NIVEL DEL AVIÓN"],
	"level_up_big": ["UÇAK SEVİYE ATLADI", "AIRCRAFT LEVEL UP", "FLUGZEUG STUFE AUF", "NIVEAU SUPÉRIEUR", "¡AVIÓN SUBE DE NIVEL!"],
	"unlocked_new": ["YENİ AÇILAN UÇAK", "NEWLY UNLOCKED", "NEU FREIGESCHALTET", "NOUVEAU DÉBLOCAGE", "RECIÉN DESBLOQUEADO"],
	"to_hangar": ["A  >  HANGAR", "A  >  HANGAR", "A  >  HANGAR", "A  >  HANGAR", "A  >  HANGAR"],
	"keyboard": ["KLAVYE", "KEYBOARD", "TASTATUR", "CLAVIER", "TECLADO"],
	"pad_lbl": ["KOL", "PAD", "PAD", "MANETTE", "MANDO"],
	"bind_swapped": ["TUŞLAR YER DEĞİŞTİRDİ: %s", "KEYS SWAPPED: %s", "TASTEN GETAUSCHT: %s", "TOUCHES ÉCHANGÉES : %s", "TECLAS INTERCAMBIADAS: %s"],
	"l1": ["Sonbahar Tarlaları", "Autumn Fields", "Herbstfelder", "Champs d'automne", "Campos de otoño"],
	"l2": ["Kızıl Çöl", "Red Desert", "Rote Wüste", "Désert rouge", "Desierto rojo"],
	"l3": ["Mavi Boğaz", "Blue Strait", "Blaue Meerenge", "Détroit bleu", "Estrecho azul"],
	"l4": ["Buzul Geçidi", "Glacier Pass", "Gletscherpass", "Col du glacier", "Paso del glaciar"],
	"l5": ["Volkan Hattı", "Volcano Line", "Vulkanlinie", "Ligne du volcan", "Línea del volcán"],
	"l6": ["Son Şehir", "Last City", "Letzte Stadt", "Dernière ville", "Última ciudad"],
}

func _ready() -> void:
	lang = Settings.language if Settings != null else "en"

func set_lang(l: String) -> void:
	if LANGS.has(l):
		lang = l

func idx() -> int:
	return LANGS.find(lang)

func t(key: String) -> String:
	var row: Variant = T.get(key)
	if row == null:
		return key
	var i := idx()
	var s: String = row[i] if i >= 0 and i < row.size() else ""
	if s == "":
		s = row[1]
	return s

func tf(key: String, arg: Variant) -> String:
	return t(key) % arg

func missing() -> Array:
	var out := []
	for k in T:
		var row: Array = T[k]
		if row.size() != LANGS.size():
			out.append(k)
	return out
