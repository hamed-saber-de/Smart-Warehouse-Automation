#!/usr/bin/env python3
# =====================================================================
#  Smart Warehouse - Modbus TCP test: heartbeat in both directions
#  Raspberry Pi (client)  <->  S7-1212C MB_SERVER (192.168.0.1:502)
#
#  Register map ("DB_Modbus".Holding_Reg[n] = Modbus register n):
#     0..9   PLC writes, Pi reads    (0 = PLC heartbeat)
#    10..19  Pi writes,  PLC reads   (10 = Pi heartbeat)
#
#  Run:   python3 pi_modbus_test.py      stop with Ctrl+C
# =====================================================================

import time
from pymodbus.client import ModbusTcpClient

PLC_IP = "192.168.0.1"
PLC_PORT = 502

R_PLC_HB = 0         # PLC heartbeat (read)
R_PI_HB = 10         # Pi heartbeat (write)

PERIOD = 1.0         # s, one cycle of this script
PLC_TIMEOUT = 3.0    # s, PLC heartbeat unchanged this long -> PLC not alive


def main():
    client = ModbusTcpClient(PLC_IP, port=PLC_PORT, timeout=1)
    pi_hb = 0
    last_plc_hb = None
    last_change = time.time()

    try:
        while True:
            # (re)connect if the link is down
            if not client.connected:
                if client.connect():
                    print("connected to PLC", PLC_IP)
                else:
                    print("PLC not reachable, retry ...")
                    time.sleep(2)
                    continue

            try:
                # 1) Pi heartbeat -> register 10
                pi_hb = (pi_hb + 1) % 65536
                wr = client.write_register(R_PI_HB, pi_hb)
                if wr.isError():
                    print("write error:", wr)

                # 2) read registers 0..3 (PLC -> Pi)
                rr = client.read_holding_registers(R_PLC_HB, count=4)
                if rr.isError():
                    print("read error:", rr)
                else:
                    plc_hb = rr.registers[0]
                    now = time.time()
                    if plc_hb != last_plc_hb:
                        last_plc_hb = plc_hb
                        last_change = now
                    alive = (now - last_change) < PLC_TIMEOUT
                    print(f"Pi HB = {pi_hb:5d}   PLC HB = {plc_hb:5d}   "
                          f"PLC {'ALIVE' if alive else 'NOT ALIVE (heartbeat frozen)'}   "
                          f"Reg[0..3] = {rr.registers}")

            except Exception as e:
                # cable pulled, PLC in STOP, ... -> close and reconnect
                print("connection lost:", e)
                client.close()

            time.sleep(PERIOD)

    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        client.close()


if __name__ == "__main__":
    main()
