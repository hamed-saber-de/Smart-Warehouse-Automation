# Smart Warehouse Automation

> **Projektstatus:** In Entwicklung – Linie 1 läuft vollständig (Einlagern **und** Auslagern), Linien 2 und 3 folgen.

Automatisiertes Hochregallager, simuliert in **Factory I/O** und gesteuert von einer **Siemens S7-1200** (TIA Portal V20, SCL, S7-PLCSIM).
Pakete werden gewogen, nach Gewichtsklasse sortiert, mit einer eindeutigen ID verfolgt, in der Höhe vermessen, über eine Staustrecke vereinzelt und von einem Regalbediengerät (RBG) automatisch eingelagert. Auf Anforderung lagert das RBG ein Paket wieder aus und übergibt es an eine separate Auslagerstrecke.

Das Projekt entsteht neben meinem Master in Automatisierungstechnik. Ziel ist eine Steuerung, die so strukturiert ist, wie man sie auch in einer echten Anlage erwarten würde: modular, nachvollziehbar und mit sauberer Fehlerbehandlung.

---

## Inhalt

- [Demo](#demo)
- [Technologien](#technologien)
- [Materialfluss](#materialfluss)
- [Softwarearchitektur](#softwarearchitektur)
- [Stationen im Detail](#stationen-im-detail)
- [Lagerverwaltung](#lagerverwaltung)
- [Auslagern](#auslagern)
- [Alarme](#alarme)
- [I/O-Belegung](#io-belegung)
- [Projekt starten](#projekt-starten)
- [Repository-Struktur](#repository-struktur)
- [Raspberry Pi, OPC UA und Barcode – warum pausiert](#raspberry-pi-opc-ua-und-barcode--warum-pausiert)
- [Lessons Learned](#lessons-learned)
- [Roadmap](#roadmap)
- [Projekthistorie](#projekthistorie)

---

## Demo

| Video | Inhalt |
|---|---|
| [weight-sorting.mp4](videos/weight-sorting.mp4) | Erste Version: Gewichtsklassifizierung (CODESYS) |
| [storage-demo.mp4](videos/storage-demo.mp4) | Einlagern: Waage → Sortierung → Linie 1 → Drehtisch → RBG → Regalfach |
| [retrieval-demo.mp4](videos/retrieval-demo.mp4) | Auslagern: Auftrag → RBG → Auslagerstrecke |

![Factory I/O](images/factory_io_overview.png)

---

## Technologien

| Bereich | Eingesetzt |
|---|---|
| Steuerung | Siemens S7-1200, CPU 1211C DC/DC/DC |
| Engineering | TIA Portal V20, SCL (Structured Control Language) |
| Simulation | S7-PLCSIM V20, Factory I/O 2.5 (Treiber: Siemens S7-PLCSIM) |
| HMI | WinCC Comfort, TP700 Comfort (in Arbeit, Runtime-Simulation) |
| Vorgängerversion | CODESYS (Structured Text), Kopplung zu Factory I/O über Modbus TCP |

---

## Materialfluss

```
Emitter
  │
  ▼
Waage ──► Gewicht, Klasse, ID
  │
  ▼
Kettenförderer (Sortierung nach Klasse)
  ├── links    : Klasse 1 (leicht)  ──► Linie 1
  ├── geradeaus: Klasse 2 (mittel)  ──► Linie 2   (geplant)
  └── rechts   : Klasse 3 (schwer)  ──► Linie 3   (geplant)

Linie 1:
  Zone A (Höhenmessung) ──► Kurve ──► Zone B ──► Drehtisch ──► Übergabeförderer
                                                                     │
                                                                     ▼
                                                           Regalbediengerät (RBG)
                                                             │              ▲
                                                  Einlagern  ▼              │ Auslagern
                                                        Hochregal (54 Fächer)
                                                                            │
                                                                            ▼
                                            Auslagerstrecke: Förderer ──► Drehtisch ──► Abförderer ──► Versand
```

---

## Softwarearchitektur

### Grundprinzipien

- **Ein Funktionsbaustein (FB) pro Station:** `System`, `Infeed`, `Line_1`, `Crane_0`, `Outfeed`.
- **Schrittketten** mit `CASE`. Ausgänge werden ausschließlich in einer eigenen Region aus dem aktuellen Schritt gebildet.
- **Schrittüberwachung (Watchdog)** in jedem Schritt mit Bewegung. Schritte, in denen nur auf eine andere Station gewartet wird, haben bewusst **keinen** Watchdog. Normales Warten ist keine Störung.
- **Timer und Flanken** werden in jedem Zyklus außerhalb des `CASE` aufgerufen.
- **Einheitliche HMI-Schnittstelle** pro Station über UDTs: `Cmd` (Befehle), `Sts` (Status), `Par` (Parameter), `Alm` (Alarmwort). Damit ist die Steuerung HMI-unabhängig. WinCC, Unified oder eine Web-Oberfläche können später angebunden werden, ohne die Logik zu ändern.
- **HMI-Befehle sind Impulse:** Das HMI setzt das Bit, die SPS verarbeitet es und setzt es im selben Zyklus zurück.
- **Rücksetzdominante Selbsthaltung** für den Automatikbetrieb. Not-Halt, Stopp oder Störung schalten immer ab.

### Bausteine

| Baustein | Typ | Aufgabe |
|---|---|---|
| `System` | FB | Start/Stopp/Not-Halt, Warnleuchte, Sirene |
| `Infeed` | FB | Waage + Kettenförderer (zwei unabhängige Schrittketten) |
| `Line_1` | FB | Staustrecke, Höhenmessung, FIFO, Drehtisch, Übergabe an RBG |
| `Crane_0` | FB | RBG: Einlagern (Schritte 10–80) und Auslagern (Schritte 100–170) |
| `Outfeed` | FB | Auslagerstrecke: Förderer → Drehtisch → Abförderer |
| `Find_Free_Cell` | FC | Lagerplatzvergabe nach Gewicht und Höhe |
| `Find_Cell_By_ID` | FC | Sucht das Fach zu einer Paket-ID |
| `HMI` | Global-DB | Schnittstelle zum HMI (je Station Cmd/Sts/Par/Alm) |
| `Plant` | Global-DB | Anlagenweite Signale (Start, Stopp, Not-Halt OK, Line1_Free) |
| `Track` | Global-DB | Übergabe-Mailboxen zwischen Stationen (Datensatz + Valid-Flag) |
| `Warehouse` | Global-DB, **remanent** | Lagerspeicher: `Cell[1..3, 1..54]` |

### Datentypen (UDT)

| UDT | Inhalt |
|---|---|
| `typePackage` | ID, Barcode, Gewicht, Klasse, Höhe, Linie, Status – der Datensatz, der mit dem Paket wandert |
| `typeSlot` | Inhalt eines Regalfachs: ID, Barcode, Gewicht, Klasse, Höhe, Status |
| `typeStation_Cmd` / `typeStation_Sts` | Standard-Befehle und -Status jeder Station |
| `typeInfeed_*`, `typeLine_*`, `typeCrane_*`, `typeOutfeed_*` | Parameter und HMI-Struktur je Station |

### Materialverfolgung

Jedes Paket bekommt an der Waage einen Datensatz (`typePackage`). Dieser Datensatz wird von Station zu Station über **Mailboxen** im DB `Track` weitergegeben:

```
Infeed ──[Track.L1_In]──► Line_1 (FIFO Queue[1..8]) ──[Track.C0_In]──► Crane_0 ──► Warehouse.Cell[..]
                                                                         Crane_0 ──[Track.Out]──► Outfeed
```

Eine Station schreibt den Datensatz und setzt `..._Valid`. Die nächste Station übernimmt ihn und setzt `..._Valid` zurück. Solange die Mailbox belegt ist, gibt die vorherige Station kein neues Paket ab.

---

## Stationen im Detail

### Infeed: Waage und Sortierung

- **Waage:** 0–10 V entspricht 0–100 kg. Tara = 2,0 V (Palette 20 kg), Faktor 10 kg/V. Ergebnis: Nettogewicht in kg.
- **Beruhigungszeit** `T_Settle`, bevor gewogen wird.
- **Klassen:** ≤ 9,0 kg leicht, ≤ 12,5 kg mittel, darüber schwer. Die Grenzen liegen bewusst zwischen den realen Paketgewichten (8 / 10 / 15 kg), damit Messrauschen keine falsche Klasse erzeugt.
- **ID je Klasse:** 100001…, 200001…, 300001…
- **Kettenförderer:** Ein leichtes Paket wird nur abgegeben, wenn Linie 1 Platz hat (`Plant.Line1_Free`). Sonst wartet es **stehend** auf dem Kettenförderer (Schritt 17). Bewegen und Warten sind getrennte Schritte.
- **Entprellung:** Paletten haben Lücken zwischen den Brettern. Ein Sensor gilt erst als frei, wenn er `T_Sensor_Free` lang frei ist.

### Linie 1: Staustrecke

- **Höhenmessung** mit Light Array (8 Strahlen) zwischen zwei Sensoren mit **Peak-Hold**. Der Light Array liefert eine Bitmaske (1 Bit pro Strahl). Gespeichert wird die Anzahl unterbrochener Strahlen.
- **Vereinzelung:** Zone A → Kurve → Zone B. Pakete werden einzeln freigegeben (`A_Pass`, `B_Pass`), Zone B hat eine Kapazität mit Platzreservierung (`B_Count`).
- **Hysterese:** Linie gilt als voll bei 7 Paketen und wieder frei bei 2. Steht sie zu lange voll, kommt eine Warnung, keine Störung.
- **FIFO** `Queue[1..8]` mit den Datensätzen der Pakete auf der Linie.
- **Drehtisch:** Eintritt über Back-Limit, Zentrierung, wenn beide Endlagen frei sind, Drehen auf 90°, Abgabe nur, wenn Übergabeförderer und RBG frei sind. Der Drehtisch dreht zurück, sobald das Paket ihn verlassen hat.

### Crane_0: Regalbediengerät (Einlagern)

| Schritt | Aktion | Weiter, wenn |
|---|---|---|
| 0 | Ruhe, Auftragswahl | Auslagerauftrag (Vorrang) oder Paket in Mailbox |
| 10 | Fahrt zur Übernahmeposition (Ruhe 55) | angekommen |
| 20 | Gabel in die Palette | Endlage Übernahmeseite |
| 30 | Hub hoch | Zeit + keine Z-Bewegung |
| 40 | Gabel Mitte | Mitte-Endlage |
| 45 | Hub runter vor der Fahrt | Zeit + keine Z-Bewegung |
| 50 | Fahrt zum Fach | angekommen (wirklich bewegt + Stillstand) |
| 55 | Hub hoch | Zeit + keine Z-Bewegung |
| 60 | Gabel ins Regal | Endlage Regalseite |
| 70 | Hub runter, Palette liegt im Fach | Zeit + keine Z-Bewegung |
| 80 | Gabel Mitte, Lagerspeicher aktualisieren | Mitte-Endlage |

Wichtige Details:

- **Ankunftserkennung:** „Angekommen“ heißt: Das RBG hat sich seit Beginn des Fahrschritts tatsächlich bewegt **und** steht seit `T_Arrive` still. Sonst würde der erste Zyklus vor dem Losfahren schon als „angekommen“ gelten.
- **Gabel-Ausgänge** bleiben während des Hubs aktiv, sonst fährt Factory I/O die Gabel sofort zurück.
- **Fahr-Verriegelung:** Das Fahrziel darf sich nur bei Gabel in Mitte **ändern**. Ist die Gabel draußen, wird das letzte Ziel gehalten (nicht 0, denn 0 = Stopp sperrt auch den Hub).

---

## Lagerverwaltung

- `Warehouse.Cell[Linie, Fach]` speichert pro Fach ID, Barcode, Gewicht, Klasse, Höhe und Status (0 = leer, 2 = belegt, 3 = Auslagerung angefordert).
- Der DB ist **remanent** und bleibt bei Netz-Aus erhalten.
- **Fachnummerierung (Factory I/O):** zeilenweise von unten, 9 Spalten × 6 Reihen. Fach 1–9 = unterste Reihe.
  `Fach = (Reihe − 1) × Spalten + Spalte`

### Lagerplatzvergabe (`Find_Free_Cell`)

1. **Kriterium 1 – Gewicht → Zone:** schwer = untere Reihen, mittel = mittlere Reihen, leicht = obere Reihen.
2. **Kriterium 2 – Höhe → Suchrichtung in der Zone:** hohe Pakete von unten, flache von oben.
3. Gesucht wird erst in der eigenen Zone, dann nur in **tieferen** Zonen, nie höher. Innerhalb einer Reihe gilt die nächstgelegene Spalte zuerst.

> **Erkenntnis:** Da der Kettenförderer bereits nach Gewicht auf die Linien sortiert, kommen auf einer Linie fast nur Pakete einer Klasse an. Das Kriterium „schwer unten“ wirkt daher vor allem über die Linien hinweg. Innerhalb einer Linie wird als Nächstes eine Strategie nach Höhe oder Zugriffshäufigkeit (ABC) untersucht.

---

## Auslagern

Ein Auslagerauftrag wird per Fachnummer **oder** Paket-ID gestellt (aktuell über die Beobachtungstabelle, später über das HMI):

| Variable | Bedeutung |
|---|---|
| `HMI.Crane_0.Ret_Cell` | Fachnummer 1…54 (0 = über ID suchen) |
| `HMI.Crane_0.Ret_ID` | Paket-ID, falls `Ret_Cell = 0` |
| `HMI.Crane_0.Ret_Req` | Impuls: Auftrag senden |
| `HMI.Crane_0.Ret_Pending` | Status: Auftrag angenommen, wartet bzw. läuft |

Ablauf:

- Der Auftrag wird **geprüft** (Fach muss belegt sein bzw. ID muss existieren). Ein ungültiger Auftrag setzt Alarm-Bit 3.
- Der Auftrag wird **gespeichert** (Latch) und geht nicht verloren, auch wenn das RBG gerade beschäftigt ist.
- **Keine Unterbrechung:** Aufträge werden nur in Schritt 0 vergeben. Eine laufende Einlagerung wird immer zu Ende gefahren. Danach hat das Auslagern Vorrang.
- **Getrennter Auslagerstich:** Ein- und Auslagerung haben eigene Übergabepunkte. Das vermeidet Deadlocks zwischen ein- und ausgehenden Paketen.
- Das RBG startet nur, wenn die Auslagerstrecke frei ist (`Track.Out_Free`).
- **Fail-safe:** Das Fach wird erst gelöscht, wenn der Sensor auf dem Auslagerförderer die Palette bestätigt.

| Schritt | Aktion |
|---|---|
| 100 | Fahrt zum Fach |
| 110 | Gabel ins Regal |
| 120 | Hub hoch |
| 130 | Gabel Mitte |
| 135 | Hub runter vor der Fahrt |
| 140 | Fahrt zur Auslagerposition |
| 145 | Hub hoch |
| 150 | Gabel zur Auslagerseite |
| 160 | Hub runter, Palette auf dem Förderer |
| 170 | Gabel Mitte + Sensor bestätigt → Fach leeren, Datensatz an Outfeed |

Die Auslagerstrecke (`Outfeed`) ist im Ruhezustand komplett aus. Sie startet, sobald das RBG ein Paket abgelegt hat, und meldet „versendet“, wenn der Endsensor entprellt frei wird.

---

## Alarme

Jede Station hat ein Alarmwort `HMI.<Station>.Alm`:

| Bit | Infeed | Line_1 | Crane_0 | Outfeed |
|---|---|---|---|---|
| 0 | Not-Halt | Not-Halt | Not-Halt | Not-Halt |
| 1 | Schritt-Timeout | – | Schritt-Timeout | Schritt-Timeout |
| 2 | – | – | Lager voll | – |
| 3 | – | FIFO-Überlauf | Auslagerauftrag ungültig | – |
| 4 | – | Keine Höhe gemessen | – | – |
| 5 | – | Linie zu lange voll (Warnung) | – | – |
| 6 | – | Drehtisch-Timeout | – | – |

---

## I/O-Belegung

Factory I/O, Treiber **Siemens S7-PLCSIM**, Modell S7-1200, Bool In/Out 128, numerische Werte DWORD ab Offset 30.

| Bereich | Eingänge | Ausgänge | Analog / numerisch |
|---|---|---|---|
| Anlage (Taster, Leuchten) | %I0.x | %Q0.x | – |
| Infeed | %I1.x | %Q1.x | %ID30 Waage (Real, V) |
| Linie 1 | %I2.x, %I3.x | %Q2.x | %ID34 Light Array (DInt) |
| RBG 0 | %I8.x | %Q8.x | %QD30 Zielposition (DInt) |
| Outfeed 1 | %I9.x | %Q9.x | – |
| Linie 2 / RBG 1 / Outfeed 2 (geplant) | %I4–5.x / %I10.x / %I11.x | %Q4.x / %Q10.x / %Q11.x | %ID38 / %QD34 |
| Linie 3 / RBG 2 / Outfeed 3 (geplant) | %I6–7.x / %I12.x / %I13.x | %Q6.x / %Q12.x / %Q13.x | %ID42 / %QD38 |

Die vollständigen Variablentabellen liegen als Excel-Export in `tia-portal/tags/`.

---

## Projekt starten

**Voraussetzungen**

- TIA Portal V20 mit STEP 7 Basic oder Professional
- S7-PLCSIM V20
- Factory I/O 2.5 (eine Edition mit dem Siemens-S7-PLCSIM-Treiber)
- Optional: WinCC Comfort für das HMI

**Schritte**

1. TIA-Archiv aus `tia-portal/` dearchivieren (*Project → Retrieve*).
2. PLC_1 übersetzen und in PLCSIM laden. PLCSIM auf **RUN**.
3. Szene aus `factory-io/` öffnen, Treiber **Siemens S7-PLCSIM** wählen, verbinden.
4. Simulation starten (Play) und Start-Taster drücken.
5. Für das Auslagern: Beobachtungstabelle `Watch_Retrieval` öffnen, `Ret_Cell` setzen, `Ret_Req` auf TRUE.

> Hinweis: Factory I/O kann Signale selbst forcen (Ausrufezeichen im Treiberfenster). Ein dort geforcter Wert überschreibt die SPS. Nach Tests immer alle Forces entfernen.

---

## Repository-Struktur

```text
smart-warehouse-automation/
│
├── tia-portal/
│   ├── Smart_Warehouse.zap20      # TIA-Projektarchiv
│   ├── sources/                   # SCL-Quellen (FB, FC, UDT, DB) zum Nachlesen und Importieren
│   └── tags/                      # Variablentabellen (Excel-Export)
├── factory-io/                    # Factory-I/O-Szene
├── codesys/                       # Vorgängerversion (CODESYS, Modbus TCP)
├── images/
├── videos/
│
├── README.md
├── LICENSE
└── .gitignore
```

Das TIA-Projekt selbst ist binär. Deshalb liegen zusätzlich alle Bausteine als **SCL-Quelltext** im Repository. So sind Änderungen im Git-Verlauf lesbar.

---

## Raspberry Pi, OPC UA und Barcode – warum pausiert

Geplant war, einen Raspberry Pi per **OPC UA** an die SPS anzubinden. Er sollte Barcodes mit einer Kamera lesen und RFID-Benutzerrechte (Visitor, Operator, Maintenance, Supervisor, Master) verwalten.

In der aktuellen Konfiguration ist das **nicht möglich**:

- Das normale **S7-PLCSIM** kommuniziert nur mit TIA Portal und WinCC. Es stellt keine Netzwerkschnittstelle nach außen bereit, also weder OPC UA noch S7-Kommunikation für Fremdgeräte.
- Externe Kommunikation mit einer simulierten SPS bietet erst **S7-PLCSIM Advanced** (virtuelle Ethernet-Schnittstelle). PLCSIM Advanced unterstützt jedoch nur **S7-1500** (und ET 200SP CPUs), nicht die S7-1200, und erfordert eine eigene Lizenz, die mir derzeit nicht zur Verfügung steht.

Deshalb ist dieser Teil vorerst **pausiert**. Die Software ist aber schon darauf vorbereitet: Ein Auslagerauftrag ist eine einfache Schnittstelle (`Ret_Cell` / `Ret_ID` / `Ret_Req`). Ein Barcode-Scanner wäre später nur eine weitere Quelle für genau diesen Auftrag, ohne Änderung der RBG-Logik.

Mögliche Wege für später:

1. CPU auf **S7-1500** umstellen und mit **PLCSIM Advanced** simulieren. Der SCL-Code ist weitgehend übertragbar.
2. Eine **reale S7-1200** verwenden. Dann läuft OPC UA bzw. die Kommunikation zum Raspberry Pi über das echte Netzwerk.

---

## Lessons Learned

- **Erst Mechanik, dann Code:** Das RBG fuhr eine Stunde lang nicht. Ein Förderer stand physisch im Fahrweg.
- **Sensorreihenfolge vorher testen**, statt sie anzunehmen. Beim Drehtisch kommt beim Eintritt zuerst das Back-Limit.
- **Factory I/O hat eigene Forces.** Ein geforcter Tag in der Simulation ignoriert jeden SPS-Wert.
- **Ein Schritt, eine Aufgabe:** „Bewegen“ und „Warten“ gehören in getrennte Schritte, sonst läuft ein Antrieb während des Wartens weiter.
- **Rückmeldung statt Hoffnung:** Ein Schritt geht nur weiter, wenn ein Sensor das Ergebnis bestätigt, nicht weil ein Befehl gegeben wurde.
- **Verriegelungen** sollen falsche Bewegungen verhindern, nicht die ganze Maschine blockieren.
- **Positionen im Numerical-Modus sind fest:** Jede Zielposition des RBG hat ein festes X und Z. Ein Übergabeförderer muss exakt auf der Höhe einer anfahrbaren Position stehen.
- **Zyklusreihenfolge beachten:** Eine Variable, die erst später im Zyklus geschrieben wird, hat weiter oben noch den Wert des letzten Zyklus.

---

## Roadmap

- [x] Infeed: Wiegen, Klassifizieren, ID, Sortierung
- [x] Linie 1: Staustrecke, Höhenmessung, FIFO, Drehtisch
- [x] RBG 0: automatisches Einlagern mit Lagerplatzvergabe
- [x] Remanenter Lagerspeicher
- [x] Auslagern per Fachnummer oder ID, Auslagerstrecke
- [ ] Bausteine wiederverwendbar machen (Ein-/Ausgänge als Parameter) → Linien 2 und 3 als Instanzen
- [ ] HMI (WinCC Comfort): Übersicht, RBG-Handbetrieb, Live-Regalansicht 6 × 9, Auslagern per Klick, Alarme
- [ ] Lagerstrategie innerhalb einer Linie (Höhe / ABC)
- [ ] Sicherheitsprogramm (F-CPU) in einer Projektkopie
- [ ] Raspberry Pi: OPC UA, Barcode, RFID-Benutzerrechte (siehe oben)

---

## Projekthistorie

| Version | Plattform | Stand |
|---|---|---|
| v1 | CODESYS, ST, Modbus TCP zu Factory I/O | Erste Version: Materialfluss und Gewichtsklassifizierung |
| v2 | TIA Portal V20, SCL, S7-PLCSIM | Komplette Neuentwicklung mit modularer Struktur, Materialverfolgung, Ein- und Auslagerung |

---

## Hinweis

Dieses Repository dokumentiert den aktuellen Entwicklungsstand. Es handelt sich um ein Simulationsprojekt (Factory I/O + S7-PLCSIM), nicht um eine reale Anlage.
