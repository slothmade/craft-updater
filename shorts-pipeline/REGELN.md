# Was wir dürfen und was nicht

Stand: Dezember 2026. Das ist eine Zusammenfassung, keine Rechtsberatung. Bei
Unsicherheit eine Anwältin oder einen Anwalt fragen.

## 1. KI kennzeichnen (Pflicht)

| Wo | Regel | Wie die Pipeline das umsetzt |
|---|---|---|
| **EU AI Act, Art. 50** (seit 2. Aug. 2026) | Wer beruflich KI-Inhalte veröffentlicht, die echt wirken könnten (Deepfakes), muss sie kennzeichnen. Bei Videos am Anfang und in angemessenen Abständen. | Hinweis „KI-generiert · Stimme & Grafik“ die **ganze Zeit** oben im Bild, dazu ein Satz in der Beschreibung. |
| **YouTube** | Realistisch wirkende, veränderte oder synthetische Inhalte müssen beim Upload offengelegt werden. | Beim Upload wird `containsSyntheticMedia = true` gesetzt. |
| **TikTok** | Realistische KI-Bilder, -Stimmen oder -Videos müssen mit dem Schalter „AI-generated“ gekennzeichnet werden. TikTok kennzeichnet auch selbst, und dieses Label kann man nicht entfernen. | Beim Posten immer den Schalter setzen. |

## 2. Monetarisierung: kein Einheitsbrei

- YouTube monetarisiert seit Juli 2026 keine **„Generic or Repetitive Content“**:
  massenhaft gleich gebaute, austauschbare Videos ohne eigenen Mehrwert.
- KI als Werkzeug ist **erlaubt**, wenn das Video echten, eigenen Mehrwert hat.
- Ausdrücklich **verboten**: KI-Figuren, die sich als Experten für **Gesundheit,
  Recht, Finanzen oder Politik** ausgeben.
- TikTok sucht seit Juli 2026 gezielt nach KI-Spam-Accounts zu **Politik,
  Finanzen und Medizin**.

**Unsere Konsequenzen:**
- Diese Themen sind in `config.json` gesperrt. Die Pipeline lehnt solche Skripte ab.
- Jedes Video beantwortet **eine konkrete Frage**, mit überprüften Fakten.
- Mindestens 2 Quellen pro Video, verlinkt in der Beschreibung.
- Jede Aussage steht in `fact_check` mit ihrer Quelle. Ohne diesen Nachweis wird nichts gerendert.
- Höchstens **1 Upload pro Tag** (einstellbar). Qualität geht vor Menge.
- Gleiches Design, aber jedes Mal ein anderes Thema und eigene Grafiken.

## 2b. Besondere Regeln für Geschichte

- **Keine realistischen Bilder echter historischer Personen.** Sie nennen ist okay,
  aber nicht „nachbauen“. Ein realistisches KI-Bild einer echten Person wäre ein
  Deepfake mit Kennzeichnungspflicht. Unser Cartoon-Stil vermeidet das ganz.
- **Legenden als Legenden kennzeichnen.** Viele „Fakten“ zur Herkunft von Dingen
  sind Mythen. Bei unklarer Quellenlage sagen wir das im Video.
- **Gesperrte Themen:** Krieg, NS-Zeit, Völkermord, Terror, Sklaverei. Hier ist das
  Risiko für Fehler, eingeschränkte Monetarisierung und Missbrauch zu hoch.

## 3. Urheberrecht

- **Musik:** keine fremde Musik. GEMA-pflichtige Songs führen zu Sperren.
  Wenn Musik, dann nur aus der YouTube-Audio-Mediathek oder mit klarer Lizenz.
- **Bilder und Videos:** Die Pipeline zeichnet alle Grafiken selbst, es gibt also
  keine fremden Bildrechte. Keine Logos, Marken oder echten Personen.
- **Stimme:** Nur Stimmen mit kommerzieller Lizenz.
  - *Kerstin* (Piper, lokal): Datensatz unter CC0, frei nutzbar.
  - *ElevenLabs:* erst ab dem bezahlten Starter-Plan (ca. 5–6 $/Monat) kommerziell
    nutzbar. Die kostenlose Version darf **nicht** kommerziell genutzt werden.
  - **Niemals** die Stimme einer echten Person klonen.

## 4. Impressum (Deutschland)

- Sobald der Kanal **geschäftlich** ist (Werbeeinnahmen, Affiliate-Links,
  Kooperationen), braucht er ein Impressum nach **§ 5 DDG**. Ein Verstoß kann bis
  zu 50.000 € Bußgeld kosten.
- YouTube: Impressum in der Kanalinfo oder als Link dorthin. TikTok: Link in der Bio.
- Erweiterte Pflichten für audiovisuelle Angebote gelten erst ab 500 Abonnenten
  bzw. 500.000 Abrufen. Die genauen Schwellen vor der Monetarisierung prüfen.

## 5. Plattform-Technik

- **YouTube:** offizielle Upload-API, funktioniert sofort. Neue Projekte laden
  zunächst nur **privat** hoch, bis Google das API-Projekt geprüft hat. Danach ist
  öffentlich oder geplant möglich.
- **TikTok:** Ohne Audit durch TikTok gehen alle API-Uploads nur **privat** raus.
  Erlaubt sind dann höchstens 5 Nutzer pro Tag, und der Account muss privat sein.
  Der Audit verlangt eine Vorschau vor dem Posten. Bis dahin auf TikTok manuell hochladen.
- **Instagram Reels:** nur über die Graph API mit Business- oder Creator-Account.
  Noch nicht eingebaut.

## Quellen

- EU-Kommission, Transparenzregeln: https://digital-strategy.ec.europa.eu/de/factpages/quick-facts-transparency-rules-ai-systems
- LTO, Kennzeichnungspflicht: https://www.lto.de/recht/kanzleien-unternehmen/k/transparenz-kennzeichungspflicht-fuer-ki-inhalte
- YouTube, Offenlegung synthetischer Inhalte: https://support.google.com/youtube/answer/14328491
- TechCrunch, YouTube-Richtlinien Juli 2026: https://techcrunch.com/2026/07/20/youtube-clarifies-policies-around-ai-slop-and-upsetting-videos/
- Tubefilter, Monetarisierungs-Update: https://www.tubefilter.com/2026/07/13/youtube-inauthentic-content-monetization-policy-update/
- TikTok, KI-Inhalte: https://support.tiktok.com/en/using-tiktok/creating-videos/ai-generated-content
- TikTok, Content Posting API: https://developers.tiktok.com/doc/content-posting-api-get-started
- TikTok-Spam-Erkennung: https://searchenginejournal.com/tiktok-targets-ai-generated-spam-accounts-in-high-risk-topics/582256
- e-recht24, YouTube-Impressum: https://www.e-recht24.de/impressum/13093-youtube-impressum.html
- Händlerbund, Impressum für Influencer: https://www.haendlerbund.de/de/leistungen/rechtssicherheit/agb-service/impressum/impressum-influencer
- ElevenLabs-Preise und Lizenz: https://bigvu.tv/blog/elevenlabs-pricing-2026-plans-credits-commercial-rights-api-costs/
