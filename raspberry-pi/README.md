# Raspberry Pi – Anbindung an die S7-1212C

Der Raspberry Pi ergänzt die SPS um Funktionen, die eine Steuerung allein nicht bietet: Mitarbeiterkarten lesen (RFID) und später Barcodes per Kamera erkennen.
Die Kommunikation läuft über **Modbus TCP**: die CPU 1212C ist Server (`MB_SERVER`), der Pi ist Client.

Register-Belegung, Handshake und Diagnose: [../docs/modbus-register-map.md](../docs/modbus-register-map.md)

## Inhalt

| Ordner / Datei | Zweck | Stand |
|---|---|---|
| [`rfid/`](rfid/) | Badge-Login: USB-RFID-Leser → Kartennummer an SPS → Berechtigungsstufe für WinCC | ✅ getestet |
| [`camera/`](camera/) | Barcode per Kamera → Paket-ID an SPS → Auslagern | geplant |
| `pi_modbus_test.py` | Verbindungstest: Heartbeat in beide Richtungen | ✅ getestet |

## Netzwerk

| Gerät | IP | Rolle |
|---|---|---|
| CPU 1212C | 192.168.0.1/24 | Modbus-Server, Port 502 |
| Raspberry Pi | 192.168.0.10/24 (`eth0`) | Modbus-Client |
| PC (TIA Portal / WinCC) | 192.168.0.x/24 | Programmierung, HMI-Simulation |

Alle Geräte hängen an einem Ethernet-Switch. Internet für den Pi (pip, Git) läuft separat über WLAN.

## Installation

```bash
pip install pymodbus --break-system-packages    # getestet mit pymodbus 3.17.0
sudo apt install mbpoll                         # optional, Modbus-Tests per Kommandozeile
```

## Verbindungstest

```bash
mbpoll -m tcp -0 -r 0 -c 4 -1 192.168.0.1   # Register 0..3 einmal lesen
python3 pi_modbus_test.py                   # Heartbeat Pi <-> SPS, Ausgabe jede Sekunde
```

Erwartet: `PLC ALIVE`, der PLC-Heartbeat (Register 0) zählt jede Sekunde hoch.
In TIA Portal: `"MB_SERVER".Connected = TRUE`, `"DB_Modbus".Holding_Reg[10]` zählt.
