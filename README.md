# TinyTelemV1 - IoT Telemetry Protocol

A lightweight, loss-tolerant telemetry protocol over UDP. Simulated IoT sensors send
temperature, humidity and voltage readings to a central collector, which logs them and
detects duplicates and sequence gaps.

Team 6 project for CSE361 Computer Networking, Faculty of Engineering, Ain Shams University.

## Structure

| Folder | Contents |
|--------|----------|
| [`phase1/`](phase1/) | Protocol, client, server, and a test runner that runs each scenario in turn, several times, using Linux `netem` |
| [`phase2/`](phase2/) | Final version: many clients at once, built-in loss and jitter simulation, one CSV per session, and automatic analysis with 5 plots |

`protocol.py` works the same way in both phases. Each folder runs on its own.

## Protocol

- 12-byte header + 2-byte checksum, big-endian
- `DATA` and `HEARTBEAT` messages
- 12 bytes per reading, up to 16 readings per packet
- 16-bit sequence numbers and an optional 16-bit additive checksum
- No acknowledgements or retransmission

## Quick start

```bash
pip install -r requirements.txt
cd phase2
```

Start the server, then run one or more clients in other terminals:

```bash
python server.py --session demo
python client.py --device-id 1001 --interval 1 --duration 30 --no-batching
python client.py --device-id 1002 --interval 1 --duration 30 --no-batching --loss-rate 5
```

Press `Ctrl+C` in the server terminal to analyse the data. Results go to `phase2/output/`.

To run the 7-client test suite:

```bash
python test_runner.py --duration 60
```

### Platform notes

- **Windows:** the Phase 2 test suite records the CSV but does not create the plots, because
  the runner force-stops the server. Start `server.py` yourself and stop it with `Ctrl+C`.
- **Packet capture and `netem`** need Linux, `sudo`, and `tcpdump` / `tc`.

## Phase 2 documentation

- [Complete guide](phase2/README.md)
- [Parameters reference](phase2/PARAMETERS_REFERENCE.md)
- [Running on several machines](phase2/NETWORK_SETUP_GUIDE.md)
- [Netem feature summary](phase2/NETEM_FEATURE_SUMMARY.md)
