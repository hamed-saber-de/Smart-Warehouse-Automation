# Smart Warehouse Automation

> **Projektstatus:** In Entwicklung – drei Linien laufen vollständig: Einlagern, Zonensteuerung und Auslagern. **Neu:** echte CPU 1212C mit Raspberry Pi über Modbus TCP und RFID-Badge-Login. Als Nächstes: HMI (WinCC) mit Bedienrechten aus dem Badge-Login.

Automatisiertes Hochregallager, simuliert in **Factory I/O** und gesteuert von einer **Siemens S7-1200** (TIA Portal V20, SCL, S7-PLCSIM).
Pakete werden gewogen, nach Gewichtsklasse auf **drei Linien** verteilt, mit einer eindeutigen ID verfolgt und in der Höhe vermessen. Jede Linie ist als **staudruckloser Stauförderer** mit Zonensteuerung aufgebaut. Am Ende jeder Linie lagert ein eigenes Regalbediengerät (RBG) die Pakete automatisch ein und auf Anforderung wieder aus.

Zusätzlich läuft das Programm auf einer **echten CPU 1212C DC/DC/DC**. Ein **Raspberry Pi** ist per **Modbus TCP** angebunden und meldet Mitarbeiter per **RFID-Karte** an der Anlage an. Die SPS prüft die Karte und liefert die Berechtigungsstufe für das HMI.

Das Projekt entsteht neben meinem Master in Automatisierungstechnik. Ziel ist eine Steuerung, die so strukturiert ist, wie man sie auch in einer echten Anlage erwarten würde: modular, nachvollziehbar und mit sauberer Fehlerbehandlung.

---

## Inhalt

