# Modbus TCP – Raspberry Pi ↔ S7-1212C

Die echte CPU 1212C DC/DC/DC ist **Modbus-TCP-Server** (`MB_SERVER`), der Raspberry Pi ist **Client**.
Über diese Verbindung meldet ein RFID-Leser am Pi Benutzer an der Anlage an (Badge-Login für WinCC).

## Netzwerk

| Gerät | Rolle | IP | Port |
|---|---|---|---|
| CPU 1212C (FW V4.4) | Modbus-Server, passiv | 192.168.0.1/24 | 502 |
| Raspberry Pi | Modbus-Client | 192.168.0.10/24 | – |
| PC (TIA Portal / WinCC) | Programmierung, HMI-Simulation | 192.168.0.x/24 | – |

Alle Geräte hängen an einem Ethernet-Switch (die 1212C hat nur einen PROFINET-Port).

## Datenbaustein `DB_Modbus` (nicht optimiert)

| Variable | Datentyp | Offset | Bedeutung |
|---|---|---|---|
| `Holding_Reg` | Array[0..19] of UInt | 0.0 | Modbus Holding Register 0..19 (`Holding_Reg[n]` = Register n, Offset 2·n) |
| `Conn` | TCON_IP_v4 | 40.0 | InterfaceId 64, ID 1, Typ 16#0B (TCP), passiv, Remote 0.0.0.0:0, LocalPort 502 |
| `Status` | Word | 54.0 | aktueller STATUS von MB_SERVER |
| `Last_Error` | Word | 56.0 | STATUS des letzten Fehlers (bleibt stehen) |
| `Write_Count` | UInt | 58.0 | +1 pro Schreibzugriff des Pi (NDR) |
| `Read_Count` | UInt | 60.0 | +1 pro Lesezugriff des Pi (DR) |
| `HB_Edge` | Bool | 62.0 | Flankenmerker für den PLC-Heartbeat |

## Register-Belegung

Regel: **0..9 schreibt nur die SPS, 10..19 schreibt nur der Pi.**

| Register | Richtung | Inhalt |
|---|---|---|
| 0 | SPS → Pi | PLC-Heartbeat (+1 pro Sekunde, Takt %M100.5) |
| 1 | SPS → Pi | Ack = zuletzt verarbeitete Karten-Sequenz |
| 2 | SPS → Pi | Ergebnis: 1 Login, 2 Logout, 3 unbekannte Karte, 4 Karte gesperrt |
| 3 | SPS → Pi | aktuelle Berechtigungsstufe (0 niemand … 5 Master) |
| 4..9 | SPS → Pi | Reserve |
| 10 | Pi → SPS | Pi-Heartbeat (+1 pro Sekunde) |
| 11 | Pi → SPS | Karten-Sequenz (+1 pro gelesener Karte, 1..65535) |
| 12 | Pi → SPS | Kartennummer High-Word |
| 13 | Pi → SPS | Kartennummer Low-Word |
| 14..19 | Pi → SPS | Reserve |

Kartennummer = Register 12 · 65536 + Register 13 (UDInt), also dieselbe Zahl, die der Leser ausgibt
(z. B. `0003309378` → Reg 12 = 16#0032, Reg 13 = 16#7F42).

## Handshake

1. Pi schreibt **Sequenz + Kartennummer in einem Request** (FC16, Register 11..13) – die SPS sieht nie eine halbe Nummer.
2. FB `Pi_Link` erkennt eine neue Sequenz, sucht die Karte in `Badge_Users`, setzt Login/Logout und schreibt Ergebnis + Stufe.
3. Zum Schluss schreibt die SPS **Ack = Sequenz** (Register 1).
4. Der Pi wartet bis zu 2 s auf Ack = Sequenz und liest dann Ergebnis und Stufe.

Beim Start übernimmt der Pi das aktuelle Ack als Startwert, damit die nächste Karte immer eine neue Sequenz hat.

## Heartbeat / Verbindungsüberwachung

- SPS → Pi: Register 0 zählt jede Sekunde. Steht er still, meldet der Pi „PLC not alive“.
- Pi → SPS: Register 10 zählt jede Sekunde. Ändert er sich 3 s lang nicht, wird `"HMI".Badge.Sts.Pi_Online = FALSE` und Alarm-Bit 0 gesetzt.

## Badge-Login (FB `Pi_Link`)

| Stufe | Rolle |
|---|---|
| 0 | niemand angemeldet |
| 1 | Visitor |
| 2 | Operator |
| 3 | Maintenance |
| 4 | Supervisor |
| 5 | Master |

- Benutzertabelle `Badge_Users.User[1..10]` (RETAIN): UID, Name, Stufe, Freigabe.
- Gleiche Karte erneut = Logout, andere bekannte Karte = Benutzerwechsel, automatischer Logout nach 10 min.
- Neue Karte anlernen: Karte zeigen (→ `Last_UID`), dann `Cmd.Teach_Slot`, `Cmd.Teach_Level`, `Cmd.Teach`.
- Schnittstelle zum HMI: `"HMI".Badge` (Cmd / Sts / Par / Alm), Alarm-Bit 0 = Pi offline, Bit 1 = unbekannte/gesperrte Karte.

## Test mit mbpoll

```bash
mbpoll -m tcp -0 -r 0 -c 4 -1 192.168.0.1            # Register 0..3 lesen
mbpoll -m tcp -0 -r 10 -1 192.168.0.1 1234           # Register 10 = 1234
mbpoll -m tcp -0 -r 11 -1 192.168.0.1 7 43981 4660   # Register 11..13 in einem Request
```

`-0` = Zählung ab 0 (wie `Holding_Reg[0]`), ohne `-0` beginnt mbpoll bei 1.

## Diagnose

| STATUS | Bedeutung |
|---|---|
| 16#7002 | wartet auf Client |
| 16#7006 | Client verbunden, Daten ausgetauscht |
| 16#80C5 | Client hat die Verbindung geschlossen (normal bei `mbpoll -1`) |

`NDR`, `DR` und `ERROR` von MB_SERVER sind nur einen Zyklus TRUE – deshalb Zähler (`Write_Count`, `Read_Count`) und `Last_Error`.
`"MB_SERVER".Connected` zeigt direkt, ob ein Client verbunden ist.
