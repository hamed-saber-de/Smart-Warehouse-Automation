# Factory I/O – Szene und I/O-Belegung

Szene: `smart_warehouse_automation.factoryio` (Factory I/O 2.5).
Die Belegung ist fuer beide Treiber gleich – nur die Verbindung unterscheidet sich.

## Treiber

| Einstellung | Simulation | Echte CPU 1212C |
|---|---|---|
| Treiber | Siemens S7-PLCSIM | Siemens S7-1200/1500 |
| Modell | S7-1200 | S7-1200 |
| Host | – | `192.168.0.1` |
| Netzwerkadapter | – | LAN-Adapter im PLC-Netz (hier Realtek PCIe GbE) |
| Bool Inputs / Outputs | Offset 0, Count 128 | Offset 0, Count 128 |
| DWORD Inputs / Outputs | Offset 30, Count 8 | Offset 30, Count 8 |

Fuer die echte CPU in TIA Portal: *Protection & Security → Connection mechanisms →* **PUT/GET erlauben**.

> **Achtung beim Treiberwechsel:** Factory I/O speichert die Zuordnung je Treiber. Vorher die Szene sichern und nach dem Wechsel zuerst die I/O-Point-Anzahl einstellen, sonst gehen Zuordnungen verloren.

> **Echte CPU:** Die 1212C hat physische Eingaenge `%I0.0`–`%I0.7`. Die CPU ueberschreibt dieses Byte in jedem Zyklus mit den echten Klemmen. Start-, Stopp- und Not-Halt-Taster auf `%I0.x` kommen daher von Factory I/O nicht an und muessen fuer den Betrieb an der echten CPU auf ein freies Byte (z. B. `%I14.x`) verlegt werden.

## Uebersicht nach Stationen

| Station | Eingaenge | Ausgaenge | Analog |
|---|---|---|---|
| Anlage (Taster, Leuchte, Sirene) | `%I15.0`–`%I15.2` | `%Q0.0`–`%Q0.1` | – |
| Infeed (Waage, Kettenfoerderer) | `%I1.1`–`%I1.5` | `%Q1.0`–`%Q1.6` | `%ID30` Waage |
| Linie 1 (leicht) | `%I2.0`–`%I3.4` | `%Q2.0`–`%Q3.3` | `%ID34` Light Array 0 |
| Linie 2 (mittel) | `%I4.0`–`%I5.4` | `%Q4.0`–`%Q5.3` | `%ID38` Light Array 1 |
| Linie 3 (schwer) | `%I6.0`–`%I7.4` | `%Q6.0`–`%Q7.3` | `%ID42` Light Array 2 |
| RBG 0 (Linie 1) = *Stacker Crane 0* | `%I8.0`–`%I8.4` | `%Q8.0`–`%Q8.2` | `%QD30` Zielposition |
| Outfeed 1 | `%I9.0`–`%I9.5` | `%Q9.0`–`%Q9.4` | – |
| RBG 1 (Linie 2) = *Stacker Crane 2* | `%I10.0`–`%I10.4` | `%Q10.0`–`%Q10.2` | `%QD34` Zielposition |
| Outfeed 2 | `%I11.0`–`%I11.5` | `%Q11.0`–`%Q11.4` | – |
| RBG 2 (Linie 3) = *Stacker Crane 1* | `%I12.0`–`%I12.4` | `%Q12.0`–`%Q12.2` | `%QD38` Zielposition |
| Outfeed 3 | `%I13.0`–`%I13.5` | `%Q13.0`–`%Q13.4` | – |

Hinweis: Die Nummern der Stacker Cranes in Factory I/O entsprechen nicht den RBG-Nummern im Programm (RBG 1 = Stacker Crane 2, RBG 2 = Stacker Crane 1).

## Eingaenge (Sensoren → SPS)

