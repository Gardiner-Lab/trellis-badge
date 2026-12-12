import os
try:
    for f in os.listdir("/shots"):
        os.remove("/shots/" + f)
    os.rmdir("/shots")
    print("removed /shots")
except OSError:
    print("no /shots")
print("files:", os.listdir("/"))
