# Shorts-Pipeline „Warum eigentlich so?“

Erstellt automatisch kurze Erklärvideos (9:16, unter 60 s) über Normen und Maße
des Alltags: recherchiert, mit Quellen, mit KI-Stimme und selbst gezeichneten Grafiken.

```
Thema wählen → recherchieren → Skript (mit Quellen) → Regel-Check
  → Stimme → Grafiken → Video → DU gibst frei → Upload → Zahlen → beste Serien bekommen mehr Folgen
```

## Dateien

| Datei | Inhalt |
|---|---|
| `REGELN.md` | Was wir dürfen und was nicht (KI-Kennzeichnung, Urheberrecht, Impressum) |
| `NISCHEN.md` | Nischen-Ideen und warum genau diese |
| `AGENT_PROMPT.md` | Auftrag für den täglichen Claude-Agenten |
| `config.json` | Kanal, Design, Stimme, gesperrte Themen, Upload-Einstellungen |
| `topics.json` | Themen-Serien mit Bewertung |
| `scripts/*.json` | Skripte (Text, Grafiken, Quellen, Faktencheck) |
| `output/<id>/` | `video.mp4`, `preview.png`, `metadata.json`, `REVIEW.md`, `status.json` |

## Befehle

```bash
./setup.sh                                    # einmalig
python3 make_short.py build scripts/din-a4.json
python3 make_short.py list                    # Status aller Videos
python3 make_short.py approve din-a4          # du gibst frei
python3 make_short.py upload                  # lädt nur Freigegebenes hoch (max. 1/Tag)
python3 make_short.py stats                   # Aufrufe holen, Serien bewerten
python3 make_short.py next                    # nächstes Thema
```

## Was noch fehlt (braucht dich)

### 1. Einzigartige Stimme (empfohlen)
Die lokale Stimme *Kerstin* ist frei nutzbar und kaum verbreitet, klingt aber
noch etwas blechern (16 kHz). Für echte Qualität:
1. ElevenLabs-Konto, **Starter-Plan** (wegen der kommerziellen Lizenz).
2. Unter **Voice Design** eine neue Stimme per Beschreibung erzeugen, zum Beispiel:
   *„Ruhige, warme Frauenstimme, Mitte 40, leicht rauchig, sachlich wie eine
   Museumsführerin, deutsches Hochdeutsch.“* Diese Stimme existiert dann nur für dich.
3. In `config.json`: `"provider": "elevenlabs"` und die `elevenlabs_voice_id` eintragen.
   Den API-Schlüssel gibt Claude über das sichere Formular ein, nicht im Chat.

### 2. YouTube-Upload
1. Google Cloud: Projekt anlegen, **YouTube Data API v3** aktivieren,
   OAuth-Client (Desktop) erstellen.
2. Einmal mit deinem Kanal anmelden und einen Refresh-Token erzeugen.
   Claude führt dich durch die Schritte.
3. `YT_CLIENT_ID`, `YT_CLIENT_SECRET` und `YT_REFRESH_TOKEN` als Umgebungsvariablen setzen.
4. In `config.json`: `upload.youtube.enabled = true`.

Hinweis: Uploads über ein ungeprüftes API-Projekt bleiben **privat**, bis Google
das Projekt freigibt. Du kannst sie in YouTube Studio manuell auf öffentlich stellen.

### 3. Impressum
Spätestens wenn Geld fließt, siehe `REGELN.md` Abschnitt 4.
