"""Soft-reset the badge and print its serial output for N seconds (default 12).
    python tools/watch.py COM12 [seconds]"""
import sys, time, serial

port = sys.argv[1] if len(sys.argv) > 1 else "COM12"
secs = float(sys.argv[2]) if len(sys.argv) > 2 else 12
s = serial.Serial(port, 115200, timeout=0.1)
s.write(b"\x03\x03")        # stop whatever is running
time.sleep(0.3); s.read(10000)
s.write(b"\x04")            # soft reset -> main.py runs
t0 = time.time()
while time.time() - t0 < secs:
    d = s.read(1000)
    if d:
        sys.stdout.write(d.decode("utf-8", "replace")); sys.stdout.flush()
s.close()
