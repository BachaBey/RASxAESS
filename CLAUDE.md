# Living Map — TSYP 14.0 RAS × AESS Technical Challenge

Context for Claude Code (read automatically when this repository is opened). Written 2026-11-30
from the working sessions on the original PC; keep it updated as the project moves on.

## The project

IEEE RAS × AESS Tunisia challenge "The Living Map: Spatial Memory for Emergency Robots" (TSYP14).
Our team qualified for the **final phase: deadline 2026-12-01**. Final scoring: physical prototype
15 pts, pitch + Q&A 8 (5 min pitch, 2 min Q&A, English), quality of solutions 8, technologies 5,
architecture 5, user manual 4, GitHub repo 5. Challenge rule: **no direct link between the robots
and the Command Post; everything goes through the Outside Network Area (ONA)**.

Our solution (Phase 1 report "Living Map: A Writer/Executor Robot System with Beacon-Relay Spatial
Memory for GPS-Denied Search and Rescue"), environment: Urban Search & Rescue, ground floor:
- **Writer** robot explores autonomously (frontiers), detects victims (alive / unresponsive), fire,
  gas, and drops **ESP-NOW beacons** at each event and where the link to the last beacon weakens
  (RSSI < about −80 dBm). Each beacon frame holds the path from the previous beacon as FORWARD/TURN
  primitives, so the beacon chain is both a radio relay and a recorded trail.
- **PEB** (Paired Entry Beacon) at the entrance: PEB-Inside (origin (0,0) of the local frame, stores
  every event frame, briefs Executors) + PEB-Outside (GPS + 4G/WiFi, converts positions to GPS,
  talks to the Command Post through an MQTT broker). Linked by a UART cable.
- **Command Post**: operator station, live map, dispatches Executors with a GO_TRIGGER.
- **Executors** (all identical, per the user's latest decision): briefed at the PEB, follow the
  beacon trail to an event, act, set Event_state to done.
- Frame translation (report §8): chain primitives → rotate by ψ (heading from east, magnetometer at
  the entrance) → flat-earth offset from the PEB GPS fix.

The teammate split: **the user owns robot navigation (Writer) and the Command Post**; a teammate has
the beacon / ESP-NOW network firmware and the PEB (not in this repository yet).

## Repository layout

```
3D/                     SolidWorks parts/assemblies + STL/3MF print files (chassis, tracks, beacon magazine, PEB stack)
3D Final/               the parts actually on the robot (STL + SLDPRT by function, README with evidence)
Beacon_Deposit/         stepper.py: early 28BYJ-48 test on the Pi GPIO (superseded: the stepper is now on the ESP32)
Full Code/
  Computer Vision/      victim_fire_demo.py (YOLOv8n-pose victims + liveness, HSV/YCrCb fire), weights
  Firmware/             ESP32 sketches (PlatformIO and Arduino IDE): base_controller (robot), motor_test
  platformio.ini        envs base_controller / motor_test; Firmware/tools/select_sketch.py picks the folder
  RaspberryPi/          serial_drive.py (keyboard driving / tests, no ROS), udev rules
  ROS2/                 living_map_base package + docker/ (ROS 2 Jazzy image) + scripts/ (helpers run in the container)
  CommandPost/          React + Vite web app (3D live map, GPS map, dispatch popup) + MQTT_PROTOCOL.md
  deploy.sh             push RaspberryPi/ and ROS2/ to the robot over SSH
```

## Robot hardware (validated on the bench)

- Tracked 3D-printed chassis, 2 × 25GA-370 12 V gear motors with Hall encoders. Since 2026-12-03:
  **two BTS7960 (IBT-2)** drivers, one per motor (battery → 10 A fuse → B+/B−, motor on M+/M−,
  logic VCC on ESP32 3.3 V, R_EN+L_EN tied, R_IS/L_IS unused); the L298N was removed.
- **ESP32 pins**: left BTS EN 25, RPWM 26, LPWM 27; right BTS EN 14, RPWM 33, LPWM 32 (20 kHz);
  encoders left A/B 16/17, right A/B 18/19 (encoders powered at 3.3 V). Invert flags for the BTS
  wiring: left motor not inverted, right motor inverted, left encoder not inverted, right encoder
  inverted (direction test all OK, 2026-12-03).
- **Beacon deposit**: 28BYJ-48 (5 V) on its ULN2003 board, IN1..IN4 = ESP32 GPIO 13, 23, 4, 5,
  powered from the ESP32's 5V/VIN pin (no other 5 V supply on the robot). Two coils on, or holding
  the rack with the coils on, browned out the ESP32: the firmware uses one coil at a time (wave
  drive) and switches the coils off whenever the rack is not moving. Magazine cycle (calibrated by
  hand 2026-12-03): each `B` pushes the rack **+0.5 turn** (1024 steps, 2.6 s); after every 2nd
  beacon it pulls back **1 turn** (5.1 s) to its start. The count is kept in the ESP32's flash
  (survives the reset at every connect); `N 0` after reloading the magazine with the rack at its
  start. A `B` received while the rack moves is queued.
- **IMU GY-521 (MPU-6050)** on ESP32 I2C SDA 21 / SCL 22, AD0 to GND, mounted flat Z-up. No
  magnetometer: to get north/ψ add a **GY-271 (QMC5883L/HMC5883L)** on the same I2C bus (recommended,
  not bought yet), away from motors; calibrate hard/soft iron; Tunisia declination about +3–4° E.
- **LiDAR YDLIDAR G4** (model code 5, fw 2.33, 230400 baud), USB CP2102. Under-powered on Pi USB
  (about 5 Hz instead of 7, checksum errors with both cables on the Pi): needs its power socket on a
  separate 5 V ≥ 1 A. The user may mount it slightly behind the robot centre: then set the real
  offset in `ROS2/src/living_map_base/launch/lidar.launch.py` (static TF, currently x 0, z 0.15).
- **Raspberry Pi 4 (4 GB)**, Raspberry Pi OS 64-bit (Debian 13 trixie), user `tsyp`, hostname `tsyp`,
  last seen at **192.168.1.22** (MAC d8:3a:dd:fd:be:eb; `tsyp14.local` does not resolve). ESP32
  connects to the Pi by USB.
- Calibration: counts per metre **left 890, right 831** (1 m hand push). Still placeholders:
  track width 0.20 m, robot footprint 30 × 26 cm, LiDAR position, speed PID gains.
- Power lessons (long debugging): a 12 V **100 mA** adapter cannot drive the motors; a 3S BMS wired
  wrong (B+ seeing 6 V) kept cutting the output. Check supply current and BMS (wake it by touching
  B− to P− with no load) before suspecting code. Bench supply should be 12 V ≥ 3 A or the 3S pack.
- **Turning**: with the L298N the robot could not turn at all (stalled at full PWM, 2026-12-02).
  With the two BTS7960 (2026-12-03, one module was dead on arrival and replaced) it turns in place:
  about +95°/s left and −60°/s right (right turns are mechanically harder). Arcs (both tracks
  forward at different speeds) barely rotate the robot, and pivoting on one stopped track does not
  move it: navigation must turn in place. Speed loop for the BTS (floor sweep with the open-loop
  `W <pwmL> <pwmR>` command): straight breakaway PWM 125 then running floor 85, slope 0.18 PWM per
  mm/s. Turning in place through ROS (0.8 rad/s = ±80 mm/s per track) stalled and kicked ("turns in
  blocks") and smeared the map, so the firmware now **pulses** turns in place (TURN_PWM for part of
  each cycle, then a stop; defaults 255 / 900 ms / 350 ms on / 250 mm/s full, tunable live with `K`).
  **Not tuned yet**: the battery was down to 3.3 V/cell (9.9 V) during the tests and even full PWM
  barely turned. Charge to 12.6 V first, then tune with `K` (2 s turns, gyro). Straight speed is
  within ~15 % of the request. The LiDAR is not mirrored (scan rotation matches the gyro).
- IMU reconnected and working (2026-12-03: `# imu found`, `# espnow ready on channel 1`). The EKF uses the gyro only for
  heading: fusing the encoder turn rate made straight driving read as a 22° turn and smeared the map.
- **Tracks slip ~40 %** on the floor (54 cm of track for 31 cm of real travel), so encoder distance
  over-estimates. SLAM tuned to trust scan matching (scan every 0.1 m, search 1.0 m):
  driving straight at 0.15 m/s with `/ws/scripts/drive_moves.py 0.15 3.0 2` gives a clean room map.

## Software status

**ESP32 `Firmware/base_controller`** (PlatformIO env `base_controller`, core 2.0.17): per-track PID
speed loop (feed-forward + PI, deadband PWM_MIN 110), 500 ms command watchdog, encoders, MPU-6050 at
50 Hz with 2 s gyro calibration at boot. Serial 115200 protocol:
`V <l_mm_s> <r_mm_s>`, `S`, `R`, `G`, `B` (deposit the next beacon), `N <count>` (beacon count), `M <steps>` (jog the rack,
+ = out), `W <pwmL> <pwmR>` (open-loop PWM), `K <pwm> <cycle> <on> <full>` (turn pulses) in; `E <t> <encL> <encR> <vL> <vR>`, `I <t> <gx gy gz mrad/s> <ax ay az mm/s²>`,
`# status` out (`# beacon deposited, total N` after a deposit). Keys **b** in `serial_drive.py`
and `drive_ros.sh` deposit a beacon (`serial_drive.py` shows the live count and rack state, `N` asks
the ESP32 for the count); from ROS publish `B` on `/esp32_tx`. Also `T` (map tile) / `P` (pose) lines → **MAP_TILE (0x05) / POSE (0x06) ESP-NOW
broadcast frames** on Wi-Fi channel 1, TTL 8 (built, compiled, **not yet tested on hardware**).

**Raspberry Pi** (`~/living_map`, venv `.venv` with pyserial): `RaspberryPi/serial_drive.py` drives
the robot by keyboard, **AZERTY keys: z forward, s back, q left, d right, space stop, +/- speed,
r zero, c recalibrate gyro, x quit**; `--test` (direction test), `--imu`. Heading is displayed
compass-style (right = +, −180..180) — only the display; internal yaw stays CCW-positive (ROS).
The script and the ROS bridge **reset the ESP32 through RTS when they connect** (after a Pi boot the
ESP32 can stay silent until reset). udev rules give **/dev/esp32 (USB port 1-1.3) and /dev/lidar
(port 1-1.4)** (since the 2026-12-02 rewiring; before: esp32 1-1.4, lidar 1-1.2): both CP2102 with the same serial number, so keep each cable in its port. Only one
program may open /dev/esp32 at a time (two readers = garbage that looks like a baud problem).

**ROS 2 Jazzy in Docker** on the Pi (Pi OS has no ROS packages): `ROS2/docker` (compose, image
`living_map_ros:jazzy` with slam_toolbox, robot_localization, navigation2, YDLIDAR SDK + driver),
container `living_map_ros`, `/ws` = `~/living_map/ROS2`, starts at boot (`restart: unless-stopped`,
`command: sleep infinity` for now — **requirement: the robot must work with no WiFi**, so the final
step is launching the robot at boot). Package `living_map_base`:
- `base_bridge`: /cmd_vel → V lines, E/I lines → /odom, /imu; reconnects to the ESP32 by itself;
  forwards /esp32_tx lines (map tiles) to the ESP32.
- EKF (`config/ekf.yaml`): forward speed from encoders, turn rate from the gyro (tracks skid).
- `slam_toolbox` (`config/slam_toolbox.yaml`, transform_timeout 0.5 s fixed Nav2 TF extrapolation).
- Nav2 (`config/nav2.yaml`: Regulated Pure Pursuit with rotate-in-place, 0.2 m/s) and
  `frontier_explorer` (nearest reachable frontier by BFS along the floor, clearance 0.15 m,
  min goal 0.5 m, blacklists failed/reached goals, returns to the PEB when done).
- `map_tiler`: SLAM map → 0.8 m tiles (16×16 cells of 5 cm, 2 bits/cell), changed tiles nearest
  first at 5/s + slow refresh, pose at 2 Hz → /esp32_tx. Encoding verified against the Command Post
  decoder (0 mismatches).
- Launch files: `robot.launch.py` (base, EKF, LiDAR, SLAM, map tiler), `lidar.launch.py`,
  `navigation.launch.py`, `writer_explore.launch.py` (everything + Nav2 + explorer).
- Helpers in the container: `/ws/scripts/restart.sh <launch>`, `topic_rates.sh`, `log.sh`,
  `save_map.py`, `save_scan.py`, `scan_check.py`.

Tested on hardware: Pi→ESP32 link, motor directions, encoders, IMU, LiDAR, SLAM map, Nav2 + explorer
**dry run only** (no motor power then). Open issue: in the dry run Nav2 logged "Failed to make
progress" yet the explorer got "Frontier reached" and declared exploration complete — investigate
before trusting autonomy with live motors.

**Command Post (`Full Code/CommandPost`)**: React 18 + Vite, three.js 3D view, react-leaflet GPS map,
MQTT over WebSockets (mqtt.js). Responsive (laptop / tablet / phone, tested at 390 px). Features:
3D site map built live from MAP_TILE messages (walls extruded, floor, PEB, Writer pose, beacon
trail, info card per event); GPS map; **popup + beep for each new event, operator clicks OK to send
an Executor** (any idle one); event list by urgency; robots (battery, Explore/Repair/Take over);
alerts (beacon lost 3 min, robot silent 30 s / down, PEB-Inside / PEB-Outside offline); log; demo
mode (`?demo` in the URL) simulating PEB-Outside with a hidden floor plan. All communication is in
one layer, `src/lib/site.js` (PEB-Outside has WiFi via its 4G module; the broker is not chosen yet,
it is a setting in the UI). **`MQTT_PROTOCOL.md` is the contract for the teammate's PEB firmware**
(topics peb/online/event/map/pose/status/order, and the MAP_TILE/POSE frame layout).

## Working with the robot from a PC

- SSH: `ssh robot` (alias in `~/.ssh/config`, key auth). **A new PC needs its own SSH key** installed
  on the Pi (`ssh-keygen -t ed25519`, then append the `.pub` to `~/.ssh/authorized_keys` on the Pi)
  and the alias:
  ```
  Host robot
    HostName tsyp.local        # mDNS: follows the Pi on any network (home, hotspot)
    User tsyp
    IdentityFile ~/.ssh/id_ed25519
  Host robot-home
    HostName 192.168.1.22      # fixed home address, if mDNS is unavailable
    User tsyp
    IdentityFile ~/.ssh/id_ed25519
  ```
  If the Pi IP changed: ping-sweep the subnet and look for MAC `d8-3a-dd-…` in `arp -a`.
- Wi-Fi: the Pi joins whichever saved network is in range (home, university, phone hotspot), highest
  priority first (NetworkManager). Save a network with `sudo bash ~/living_map/RaspberryPi/wifi/add_wifi.sh`
  (asks SSID, password hidden, priority; password, eduroam-style username + password, or open). Networks:
  home `TOPNET_55C0` (priority 30), university `EVENT_SMU` (20), phone hotspot
  **`BachBey`** (10; spelled without the second a). All three are saved on the Pi. Passwords live only
  on the Pi. The script enables mDNS, so `ssh robot-mdns` (HostName `tsyp.local`) works on any network
  that allows mDNS; on a phone hotspot the Pi's IP is also listed in the hotspot's connected devices.
  Verified 2026-12-02 on the iPhone hotspot: Pi at 172.20.10.3, `ssh robot` (tsyp.local) works there;
  `ssh robot-home` (fixed 192.168.1.22) only works on the home network.
  **On EVENT_SMU (university) mDNS is blocked**: `tsyp.local` does not resolve. Find the Pi with
  `arp -a | findstr d8-3a-dd` (seen at 192.168.48.64 and 192.168.53.242, /20 network) and connect with
  `ssh -o HostKeyAlias=tsyp.local tsyp@<ip>`. The Pi does not leave a connected network for a
  higher-priority one: to move it, `sudo nmcli connection up <profile>` (it drops the SSH session).
- On Windows the OpenSSH folder may be missing from PATH in PowerShell: `.vscode/settings.json` in
  `Full Code` adds `C:\Windows\System32\OpenSSH` for VS Code terminals. PowerShell does not accept
  `&&` or `source` — those commands are typed **after** `ssh robot`, on the Pi.
- Deploy Pi code: `./deploy.sh` (Git Bash, from `Full Code`). Flash the ESP32 **through the Pi**:
  `Firmware/tools/flash_via_pi.sh [env]` (builds on the PC, esptool on the Pi at 115200: 460800 failed). Nothing else may hold
  /dev/esp32 while flashing.
- ROS in the container: `ssh robot "sg docker -c 'docker exec living_map_ros /ws/scripts/restart.sh robot.launch.py'"`;
  after code changes `colcon build --symlink-install` in `/ws` inside the container.
- Command Post: `cd "Full Code/CommandPost" && npm install && npm run dev`, open
  `http://localhost:5173/?demo`.
- **Live robot map on the Command Post (TEST mode, bypasses beacons/PEB):** on the Pi,
  `/ws/scripts/restart.sh command_post_test.launch.py` in the container (robot bring-up + `mqtt_test_bridge`,
  20 tiles/s, refresh 10/s). Mosquitto runs as compose service `broker` (container `living_map_broker`,
  MQTT 1883, WebSockets 9001). Open `http://localhost:5173/?broker=ws://tsyp.local:9001` on the PC (same
  network as the Pi). Drive with `ssh -t robot "bash ~/living_map/RaspberryPi/drive_ros.sh"` (teleop: i
  forward, `,` back, k stop) — not serial_drive.py, base_bridge owns the ESP32 port. Verified 2026-12-03:
  tiles + pose reach the website over the hotspot. The real PEB-Outside later publishes the same topics.
- Restart helper stops every robot node (incl. map_tiler, mqtt_test_bridge, Nav2): an older version left
  duplicate map_tilers running. `pkill -f <pattern>` over ssh must not match its own command line
  (use `[s]erial_drive`).

## Decisions taken by the user (do not re-ask)

- Interface in **React**, responsive everywhere; live **3D** map built as the Writer explores.
- Map path: **Writer → beacons (ESP-NOW tiles) → PEB → Command Post**, real time.
- **Executors are identical**; dispatch = popup, operator gives the OK.
- AZERTY driving keys; compass-style heading display (right = +).
- Calibration and PID tuning postponed to the end; navigation/LiDAR/Command Post first.

## Next steps (as of 2026-11-30)

1. Hardware test of ESP-NOW tile broadcasting (`# espnow ready on channel 1`, frames sent rising);
   optionally a second ESP32 as a listener.
2. Teammate: beacons relay 0x05/0x06 without storing; PEB-Outside publishes per MQTT_PROTOCOL.md.
3. Fix the right track friction; give the LiDAR its own 5 V; measure footprint, LiDAR offset, track
   width; tune the speed PID; then the first real autonomous exploration (check the "false reached"
   issue first).
4. Add the GY-271 magnetometer for ψ (ORIGIN frame).
5. Launch the robot stack at boot (no WiFi needed).
6. Command Post extras proposed: order acknowledgement from PEB-Outside, targeted repair/take-over,
   Writer beacon budget (10 beacons, keep 2 for events), robot position by last beacon, rescuer
   report (victims with GPS).
