# Einspeisewacht – Projektkontext für Claude

Home-Assistant-Custom-Integration (HACS), Domain `einspeisewacht`. Berechnet für PV-Anlagen mit fester Einspeisevergütung, wie viel Einspeisung wegen negativer Day-Ahead-Preise unvergütet bleibt (§ 51 EEG), den Erlös, den entgangenen Erlös und die Nachholung (§ 51a EEG). Schwesterprojekt von Streckenwacht (`../streckenwacht`), Eilwacht (`../eilwacht`), Tarifwacht (`../tarifwacht`), Wärmewacht (`../waermewacht`) und Speicherwacht (`../speicherwacht`) – deren Muster übernehmen, wo es passt.

## Dokumentation

- **`docs/ENTWICKLUNG.md`** – Umfang, Rechtsregeln mit Quellen, verifizierte Eigenheiten der Datenquellen, Entscheidungen, offene Fragen. Vor größeren Arbeiten lesen.
- **`CHANGELOG.md`** – Versionsgeschichte und was auf `dev` unveröffentlicht liegt (Abschnitt „Unveröffentlicht“). Hier stehen keine Statusberichte.
- **`NOTES.md`** (lokal, nicht im Repo) – Arbeitsstand, offene Punkte, Beobachtungen. Nach jeder Sitzung fortschreiben. Interna (Zahlen, Einschätzungen, Werte der Testanlage) gehören nur dorthin – das Repo ist öffentlich.
- **`docs/BRAND.md`** – Farben, Schrift, Bilddateien, Regenerierung. Brand-Bilder nicht verändern oder neu erzeugen, außer auf ausdrücklichen Wunsch.
- Konzept (Claude Docs): https://claude.ai/artifact/DLtTLdGpmePqYRZ1BT1GB7 – Stand 2026-10-22, bei Widersprüchen gilt `docs/ENTWICKLUNG.md`.

## Verbindliche Entscheidungen

- **Liest vorhandene Entitäten** (Einspeisezähler, Preissensor), keine `requirements`. Erscheint als Integration (`integration_type: service`), nicht als Helfer (Entscheidung 2026-10-26).
- **Einziger HTTP-Abruf: SMARD.de, nur als Opt-in** (Entscheidung 2026-10-26), um negative Viertelstunden vor der Einrichtung für die Nachholung nachzuzählen – und (Entscheidung 2026-10-29) als Ersatz für Preise, die der Preissensor länger als eine Stunde schuldig bleibt (höchstens ein Abruf je Stunde; der Hinweis „kein Preis“ richtet sich weiter nach dem Sensor). User-Agent `Einspeisewacht/<version> (+https://github.com/einspeisewacht/integration)`, Quellenangabe „Bundesnetzagentur | SMARD.de“ (CC BY 4.0). Ein SMARD-Fehler darf nie Setup oder Buchung blockieren. Die Schnittstelle (`/app/chart_data/…`) ist nicht offiziell dokumentiert.
- Nur UI-Config-Flow, kein YAML. Ein Config-Entry je Anlage und Zähler.
- **Buchungskern ohne HA-Importe** und wiederverwendbar für einen späteren Tarifvergleich (Bezug fest vs. dynamisch): Viertelstunden-Delta des Zählers × Preis dieser Viertelstunde, dauerhaft gespeichert. Einspeisung und Bezug unterscheiden sich nur in der Bewertungsregel.
- **Rechtsregeln als austauschbare Bausteine** je Inbetriebnahme-Zeitraum, jede mit Paragraphen-Verweis im Code. „Negativ“ heißt `< 0`; exakt 0 ist vergütet.
- Intern UTC, Raster 15 Minuten (Umstellungstage: 92 bzw. 100 Viertelstunden).
- Greift eine Regel rechtlich noch nicht (z. B. kein iMSys), bleibt „unvergütet“ bei 0; ein Schattenwert zeigt, was entgangen wäre.
- Lizenz MIT. Repo: `github.com/einspeisewacht/integration` (öffentlich seit 2026-10-26). `codeowners`: `@n42net`.

