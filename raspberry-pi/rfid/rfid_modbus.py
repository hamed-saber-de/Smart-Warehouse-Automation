#!/usr/bin/env python3
# =====================================================================
#  Smart Warehouse - USB RFID reader (keyboard type) -> S7-1212C via Modbus TCP
#  Based on rfid_test.py: the reader "types" the card number + ENTER.
#  New: card number + heartbeat are sent to the PLC (MB_SERVER).
#
#  Register map ("DB_Modbus".Holding_Reg[n] = Modbus register n, UInt):
#     PLC -> Pi:  0 PLC heartbeat, 1 Ack (= last processed sequence),
#                 2 Result (1 login, 2 logout, 3 unknown, 4 blocked),
#                 3 Level (0 nobody .. 5 Master)
#     Pi -> PLC: 10 Pi heartbeat, 11 Card sequence (+1 per card),
#                12 Card number high word, 13 Card number low word
#
#  Run:   python3 rfid_modbus.py      stop with Ctrl+C
# =====================================================================

import time
import threading

from evdev import InputDevice, ecodes
from pymodbus.client import ModbusTcpClient

# ---------------- Settings ----------------
DEVICE = "/dev/input/event4"   # better: the /dev/input/by-id/... path (stays the same after reboot)
PLC_IP = "192.168.0.1"
PLC_PORT = 502

R_PLC_HB = 0
R_ACK = 1          # Ack, Result, Level are read together (1..3)
R_PI_HB = 10
R_SEQ = 11         # Sequence, UID high, UID low are written together (11..13)

HB_PERIOD = 1.0        # s, Pi heartbeat interval
ACK_TIMEOUT = 2.0      # s, max. wait for the PLC answer
SAME_CARD_BLOCK = 2.0  # s, same card again within this time is ignored

RESULT_TEXT = {0: "-", 1: "LOGIN", 2: "LOGOUT", 3: "UNKNOWN CARD", 4: "CARD BLOCKED"}
LEVEL_TEXT = {0: "nobody", 1: "Visitor", 2: "Operator", 3: "Maintenance",
              4: "Supervisor", 5: "Master"}

# Number keys of the reader (top row and keypad)
KEYS = {getattr(ecodes, f"KEY_{i}"): str(i) for i in range(10)}
KEYS.update({getattr(ecodes, f"KEY_KP{i}"): str(i) for i in range(10)})
ENTER_KEYS = (ecodes.KEY_ENTER, ecodes.KEY_KPENTER)

client = ModbusTcpClient(PLC_IP, port=PLC_PORT, timeout=1)
lock = threading.Lock()     # heartbeat thread and card handling share one client
running = True


# ---------------- Modbus helpers ----------------
def ensure_connected():
    if not client.connected:
        client.connect()
    return client.connected


def write_regs(address, values):
    with lock:
        try:
            if not ensure_connected():
                return False
            return not client.write_registers(address, values).isError()
        except Exception:
            client.close()
            return False


def read_regs(address, count):
    with lock:
        try:
            if not ensure_connected():
                return None
            rr = client.read_holding_registers(address, count=count)
            return None if rr.isError() else rr.registers
        except Exception:
            client.close()
            return None


# ---------------- Heartbeat thread ----------------
def heartbeat():
    hb = 0
    online = None
    while running:
        hb = (hb + 1) % 65536
        ok = write_regs(R_PI_HB, [hb])
        if ok != online:
            print("PLC link:", "ONLINE" if ok else "OFFLINE")
            online = ok
        time.sleep(HB_PERIOD)


# ---------------- Send one card to the PLC ----------------
def send_card(card, seq):
    hi = (card >> 16) & 0xFFFF
    lo = card & 0xFFFF
    # sequence + card number in ONE request: the PLC never sees half a number
    if not write_regs(R_SEQ, [seq, hi, lo]):
        print("  -> write failed (PLC not reachable)")
        return
    t0 = time.time()
    while time.time() - t0 < ACK_TIMEOUT:
        regs = read_regs(R_ACK, 3)
        if regs and regs[0] == seq:
            result, level = regs[1], regs[2]
            print(f"  -> PLC: {RESULT_TEXT.get(result, result)}, "
                  f"level = {LEVEL_TEXT.get(level, level)}")
            return
        time.sleep(0.05)
    print("  -> no answer from PLC (FB Pi_Link called in OB1?)")


def main():
    global running
    device = InputDevice(DEVICE)
    try:
        device.grab()   # the card number no longer goes into the terminal
    except OSError:
        pass

    threading.Thread(target=heartbeat, daemon=True).start()

    # start with the PLC's last Ack, so the next card always has a new sequence
    regs = read_regs(R_ACK, 1)
    seq = regs[0] if regs else 0

    uid = ""
    last_card, last_time = None, 0.0
    print("Waiting for RFID tag...")

    try:
        for event in device.read_loop():
            if event.type != ecodes.EV_KEY or event.value != 1:
                continue

            if event.code in ENTER_KEYS:
                if uid:
                    card = int(uid)
                    now = time.time()
                    if card > 0xFFFFFFFF:
                        print("RFID UID:", uid, "-> too long for 32 bit, ignored")
                    elif card == last_card and now - last_time < SAME_CARD_BLOCK:
                        pass   # same card read twice, ignore
                    else:
                        last_card, last_time = card, now
                        seq = seq % 65535 + 1      # 1..65535, never 0
                        print(f"RFID UID: {uid}   (seq {seq})")
                        send_card(card, seq)
                uid = ""

            elif event.code in KEYS:
                uid += KEYS[event.code]

    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        running = False
        try:
            device.ungrab()
        except OSError:
            pass
        client.close()


if __name__ == "__main__":
    main()