| Adresse | Factory-I/O-Element | Adresse | Factory-I/O-Element |
|---|---|---|---|
| `%I0.0` | Start Button 0 | `%I7.0` | Turntable 1 (Front Limit) |
| `%I0.1` | Stop Button 0 | `%I7.1` | Turntable 1 (Back Limit) |
| `%I0.2` | Emergency Stop 0 | `%I7.2` | Turntable 1 (Limit 0) |
| `%I1.1` | Diffuse Sensor 1 | `%I7.3` | Turntable 1 (Limit 90) |
| `%I1.2` | Diffuse Sensor 19 | `%I7.4` | Diffuse Sensor 13 |
| `%I1.3` | Diffuse Sensor 31 | `%I8.0` | Stacker Crane 0 Moving-X |
| `%I1.4` | Diffuse Sensor 6 | `%I8.1` | Stacker Crane 0 Moving-Z |
| `%I1.5` | Diffuse Sensor 0 | `%I8.2` | Stacker Crane 0 Left Limit |
| `%I2.0` | Diffuse Sensor 15 | `%I8.3` | Stacker Crane 0 Middle Limit |
| `%I2.1` | Diffuse Sensor 16 | `%I8.4` | Stacker Crane 0 Right Limit |
| `%I2.2` | Diffuse Sensor 17 | `%I9.0` | Diffuse Sensor 26 |
| `%I2.3` | Diffuse Sensor 18 | `%I9.1` | Turntable 0 (Front Limit) |
| `%I2.4` | Diffuse Sensor 22 | `%I9.2` | Turntable 0 (Back Limit) |
| `%I2.5` | Diffuse Sensor 23 | `%I9.3` | Turntable 0 (Limit 0) |
| `%I3.0` | Turntable 3 (Front Limit) | `%I9.4` | Turntable 0 (Limit 90) |
| `%I3.1` | Turntable 3 (Back Limit) | `%I9.5` | Diffuse Sensor 25 |
| `%I3.2` | Turntable 3 (Limit 0) | `%I10.0` | Stacker Crane 2 Moving-X |
| `%I3.3` | Turntable 3 (Limit 90) | `%I10.1` | Stacker Crane 2 Moving-Z |
| `%I3.4` | Diffuse Sensor 24 | `%I10.2` | Stacker Crane 2 Left Limit |
| `%I4.0` | Diffuse Sensor 3 | `%I10.3` | Stacker Crane 2 Middle Limit |
| `%I4.1` | Diffuse Sensor 5 | `%I10.4` | Stacker Crane 2 Right Limit |
| `%I4.2` | Diffuse Sensor 20 | `%I11.0` | Diffuse Sensor 28 |
| `%I4.3` | Diffuse Sensor 34 | `%I11.1` | Turntable 4 (Front Limit) |
| `%I4.4` | Diffuse Sensor 32 | `%I11.2` | Turntable 4 (Back Limit) |
| `%I5.0` | Turntable 2 (Front Limit) | `%I11.3` | Turntable 4 (Limit 0) |
| `%I5.1` | Turntable 2 (Back Limit) | `%I11.4` | Turntable 4 (Limit 90) |
| `%I5.2` | Turntable 2 (Limit 0) | `%I11.5` | Diffuse Sensor 27 |
| `%I5.3` | Turntable 2 (Limit 90) | `%I12.0` | Stacker Crane 1 Moving-X |
| `%I5.4` | Diffuse Sensor 2 | `%I12.1` | Stacker Crane 1 Moving-Z |
| `%I6.0` | Diffuse Sensor 7 | `%I12.2` | Stacker Crane 1 Left Limit |
| `%I6.1` | Diffuse Sensor 8 | `%I12.3` | Stacker Crane 1 Middle Limit |
| `%I6.2` | Diffuse Sensor 9 | `%I12.4` | Stacker Crane 1 Right Limit |
| `%I6.3` | Diffuse Sensor 10 | `%I13.0` | Diffuse Sensor 30 |
| `%I6.4` | Diffuse Sensor 11 | `%I13.1` | Turntable 5 (Front Limit) |
| `%I6.5` | Diffuse Sensor 12 | `%I13.2` | Turntable 5 (Back Limit) |
| | | `%I13.3` | Turntable 5 (Limit 0) |
| | | `%I13.4` | Turntable 5 (Limit 90) |
| | | `%I13.5` | Diffuse Sensor 29 |

| Adresse | Typ | Factory-I/O-Element |
|---|---|---|
| `%ID30` | REAL | Conveyor Scale 0 Weight (V) |
| `%ID34` | DINT | Light Array Emitter 0 (Value) – Linie 1 |
| `%ID38` | DINT | Light Array Emitter 1 (Value) – Linie 2 |
| `%ID42` | DINT | Light Array Emitter 2 (Value) – Linie 3 |

## Ausgaenge (SPS → Aktoren)

