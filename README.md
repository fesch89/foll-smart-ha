# Foll smart Fulda → Home Assistant

Custom Integration (HACS), die Messwerte der Smart-City-Plattform der Stadt Fulda ([Foll smart](https://verwaltung.foll-smart.de/dashboard)) als Sensoren in Home Assistant bereitstellt.

> **Inoffiziell.** Es gibt keine dokumentierte öffentliche API. Die Integration nutzt dieselben JSON-Endpunkte, die das öffentliche Dashboard ohne Login abruft. Sie kann bei Änderungen am Dashboard jederzeit brechen. Abfrageintervall wie im Dashboard: 5 Minuten.

## Unterstützte Daten

| Kategorie | Standorte | Sensoren je Standort |
|---|---|---|
| Abfallwirtschaft | Parkplatz Weimarer Straße, Parkplatz Ochsenwiese | Füllstand je Container (%), z. B. „Füllstand Papier 8016“ |
| Temperatur | 9 (Bahnhof, Krankenhaus, Schlossgarten, …) | Temperatur (°C), Luftfeuchtigkeit (%) |
| Grünflächen | 4 (Schlossgarten Treppe links/rechts, Frankfurter Straße, Johannisstraße) | Bodenfeuchte (%), Regen heute (mm), Regenwahrscheinlichkeit heute (%) |
| Parken | 4 Straßenbereiche, 7 Parkhäuser | Freie Plätze, Belegte Plätze, Kapazität, Auslastung (%) |
| Leuchtenmanagement | 7 (Am Bahnhof, Pacelliallee, Leipziger Straße oben/unten, …) | Leuchten gesamt/online/offline, Energieeinsparung (kWh), CO₂-Einsparung (kg) |
| Verkehr | 38 Messstellen je Richtung (MQ_TEU001 … MQ_TEU027) | Verkehrslage: frei, zähfließend, Stau, unbekannt |

Jeder Standort ist ein eigenes Gerät. Koordinaten stehen als Attribute `latitude`/`longitude` zur Verfügung. Parkhäuser haben zusätzlich `facility_name`, `last_reported` und `opening_hours`.

Beim Verkehr ist ohne Login nur die Verkehrslage öffentlich. Geschwindigkeiten, Verkehrsstärke und die ILCS-Messstelle Maberzeller Straße verlangen eine Anmeldung und sind nicht enthalten.

**Update von 0.1:** Neue Kategorien werden bei einer bestehenden Einrichtung nicht automatisch aktiviert. Aktiviere sie unter **Einstellungen → Geräte & Dienste → Foll smart Fulda → Konfigurieren**.

## Installation

1. HACS → Integrationen → ⋮ → **Benutzerdefinierte Repositories** → `https://github.com/fesch89/foll-smart-ha`, Typ „Integration“.
2. „Foll smart Fulda“ installieren und Home Assistant neu starten.
3. **Einstellungen → Geräte & Dienste → Integration hinzufügen → Foll smart Fulda**, Kategorien wählen.

Die Kategorien lassen sich später über **Konfigurieren** ändern. Einzelne Sensoren, die du nicht brauchst, kannst du in HA deaktivieren.

## Entwicklung

```bash
uv venv --python 3.14 .venv
uv pip install --python .venv/bin/python -r requirements_test.txt ruff
.venv/bin/pytest
.venv/bin/ruff check .
```

Neue oder umbenannte Standorte: `python3 scripts/extract_catalog.py` liest den Standortkatalog aus dem Frontend-Bundle und schreibt `custom_components/foll_smart/catalog.py` neu.

## Hintergrund: die Dashboard-API

Recherche vom 29.11.2026. Eine offizielle API oder ein Open-Data-Angebot gibt es weiterhin nicht. Eine Anfrage an die Stadt Fulda (`follsmart@fulda.de`) ist offen.

Das Dashboard (Next.js) holt die Werte über `GET https://verwaltung.foll-smart.de/api/widgets/<pfad>/<use-case-id>`. Die Antwort hat immer die Form `{"data": {...}, "error": null}`. Eine unbekannte ID liefert `404 {"error":"Use case not found"}`.

| Pfad | Beispiel `data` |
|---|---|
| `abfall` | `{"sensor_data": {"eui-24e124329f468016": 79, …}}` (Füllstand % je Sensor-EUI) |
| `temperature` | `{"temperature": 1.7, "humidity": 74}` |
| `gruenflaechenmanagement` | `{"soilMoisture": 90, "rainAmountToday": 0.04, "rainProbabilityToday": 30}` |
| `parkmanagement` | `{"totalSpaces": 103, "curOccupied": 58, "occupationPercentage": 56.3, "trendWillIncrease": -1}` |
| `parkhausmanagement` | `{"shortTermFree": 162, "short_term_capacity": 457, "short_term_occupied": 295, "short_term_occupied_percentage": 65, "facility_name": "…", "timestamp": "…", "opening_hours": […]}` |
| `leuchtenmanagement` | `{"total_light_fixtures": 116, "online": 115, "offline": 1, "energy_savings": 110849.9, "co2_savings": 38970.4}` (kWh, kg) |

Verkehr hat keinen Endpunkt pro Standort. `GET /api/detail/verkehrsmanagement/teu/auslastung` liefert alle Messstellen auf einmal: `[{"device_id": "MQ_TEU001", "direction_id": "01", "los": 0}, …]` mit `los` 0 = frei, 1 = zähfließend, 3 = Stau, 5 = unbekannt. Die Widget-Endpunkte `verkehrsmanagement/teu|ilcs/…` und die übrigen Detail-Endpunkte antworten ohne Login mit `401`.

Die Use-Case-IDs, Namen, Koordinaten und die Zuordnung Sensor-EUI → Containertyp (Braunglas, Papier, …) stehen als statischer Katalog im JavaScript-Bundle des Dashboards.

Bekannte Eigenheiten:
- `parkhaus_richthalle` meldet den `facility_name` „Rosengarten Bereich P1“. Das kommt so vom Backend.
- „Am Bahnhof (Taxi- & Sonderstellflächen)“ liefert `totalSpaces: 0`. Die Sensoren zeigen dort `unbekannt`.
- Am Parkplatz Weimarer Straße liefert die API einen Grünglas-Sensor, den das Dashboard nicht anzeigt. Dafür zeigt das Dashboard einen Weißglas-Container ohne Wert („–“).

Datenplattform: Urbane Datenplattform der KI-P GmbH. Quellen: [Stadt Fulda – Plattform „Foll smart“ geht online](https://www.fulda.de/news/artikel/plattform-foll-smart-geht-online), [KI-P – Smart-City-Projekt Fulda](https://ki-p.de/smart-city-projekt-fulda/).

## Rechtliches

Nutzungsbedingungen, [Impressum](https://www.fulda.de/impressum) und [Datenschutz](https://www.fulda.de/datenschutz) der Stadt Fulda beachten. Das Intervall nicht verkürzen.

Das Icon (`custom_components/foll_smart/brand/`, ab HA 2026.3 angezeigt) ist eine vereinfachte Darstellung des Fuldaer Stadtwappens. Die Nutzung des Wappens regelt die „Satzung zum Schutze des Stadtwappens der Stadt Fulda“. Vor einer Veröffentlichung, etwa im HACS-Standardkatalog, sollte die Stadt zustimmen. Sonst muss das Icon ersetzt werden.
