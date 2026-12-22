<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/einspeisewacht/integration/main/assets/github/readme-header-dark@2x.png">
  <img alt="Einspeisewacht – Jede Viertelstunde im Blick." src="https://raw.githubusercontent.com/einspeisewacht/integration/main/assets/github/readme-header-light@2x.png" width="640">
</picture>

[![HACS Default](https://img.shields.io/badge/HACS-Default-005B8C.svg)](https://hacs.xyz/)
[![Release](https://img.shields.io/github/v/release/einspeisewacht/integration?color=008351)](https://github.com/einspeisewacht/integration/releases)
[![CI](https://github.com/einspeisewacht/integration/actions/workflows/ci.yml/badge.svg)](https://github.com/einspeisewacht/integration/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-F5A623.svg)](LICENSE)
[![Demo](https://img.shields.io/badge/Demo-erfundene_Daten-F5A623.svg)](https://einspeisewacht.github.io/integration/?lang=de)

🇩🇪 **Deutsch** · 🇬🇧 [English](https://github.com/einspeisewacht/integration/blob/main/README.en.md)

> ℹ️ **EEG 2027:** Bundestag und Bundesrat haben die Novelle im Dezember 2026 beschlossen. Für bestehende Anlagen ändert sich nichts, neue Anlagen ab 2027 verlieren die Vergütung wie bisher in jeder Viertelstunde mit negativem Preis. Ob sich der freiwillige Wechsel nach § 102 für deine ältere Anlage lohnt, zeigt der [Bericht](#lohnt-sich-der-wechsel-nach--102). Ein Teil der neuen Regeln, darunter § 102, gilt erst, wenn die EU-Kommission zugestimmt hat.

**Wie viel deiner PV-Einspeisung wird wegen negativer Strompreise nicht vergütet?** Seit dem Solarspitzengesetz verlieren neue PV-Anlagen die Einspeisevergütung in jeder Viertelstunde mit negativem Börsenpreis. Einspeisewacht rechnet das in Home Assistant für dich mit: Viertelstunde für Viertelstunde, mit dem Preis genau dieser Viertelstunde – und zeigt, was dich das kostet und wie viel Förderzeit dafür am Ende angehängt wird.

**Ausprobieren ohne Installation:** Die [Demo](https://einspeisewacht.github.io/integration/?lang=de) zeigt die Karte, Kalender, Hinweis am Vortag, Gerät und Bericht für eine Anlage mit und eine ohne Smart-Meter-Gateway – mit erfundenen Erträgen und Preisen, aber gerechnet vom Code der Integration.

> **Keine Rechts- oder Abrechnungsberatung.** Die Werte sind eine Orientierung. Maßgeblich ist die Abrechnung deines Netzbetreibers – er rechnet mit den Messwerten seines Zählers, Home Assistant meist mit Wechselrichter- oder Lesekopfwerten.

Die Oberfläche gibt es auf Deutsch und Englisch; sie folgt der Sprache deines Home Assistant.

## Inhalt

- [Was Einspeisewacht kann](#was-einspeisewacht-kann) · [Welche Regel gilt](#welche-regel-gilt--51-eeg) · [Was Einspeisewacht nicht kann](#was-einspeisewacht-nicht-kann)
- **Loslegen:** [Voraussetzungen](#voraussetzungen) · [Installation](#installation) · [Einrichtung](#einrichtung)
- **Nutzen:** [Entitäten](#entitäten) · [Karte](#karte) · [Bericht für einen Zeitraum](#bericht-für-einen-zeitraum) · [Statistik nachtragen](#statistik-nachtragen) · [Statistik neu berechnen](#statistik-neu-berechnen)
- **[Was du damit bauen kannst](#was-du-damit-bauen-kannst):** [Karte mit Bordmitteln](#dashboard-karte-mit-tages--und-jahreswerten) · [Blueprints](#fertige-blueprints) · [Hinweis am Vortag](#hinweis-am-vortag) · [Speicher laden](#speicher-laden-solange-es-keine-vergütung-gibt-als-eigene-automation)
- **Mehr:** [Datenschutz](#datenschutz) · [Fehlerbehebung](#fehlerbehebung) · [Entfernen](#entfernen) · [Fehler melden](#fehler-melden) · [Weitere Wachten](#weitere-wachten) · [Lizenz und Quellen](#lizenz-und-quellen)

## Was Einspeisewacht kann

- **Einspeisung vergütet / unvergütet** (kWh) und **Erlös / entgangener Erlös** (€) – mit Langzeitstatistik, also auch für Tag, Monat und Jahr.
- **Viertelstunden ohne Vergütung** im laufenden Jahr und die daraus folgende **Nachholung** nach § 51a EEG: Volllast-Viertelstunden und das Datum, bis zu dem deine Vergütung dann läuft.
- **Vergütung aktiv**: Binärsensor für Automationen – Speicher laden, Wallbox, Abregeln.
- **Zwei Blueprints:** am Vortag eine Nachricht aufs Handy, wann es morgen keine Vergütung gibt, und eigene Aktionen, sobald die Vergütung entfällt oder wieder gezahlt wird ([mehr](#fertige-blueprints)).
- **Eigene Dashboard-Karte** mit Vergütung jetzt, Zeitfenstern heute und morgen, dem Jahr und den letzten zwölf Monaten, ohne Zusatzkarten aus dem Marketplace.
- **Kalender „Negative Preise“** mit den Zeitfenstern ohne Vergütung – heute und, sobald die Day-Ahead-Prognose da ist (meist ab etwa 13 Uhr), morgen.
- **Aktion „Bericht“** für einen frei wählbaren Zeitraum, je Monat aufgeschlüsselt – auch für die Zeit vor der Einrichtung, soweit die Statistik deines Zählers zurückreicht.
- **Lohnt sich der Wechsel nach § 102?** Für Anlagen von vor dem 25.02.2025 rechnet der Bericht mit deiner eigenen Einspeisung aus, was der freiwillige, unwiderrufliche Wechsel in die Viertelstunden-Regel gebracht hätte ([mehr](#lohnt-sich-der-wechsel-nach--102)).
- Leitet die **geltende Regel** aus Inbetriebnahme, Leistung und Smart Meter ab – mit manueller Übersteuerung, falls dein Netzbetreiber anders abrechnet.
- **Genau an den Viertelstundengrenzen:** Jedes Zählerdelta wird zeitanteilig auf die Viertelstunden verteilt, jede mit ihrem eigenen Preis. Ein Preis von genau 0 gilt nicht als negativ.
- **Robust:** erkennt Zähler-Resets und unplausible Sprünge und bucht sie nicht; der Stand übersteht Neustarts; die Zeitumstellung (92 bzw. 100 Viertelstunden) ist berücksichtigt.

<img src="https://raw.githubusercontent.com/einspeisewacht/integration/main/assets/screenshots/geraet.png" alt="Geräteseite einer Anlage mit allen Sensoren" width="720">

## Welche Regel gilt (§ 51 EEG)

| Inbetriebnahme | Installierte Leistung | Keine Vergütung, wenn … |
|---|---|---|
| ab 25.02.2025 | ab 100 kW | jede Viertelstunde mit negativem Day-Ahead-Preis |
| ab 25.02.2025 | 2 bis unter 100 kW | wie oben, aber erst ab dem 1. Januar des Jahres **nach** dem Einbau eines intelligenten Messsystems (iMSys) |
| ab 25.02.2025 | unter 2 kW | nicht betroffen |
| 2016 bis 24.02.2025 | ab 400 bzw. 500 kW | zusammenhängend negative Stunden – nicht umgesetzt (siehe unten) |
| sonst | | nicht betroffen |

Ein iMSys ist ein Smart Meter **Gateway** des Messstellenbetreibers; ein digitaler Zähler ohne Gateway zählt nicht. Greift die Regel für deine Anlage noch nicht, legt Einspeisewacht zusätzliche Sensoren an, die zeigen, was dann entgangen wäre.

**Feste Einspeisevergütung gibt es nur bis 100 kW** (§ 21 EEG). Größere Anlagen vermarkten direkt; bei negativen Preisen entfällt dort die Marktprämie, nicht ein fester Satz. Einspeisewacht zählt für sie Energie und Viertelstunden richtig, Erlös und entgangener Erlös sind dann nur ein grober Anhaltspunkt. Die Stunden-Regeln älterer Großanlagen betreffen deshalb nie eine Anlage mit fester Vergütung und sind nicht umgesetzt.

Ältere Anlagen können ab 2027 freiwillig in die Viertelstunden-Regel wechseln und bekommen dafür 0,6 ct/kWh mehr – ob sich das für dich lohnt, zeigt der [Bericht](#lohnt-sich-der-wechsel-nach--102).

Fundstellen und Details: [docs/ENTWICKLUNG.md](docs/ENTWICKLUNG.md), Abschnitt 2.

## Voraussetzungen

- Home Assistant 2026.3 oder neuer.
- Ein **Einspeisezähler**: fortlaufender Energiesensor (Wh, kWh oder MWh, `state_class` `total` oder `total_increasing`) – am besten der Zähler am Netzanschlusspunkt, z. B. ein Smart Meter des Wechselrichterherstellers.
- Ein **Preissensor** mit Day-Ahead-Prognose je Viertelstunde, z. B. aus der Integration [EPEX Spot](https://github.com/mampfes/ha_epex_spot) (Quelle SMARD.de, Markt DE-LU). Getestet ist das Attribut `data` von EPEX Spot. Ohne Prognose-Attribut gilt der aktuelle Zustand als Preis der laufenden Viertelstunde – dann fehlen Preise für Zeiten, in denen Home Assistant aus war, und aktualisiert sich der Sensor erst einige Minuten nach der Viertelstundengrenze, gilt so lange noch der alte Wert. Nutzt du eine andere Preisquelle (Nord Pool, Tibber, ENTSO-E …) oder wird dein Sensor nicht vorgeschlagen? Gib gern Bescheid ([Fehler melden](#fehler-melden)), mit der Diagnose-Datei lässt sie sich einbauen.

<img src="https://raw.githubusercontent.com/einspeisewacht/integration/main/assets/screenshots/integration.png" alt="Einspeisewacht mit zwei Einträgen" width="620">

## Installation

**Mit einem Klick:** [![Im Marketplace öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=einspeisewacht&repository=integration&category=integration) → installieren, Home Assistant neu starten → [![Integration hinzufügen](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=einspeisewacht)

Oder von Hand:

1. *Einstellungen → Marketplace → Durchstöbern*, nach Einspeisewacht suchen und installieren (vor Home Assistant 2026.11: in HACS suchen und herunterladen). Home Assistant neu starten.
2. *Einstellungen → Geräte & Dienste → Integration hinzufügen → Einspeisewacht*.

## Einrichtung

Drei Schritte; was nur wenige brauchen, ist eingeklappt.

1. **Anlage:** Name, Inbetriebnahme, installierte Leistung (kWp), ob ein iMSys eingebaut ist und seit wann.
2. **Vergütung:** der Satz aus der Abrechnung deines Netzbetreibers in ct/kWh (nach Abzug der 0,4 ct). Ist im Energie-Dashboard für deinen Einspeisezähler eine feste Vergütung eingetragen (als Zahl oder über einen Zahlen-Helfer), steht sie schon im Feld. Anlagen über 10 kWp mit mehreren Sätzen öffnen „Mehrere Sätze nach Leistungsstufe“ und tragen danach den Satz je Stufe ein; Einspeisewacht bildet den Mischsatz (§ 23c EEG).
3. **Datenquellen und Regel:** oben die Regel, die sich aus deinen Angaben ergibt, ab wann sie gilt, und der Satz. Darunter Einspeisezähler und Preissensor – hast du [Tarifwacht](https://github.com/tarifwacht/integration) eingerichtet, schlägt Einspeisewacht beide von dort vor, sonst die Netzeinspeisung aus dem Energie-Dashboard und den Marktpreis von EPEX Spot (jeder Vorschlag lässt sich ändern) – und die Option **SMARD.de nutzen**: Sie zählt frühere negative Viertelstunden nach, damit die Nachholung auch die Zeit vor der Einrichtung enthält, und springt ein, wenn der Preissensor ausfällt (öffentliche Preisdaten, siehe [Datenschutz](#datenschutz)). Rechnet dein Netzbetreiber anders ab, übersteuerst du die Regel unter „Rechnet dein Netzbetreiber anders ab?“ („jede negative Viertelstunde ab …“ oder „nicht betroffen“).

<img src="https://raw.githubusercontent.com/einspeisewacht/integration/main/assets/screenshots/einrichtung_regel.png" alt="Letzter Einrichtungsschritt: Regel nach deinen Angaben, Datenquellen, SMARD.de" width="420">

Mehrere Anlagen oder Zähler: je einen Eintrag anlegen. Ändern: *Einspeisewacht → Eintrag → ⋮ → Neu konfigurieren*. Dort steht oben eine kurze Übersicht – Anlage, Satz, welche Regel heute gilt, Zähler, Preis, SMARD.de – und darunter, was fehlt und was das kostet (z. B. „Einspeisezähler nicht gefunden – bis er wieder da ist, wird nichts gebucht“).

Was eine Änderung für die Zeit davor bedeutet:

- **Vergütungssatz** (auch Staffelung, Leistung, Voll-/Teileinspeisung): gilt rückwirkend ab der Einrichtung – Erlös und entgangener Erlös werden aus den gebuchten kWh neu berechnet. Die Langzeitstatistik vergangener Stunden (Statistik-Diagramme, Werte je Tag und Monat), auch [nachgetragene](#statistik-nachtragen), behält aber den alten Satz; Home Assistant bucht den ganzen Unterschied in die Stunde der Änderung. Unter *Reparaturen* erscheint deshalb der Hinweis „Statistik mit altem Satz“ – [Statistik neu berechnen](#statistik-neu-berechnen) bringt sie auf den neuen Satz.
- **Regel** (Inbetriebnahme, Leistung, Smart-Meter-Datum, Übersteuerung): Viertelstunden ohne Vergütung, Nachholung, „Vergütung bis“ und der [Bericht](#bericht-für-einen-zeitraum) folgen sofort der neuen Regel, auch rückwirkend. Die Summen „Einspeisung vergütet/unvergütet“, „Erlös“ und „Entgangener Erlös“ behalten für die Zeit vor der Änderung aber ihre Aufteilung: Eine sinkende kWh-Summe hielte Home Assistant für einen Zählerwechsel und verfälschte die Statistik. Die Werte nach neuer Regel liefert der Bericht. Betrifft die Änderung schon gebuchte negative Viertelstunden, erscheint unter *Einstellungen → Reparaturen* der Hinweis „Summen teils nach alter Regel“ mit dem Datum der Änderung und der Zahl der betroffenen Viertelstunden. Er verschwindet, wenn die Regel zurückgeändert wird, und lässt sich sonst ignorieren.
- **Einspeisezähler:** Der neue Zähler beginnt mit eigenem Ausgangswert; die Einspeisung zwischen dem letzten Wert des alten und dem ersten Wert des neuen Zählers wird nicht gebucht.

Benennst du Einspeisezähler oder Preissensor in Home Assistant um (neue Entity-ID), zieht Einspeisewacht das selbst nach – ohne Neu konfigurieren und ohne Verlust.

## Entitäten

| Entität | Typ | Bedeutung |
|---|---|---|
| Einspeisung vergütet | kWh | Netzeinspeisung in Viertelstunden mit Vergütung, seit Einrichtung |
| Einspeisung unvergütet | kWh | Netzeinspeisung in Viertelstunden ohne Vergütung |
| Erlös | € | vergütete Einspeisung × Satz |
| Entgangener Erlös | € | unvergütete Einspeisung × Satz |
| Viertelstunden ohne Vergütung | Anzahl | im laufenden Kalenderjahr, auch ohne Einspeisung (zählt für § 51a); Attribut `years` je Jahr |
| Nachholung | Volllast-Viertelstunden | Viertelstunden × 0,5, aufgerundet; Attribut `months` mit den Verlängerungsmonaten |
| Vergütung bis | Datum | Ende der Förderung einschließlich Nachholung |
| Vergütung aktiv | vergütet/unvergütet | ob die laufende Viertelstunde vergütet wird; unbekannt ohne Preis |
| Negative Preise | Kalender | Zeitfenster mit negativem Preis |
| Regel | Diagnose | die angewandte Regel, Attribute `applies_from`, `applies_today` (greift die Regel heute – `false` z. B. vor dem 1. Januar nach dem iMSys-Einbau) und `rate_ct_per_kwh` |
| Statistik neu berechnen | Schaltfläche (Konfiguration) | rechnet die Statistik von Erlös und entgangenem Erlös mit dem aktuellen Satz neu, siehe [Statistik neu berechnen](#statistik-neu-berechnen) |
| Bericht für Fehlermeldung | Schaltfläche (Diagnose) | zeigt einen kurzen Bericht zum Kopieren in ein Issue, siehe [Fehler melden](#fehler-melden) |

Solange die Regel noch nicht greift (z. B. ohne iMSys), kommen „Unvergütet bei greifender Regel“, „Entgangener Erlös bei greifender Regel“ und „Viertelstunden ohne Vergütung bei greifender Regel“ dazu; Nachholung und „Vergütung bis“ entfallen dann.

Tages-, Monats- und Jahreswerte: Die Summen-Sensoren haben Langzeitstatistik – z. B. mit der Statistik-Karte (Zeitraum „Monat“, Statistik „Änderung“); Einspeisewacht bringt dafür eine eigene [Karte](#karte) mit. Während der Einspeisung folgen die Summen dem Zähler höchstens alle 5 Minuten und zu jeder Viertelstunde, nicht bei jeder Ablesung: Jeder neue Wert ist eine Zeile in der Datenbank.

## Karte

Einspeisewacht bringt eine eigene Karte mit, ganz ohne Zusatzkarten aus dem Marketplace: *Dashboard bearbeiten → Karte hinzufügen* und nach „Einspeisewacht“ suchen. Die Dashboard-Ressource trägt Einspeisewacht selbst ein (*Einstellungen → Dashboards → ⋮ → Ressourcen*, beim Entfernen des letzten Eintrags wieder ausgetragen; bei Ressourcen im YAML-Modus lädt Home Assistant die Karte stattdessen direkt).

<img src="https://raw.githubusercontent.com/einspeisewacht/integration/main/assets/screenshots/karte.png" alt="Karte einer Anlage: jetzt keine Vergütung, heute 9 bis 17 Uhr ohne Vergütung, im Jahr 7,45 Euro entgangen bei 116,82 Euro Erlös und 6 Prozent unvergütet, Kacheln für Viertelstunden ohne Vergütung, Nachholung und Vergütung bis, darunter Säulen der Einspeisung je Monat, vergütet grün und unvergütet magenta" width="420">

- **Jetzt:** ob die laufende Viertelstunde vergütet wird, und die Zeitfenster mit negativem Preis heute und morgen – morgen, sobald die Day-Ahead-Preise da sind (meist ab etwa 13 Uhr).
- **Jahr:** das Kalenderjahr – der entgangene Erlös groß, daneben Erlös und Anteil unvergütet, darunter Viertelstunden ohne Vergütung, [Nachholung](#welche-regel-gilt--51-eeg) und „Vergütung bis“. Greift die Regel noch nicht (ohne iMSys), zeigt die Karte, was bei greifender Regel unvergütet wäre.
- **Monate:** die Einspeisung der letzten zwölf Monate, vergütet und unvergütet gestapelt, darüber der Anteil unvergütet in Prozent. Die Monate des laufenden Jahres sind kräftig, die davor blasser.

Jahr und Monate kommen aus der Langzeitstatistik der Summen-Sensoren, also nach [Statistik nachtragen](#statistik-nachtragen) auch für die Zeit vor der Einrichtung. Die Karte fragt sie einmal beim Öffnen der Seite ab und danach höchstens stündlich. Offene Reparaturhinweise der Anlage stehen orange oben; ein Klick führt zu *Reparaturen*. Ein Klick auf einen Wert öffnet den Sensor; fährst du mit der Maus darüber, erklärt ein kurzer Satz, was er zeigt. Die Karte findet ihre Entitäten selbst (unabhängig von Sprache und Entity-IDs); eine Anlage wählst du nur, wenn es mehrere gibt.

```yaml
type: custom:einspeisewacht-card
# device_id: …              # nur bei mehreren Anlagen
# sections: [now, year]     # nur diese Abschnitte (now, year, months)
# title: PV                 # eigene Überschrift; ein Leerzeichen blendet sie aus
```

**Die Karte taucht in der Suche nicht auf?** Home Assistant lädt sie mit der Integration, also erst nach dem Neustart mit einem eingerichteten Eintrag. Danach die Seite einmal neu laden (Strg+F5), in der Companion-App den Frontend-Cache zurücksetzen. Ob die Datei da ist, zeigt `http://<HA-Adresse>:8123/einspeisewacht/einspeisewacht-card.js`.

## Bericht für einen Zeitraum

*Entwicklerwerkzeuge → Aktionen →* **Einspeisewacht: Bericht**, Anlage und Zeitraum wählen, „Antwort anzeigen“:

```yaml
action: einspeisewacht.report
data:
  config_entry_id: <Eintrag auswählen>
  start: "2026-01-01"
  end: "2026-12-31"
```

Beispielantwort (gekürzt, Werte erfunden):

```yaml
plant: Dach
rule: quarter_hour
rate_ct_per_kwh: 7.94
energy_paid_kwh: 1800.0
energy_unpaid_kwh: 900.0
revenue_eur: 142.92
revenue_lost_eur: 71.46
negative_quarter_hours: 1860
months:
  - month: 2026-04
    energy_paid_kwh: 120.0
    energy_unpaid_kwh: 210.0
    ...
gaps:
  quarter_hours_without_price: 0
```

Die Antwort enthält kWh vergütet und unvergütet, Erlös, entgangenen Erlös und die negativen Viertelstunden – gesamt und je Monat. Grundlage ist die Langzeitstatistik deines Einspeisezählers (Stundenwerte, gleichmäßig auf die vier Viertelstunden verteilt – exakt, wenn alle vier gleich ausgehen, sonst eine gute Näherung). Viertelstunden ohne bekannten Preis zählen als vergütet und stehen unter `gaps` – auch die Zeit, in der Home Assistant länger als 14 Tage aus war; mit der SMARD-Option reichen die Preise bis zur Inbetriebnahme zurück.

**Unplausible Stunden** in der Statistik des Zählers bleiben außen vor und stehen unter `gaps.hours_implausible` (Anzahl und die ersten fünf Stunden): eine Stunde mit mehr Einspeisung als Anlagenleistung × 1,5 – dieselbe Grenze wie für jede Ablesung im laufenden Betrieb, bei 9 kWp also 13,5 kWh; nach einer Pause von Home Assistant entsprechend mehr –, eine negative Stunde (Zähler getauscht, Statistik korrigiert) und die Stunde danach, in der der Zählerstand nach so einem Sprung wieder fällt. Typischer Fall: Ein Zähler meldet kurz Wh als kWh (107 → 109.851 → 110 kWh); ohne die Prüfung käme so ein Tag auf über 100.000 kWh. Diese Stunden zählen auch unter `hours_without_energy`.

### Lohnt sich der Wechsel nach § 102?

Anlagen mit Inbetriebnahme vor dem 25.02.2025, deren Vergütung bei negativen Preisen bisher nicht sinkt, können nach § 102 EEG 2027 freiwillig in die Viertelstunden-Regel wechseln: Dann gibt es in jeder Viertelstunde mit negativem Preis nichts, dafür auf alles andere **0,6 ct/kWh mehr**. Die Erklärung an den Netzbetreiber wirkt frühestens ab dem 1. Januar nach dem Einbau eines iMSys und ist **unwiderruflich**. Gelten wird die Regel erst, wenn die EU-Kommission zugestimmt hat (§ 104).

Für solche Anlagen enthält der Bericht einen Block `switch_102`: dieselben Stunden so gerechnet, als hättest du gewechselt.

```yaml
switch_102:
  pays_off: false
  break_even_share_percent: 7.0
  energy_in_negative_quarter_hours_kwh: 900.0
  share_in_negative_quarter_hours_percent: 33.3
  revenue_lost_eur: 71.46
  bonus_eur: 10.8
  balance_eur: -60.66
  negative_quarter_hours: 1860
  extension_days: 19.4
  earliest_effect: "2027-01-01"
  months:
    - month: 2026-04
      ...
  notes: [needs_state_aid_approval, irrevocable, extension_interpretation]
```

- `balance_eur` = Aufschlag (`bonus_eur`) minus Verlust (`revenue_lost_eur`); `pays_off` heißt: im Zeitraum mehr Geld als ohne Wechsel.
- **Faustregel:** Der Wechsel lohnt sich nur, wenn weniger als `break_even_share_percent` deiner Einspeisung in negative Viertelstunden fällt, also 0,6 ÷ (Satz + 0,6): bei 8 ct 7 %, bei 12 ct 4,8 %, bei 25 ct 2,3 %. Eine Südanlage ohne Steuerung liegt meist weit darüber, weil negative Preise vor allem mittags an sonnigen Tagen kommen. Ein Speicher, der genau dann lädt, oder Abregeln bei negativen Preisen senken den Anteil.
- `extension_days`: Die Laufzeit verlängert sich um die negativen Viertelstunden (§ 51a). Für Solaranlagen von vor dem 25.02.2025 nach dem Wortlaut nur als Zeit, angehängt im Januar nach dem regulären Ende (Hinweis `extension_interpretation`) – deshalb ohne Euro-Betrag.
- `earliest_effect`: ab wann die Erklärung frühestens wirken kann; ohne Smart-Meter-Datum steht der Hinweis `needs_smart_meter`.
- Gerechnet wird mit deiner Einspeisung, wie sie war. Ein Jahr mit vielen negativen Preisen sagt mehr als ein Monat; ihre Zahl ist zuletzt jedes Jahr gestiegen.

Das ist eine Rechnung aus deinen Daten, keine Rechtsberatung. Maßgeblich ist die Abrechnung deines Netzbetreibers.

## Statistik nachtragen

Die Summen-Sensoren beginnen mit der Einrichtung. Damit Statistik-Karten und Verlauf auch die Zeit davor zeigen, gibt es die Aktion **Einspeisewacht: Statistik nachtragen** (*Entwicklerwerkzeuge → Aktionen*), z. B. ab dem 1. Januar oder ab der Inbetriebnahme:

```yaml
action: einspeisewacht.import_statistics
data:
  config_entry_id: <Eintrag auswählen>
  start: "2026-01-01"
```

Sie rechnet wie der Bericht (Stundenwerte des Zählers gegen die negativen Viertelstunden) und schreibt die Stunden **vor** dem ersten vorhandenen Statistikwert in die Langzeitstatistik von „Einspeisung vergütet/unvergütet“, „Erlös“ und „Entgangener Erlös“; die späteren Summen werden passend verschoben. Voraussetzungen: die SMARD-Option ist an und ihr Abruf fertig (sonst fehlen Preise), und die Sensoren haben schon mindestens eine Stunde Statistik. [Unplausible Stunden](#bericht-für-einen-zeitraum) des Zählers werden nicht nachgetragen und stehen in der Antwort unter `hours_implausible`. **Das greift in die Statistik-Datenbank ein – vorher ein Backup anlegen.** Ein zweiter Aufruf findet nichts mehr nachzutragen.

## Statistik neu berechnen

Korrigierst du den Vergütungssatz (unter *Neu konfigurieren*; auch Staffelung, Leistung oder Voll-/Teileinspeisung, wenn sie den Satz ändern), zeigen Erlös und entgangener Erlös sofort die neuen Summen. Die Langzeitstatistik vergangener Stunden, aus der Statistik-Diagramme, Werte je Tag und Monat und die [Karte](#karte) kommen, behält dagegen den alten Satz, auch nachgetragene; den ganzen Unterschied bucht Home Assistant in die Stunde der Änderung. Unter *Reparaturen* erinnert der Hinweis „Statistik mit altem Satz“ daran. Dafür gibt es am Gerät der Anlage die Schaltfläche **Statistik neu berechnen** (unter *Konfiguration*):

- Sie berechnet die Statistik von Erlös, entgangenem Erlös und – solange die Regel noch nicht greift – „Entgangener Erlös bei greifender Regel“ von deren erstem Wert bis zum letzten mit dem aktuellen Satz neu: aus der Statistik der Energie-Sensoren, also exakt aus dem, was je Stunde gebucht ist. Die Statistik danach schließt ohne Sprung an.
- Geschrieben werden nur Zeilen, deren Wert sich ändert; Sensoren ohne Änderung bleiben unberührt. Das schont die SD-Karte eines Raspberry Pi.
- Das Ergebnis erscheint als Benachrichtigung: Zeitraum, Satz, wie viele Zeilen geschrieben wurden und um wie viel sich die Summe jedes Sensors geändert hat. Der Reparaturhinweis verschwindet danach (oder wenn du den Satz zurückänderst).
- Zweimal drücken ergibt dasselbe und schreibt beim zweiten Mal nichts. Sensoren ohne Statistik bleiben, wie sie sind.
- Auch die Fünf-Minuten-Statistik der letzten 10 Tage wird neu berechnet; ältere (bei längerem `purge_keep_days`) bleibt, die zeigen nur Fünf-Minuten-Diagramme.
- Ab einem bestimmten Tag: die Aktion **Statistik nachtragen** mit **Vorhandene Statistik ersetzen** (`replace: true`). Davor bleibt die Statistik unverändert; liegt der Tag vor der Einrichtung, wird die Zeit davor zuerst nachgetragen.
- Nicht neu berechnet wird die Aufteilung vergütet/unvergütet nach einer Regeländerung (siehe [Einrichtung](#einrichtung)): Die Summen-Sensoren behalten sie bewusst, die Statistik folgt ihnen.
- **Auch das greift in die Statistik-Datenbank ein – vorher ein Backup anlegen.**

## Was du damit bauen kannst

Der Kalender „Negative Preise“ zeigt die Zeitfenster ohne Vergütung – hier der Tag der Zeitumstellung 2026:

<img src="https://raw.githubusercontent.com/einspeisewacht/integration/main/assets/screenshots/kalender.png" alt="Kalender mit fünf Zeitfenstern ohne Vergütung am 25.10.2026" width="620">

### Dashboard-Karte mit Tages- und Jahreswerten

Die Summen-Sensoren zählen ab der Einrichtung; Tages-, Monats- und Jahreswerte kommen aus ihrer Langzeitstatistik – nach [Statistik nachtragen](#statistik-nachtragen) auch für die Zeit davor. Lieber nur mit Bordmitteln oder Werten je Tag als die [eigene Karte](#karte)? Diese Karte nutzt nur Bordmittel (Werte erfunden):

<img src="https://raw.githubusercontent.com/einspeisewacht/integration/main/assets/screenshots/dashboard.png" alt="Karte mit Balken vergütet/unvergütet je Tag, Erlös und entgangenem Erlös für heute und das Jahr, negativen Viertelstunden, Nachholung und Vergütungsende" width="400">

<details>
<summary>YAML der Karte (Entitäten der Anlage „Dach“ anpassen)</summary>

```yaml
type: vertical-stack
cards:
  - type: statistics-graph
    title: Einspeisung je Tag
    entities:
      - entity: sensor.dach_einspeisung_vergutet
        name: Vergütet
        color: "#27ae60"
      - entity: sensor.dach_einspeisung_unvergutet
        name: Unvergütet (0 ct)
        color: "#e6007e"
    period: day
    days_to_show: 30
    chart_type: bar-stack
    stat_types:
      - change
  - type: grid
    columns: 2
    square: false
    cards:
      - type: statistic
        entity: sensor.dach_erlos
        name: Erlös heute
        stat_type: change
        period:
          calendar:
            period: day
      - type: statistic
        entity: sensor.dach_entgangener_erlos
        name: Entgangen heute
        stat_type: change
        period:
          calendar:
            period: day
      - type: statistic
        entity: sensor.dach_erlos
        name: Erlös Jahr
        stat_type: change
        period:
          calendar:
            period: year
      - type: statistic
        entity: sensor.dach_entgangener_erlos
        name: Entgangen Jahr
        stat_type: change
        period:
          calendar:
            period: year
  - type: entities
    title: Negative Preise in diesem Jahr
    entities:
      - entity: sensor.dach_viertelstunden_ohne_vergutung
        name: Ohne Vergütung
      - entity: sensor.dach_nachholung
        name: Nachholung
      - entity: sensor.dach_vergutung_bis
        name: Vergütung bis
  - type: tile
    entity: binary_sensor.dach_vergutung_aktiv
    name: Jetzt
```

</details>

### Fertige Blueprints

| Blueprint | Was er tut | |
|---|---|---|
| **Hinweis am Vortag** | schickt dir abends eine Nachricht aufs Handy, wann es morgen keine Vergütung gibt ([mehr](#hinweis-am-vortag)) | [![Blueprint importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Feinspeisewacht%2Fintegration%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Feinspeisewacht%2Fhinweis_am_vortag.yaml) |
| **Bei negativem Preis umschalten** | führt eigene Aktionen aus, sobald die Vergütung entfällt (z. B. Speicher laden, Wallbox an, abregeln), und andere, sobald sie wieder gezahlt wird | [![Blueprint importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Feinspeisewacht%2Fintegration%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Feinspeisewacht%2Fvergutung_aus_an.yaml) |

### Hinweis am Vortag

Der Blueprint **Hinweis am Vortag** fragt nur nach dem Kalender „Negative Preise“ deiner Anlage, deinem Handy (mit der Home-Assistant-App) und der Uhrzeit, vorgegeben 18 Uhr. Dann schaut er jeden Tag zu dieser Uhrzeit in den Kalender und schickt dir alle Zeitfenster ohne Vergütung von morgen in einer Nachricht:

> **Einspeisewacht: Negative Strompreise morgen**<br>
> 11:00–14:30 und 15:00–15:45 Uhr ohne Vergütung.

- Gibt es morgen keine, kommt keine Nachricht.
- Die Day-Ahead-Preise für morgen sind ab etwa 13 Uhr bekannt. Wählst du eine frühere Uhrzeit, findet er oft noch nichts.
- Greift die Regel für deine Anlage noch nicht (Kalendereintrag „Negativer Preis (noch vergütet)“), meldet er nichts.
- Mehrere Anlagen: je Anlage eine Automation aus dem Blueprint anlegen. Dann steht der Name der Anlage im Titel, etwa „Einspeisewacht · Dach: Negative Strompreise morgen“.
- **Sprache** der Nachricht: Deutsch (Vorgabe) oder Englisch („Negative electricity prices tomorrow“, „11:00–14:30 and 15:00–15:45 without remuneration.“).
- **Handy** ist optional: Ohne Handy geht die Nachricht nur an die weiteren Aktionen.
- **Weitere Aktionen** (eingeklappt): laufen mit dem fertigen Text; `{{ title }}` und `{{ message }}` stehen bereit. Für Telegram: *Aktion hinzufügen*, nach „Telegram“ suchen, „Nachricht senden“ wählen, als Text `{{ title }}: {{ message }}`, in YAML:

  ```yaml
  - action: telegram_bot.send_message
    data:
      message: "{{ title }}: {{ message }}"
  ```

### Speicher laden, solange es keine Vergütung gibt (als eigene Automation)

```yaml
alias: Speicher bei negativem Preis laden
triggers:
  - trigger: state
    entity_id: binary_sensor.dach_vergutung_aktiv
    to: "off"
actions:
  - action: select.select_option
    target:
      entity_id: select.wechselrichter_speichermodus   # deine Entität
    data:
      option: "Laden aus PV"
mode: single
```

Die Entitäts-IDs hängen vom Namen deiner Anlage ab (hier „Dach“).

## Datenschutz

Einspeisewacht rechnet lokal und liest nur die Entitäten, die du auswählst. Einzige Ausnahme, nur wenn du sie einschaltest: Die SMARD-Option lädt öffentliche Day-Ahead-Preise von smard.de (Bundesnetzagentur) – einmalig für die Zeit vor der Einrichtung und danach nur, wenn dein Preissensor länger als eine Stunde keine Preise liefert (höchstens einmal je Stunde). Dabei wird nichts über dich oder deine Anlage übertragen – nur der Abruf der Preisdateien mit der Kennung `Einspeisewacht/<Version>`. Die Diagnose-Datei enthält weder den Anlagennamen noch Zählerstände, Energie- oder Erlössummen; der [Bericht für Fehlermeldung](#fehler-melden) auch nicht, dazu keine Entity-IDs.

## Was Einspeisewacht nicht kann

- **Keine Abrechnung:** Abweichungen zur Abrechnung des Netzbetreibers sind normal (andere Messung, Rundung).
- **Keine Direktvermarktung:** Marktprämie und Ausfallvergütung bildet Einspeisewacht nicht ab (siehe oben, über 100 kW).
- **Keine Altregeln** für Großanlagen (Stunden-Blöcke 2016 bis 24.02.2025).
- **Freiwilliger Wechsel ins neue Regime** (§ 100 Abs. 47 EEG, +0,6 ct/kWh) wird nicht angeboten, solange die beihilferechtliche Genehmigung der EU fehlt.
- **Der Zähler muss die Netzeinspeisung messen.** Ein Erzeugungszähler (PV-Ertrag) zählt auch Eigenverbrauch und Speicherladung mit – die sind von der Regel nicht betroffen.
- Die Summen-Sensoren beginnen bei der Einrichtung; für die Zeit davor gibt es die Aktionen „Bericht“ und „Statistik nachtragen“.

## Fehlerbehebung

- **Werte bleiben bei 0:** Prüfe, ob der Einspeisezähler Werte liefert und ob die Regel schon greift (Sensor „Regel“, Attribut `applies_from`).
- **„Vergütung aktiv“ ist unbekannt:** Der Preissensor liefert für die laufende Viertelstunde keinen Preis.
- **Hinweis „Einspeisezähler fehlt“ unter Reparaturen:** Die Zähler-Entität gibt es nicht mehr (gelöscht oder umbenannt, während Einspeisewacht nicht geladen war). Bis sie wieder da ist, bucht Einspeisewacht nichts. Unter *Neu konfigurieren* den richtigen Zähler wählen; die bisherigen Summen bleiben erhalten. Der gewählte Zähler beginnt dann wie bei einem Zählertausch mit eigenem Ausgangswert: Einspeisung aus der Zeit, in der der alte Zähler fehlte, wird nicht gebucht.
- **Hinweis „Sensor von Einspeisewacht als Quelle“ unter Reparaturen:** Der Eintrag nutzt einen Sensor von Einspeisewacht selbst (seine eigenen Summen oder die einer anderen Anlage) als Einspeisezähler oder Preissensor – das ließ das Formular früher zu. Einspeisewacht liest ihn nicht: Ohne Zähler wird nichts gebucht, ohne Preis gilt die Einspeisung nach 24 Stunden als vergütet (mit der SMARD-Option: Preise von SMARD.de). Unter *Einspeisewacht → ⋮ → Neu konfigurieren* den echten Zähler bzw. Preissensor wählen; schon Gebuchtes bleibt.
- **Hinweis „SMARD.de nicht erreichbar“ unter Reparaturen:** Der Abruf früherer Preise ist fehlgeschlagen; beim nächsten Start von Home Assistant wird es erneut versucht. Die laufende Buchung ist nicht betroffen.
- **Bericht für Fehlermeldung:** Schaltfläche am Gerät unter *Diagnose*, siehe [Fehler melden](#fehler-melden). **Diagnose:** *Einspeisewacht → Eintrag → ⋮ → Diagnose herunterladen*. **Debug-Protokoll:** *Einspeisewacht → ⋮ → Debug-Protokollierung aktivieren*.

## Entfernen

1. *Einstellungen → Geräte & Dienste → Einspeisewacht* → bei jedem Eintrag ⋮ → *Löschen*. Die gespeicherten Buchungen dieses Eintrags werden mit gelöscht.
2. Optional: *Einstellungen → Marketplace → Installiert* → Einspeisewacht → ⋮ → *Deinstallieren* (vor Home Assistant 2026.11: HACS → Einspeisewacht → ⋮ → *Entfernen*), dann Home Assistant neu starten.

Die Langzeitstatistik der gelöschten Sensoren bleibt in Home Assistant erhalten, bis du sie unter *Entwicklerwerkzeuge → Statistik* entfernst.

## Fehler melden

Fragen, Ideen und Erfahrungen sind in den [Discussions](https://github.com/einspeisewacht/integration/discussions) gut aufgehoben. Für Fehler:

Bitte als [Issue](https://github.com/einspeisewacht/integration/issues), mit dem **Bericht für Fehlermeldung**: *Einspeisewacht → Eintrag → Gerät → Diagnose → Bericht für Fehlermeldung* drücken. Der Bericht erscheint als Benachrichtigung (Glocke unten links) zum Kopieren. Er enthält die Versionen, Regel und Beginn, den Vergütungssatz, den Stand von Preisen, Zähler und Buchung (Zeitpunkte und Anzahlen), die Zuordnung nach Rolle (Integration, Einheit, Zustandsklasse, Zustand – beim Zähler ohne Zählerstand), die Einstellungen (Inbetriebnahme und Smart-Meter-Datum nur mit Monat), welche Sensoren unbekannt sind und warum, und offene Reparaturhinweise. Entity-IDs, der Name der Anlage und Bereiche stehen nicht darin. Lies ihn trotzdem vor dem Teilen und lösche, was du nicht zeigen willst. Sicherheitslücken bitte vertraulich, siehe [SECURITY.md](SECURITY.md).

### Was steht in der Diagnose-Datei?

Reicht der Bericht nicht, kommt im Issue die Bitte um die Diagnose-Datei (*⋮ → Diagnose herunterladen*). Sie ist ausführlicher, und nicht alles darin kommt von Einspeisewacht:

- **Von Home Assistant** (jede Integration hat diesen Kopf, Einspeisewacht kann ihn nicht ändern): Version und Installationsart, Betriebssystem, Zeitzone und unter `custom_components` die Liste **aller** installierten benutzerdefinierten Integrationen mit Versionen. Diese Blöcke darfst du vor dem Hochladen löschen, sie werden nicht gebraucht.
- **Von Einspeisewacht** (unter `data`): die Einstellungen ohne den Namen der Anlage – also mit den Entity-IDs von Einspeisezähler und Preissensor, Inbetriebnahme- und Smart-Meter-Datum auf den Tag, Leistung und Vergütungssatz –, die Regel, der Stand von Preisen, Zähler und Buchung, die Zahl negativer Viertelstunden je Jahr, Lücken und der SMARD-Abruf. Zählerstände, Energie- und Erlössummen stehen nicht darin.

Willst du die Datei nicht öffentlich teilen, ist das in Ordnung: Dann reichen meist der Bericht und gezielte Angaben, nach denen im Issue gefragt wird.

Pull Requests sind willkommen. Wie, steht in [CONTRIBUTING.md](CONTRIBUTING.md).

## Weitere Wachten

Vom selben Autor und nach demselben Muster gebaut: Einrichtung über die Oberfläche, deutsch und englisch, schonend für SD-Karten.

- **Energie**
  - [Tarifwacht](https://github.com/tarifwacht/integration) – was der eigene Strombezug mit anderen Tarifen gekostet hätte, auch dynamisch und mit Modul 3 · [Demo](https://tarifwacht.github.io/integration/?lang=de)
  - [Speicherwacht](https://github.com/speicherwacht/integration) – Wirkungsgrad, Zyklen und Kapazität des Batteriespeichers · [Demo](https://speicherwacht.github.io/integration/?lang=de)
  - [Wärmewacht](https://github.com/waermewacht/integration) – Arbeitszahlen und Gesundheits-Check der Wärmepumpe · [Demo](https://waermewacht.github.io/integration/?lang=de)
- **Alltag**
  - [Eilwacht](https://github.com/eilwacht/integration) – Tagesschau-Eilmeldungen und Regionalnachrichten als Auslöser für Automationen · [Demo](https://eilwacht.github.io/integration/?lang=de)
  - [Streckenwacht](https://github.com/streckenwacht/integration) – Baustellen, Sperrungen und Staus auf den eigenen Strecken · [Demo](https://streckenwacht.github.io/integration/?lang=de)

## Lizenz und Quellen

MIT. Historische Day-Ahead-Preise (optional): Bundesnetzagentur | [SMARD.de](https://www.smard.de), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); Einspeisewacht zählt daraus nur die negativen Viertelstunden.
