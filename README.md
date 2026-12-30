# Living Map: the Writer robot and its Command Post

A tracked robot that explores a building with no GPS, maps it live, and drops radio beacons that mark the way back. Built by Team Sanafer (South Mediterranean University) for the TSYP 14 IEEE RAS × AESS Challenge, "The Living Map: Spatial Memory for Emergency Robots".

This repository holds the robot's navigation, firmware and 3D parts, plus the Command Post web app, as developed up to 4 December 2026.

> **Looking for the complete project?** The final version, with the beacon network, the entry beacons, the simulation and the report, is in [Team-Sanafer-Submission](https://github.com/BachaBey/Team-Sanafer-Submission).

<p align="center">
  <img src="docs/images/writer_side.jpg" width="49%" alt="The Writer robot from the side: red body, yellow tracks, LiDAR on top">
  <img src="docs/images/writer_front.jpg" width="49%" alt="The Writer robot from the front, with its camera">
</p>

## How it works

```mermaid
flowchart LR
    L[LiDAR] --> Pi
    subgraph Pi[Raspberry Pi 4 · ROS 2 Jazzy]
      S[SLAM] --> N[Nav2] --> F[Frontier explorer]
    end
    Pi <-->|USB serial| E[ESP32]
    E --> M[Tracks, encoders, IMU]
    E --> B[Beacon rack]
    E -.->|ESP-NOW, through the beacons| P[Entry beacon]
    P -.->|MQTT| C[Command Post]
```

- **Exploring:** the robot builds a map with its LiDAR and keeps driving to the nearest unexplored edge. When nothing is left, it returns to the entrance.
- **Driving:** the ESP32 controls the speed of each track and stops the motors if the Raspberry Pi is silent for 500 ms.
- **Sharing the map:** the map is cut into small tiles that fit in radio frames, so it can travel from beacon to beacon.
- **Acting on it:** the Command Post shows the map in 3D. For each victim, fire or gas leak, it asks the operator before sending another robot.

The dotted links need the beacon firmware, which is in the complete project. Here, a test bridge sends the map straight from the Raspberry Pi to the Command Post over Wi-Fi.

## Try the Command Post

No robot needed. With [Node.js](https://nodejs.org) installed:

```bash
git clone https://github.com/BachaBey/RASxAESS.git
cd "RASxAESS/Full Code/CommandPost"
npm install
npm run dev
```

Open <http://localhost:5173/?demo>: a simulated mission starts by itself.

![Command Post in demo mode: 3D map, events and robots](docs/images/command_post.jpg)

*Demo mode, with simulated data.*

## Hardware

| Part | Used for |
|---|---|
| Raspberry Pi 4 (4 GB) | ROS 2, mapping and navigation |
| ESP32 | Motors, sensors, beacon rack and radio |
| YDLIDAR G4 | Mapping |
| 2 × 25GA-370 12 V motors with encoders | Tracks |
| 2 × BTS7960 | Motor drivers |
| MPU-6050 (GY-521) | Heading |
| 28BYJ-48 stepper with ULN2003 | Pushing beacons out of the magazine |
| 3S Li-ion battery | Power |

<details>
<summary><b>ESP32 wiring</b></summary>

| Function | GPIO |
|---|---|
| Left BTS7960: EN / RPWM / LPWM | 25 / 26 / 27 |
| Right BTS7960: EN / RPWM / LPWM | 14 / 33 / 32 |
| Left encoder: A / B | 16 / 17 |
| Right encoder: A / B | 18 / 19 |
| IMU: SDA / SCL | 21 / 22 |
| Stepper: IN1 / IN2 / IN3 / IN4 | 13 / 23 / 4 / 5 |

On each BTS7960, R_EN and L_EN are joined on the EN pin, and VCC is on 3.3 V.

</details>

## Running the robot

The commands below run from `Full Code`. They expect an SSH host named `robot` that points to the Raspberry Pi (64-bit Raspberry Pi OS with Docker).

1. **Copy the code to the Pi:**

   ```bash
   ./deploy.sh
   ```

   The first time only, on the Pi, install the flashing tool and the fixed USB names. The names depend on the USB port: see [the rules file](Full%20Code/RaspberryPi/udev/99-living-map.rules).

   ```bash
   cd ~/living_map
   python3 -m venv .venv && .venv/bin/pip install esptool pyserial
   sudo bash RaspberryPi/udev/install_udev.sh
   ```

2. **Flash the ESP32**, through the Pi. This needs [PlatformIO](https://platformio.org) on the PC; outside Windows, set `PIO` to its path.

   ```bash
   Firmware/tools/flash_via_pi.sh base_controller
   ```

3. **Start ROS 2 and build the package.** On the Pi:

   ```bash
   cd ~/living_map/ROS2/docker && docker compose up -d
   docker exec -it living_map_ros bash
   # inside the container
   cd /ws && colcon build --symlink-install
   ```

4. **Launch**, inside the container:

   ```bash
   /ws/scripts/restart.sh writer_explore.launch.py                   # explore alone
   /ws/scripts/restart.sh writer_explore.launch.py dashboard:=true   # and show the map on the Command Post
   /ws/scripts/restart.sh stop                                       # stop everything
   ```

To drive by keyboard instead, launch `robot.launch.py`, then run `bash ~/living_map/RaspberryPi/drive_ros.sh` on the Pi. The keys follow an AZERTY layout: `z` `q` `s` `d`, space to stop, `b` to drop a beacon.

## Lessons from the real robot

- **The tracks slip by about 40%.** Turn rates from the encoders bent the map, so heading comes from the gyro only and position relies on matching LiDAR scans.
- **Turning in place needs real power.** The first motor driver (L298N) stalled. Two BTS7960 fixed it.
- **The beacon stepper could reset the ESP32.** It now powers one coil at a time and switches off when the rack is still.

## Repository layout

```
├── Full Code/
│   ├── Firmware/          ESP32: speed control, IMU, beacon rack, radio
│   ├── ROS2/              living_map_base package, Docker image, helper scripts
│   ├── RaspberryPi/       keyboard driving, USB rules, Wi-Fi setup
│   ├── CommandPost/       React and three.js web app
│   └── Computer Vision/   victim and fire detection (YOLOv8 pose, OpenCV)
├── 3D Final/              parts on the finished robot: STL and SolidWorks
├── 3D/                    earlier design and print files
└── Beacon_Deposit/        first stepper test
```

More detail: [3D parts](3D%20Final/README.md) · [messages between the robot and the Command Post](Full%20Code/CommandPost/MQTT_PROTOCOL.md)
