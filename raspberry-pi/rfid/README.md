# RFID – Badge-Login über Modbus TCP

Ein USB-RFID-Leser am Raspberry Pi liest Mitarbeiterkarten. Der Pi schickt die Kartennummer per Modbus TCP an die S7-1212C,
der FB `Pi_Link` prüft sie in der Benutzertabelle und meldet Ergebnis und Berechtigungsstufe zurück. WinCC nutzt die Stufe für die Bedienrechte.

```
Karte → USB-Leser → Pi (rfid_modbus.py) → Modbus TCP → MB_SERVER → FB Pi_Link → "HMI".Badge → WinCC
```

Register-Belegung und Handshake: [../../docs/modbus-register-map.md](../../docs/modbus-register-map.md)
SPS-Code: [../../tia-portal/sources/Pi_Link.scl](../../tia-portal/sources/Pi_Link.scl)

## Hardware

- USB-RFID-Leser im Tastatur-Modus: „tippt“ die 10-stellige Kartennummer und ENTER, z. B. `0003309378`
- Gerät: `/dev/input/event4` (sicherer: Pfad unter `/dev/input/by-id/`)

## Installation

```bash
pip install pymodbus --break-system-packages    # getestet mit pymodbus 3.17.0
sudo apt install python3-evdev                  # falls noch nicht vorhanden
sudo usermod -aG input $USER                    # Zugriff auf /dev/input ohne sudo (danach neu anmelden)
```

## Start

```bash
python3 rfid_modbus.py
```

Beispielausgabe:

```
PLC link: ONLINE
Waiting for RFID tag...
RFID UID: 0003309378   (seq 3)
  -> PLC: UNKNOWN CARD, level = nobody
RFID UID: 0003309378   (seq 4)
  -> PLC: LOGIN, level = Master
```

## Ablauf

1. Heartbeat-Thread schreibt jede Sekunde Register 10; Verbindungsabbrüche werden automatisch neu aufgebaut.
2. Karte gelesen → Sequenz + Kartennummer in **einem** Request in Register 11..13.
3. Die SPS sucht die Karte, setzt Login/Logout und schreibt Ack (Register 1), Ergebnis (2) und Stufe (3).
4. Der Pi wartet max. 2 s auf Ack = Sequenz und zeigt das Ergebnis an.
5. Dieselbe Karte innerhalb von 2 s zählt nur einmal; `device.grab()` verhindert, dass die Nummer im Terminal landet.

## Berechtigungsstufen

| Stufe | Rolle |
|---|---|
| 0 | niemand angemeldet |
| 1 | Visitor |
| 2 | Operator |
| 3 | Maintenance |
| 4 | Supervisor |
| 5 | Master |

- Gleiche Karte erneut = Logout, andere bekannte Karte = Benutzerwechsel, automatischer Logout nach 10 min.
- Neue Karte anlernen (TIA Watch table oder später WinCC): Karte zeigen (→ `"HMI".Badge.Sts.Last_UID`), dann `Cmd.Teach_Slot`, `Cmd.Teach_Level`, `Cmd.Teach = TRUE`.
- Benutzertabelle `Badge_Users.User[1..10]` ist RETAIN und bleibt nach Spannungsausfall erhalten.
