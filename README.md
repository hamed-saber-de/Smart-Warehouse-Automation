# Smart Warehouse Automation

> 🚧 **Projektstatus:** In Entwicklung (Work in Progress)

## Projektübersicht

Dieses Projekt verfolgt das Ziel, ein intelligentes Lagerautomatisierungssystem auf Basis moderner Industrieautomatisierung zu entwickeln.

Dabei werden SPS-Steuerung, Factory I/O, Raspberry Pi, RFID, Barcode-Erkennung, Datenbanktechnologien sowie intelligente Lagerlogik zu einem integrierten Smart-Warehouse-System kombiniert.

Das System wird schrittweise erweitert und kontinuierlich dokumentiert.

---

## Systemarchitektur

Die Systemarchitektur verbindet industrielle Automatisierung mit Edge Computing und intelligenter Lagerverwaltung.

![System Architecture](bilder/system_architecture.png)

Die Hauptkomponenten des Systems sind:

- Siemens SPS (TIA Portal)
- Factory I/O
- Raspberry Pi
- RFID-Benutzerverwaltung
- Barcode-Erkennung
- SQLite-Datenbank
- HMI
- Automatisches Hochregallager (ASRS)

---

## Materialfluss

Der geplante Materialfluss innerhalb des Lagers ist wie folgt aufgebaut:

![Package Flow](bilder/package_flow.png)

1. Paketeingang
2. Gewichtsklassifizierung
3. Höhenklassifizierung
4. Barcode-Erkennung
5. Datenbankabfrage
6. Automatische Lagerplatzzuweisung
7. Förderband-Routing
8. Pufferbereich
9. ASRS-Einlagerung
10. Aktualisierung der Lagerdatenbank

---

## Factory I/O Modell

Die Lagerumgebung wird vollständig in Factory I/O simuliert und dient als virtuelle Testplattform für die SPS-Programmierung und die Materialflusssteuerung.

![Factory I/O](bilder/factory_io_overview.png)

---

## Aktueller Entwicklungsstand

### Bereits umgesetzt

- ✅ Aufbau der Lagerumgebung in Factory I/O
- ✅ SPS-Grundsteuerung
- ✅ Materialflusssteuerung
- ✅ Gewichtsklassifizierung
- ✅ RFID-Benutzerverwaltung
- ✅ Raspberry Pi Integration
- ✅ Softwarearchitektur entworfen

### Aktuell in Entwicklung

- 🔄 Barcode-Erkennung mit Raspberry Pi Kamera
- 🔄 SQLite-Datenbankintegration
- 🔄 Dynamische Lagerplatzzuweisung
- 🔄 Förderband-Routing
- 🔄 Automatische ASRS-Ansteuerung
- 🔄 HMI-Visualisierung

---

## Demonstration

### Gewichtsklassifizierung

Eine erste Demonstration der Gewichtsklassifizierung befindet sich im Verzeichnis:

```text
videos/
└── weight_sorting_demo.mp4
```

---

## Eingesetzte Technologien

### SPS & Automatisierung

- Siemens TIA Portal
- Structured Text (ST)
- Ladder Logic (LD)

### Simulation

- Factory I/O

### Embedded Systems

- Raspberry Pi
- Python

### Identifikation

- RFID
- Barcode-System

### Datenbank

- SQLite

### Hardware

- Siemens SPS
- Raspberry Pi
- RFID Reader
- Raspberry Pi Kamera
- Industrie-Sensoren

---

## Projektstruktur

```text
smart-warehouse-automation/
│
├── codesys/
├── factory-io/
├── images/
├── videos/
│
├── README.md
├── LICENSE
└── .gitignore
```

---

## Geplante Erweiterungen

- Vollständige Barcode-Erkennung
- Intelligente Lagerplatzverwaltung
- Dynamisches Förderband-Routing
- Automatische Ein- und Auslagerung (ASRS)
- HMI zur Bedienung und Überwachung
- Datenbankgestützte Lagerverwaltung
- Performance-Optimierung

---

## Hinweis

Dieses Repository dokumentiert den aktuellen Entwicklungsstand des Projekts.

Neue Funktionen werden schrittweise implementiert und das Gesamtsystem kontinuierlich erweitert.