## Arbeitsregeln

1. **Formate nie raten.** Die Dateien in `tests/fixtures/` sind die Wahrheit über Formate der Preissensoren und von SMARD.de (Herkunft in `tests/fixtures/_index.json`). Neue Preisquellen erst mit echtem Fixture.
2. **Rechtsregeln nie aus dem Gedächtnis.** Jede Regel mit Fundstelle (§, Absatz, Satz) aus dem Gesetzestext in `docs/ENTWICKLUNG.md` belegen; Abweichungen von Sekundärquellen dort vermerken.
3. **Keine personenbezogenen Daten ins Repo:** keine Zählerstände, Verläufe oder Anlagendaten des Nutzers. Preis-Fixtures (Marktdaten, SMARD.de, CC BY 4.0) sind erlaubt; Rohdaten nur in `raw/`.
4. Entwickelt wird gegen eine produktive Home-Assistant-Instanz. Logik (Buchung, Regeln, Preisquellen, Nachholung) erst als reines Python ohne HA-Importe testen. Ein Fehler (Preis fehlt, Zähler unavailable) darf nie die Integration oder HA blockieren und nie still falsch buchen.
5. Code, Kommentare, Entity-IDs auf Englisch; UI-Texte über `strings.json` + `translations/de.json` und `en.json`. Doku auf Deutsch.
6. Tests gegen Fixtures. HA-Tests (`tests/ha/`, `pytest-homeassistant-custom-component`) nur in GitHub Actions.
7. **Branches:** Entwickelt wird auf `dev`; `main` erhält nur freigegebene Stände (Ablauf unter „Release“), weil die HACS-Installationen daran hängen. Ein Ruleset erzwingt grüne CI (`test`, `hassfest`, `compat`) für `main`. Kein Force-Push, Tags `v*` sind unveränderlich.
8. **Werkzeuge:** `uv run pytest`, `uv run ruff check .`, `uv run ruff format .`. `homeassistant` (dev) und `pytest-homeassistant-custom-component` (ha-tests) immer gemeinsam anheben. Rechnerspezifisches und die Testanlage stehen in `CLAUDE.local.md`.

## Release

Gleicher Ablauf in allen Schwesterprojekten (Eilwacht, Einspeisewacht, Speicherwacht, Streckenwacht, Tarifwacht, Wärmewacht). Neue Erkenntnisse zum Ablauf hier eintragen und für die Schwestern melden.

**Versionsnummer** (seit 2026-11-13, Andys Ja, gleich in allen sechs Wachten): die zweite Ziffer (0.x.0) bei neuen Sensoren, Blueprints oder Funktionen und bei allem mit „Bitte prüfen“; die dritte (0.x.y) nur bei Fehlerbehebungen und geänderten Texten. Nach Vorabversionen gilt zusätzlich Schritt 6.

**Version 1.0** (seit 2026-11-13, Andys Ja, gleich in allen sechs Wachten): 1.0.0 erst, wenn (1) ein paar Wochen kein Eintrag „Bitte prüfen“, keine umgezogenen Attribute und keine geänderte Bedeutung von Werten kamen, (2) der Kern fertig ist und die wichtigen Vorlagen bzw. Quellen von echten Nutzern bestätigt sind, (3) keine Fehlerberichte offen sind und die CI dauerhaft grün ist. Ab 1.0 bekommt alles, was bestehende Automationen, Dashboards oder Einstellungen bricht, eine neue erste Ziffer (2.0.0) und einen Eintrag „Bitte prüfen“. Stand 13.11.: erster Kandidat Streckenwacht (nach 0.10.0 und 2–3 Wochen ohne Fehler), Einspeisewacht zusammen mit dem EEG-2027-Update, Wärmewacht frühestens nach dem Winter.

