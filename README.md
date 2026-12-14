# WILDSHIFT – Jenseits des Nebels

**MOSSBOUND INTERACTIVE · Version 1.0.0 · Neues 2D-Survival-Abenteuer**

WILDSHIFT ist der vollständige Neustart des Spiels: eine eigenständige Welt, eine neue Geschichte, neue Regionen, ein neues Ökosystem und ein neues Fortschrittssystem. Das frühere AETHERFALL bleibt in diesem Entwicklungszweig als historische Vorlage erhalten; gestartet wird ausschließlich die neue WILDSHIFT-Version.

## Schnellstart

Ubuntu / Linux mit Python 3.10+:

    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    python WILDSHIFT.py

In Thonny: `WILDSHIFT.py` öffnen und mit F5 starten. Benötigt wird nur `pygame-ce`.

## Das Spiel

Der Grauschleier bringt Hainmark aus dem Gleichgewicht. Erkunde fünf Regionen, beobachte Tiere, sammle natürliche Materialien, baue ein Lager und erneuere vier Lebensorte. Wenn alle Orte wiederhergestellt sind, kehre zum Wurzelherz zurück.

- **Herzwiese:** Startgebiet, Bachfurt und altes Lager.
- **Altforst:** alte Bäume, Hirsche, Füchse und Waldspuren.
- **Moorgrund:** Schilf, Pilze, Harz und die Moorquelle.
- **Graukamm:** steinige Höhen, Eulen und Nebelglas.
- **Dämmerstrand:** Sandküste, Treibholz und das Tideglas-Leuchtfeuer.

Tag und Nacht, wechselndes Wetter, Ausdauer, Hunger, Durst, Wärme, Tierverhalten und seltene Nebelwesen machen jede Expedition anders. Licht schützt vor dem Dunst. Die Spielidee setzt auf Erkundung, Beobachtung, Handwerk und Wiederherstellung statt auf Kampf.

## Spielsysteme

- Neu generierte, seed-basierte Karte mit fünf Biomen und handgesetzten Orten.
- Eigene 2D-Modelle für Spielfigur, Bäume, Tiere, Nebelwesen und Wurzelhüter.
- Handgezeichnete Bodenkacheln, Lichtstimmung, Wettereffekte und Minikarte.
- Beschleunigungsbasierte Bewegung, Kollision, Sprint und Traglast.
- Inventar mit Gewicht, Kategorien, Schnellzugriff und Gegenstandsbeschreibungen.
- Handwerk, Kochen, Feldflasche, Werkzeuge, Laterne und Lagerbauten.
- Beobachtungsjournal, Einweisung, vier regionale Aufgaben und Abschlusssequenz.
- Prozedural erzeugte Ambient-Musik und Soundeffekte.
- Vollbild, Lautstärke, Grafikqualität, Schwierigkeit und FPS-Anzeige.
- Autospeichern sowie manuelles Speichern/Laden.

Alle Grafiken und Klänge der neuen Version werden zur Laufzeit selbst erzeugt. Es werden keine fremden oder unklar lizenzierten Sprite- oder Musikpakete benötigt.

## Steuerung

| Taste | Aktion |
|---|---|
| WASD / Pfeiltasten | Bewegen |
| SHIFT | Sprinten |
| E | Interagieren, sammeln, beobachten |
| TAB | Inventar |
| C | Handwerk |
| B | Bauen |
| F | Wanderlaterne |
| 1–6 | Schnellzugriff |
| J | Feldtagebuch |
| M | Karte |
| ESC | Pause / zurück |
| F5 / F9 | Speichern / Laden |

## Speicherort

Spielstände und Einstellungen werden unter `~/.local/share/wildshift/` abgelegt.

## Vollständige Dokumentation

Siehe [README_WILDSHIFT.md](README_WILDSHIFT.md) für Spielziel, Regionen, Rezepte und technische Details.

## Teststatus

Die GitHub-CI prüft die Python-Syntax und führt Headless-Tests für Weltgenerierung, Inventar, Handwerk, Interaktionen, Speichern/Laden und die wichtigsten Menüansichten aus. Sie ersetzt keinen echten Grafik-, Audio- und Performance-Test auf dem Ziel-PC. Diese letzte Prüfung ist nach dem ersten lokalen Start vorgesehen.
