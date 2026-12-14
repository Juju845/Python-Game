# WILDSHIFT – Jenseits des Nebels

**MOSSBOUND INTERACTIVE · Version 1.0.0 · Eigenständiges 2D-Survival-Abenteuer**

WILDSHIFT ist ein vollständig neu konzipiertes Top-down-Survival-Abenteuer. Hainmark ist ein Tal mit fünf klar unterscheidbaren Regionen, täglichen Tierbewegungen, Wetterwechseln, vergessenen Orten und einem Ökosystem, das auf deine Expedition reagiert.

## Spielidee

Der Grauschleier hat die natürlichen Kreisläufe Hainmarks aus dem Gleichgewicht gebracht. Tiere verlassen ihre gewohnten Gebiete, Quellen versiegen und nachts bewegen sich schemenhafte Wesen durch den Dunst. Deine Aufgabe ist es, die Region zu erforschen, Tiere zu beobachten, ein sicheres Lager aufzubauen und vier Lebensorte wiederherzustellen. Licht hält die Nebelwesen auf Abstand; Gewalt ist kein notwendiger Teil des Spielprinzips.

## Die neue Welt

- **Herzwiese:** Startgebiet mit altem Lager, Bachfurt und sicheren Pfaden.
- **Altforst:** dichter Mischwald mit Hirschen, Füchsen und alten Baumriesen.
- **Moorgrund:** feuchtes Moor mit Schilf, Pilzen, Harz und der Moorquelle.
- **Graukamm:** steinige Höhen mit Eulen, Felsen und seltenem Nebelglas.
- **Dämmerstrand:** sandige Küste mit Treibholz und dem Tideglas-Leuchtfeuer.

Die Karte wird aus einem Seed erzeugt. Die vier Hauptorte und die Pfade zwischen ihnen sind bewusst gesetzt; Bodentexturen, Ressourcen und Bewuchs variieren pro Welt.

## Kernsysteme in Version 1.0

- Beschleunigungsbasierte Bewegung, Ausdauer, Sprinten, Kollisionsprüfung und Gelände-Effekte.
- Tag/Nacht-Zyklus, Tageszähler und wechselnde Wetterlagen.
- Überlebenswerte für Gesundheit, Hunger, Durst und Wärme.
- Wildtiere mit Wander-, Flucht- und Annäherungsverhalten.
- Nebelwesen, die nachts bei schlechtem Wetter auftauchen und Licht meiden.
- Ressourcen sammeln, Inventar mit Traglast, Werkzeuge, Rezepte und Lagerbauten.
- Beobachtungsjournal, regionale Wiederherstellungsorte, Minikarte und Einweisung.
- Autospeichern, manuelles Speichern, Einstellungen und neu erzeugte Ambient-Musik sowie Effekte.
- Alle 2D-Figuren, Tiere, Monster, Bodenkacheln und Bauwerke dieser Version werden direkt mit Pygame gezeichnet. Es werden keine fremden Sprite-Pakete oder unklar lizenzierten Grafiken eingebunden.

## Installation

Ubuntu / Linux:

    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install pygame-ce
    python WILDSHIFT.py

In Thonny: pygame-ce über die Paketverwaltung installieren, WILDSHIFT.py öffnen und mit F5 starten.

Benötigt werden Python 3.10+ und pygame-ce (pygame 2.x wird ebenfalls unterstützt). Es gibt keine zusätzlichen Bild-, Audio- oder Engine-Abhängigkeiten.

## Steuerung

| Taste | Aktion |
|---|---|
| WASD / Pfeiltasten | Bewegen |
| SHIFT | Sprinten |
| E | Interagieren, sammeln, beobachten, Orte untersuchen |
| TAB | Inventar |
| C | Handwerk |
| B | Bauen |
| F | Wanderlaterne ein-/ausschalten |
| 1–6 | Schnellzugriff |
| J | Feldtagebuch |
| M | Karte |
| ESC | Pause / zurück |
| F5 | Speichern |
| F9 | Laden |

## Spielziel

Erneuere den Elderroot-Hain, den Moorquell, die Steinwacht und das Tideglas-Leuchtfeuer. Jeder Ort benötigt andere Materialien aus seiner Region. Wenn alle vier Lebensorte wiederhergestellt sind, kehre zum alten Wurzelherz in der Herzwiese zurück.

## Daten und Speicherstände

Spielstände und Einstellungen liegen unter:

    ~/.local/share/wildshift/

Die Welt wird über ihren Seed wiederhergestellt. Abgebaute Ressourcen, beobachtete Tierarten, gebaute Strukturen und wiederhergestellte Orte werden gespeichert.

## Entwicklung

Der Neustart übernimmt gezielt bewährte Rendering-, Tier-, Weltgenerierungs- und Audioideen aus dem früheren Waldspiel und verbindet sie mit den dynamischen Zeit-, Wetter- und Expeditionssystemen aus AETHERFALL. Die neue Spielschleife, Weltkarte, Geschichte, Benutzeroberfläche und der Markenauftritt sind eigenständig.

Die CI führt Syntaxprüfung und Headless-Smoke-Tests aus. Sie kann echte Grafikqualität, Audioausgabe, Performance und Vollbildverhalten auf deinem Ubuntu-PC nicht ersetzen. Diese Punkte müssen anschließend im echten Spiel geprüft und weiter verbessert werden.