**Texte vor dem Release** (seit 2026-11-16, Andys Ja, gleich in allen sechs Wachten; Anlass: englische READMEs und Sammeltexte waren mehrere Releases hinterher): Für jeden Eintrag unter „Neu“ und jedes „Geändert“, das Verhalten beschreibt, prüfen – und in der Release-Meldung an Andy in einer Zeile nennen, z. B. „Texte: Funktionsliste ✓, Übersicht ✓, Demo nicht nötig“:

- **README:** Funktionsliste („Was … kann“), bei Großem auch die Einleitung, in `README.md` und (falls vorhanden) `README.en.md`. Den Gleichlauf der Sprachen prüft `tests/test_readme_sync.py` (Abschnitte, Tabellen, Listen, Absätze, Code, Links, Länge; Ausnahmen in `tests/readme_sync_allow.json`); ob der Inhalt stimmt, nur der Mensch.
- **Mehrfach genannte Angaben** überall gleich, z. B. erprobte Quellen bzw. Vorlagen (Hinweis oben, Funktionsliste, Tabelle; bei Wärmewacht prüft das `tests/test_readme_templates.py`).
- **GitHub-Beschreibung** (= Zusammenfassung im Marketplace): `gh repo view <org>/integration --json description`, zweisprachig mit „ · “, höchstens 350 Zeichen. Ändern nur nach Andys Ja.
- **Übersichtsseite** `n42net.github.io/home-assistant/`: Steckbrief in `home-assistant/index.html` und `home-assistant/en.js`. Push veröffentlicht sofort, nur nach Andys Ja.
- **Demo:** Baut sie das nach (`docs/ENTWICKLUNG.md`, Absatz „Demo“)? Sonst mitziehen oder bewusst weglassen und das in der Meldung sagen.

