# Command Post ⇄ PEB-Outside protocol

All traffic between the site and the Command Post goes through PEB-Outside and the MQTT broker
(report §4.4). Robots never talk to the Command Post. Every entrance has its own PEB pair and
its own topic prefix, e.g. `livingmap/peb1`. All MQTT payloads are UTF-8 JSON.

**Local frame** (report §8): origin (0, 0) at PEB-Inside, x along the Writer's heading at the
origin, y to its left, metres. The Writer's SLAM map uses the same frame because the Writer
starts mapping at PEB-Inside. PEB-Outside converts event positions to GPS; the live map stays in
the local frame and the Command Post places it on the GPS map with the PEB fix and ψ.

## PEB-Outside → Command Post

### `<prefix>/peb` (retained)
```json
{"lat": 36.84325, "lon": 10.19705, "fix": true, "psi_deg": 30.0, "inside_ok": true}
```
`psi_deg`: ψ from the ORIGIN frame, angle from east to the local x-axis. `inside_ok`: false when
PEB-Inside stops answering the pings (report §11).

### `<prefix>/online` (retained, also the MQTT last-will)
`"online"` after connecting; the broker publishes `"offline"` if PEB-Outside disappears.

### `<prefix>/event`
One message per event frame (Frame_type 0x01), connectivity beacons included. Republished when
the frame is reflooded (~once a minute) or when its state rises.
```json
{"writer": 1, "msg_id": 7, "seq": 3, "type": 3, "value": 200, "state": 0,
 "t_s": 152, "x": 4.6, "y": 2.1, "lat": 36.84331, "lon": 10.19712}
```
| Field | Frame field | Meaning |
|---|---|---|
| `writer` | Origin_id | Writer that composed the frame |
| `msg_id` | Msg_id | unique per Writer; `writer` + `msg_id` identifies the frame |
| `seq` | Seq_num | drop order of the beacon in this Writer's run (the trail order) |
| `type` | Event_type | 0 connectivity beacon, 1 gas, 2 fire, 3 victim alive, 4 victim unresponsive, 5 robot down |
| `value` | Event_value | severity 0–255 |
| `state` | Event_state | 0 pending, 1 in progress, 2 done |
| `t_s` | Timestamp | seconds since this Writer's GO_TRIGGER |
| `x`, `y` | (chained primitives) | local position in m, rebuilt by PEB-Outside (report §8 eq. 1) |
| `lat`, `lon` | — | GPS position (report §8 eq. 2–3) |

### `<prefix>/map` — live map tile (from MAP_TILE frames)
```json
{"writer": 1, "tx": 3, "ty": -1, "ver": 12, "cells": "<base64 of 64 bytes>"}
```
The map is cut into tiles of **16 × 16 cells of 5 cm** (0.8 m × 0.8 m). Tile (`tx`, `ty`) covers
x ∈ [0.8·tx, 0.8·(tx+1)), y ∈ [0.8·ty, 0.8·(ty+1)) in the local frame. Each cell takes 2 bits:
**0 unknown, 1 free, 2 wall/obstacle**. Cell (i, j) (i along x, j along y, 0–15 from the tile's
lower-left corner) is cell number n = 16·j + i; it sits in byte n / 4, bits 2·(n mod 4) and up
(least significant first). `ver` increases each time the Writer resends that tile; the Command
Post ignores a tile older than the one it has.

### `<prefix>/pose` — Writer position (from POSE frames)
```json
{"writer": 1, "x": 6.25, "y": 3.10, "yaw_deg": 92.0, "t_s": 160}
```
`yaw_deg`: heading in the local frame, counter-clockwise from the x-axis.

### `<prefix>/status`
```json
{"kind": "heartbeat", "robot": 1, "battery": 78}
{"kind": "robot_down", "robot": 2, "battery": 4}
{"kind": "beacon_low_battery", "writer": 1, "seq": 4}
```

## Command Post → PEB-Outside

### `<prefix>/order` — GO_TRIGGER
```json
{"target": 2, "mission_code": 3, "mission": "victim alive", "event": {"writer": 1, "msg_id": 7}}
```
| `mission_code` | Mission |
|---|---|
| 1, 2, 3, 4 | Executor: handle this event type (gas, fire, victim alive, victim unresponsive) |
| 16 (0x10) | Writer: explore |
| 17 (0x11) | Writer: repair (replace beacons or a PEB) |
| 18 (0x12) | take over the work of a robot that is down |

All Executors are identical; the operator approves each dispatch in a popup when an event
arrives. `event` names the event the Executor must reach; PEB-Inside briefs it with the frames.

## Frames on the beacon network (for the beacon / PEB firmware)

The live map adds two frame types to the ESP-NOW network (report §5). They share the first five
bytes and the XOR checksum of the other frames. Beacons **relay** them with the usual flooding
(drop duplicates and bad checksums, decrement TTL) but **do not store or reflood** them: the
Writer resends tiles that change, so a lost tile is replaced by a newer one.

| Byte | MAP_TILE (0x05), 73 bytes | POSE (0x06), 14 bytes |
|---|---|---|
| 0 | Frame_type 0x05 | Frame_type 0x06 |
| 1 | Origin_id (Writer) | Origin_id (Writer) |
| 2–3 | Msg_id | Msg_id |
| 4 | TTL | TTL |
| 5 | tx (int8) | x (int16, cm) bytes 5–6 |
| 6 | ty (int8) | y (int16, cm) bytes 7–8 |
| 7 | ver (uint8) | yaw (int16, 0.01°) bytes 9–10 |
| 8–71 | cells: 64 bytes, 2 bits per cell as above | t_s (uint16) bytes 11–12 |
| last | checksum | checksum |

Multi-byte values are little-endian, Msg_id included. The Writer ESP32 broadcasts these frames to
FF:FF:FF:FF:FF:FF on Wi-Fi **channel 1** with TTL 8 (`ESPNOW_CHANNEL`, `FRAME_TTL` in
`Firmware/base_controller/base_controller.ino`): the beacons must listen on the same channel. PEB-Outside publishes MAP_TILE frames on `<prefix>/map`
(cells as base64) and POSE frames on `<prefix>/pose`. Budget: the Writer sends at most ~5 tiles
per second (≈ 365 B/s), well within ESP-NOW; tiles near the Writer go first.

## Detected by the Command Post itself
- **Beacon lost**: no copy of a frame for 3 minutes (frames are reflooded every ~60 s, report §11).
- **Robot silent**: no heartbeat for 30 s (heartbeats come every 10 s).
- **PEB-Outside offline**: `<prefix>/online` becomes `"offline"`.