- [Demo](#demo)
- [Technologien](#technologien)
- [Systemübersicht](#systemübersicht)
- [Materialfluss](#materialfluss)
- [Softwarearchitektur](#softwarearchitektur)
- [Stationen im Detail](#stationen-im-detail)
- [Zonensteuerung](#zonensteuerung)
- [Lagerverwaltung](#lagerverwaltung)
- [Auslagern](#auslagern)
- [Alarme](#alarme)
- [I/O-Belegung](#io-belegung)
- [Projekt starten](#projekt-starten)
- [Repository-Struktur](#repository-struktur)
- [Raspberry Pi und Badge-Login (Modbus TCP)](#raspberry-pi-und-badge-login-modbus-tcp)
- [Lessons Learned](#lessons-learned)
- [Roadmap](#roadmap)
- [Projekthistorie](#projekthistorie)

---

## Demo

| Video | Inhalt |
|---|---|
| [three-lines-demo.mp4](videos/three-lines-demo.mp4) | **Aktuell:** drei Linien mit Zonensteuerung, drei RBG, Ein- und Auslagern |
| [storage-demo.mp4](videos/storage-demo.mp4) | Einlagern auf Linie 1: Waage → Sortierung → Linie → Drehtisch → RBG → Regalfach |
| [retrieval-demo.mp4](videos/retrieval-demo.mp4) | Auslagern: Auftrag → RBG → Auslagerstrecke |
| [weight-sorting.mp4](videos/weight-sorting.mp4) | Erste Version: Gewichtsklassifizierung (CODESYS) |

![Factory I/O](images/factory_io_overview.png)

---

## Technologien

| Bereich | Eingesetzt |
|---|---|
| Steuerung | Siemens S7-1200, CPU 1212C DC/DC/DC (Firmware V4.4) – echte Hardware und PLCSIM |
| Engineering | TIA Portal V20, SCL (Structured Control Language), LAD |
| Simulation | S7-PLCSIM V20, Factory I/O 2.5 (Treiber: Siemens S7-PLCSIM) |
| Kommunikation | Modbus TCP: `MB_SERVER` auf der CPU, Raspberry Pi als Client |
| Edge-Gerät | Raspberry Pi, Python 3 (pymodbus, evdev), USB-RFID-Leser |
| HMI | WinCC Comfort, TP700 Comfort (in Arbeit, Runtime-Simulation) |
| Vorgängerversion | CODESYS (Structured Text), Kopplung zu Factory I/O über Modbus TCP (nur noch im Git-Verlauf) |

---

## Systemübersicht

![Systemarchitektur](images/system_architecture.png)

---

## Materialfluss

```mermaid
flowchart TB
  E["Emitter"] --> W["Waage<br/>Gewicht · Klasse · ID"]
  W --> K{"Kettenförderer<br/>Sortierung"}
  K -- "Klasse 1 – leicht" --> L1["Linie 1<br/>6 Zonen · Höhe · FIFO"]
  K -- "Klasse 2 – mittel" --> L2["Linie 2<br/>5 Zonen · Höhe · FIFO"]
  K -- "Klasse 3 – schwer" --> L3["Linie 3<br/>6 Zonen · Höhe · FIFO"]
  L1 --> R1["Drehtisch → RBG 0"]
  L2 --> R2["Drehtisch → RBG 1"]
  L3 --> R3["Drehtisch → RBG 2"]
  R1 <--> H1[("Regal 1<br/>54 Fächer")]
  R2 <--> H2[("Regal 2<br/>54 Fächer")]
  R3 <--> H3[("Regal 3<br/>54 Fächer")]
  R1 -- "Auslagern" --> O1["Auslagerstrecke 1"]
  R2 -- "Auslagern" --> O2["Auslagerstrecke 2"]
  R3 -- "Auslagern" --> O3["Auslagerstrecke 3"]
```

```
Emitter → Waage (Gewicht, Klasse, ID) → Kettenförderer
   ├── links     : Klasse 1 (leicht)  → Linie 1 → Drehtisch 3 → Übergabe → RBG 0 → Regal 1 → Auslagerstrecke 1
   ├── geradeaus : Klasse 2 (mittel)  → Linie 2 → Drehtisch 2 → Übergabe → RBG 1 → Regal 2 → Auslagerstrecke 2
   └── rechts    : Klasse 3 (schwer)  → Linie 3 → Drehtisch 1 → Übergabe → RBG 2 → Regal 3 → Auslagerstrecke 3

Jede Linie: Zone 1 (2 m, Höhenmessung) → Zone 2 … Zone n (je 2 m, Kurve = eigene Zone) → Drehtisch
```

---

## Softwarearchitektur

### Grundprinzipien

- **Ein Funktionsbaustein (FB) pro Station:** `System`, `Infeed`, `Line_1..3`, `Crane_0..2`, `Outfeed`, `Outfeed_2..3`.
- **Ein wiederverwendbarer FB `Zone`** für jede Förderzone, als Multiinstanz in den Linien-FBs (Linie 1 und 3: 6 Zonen, Linie 2: 5 Zonen).
- **Schrittketten** mit `CASE`. Ausgänge werden ausschließlich in einer eigenen Region aus dem aktuellen Schritt gebildet.
- **Schrittüberwachung (Watchdog)** in jedem Schritt mit Bewegung. Schritte, in denen nur auf eine andere Station gewartet wird, haben bewusst **keinen** Watchdog. Normales Warten ist keine Störung.
- **Timer und Flanken** werden in jedem Zyklus außerhalb des `CASE` aufgerufen.
- **Einheitliche HMI-Schnittstelle** pro Station über UDTs: `Cmd` (Befehle), `Sts` (Status), `Par` (Parameter), `Alm` (Alarmwort). Damit ist die Steuerung HMI-unabhängig.
- **HMI-Befehle sind Impulse:** Das HMI setzt das Bit, die SPS verarbeitet es und setzt es im selben Zyklus zurück.
- **Rücksetzdominante Selbsthaltung** für den Automatikbetrieb. Not-Halt, Stopp oder Störung schalten immer ab.

### Variablen in Schichten

```
Factory I/O  →  Variablentabellen (IO_...)  →  FB + Instanz-DB  →  Global-DBs (HMI / Plant / Track / Warehouse)  →  HMI
```

| Schicht | Inhalt | Regel |
|---|---|---|
| Variablentabellen | `IO_Plant`, `IO_Line_1..3`, `IO_Crane_0..2`, `IO_Outfeed_1..3` | Ein Name pro Adresse |
| Instanz-DB | Schritt, FIFO, Timer, Zonen | Gedächtnis einer Station |
| `HMI` | `Cmd` / `Sts` / `Par` / `Alm` je Station, `Badge` (Login) | Einzige Schnittstelle zum HMI |
| `Plant` | Start, Stopp, Not-Halt OK, `Line1..3_Free` | Anlagenweite Signale |
| `Track` | Mailboxen zwischen Stationen | Datensatz + Valid-Flag |
| `Warehouse` (remanent) | `Cell[1..3, 1..54]` | Lagerspeicher je Linie |
| `DB_Modbus` (nicht optimiert) | `Holding_Reg[0..19]`, Verbindung, Diagnose | Einzige Schnittstelle zum Raspberry Pi |
| `Badge_Users` (remanent) | `User[1..10]`: Kartennummer, Name, Stufe, Freigabe | Benutzertabelle |

### Bausteine

| Baustein | Typ | Aufgabe |
|---|---|---|
| `System` | FB | Start/Stopp/Not-Halt, Warnleuchte, Sirene |
| `Infeed` | FB | Waage + Kettenförderer (zwei unabhängige Schrittketten), Verteilung auf drei Linien |
| `Zone` | FB | Eine Förderzone: fahren, am Ende anhalten, nur an eine freie Folgezone übergeben |
| `Line_1`, `Line_2`, `Line_3` | FB | Zonen, Höhenmessung, FIFO, Drehtisch, Übergabe an RBG |
| `Crane_0`, `Crane_1`, `Crane_2` | FB | RBG: Einlagern (Schritte 10–80) und Auslagern (Schritte 100–170) |
| `Outfeed`, `Outfeed_2`, `Outfeed_3` | FB | Auslagerstrecke: Förderer → Drehtisch → Abförderer |
| `Find_Free_Cell` | FC | Lagerplatzvergabe nach Gewicht und Höhe (Score) |
| `Find_Cell_By_ID` | FC | Sucht das Fach zu einer Paket-ID |
| `MB_SERVER` | System-FB | Modbus-TCP-Server (Port 502) für den Raspberry Pi |
| `Pi_Link` | FB | Heartbeat-Überwachung des Pi, Badge-Login/Logout, Anlernen neuer Karten |

### Materialverfolgung

Jedes Paket bekommt an der Waage einen Datensatz (`typePackage`: ID, Gewicht, Klasse, Höhe, Linie, Status). Er wandert über **Mailboxen** im DB `Track` von Station zu Station:

```
Infeed ──[Lx_In]──► Line_x (FIFO) ──[Cy_In]──► Crane_y ──► Warehouse.Cell[x, ..]
                                                Crane_y ──[Out_x]──► Outfeed_x
```

Eine Station schreibt den Datensatz und setzt `..._Valid`. Die nächste Station übernimmt ihn und setzt `..._Valid` zurück. Solange die Mailbox belegt ist, gibt die vorherige Station kein neues Paket ab.

---

## Stationen im Detail

### Infeed: Waage und Sortierung

- **Waage:** 0–10 V entspricht 0–100 kg. Tara = 2,0 V (Palette 20 kg), Faktor 10 kg/V → Nettogewicht in kg.
- **Klassen:** ≤ 9,0 kg leicht (Linie 1), ≤ 12,5 kg mittel (Linie 2), darüber schwer (Linie 3). IDs je Klasse: 100001…, 200001…, 300001…
- **Kettenförderer:** Ein Paket wird nur abgegeben, wenn seine Ziellinie frei ist (`Plant.LineX_Free`). Sonst wartet es **stehend** auf dem Kettenförderer. Bewegen und Warten sind getrennte Schritte.
- **Entprellung:** Paletten haben Lücken zwischen den Brettern. Ein Sensor gilt erst als frei, wenn er eine einstellbare Zeit lang frei ist.

### Linien: Höhenmessung und Drehtisch

- **Höhenmessung** in Zone 1 mit Light Array (8 Strahlen) und **Peak-Hold** zwischen Eingangssensor und Zonenende. Der Light Array liefert eine Bitmaske; gespeichert wird die Anzahl unterbrochener Strahlen.
- **FIFO** `Queue[1..8]` mit den Datensätzen der Pakete auf der Linie.
- **Drehtisch:** Eintritt über Back-Limit, Zentrierung, wenn beide Endlagen frei sind, Drehen auf 90°, Abgabe nur, wenn Übergabeförderer und RBG frei sind. Der Drehtisch dreht zurück, sobald das Paket ihn verlassen hat.

### RBG: Einlagern

| Schritt | Aktion | Weiter, wenn |
|---|---|---|
| 0 | Ruhe, Auftragswahl | Auslagerauftrag (Vorrang) oder Paket in Mailbox |
| 10 | Fahrt zur Übernahmeposition | angekommen |
| 20 | Gabel in die Palette | Endlage Übernahmeseite |
| 30 | Hub hoch | Zeit + keine Z-Bewegung |
| 40 | Gabel Mitte | Mitte-Endlage |
| 45 | Hub runter vor der Fahrt | Zeit + keine Z-Bewegung |
| 50 | Fahrt zum Fach | angekommen (wirklich bewegt + Stillstand) |
| 55 | Hub hoch | Zeit + keine Z-Bewegung |
| 60 | Gabel ins Regal | Endlage Regalseite |
| 70 | Hub runter, Palette liegt im Fach | Zeit + keine Z-Bewegung |
| 80 | Gabel Mitte, Lagerspeicher aktualisieren | Mitte-Endlage |

- **Ankunftserkennung:** „Angekommen“ heißt: Das RBG hat sich seit Beginn des Fahrschritts tatsächlich bewegt **und** steht seit `T_Arrive` still.
- **Gabel-Ausgänge** bleiben während des Hubs aktiv, sonst fährt Factory I/O die Gabel sofort zurück.
- **Fahr-Verriegelung:** Das Fahrziel darf sich nur bei Gabel in Mitte **ändern**. Ist die Gabel draußen, wird das letzte Ziel gehalten (nicht 0, denn 0 = Stopp sperrt auch den Hub).

---

## Zonensteuerung

Jede Linie besteht aus 2-m-Förderern. Jeder Förderer ist eine **Zone** mit eigenem Antrieb und einem Sensor am Zonenende. Die Kurve ist eine eigene Zone.

```
Kette ─● [Zone 1 + Light Array ●] → [Zone 2 ●] → [Zone 3 ●] → [Kurve ●] → [Zone 5 ●] → [Zone 6 ●] → Drehtisch
```

Regel des FB `Zone`:

> Der Förderer läuft, bis das Paket am Zonenende ankommt, und hält dort an. Er gibt das Paket nur weiter, wenn die nächste Zone leer ist. Die Zone ist wieder frei, wenn der Endsensor entprellt frei ist.

So stauen sich die Pakete **ohne Berührung** und mit Abstand. Ist das RBG beschäftigt, füllt sich die Linie von vorne nach hinten; ist sie voll, wartet das nächste Paket auf dem Kettenförderer. Derselbe FB wird pro Linie fünf- bzw. sechsmal als Multiinstanz verwendet.

---

## Lagerverwaltung

- `Warehouse.Cell[Linie, Fach]` speichert pro Fach ID, Barcode, Gewicht, Klasse, Höhe und Status (0 = leer, 2 = belegt, 3 = Auslagerung angefordert).
- Der DB ist **remanent** und bleibt bei Netz-Aus und Download erhalten.
- **Fachnummerierung (Factory I/O):** zeilenweise von unten, 9 Spalten × 6 Reihen. Fach 1–9 = unterste Reihe.

### Lagerplatzvergabe (`Find_Free_Cell`)

Da der Kettenförderer die Pakete schon nach Gewichtsklasse auf die Linien verteilt, wird **innerhalb jeder Linie** relativ bewertet:

```
Score = 0,6 × Gewichtsanteil (innerhalb des Gewichtsbereichs der Linie) + 0,4 × Höhenanteil
Score 1 (schwer/hoch) → unterste Reihe      Score 0 (leicht/flach) → oberste Reihe
```

Ist die bevorzugte Reihe voll, wird abwechselnd eine Reihe tiefer und eine höher gesucht. Innerhalb einer Reihe gilt die nächstgelegene Spalte zuerst.

---

## Auslagern

| Variable | Bedeutung |
|---|---|
| `HMI.Crane_x.Ret_Cell` | Fachnummer 1…54 (0 = über ID suchen) |
| `HMI.Crane_x.Ret_ID` | Paket-ID, falls `Ret_Cell = 0` |
| `HMI.Crane_x.Ret_Req` | Impuls: Auftrag senden |
| `HMI.Crane_x.Ret_Pending` | Status: Auftrag angenommen, wartet bzw. läuft |

- Der Auftrag wird **geprüft** (Fach belegt bzw. ID vorhanden) und **gespeichert** (Latch).
- **Keine Unterbrechung:** Aufträge werden nur in Schritt 0 vergeben. Eine laufende Einlagerung wird zu Ende gefahren, danach hat das Auslagern Vorrang.
- **Getrennter Auslagerstich** je Linie: keine Deadlocks zwischen ein- und ausgehenden Paketen.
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

---

## Alarme

| Bit | Infeed | Line_x | Crane_x | Outfeed_x |
|---|---|---|---|---|
| 0 | Not-Halt | Not-Halt | Not-Halt | Not-Halt |
| 1 | Schritt-Timeout | – | Schritt-Timeout | Schritt-Timeout |
| 2 | – | – | Lager voll | – |
| 3 | – | FIFO-Überlauf | Auslagerauftrag ungültig | – |
| 4 | – | Keine Höhe gemessen | – | – |
| 5 | – | Linie zu lange voll (Warnung) | – | – |
| 6 | – | Drehtisch-Timeout | – | – |

Badge-Login (`HMI.Badge.Alm`): Bit 0 = Raspberry Pi offline (kein Heartbeat seit 3 s), Bit 1 = unbekannte oder gesperrte Karte.

---

## I/O-Belegung

Factory I/O, Treiber **Siemens S7-PLCSIM**, Modell S7-1200, Bool In/Out 128, numerische Werte DWORD ab Offset 30.

| Bereich | Eingänge | Ausgänge | Numerisch |
|---|---|---|---|
| Anlage, Infeed | %I0.x, %I1.x | %Q0.x, %Q1.x | %ID30 Waage |
| Linie 1 / RBG 0 / Outfeed 1 | %I2–3.x / %I8.x / %I9.x | %Q2–3.x / %Q8.x / %Q9.x | %ID34 / %QD30 |
| Linie 2 / RBG 1 / Outfeed 2 | %I4–5.x / %I10.x / %I11.x | %Q4–5.x / %Q10.x / %Q11.x | %ID38 / %QD34 |
| Linie 3 / RBG 2 / Outfeed 3 | %I6–7.x / %I12.x / %I13.x | %Q6–7.x / %Q12.x / %Q13.x | %ID42 / %QD38 |

---

## Projekt starten

**Simulation (Lager mit Factory I/O)**

1. TIA-Archiv aus `tia-portal/` dearchivieren (*Project → Retrieve*).
2. PLC_1 übersetzen und in PLCSIM laden. PLCSIM auf **RUN**.
3. Szene aus `factory-io/` öffnen, Treiber **Siemens S7-PLCSIM** wählen, verbinden.
4. Simulation starten und Start-Taster drücken.
5. Vor einem neuen Test: Factory I/O zurücksetzen **und** den Lagerspeicher leeren (`Test_Store.Clear_All`), sonst passen Szene und Speicher nicht zusammen.

> Hinweis: Factory I/O kann Signale selbst forcen (Ausrufezeichen im Treiberfenster). Ein dort geforcter Wert überschreibt die SPS.

**Echte CPU + Raspberry Pi (Badge-Login)**

1. PLC_1 in die echte CPU 1212C laden (IP 192.168.0.1). PC, CPU und Pi hängen am selben Switch.
2. Auf dem Pi: `pip install pymodbus --break-system-packages`, dann `python3 raspberry-pi/rfid/rfid_modbus.py`.
3. In TIA Portal (Beobachtungstabelle): `"MB_SERVER".Connected = TRUE`, `"HMI".Badge.Sts.Pi_Online = TRUE`.
4. Karte zeigen, anlernen und anmelden – siehe [raspberry-pi/rfid/README.md](raspberry-pi/rfid/README.md).

---

## Repository-Struktur

```text
smart-warehouse-automation/
├── tia-portal/
│   ├── Smart_Warehouse.zap20   # TIA-Projektarchiv
│   └── sources/                # SCL-Quellen je Ordner (00_Common … 90_Test) + PLC_data_types.udt
├── factory-io/                 # Factory-I/O-Szene
├── raspberry-pi/
│   ├── pi_modbus_test.py       # Verbindungstest: Heartbeat Pi <-> SPS
│   ├── rfid/                   # Badge-Login: USB-RFID-Leser -> SPS
│   └── camera/                 # geplant: Barcode -> Auslagern
├── docs/
│   └── modbus-register-map.md  # Register-Belegung, Handshake, Diagnose
├── images/
├── videos/
├── README.md
├── LICENSE
└── .gitignore
```

---

## Raspberry Pi und Badge-Login (Modbus TCP)

Das normale S7-PLCSIM hat keine Netzwerkschnittstelle nach außen, und PLCSIM Advanced unterstützt nur S7-1500. Deshalb läuft die Anbindung an den Raspberry Pi auf einer **echten CPU 1212C**.

```mermaid
flowchart LR
  C["RFID-Karte"] --> R["USB-Leser"]
  R --> P["Raspberry Pi<br/>rfid_modbus.py"]
  P -- "Modbus TCP<br/>Register 10..13" --> S["CPU 1212C<br/>MB_SERVER"]
  S -- "Register 0..3<br/>Ack · Ergebnis · Stufe" --> P
  S --> F["FB Pi_Link<br/>Benutzertabelle"]
  F --> H["HMI.Badge<br/>Login · Stufe · Name"]
  H --> W["WinCC<br/>Bedienrechte"]
```

| Register | Richtung | Inhalt |
|---|---|---|
| 0 | SPS → Pi | Heartbeat (+1 pro Sekunde) |
| 1 / 2 / 3 | SPS → Pi | Ack, Ergebnis (Login, Logout, unbekannt, gesperrt), Stufe 0–5 |
| 10 | Pi → SPS | Heartbeat (+1 pro Sekunde) |
| 11 / 12 / 13 | Pi → SPS | Karten-Sequenz, Kartennummer High / Low |

- **Regel:** Register 0..9 schreibt nur die SPS, 10..19 nur der Pi.
- **Handshake:** Der Pi schreibt Sequenz und Kartennummer in **einem** Request. Die SPS antwortet mit Ack = Sequenz, erst dann liest der Pi das Ergebnis.
- **Heartbeat in beide Richtungen:** Bleibt der Zähler des Pi 3 s stehen, meldet die SPS „Pi offline“. Bleibt der Zähler der SPS stehen, meldet der Pi „PLC not alive“.
- **Rollen:** 1 Visitor, 2 Operator, 3 Maintenance, 4 Supervisor, 5 Master. Gleiche Karte erneut = Logout, automatischer Logout nach 10 min. Neue Karten werden über `HMI.Badge.Cmd.Teach` angelernt.

Details: [docs/modbus-register-map.md](docs/modbus-register-map.md) · [raspberry-pi/](raspberry-pi/)

Ein Auslagerauftrag bleibt eine einfache Schnittstelle (`Ret_Cell` / `Ret_ID` / `Ret_Req`). Der geplante Barcode-Scanner am Pi wird nur eine weitere Quelle für denselben Auftrag – mit Freigabe erst ab Stufe Operator.

---

## Lessons Learned

- **Erst Mechanik, dann Code:** Ein Förderer im Fahrweg hat das RBG eine Stunde lang blockiert.
- **Sensorreihenfolge vorher testen**, statt sie anzunehmen.
- **Factory I/O hat eigene Forces**, und ein Element kann versehentlich auf zwei Adressen gemappt sein – Treiberliste immer prüfen.
- **Ein Schritt, eine Aufgabe:** Bewegen und Warten gehören in getrennte Schritte.
- **Rückmeldung statt Hoffnung:** Ein Schritt geht nur weiter, wenn ein Sensor das Ergebnis bestätigt.
- **Verriegelungen** sollen falsche Bewegungen verhindern, nicht die ganze Maschine blockieren.
- **Positionen im Numerical-Modus sind fest:** Ein Übergabeförderer muss auf der Höhe einer anfahrbaren Position stehen.
- **Ein Förderer = ein Antrieb:** Auf einem langen Förderer kann man Pakete nicht einzeln anhalten. Deshalb 2-m-Zonen.
- **Remanente Daten überleben einen Download:** Simulation und Lagerspeicher müssen gemeinsam zurückgesetzt werden.
- **Jeder neue FB braucht einen Aufruf in OB1** – sonst läuft er nie.
- **Kommunikationsbausteine melden nur einen Zyklus lang:** `NDR`, `DR` und `ERROR` von `MB_SERVER` sind in der Beobachtungstabelle nie zu sehen. Zähler und ein gespeicherter Fehlercode machen sie sichtbar.
- **Nicht jeder Fehlercode ist ein Fehler:** 16#80C5 heißt nur, dass der Client die Verbindung geschlossen hat.
- **Eine Register-Tabelle zuerst:** Wer welches Register schreibt, wird vor dem Code festgelegt (0..9 SPS, 10..19 Pi).
- **Simulation ist schneller als Hardware:** In PLCSIM unauffällig, auf der echten 1212C braucht das Gesamtprogramm rund 155 ms pro Zyklus (Grenze 150 ms). Die Optimierung ist der nächste Schritt.

---

## Roadmap

- [x] Infeed: Wiegen, Klassifizieren, ID, Sortierung auf drei Linien
- [x] Drei Linien mit Zonensteuerung (FB `Zone`), Höhenmessung, FIFO, Drehtisch
- [x] Drei RBG: Einlagern mit Score-basierter Lagerplatzvergabe
- [x] Remanenter Lagerspeicher, Auslagern per Fachnummer oder ID, drei Auslagerstrecken
- [x] Echte CPU 1212C, Modbus TCP zum Raspberry Pi mit Heartbeat in beide Richtungen
- [x] RFID-Badge-Login: Kartennummer → Benutzertabelle → Login, Logout, Stufe, Anlernen
- [ ] HMI (WinCC Comfort): Übersicht, Regalansicht 6 × 9, Auslagern per Klick, Alarme, Bedienrechte aus dem Badge-Login
- [ ] Zykluszeit auf der echten CPU optimieren
- [ ] Barcode per Pi-Kamera → Auslagerauftrag (ab Stufe Operator)
- [ ] RFID-Identifikation der Pakete (Factory I/O RFID-Reader)
- [ ] Sicherheitsprogramm (F-CPU) in einer Projektkopie

---

## Projekthistorie

| Version | Plattform | Stand |
|---|---|---|
| v1 | CODESYS, ST, Modbus TCP zu Factory I/O | Erste Version: Materialfluss und Gewichtsklassifizierung |
| v2 | TIA Portal V20, SCL, S7-PLCSIM | Neuentwicklung: modulare Struktur, Materialverfolgung, Ein- und Auslagern auf Linie 1 |
| v3 | TIA Portal V20, SCL, S7-PLCSIM | Drei Linien, Zonensteuerung, drei RBG und Auslagerstrecken |
| v4 | + echte CPU 1212C, Raspberry Pi, Modbus TCP | Badge-Login per RFID, Heartbeat-Überwachung, Benutzertabelle für WinCC |

---

## Hinweis

Dieses Repository dokumentiert den aktuellen Entwicklungsstand. Die Lageranlage ist simuliert (Factory I/O + S7-PLCSIM); CPU 1212C, Raspberry Pi und RFID-Leser sind echte Hardware auf dem Labortisch.