1. Version in `manifest.json`, `const.py` und `pyproject.toml` anheben, `uv lock`; `tests/test_manifest.py` prüft die Gleichheit. „Unveröffentlicht“ in `CHANGELOG.md` zur Version machen und die Release-Notes als `docs/release-notes/vX.md` anlegen (Form unter „Release-Notes“; `tests/test_release_notes.py` prüft sie und vergleicht den deutschen Teil wörtlich mit dem `CHANGELOG.md`). Danach `uv run tools/make_demo.py` laufen lassen und geänderte Dateien unter `docs/demo/` in den Versions-Commit nehmen: Die Demo zeigt die Version und rechnet mit dem Code der Integration, Pages baut nur `main` (Eilwacht 0.3.2 zeigte so noch 0.3.1). **Nach Betas `0.x.0bN` nie `0.x.0` veröffentlichen, sondern `0.x.1`:** GitHub listet `0.1.0b11` vor `0.1.0`, HACS nimmt den ersten Eintrag und bietet die Endversion nicht an (erlebt 2026-10-27, behoben mit 0.1.1).
2. `dev` pushen und auf den CI-Lauf **genau dieses Commits** warten (`gh run list --commit <sha>` mit vollem SHA aus `git rev-parse HEAD`, ein Kurz-SHA findet nichts): Push-CI startet manchmal Minuten verspätet, ein älterer grüner Lauf täuscht.
3. `main` vorspulen mit `git push origin dev:main` – **ohne Branch-Wechsel** im Arbeitsverzeichnis (auf dem Netzlaufwerk hat `git switch` schon Dateien verloren, ein Release entstand so auf altem Stand). Danach prüfen, dass `origin/main` auf dem Versions-Commit steht.
4. **Tag pushen, den Rest macht der Bot** (seit 2026-12-14): `git tag vX origin/main && git push origin vX`. Der Workflow „Release“ (`.github/workflows/release-asset.yml`) prüft Tag gegen `manifest.json`, ob der Commit auf `main` liegt und ob es die Notes-Datei gibt, baut die ZIP und legt das Release mit `GITHUB_TOKEN` an: Verfasser ist `github-actions[bot]`, nicht n42net. **Warum:** Bei der Sperre von n42net (20.11.2026) blendete GitHub alle Releases aus, die das Konto angelegt hatte, und HACS bot keine Updates mehr an. Der Workflow setzt Titel = Tag (sonst zeigt HACS „v0.3.0 - 0.3.0“, `update.py` Z. 115–117, geprüft 13.11.) und legt immer ein **reguläres** Release mit `--latest` an, auch für Betas, nie eine Vorabversion: Sonst nimmt HACS den letzten Commit und sucht dort vergeblich die ZIP. Blockiert der Auto-Modus den Tag-Push: Befehl nennen, der Inhaber führt ihn aus – nie umgehen.
5. Workflow „Release“ prüfen (`gh run list --workflow release-asset.yml -L 1`): Das Release muss da sein, `einspeisewacht.zip` daran hängen, Verfasser der Bot (`gh api repos/einspeisewacht/integration/releases/tags/vX --jq .author.login`). Bricht er ab: Tags sind unveränderlich, also passt das Tag nicht zu `manifest.json`, die nächste Version nehmen; fehlt nur die Notes-Datei, sie auf `dev` nachtragen, nach `main` vorspulen und den Workflow per Hand mit dem Tag starten (er liest die Notes dann von `main`). Per Hand gestartet ersetzt er bei einem bestehenden Release nur die ZIP. **Rückfall**, wenn der Workflow gar nicht geht: `gh release create vX --verify-tag --latest --title vX --notes-file docs/release-notes/vX.md` (Verfasser dann n42net), danach den Workflow per Hand für die ZIP. Ohne ZIP scheitern HACS-Installationen.
6. Prüfen, dass HACS die neue Version sieht: `gh api repos/einspeisewacht/integration/releases --jq '.[0].tag_name'` muss das neue Tag sein – HACS nimmt den **ersten** Eintrag dieser Liste, nicht „Latest“. GitHub sortiert sie offenbar nach der Basisversion; innerhalb derselben Basis (`0.1.0b1` … `0.1.0b10`, `0.1.0`) ist die Reihenfolge willkürlich (Tarifwacht 2026-10-27: b10 und 0.1.0 landeten hinter b6, HACS bot keine von beiden an). **Regel:** Nach Vorabversionen die nächste Version mit **höherer Basis** veröffentlichen (`0.1.1` statt `0.1.0` nach `0.1.0b…`), und Vorabnummern zweistellig gar nicht erst erreichen.
7. Bricht eine Sitzung mitten im Release ab: erst den Stand prüfen (`git log origin/dev origin/main`, CI des Commits, `gh release list`), dann weitermachen.

### Release-Notes (seit 2026-11-11, Anlass Wärmewacht-Issue #5)

HACS zeigt den Release-Text in der Update-Entität von HA. Deshalb **Englisch zuerst, Deutsch darunter** (gleich in allen sechs Wachten):

