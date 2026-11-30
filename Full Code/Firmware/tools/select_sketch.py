# PlatformIO pre-build script: build the sketch in Firmware/<env name>/ for each environment.
Import("env")

env.Replace(PROJECT_SRC_DIR="$PROJECT_DIR/Firmware/" + env["PIOENV"])
