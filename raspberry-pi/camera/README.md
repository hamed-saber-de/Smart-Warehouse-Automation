# Kamera – Barcode-Auslagerung (geplant)

Geplanter Ablauf:

```
Barcode → Pi-Kamera (OpenCV + pyzbar) → Paket-ID per Modbus TCP → SPS sucht die Zelle → Regalbediengerät lagert aus → Outfeed
```

- Auslagern nur mit angemeldetem Benutzer ab Stufe **Operator** (siehe [../rfid/](../rfid/)).
- Fehlerfälle als Meldung/Alarm in WinCC: Paket-ID nicht im Lager, keine Berechtigung.
- Register: Bereich 14..19 (Pi → SPS) und 4..9 (SPS → Pi) ist dafür reserviert, siehe [../../docs/modbus-register-map.md](../../docs/modbus-register-map.md).