- Erste Zeile `*(German version below · Deutsche Fassung weiter unten)*`, dann `## English` mit der englischen Fassung, dann `## Deutsch` mit dem Abschnitt aus dem `CHANGELOG.md` wörtlich. **Kein eigenes `---`:** HACS hängt die Texte aller Releases zwischen installierter und neuester Version aneinander (höchstens fünf, Einstellung `release_limit`), je mit `# vX` davor und `---` danach (`update.py`, `async_release_notes`, geprüft 11.11.). Deshalb zählen auch die Texte der letzten fünf Releases, nicht nur der neueste.
- Gruppen, nur wenn belegt, in dieser Reihenfolge: **Action needed / Bitte prüfen** (Breaking Changes, alles, was man nach dem Update selbst tun muss), **New / Neu**, **Fixed / Behoben**, **Changed / Geändert**. Das `CHANGELOG.md` hat dieselben Gruppen als `###`.
- Jeder Eintrag: fette Überschrift, dann ein bis drei Sätze (was ändert sich, wen betrifft es, was ist zu tun). Hintergrund (Rechenweg, Quellen, Messwerte) gehört in README oder `docs/ENTWICKLUNG.md`, im Eintrag höchstens ein Link.
- Statt „Anlass: …“ am Ende des Eintrags „(thanks to … / danke an …)“. GitHub-Nutzer mit `@login` (GitHub benachrichtigt sie und zeigt sie als Beitragende am Release), Forum-Nutzer mit ihrem öffentlichen Namen und dem Forum, z. B. „(thanks to suedschwede, simon42 forum)“. Eigene Prüfung: nichts dazuschreiben.
- Im englischen Teil die Begriffe aus `translations/en.json` verwenden, keine eigene Übersetzung von Feldnamen.

„Unveränderliche Releases“ bleibt in GitHub aus, damit der Workflow die ZIP eines bestehenden Release ersetzen kann (Reparatur, Nachreichen); die Tags `v*` schützt das Ruleset.

## Fallstricke (dauerhaft)

- **HA-Tests mit Blueprints und Templates** (gefunden 2026-11-13 beim Release der Blueprints, gleich in allen sechs Wachten): (1) Wer in einem lokalen Test eine eigene `HomeAssistant`-Instanz baut und die Zeitzone setzt, setzt sie danach mit `dt_util.set_default_time_zone(datetime.UTC)` zurück – das Test-Plugin prüft nach jedem Test `DEFAULT_TIME_ZONE is datetime.UTC`, sonst scheitern die folgenden Tests in der CI (lokal ohne Plugin unsichtbar). (2) Automationen mit Zeit-Trigger lassen einen Timer stehen: Test mit `@pytest.mark.parametrize("expected_lingering_timers", [True])` markieren. (3) `homeassistant.helpers.template.extensions.*` gibt es in HA 2026.3 (Job `compat`) noch nicht: solche Importe in Tests absichern und die betroffenen Tests dort überspringen. (4) `integration_entities(<domain>)` findet nur geladene Entitäten (`entity_sources`), keine bloßen Registry-Einträge: in HA-Tests die Integration wirklich einrichten oder `entity_sources` füllen. (5) Optionales Handy in Blueprints nie über die Geräteaktion `domain: mobile_app` (ein leeres Gerät macht die Automation ungültig), sondern `notify.mobile_app_<Gerätename|slugify>` nur mit gewähltem Gerät; `device_attr(None, …)` wirft, `device_name(…)` nicht.
- **Zeitrechnung nur in UTC**, auch in Tests und Hilfsfunktionen: Schritte in Ortszeit verlieren oder verdoppeln am Umstellungstag Viertelstunden (zweimal passiert: Bericht und Test-Helfer).
- **HA-Tests mit Recorder:** `auto_enable_custom_integrations` im Testmodul überschreiben und `recorder_mock` vor `enable_custom_integrations` anfordern (siehe `tests/ha/test_statistics_import.py`), sonst Fixture-Reihenfolgefehler.
- **Schreiblast:** `Store.async_delay_save` verschiebt den Termin bei jeder Änderung – für häufig geänderte Daten eigene Intervalle (siehe `docs/ENTWICKLUNG.md`, Speichern in zwei Dateien). Jede Änderung von Zustand oder Attribut einer Entität ist eine Recorder-Zeile: Zählerablesungen erreichen die Entitäten höchstens alle 5 Minuten (`NOTIFY_INTERVAL`), nie bei jeder Ablesung. Schätzungen zur Schreiblast messen, nicht hochrechnen.
- **Screenshots und Forentexte:** keine echten Werte der Testanlage in Repo-Bildern. Forenentwürfe liegen in `raw/forum/`; posten macht der Inhaber selbst.