| Adresse | Factory-I/O-Element | Adresse | Factory-I/O-Element |
|---|---|---|---|
| `%Q0.0` | Warning Light 0 | `%Q6.4` | Roller Conveyor (2m) 18 |
| `%Q0.1` | Alarm Siren 0 | `%Q6.5` | Roller Conveyor (2m) 19 |
| `%Q1.0` | Emitter 0 (Emit) | `%Q7.0` | Turntable 1 Turn |
| `%Q1.1` | Roller Conveyor (2m) 0 | `%Q7.1` | Turntable 1 Roll (+) |
| `%Q1.2` | Conveyor Scale 0 (+) | `%Q7.2` | Turntable 1 Roll (-) |
| `%Q1.3` | Roller Conveyor (2m) 1 | `%Q7.3` | Loading Conveyor 4 |
| `%Q1.4` | Chain Transfer 0 (+) | `%Q8.0` | Stacker Crane 0 (Left) |
| `%Q1.5` | Chain Transfer 0 (Left) | `%Q8.1` | Stacker Crane 0 (Right) |
| `%Q1.6` | Chain Transfer 0 (Right) | `%Q8.2` | Stacker Crane 0 Lift |
| `%Q2.0` | Roller Conveyor (2m) 10 | `%Q9.0` | Loading Conveyor 1 |
| `%Q2.1` | Roller Conveyor (2m) 11 | `%Q9.1` | Turntable 0 Turn |
| `%Q2.2` | Roller Conveyor (2m) 12 | `%Q9.2` | Turntable 0 Roll (+) |
| `%Q2.3` | Curved Roller Conveyor 2 CW | `%Q9.3` | Turntable 0 Roll (-) |
| `%Q2.4` | Roller Conveyor (2m) 13 | `%Q9.4` | Roller Conveyor (2m) 3 |
| `%Q2.5` | Roller Conveyor (2m) 14 | `%Q10.0` | Stacker Crane 2 (Left) |
| `%Q3.0` | Turntable 3 Turn | `%Q10.1` | Stacker Crane 2 (Right) |
| `%Q3.1` | Turntable 3 Roll (+) | `%Q10.2` | Stacker Crane 2 Lift |
| `%Q3.2` | Turntable 3 Roll (-) | `%Q11.0` | Loading Conveyor 2 |
| `%Q3.3` | Loading Conveyor 0 | `%Q11.1` | Turntable 4 Turn |
| `%Q4.0` | Roller Conveyor (2m) 2 | `%Q11.2` | Turntable 4 Roll (+) |
| `%Q4.1` | Roller Conveyor (2m) 4 | `%Q11.3` | Turntable 4 Roll (-) |
| `%Q4.2` | Roller Conveyor (2m) 7 | `%Q11.4` | Roller Conveyor (2m) 5 |
| `%Q4.3` | Roller Conveyor (2m) 8 | `%Q12.0` | Stacker Crane 1 (Left) |
| `%Q4.4` | Roller Conveyor (2m) 9 | `%Q12.1` | Stacker Crane 1 (Right) |
| `%Q5.0` | Turntable 2 Turn | `%Q12.2` | Stacker Crane 1 Lift |
| `%Q5.1` | Turntable 2 Roll (+) | `%Q13.0` | Loading Conveyor 3 |
| `%Q5.2` | Turntable 2 Roll (-) | `%Q13.1` | Turntable 5 Turn |
| `%Q5.3` | Loading Conveyor 5 | `%Q13.2` | Turntable 5 Roll (+) |
| `%Q6.0` | Roller Conveyor (2m) 15 | `%Q13.3` | Turntable 5 Roll (-) |
| `%Q6.1` | Roller Conveyor (2m) 16 | `%Q13.4` | Roller Conveyor (2m) 6 |
| `%Q6.2` | Roller Conveyor (2m) 17 | | |
| `%Q6.3` | Curved Roller Conveyor 0 CCW | | |

| Adresse | Typ | Factory-I/O-Element |
|---|---|---|
| `%QD30` | DINT | Stacker Crane 0 Target Position (RBG 0) |
| `%QD34` | DINT | Stacker Crane 2 Target Position (RBG 1) |
| `%QD38` | DINT | Stacker Crane 1 Target Position (RBG 2) |

## Hinweise

- **Forces in Factory I/O:** Ein Ausrufezeichen am Signal (z. B. `Emitter 0 (Emit)`) bedeutet, dass Factory I/O den Wert selbst erzwingt. Ein geforcter Wert ueberschreibt die SPS.
- **Vor jedem Test:** Szene zuruecksetzen und den Lagerspeicher leeren (`Test_Store.Clear_All`), da `Warehouse` remanent ist.
- Numerical-Modus der Stacker Cranes: Position 1–54 = Regalfach, 55 = Ruheposition.
