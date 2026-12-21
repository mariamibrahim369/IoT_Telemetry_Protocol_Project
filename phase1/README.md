# TinyTelemV1 - IoT Telemetry Protocol

A lightweight, efficient IoT telemetry protocol designed for constrained sensor devices that periodically send small readings to a central collector.

## Project Overview

This implementation provides:
- *Compact binary protocol* over UDP with 12-byte header
- *Loss-tolerant design* without per-packet retransmission
- *Batching support* for multiple readings per packet
- *Heartbeat mechanism* for device liveness monitoring
- *Comprehensive testing* with network impairment simulation

## Protocol Features

- *Message Types*: DATA (0x00), HEARTBEAT (0x01)
- *Header Size*: 12 bytes + 2 bytes checksum
- *Maximum Payload*: 200 bytes
- *Reading Size*: 12 bytes per sensor reading (3× float32)
- *Sequence Numbers*: 16-bit with wrap-around
- *Checksum*: Optional 16-bit verification

## File Structure


├── client.py              # IoT sensor client simulator
├── protocol.py            # Protocol encoder/decoder implementation  
├── server.py              # Telemetry collection server
├── test_runner.py         # Automated test suite with network simulation
└── README.md              # This documentation file


## Requirements

- Python 3.6+
- Required packages: pandas, psutil

## Quick Start

### Installation

bash
# Install required Python packages
pip install pandas psutil


## Protocol Specification

### Packet Format

### Field Descriptions

- *Device ID (2 bytes)*: Unique device identifier
- *Version (1 byte)*: Protocol version (currently 1)
- *Sequence (2 bytes)*: Monotonically increasing sequence number
- *Timestamp (4 bytes)*: Unix timestamp in seconds
- *Msg Type (1 byte)*: 0x00 = DATA, 0x01 = HEARTBEAT
- *Readings Count (1 byte)*: Number of sensor readings in payload
- *Checksum Flag (1 byte)*: 0x01 = checksum enabled, 0x00 = disabled
- *Checksum (2 bytes)*: Optional CRC-16 checksum
- *Sensor Readings (variable)*: Array of 12-byte sensor readings

### Sensor Reading Format
Each sensor reading contains:
- Temperature (4 bytes, float32)
- Humidity (4 bytes, float32) 
- Voltage (4 bytes, float32)

## Instructions for Running Locally

### *Manual Mode (server + client):*

#### 1. Start the Server:
bash
python server.py

- This starts a UDP server listening on port 8888
- Creates a CSV file named telemetry.csv where all received readings are logged
- Server displays real-time reception statistics

#### 2. Run the Client:
bash
python client.py

- Simulates an IoT device sending sensor readings
- Default: 1 reading per second, runs for 60 seconds
- Generates temperature, humidity, and voltage readings

#### 3. Customize Client Behavior:
bash
# Send readings every 5 seconds for 2 minutes
python client.py --interval 5 --duration 120

# Use batching (8 readings per packet) every 30 seconds
python client.py --batch-size 8 --interval 30 --duration 300

# Disable batching (single reading per packet)
python client.py --no-batching --interval 1 --duration 60

# Custom device ID
python client.py --device-id 2001 --interval 2 --duration 120


#### 4. Check CSV Output:
- After running your client, open telemetry.csv
- Contains detailed logs of all received packets and sensor readings

## Network Simulation and Testing

### *Windows with Manual Network Simulation:*

#### 1. Simulate Network Conditions using Clumsy:
- Download and install [Clumsy](https://jagt.github.io/clumsy/)
- Open Clumsy and check the boxes for:
  - *Loss*: 5% Random Loss (packet loss simulation)
  - *Delay*: 100ms (network latency) 
  - *Jitter*: 10ms (network instability)
  - *Duplicate*: ≤1% (packet duplication)
- Click "Start" to activate network impairment
- Run your client while Clumsy is active
- Observe how the server detects gaps, duplicates, or checksum errors

#### 2. Capture Packets with Wireshark:
- Open Wireshark
- Start capturing on the loopback interface
- Apply display filter: udp.port == 8888
- Save the capture as capture_test.pcap for analysis

### *Automated Test Suite (Windows PowerShell):*

#### 1. Run the Test Runner:
powershell
python test_runner.py


#### 2. What the Test Runner Does:
- Launches the telemetry server automatically
- Starts a simulated IoT client
- Applies different test conditions (baseline, loss, delay, jitter)
- Generates CSVs with detailed results
- Produces a summary of performance metrics

#### 3. Output Files:
- telemetry.csv - Output from manual runs with detailed packet logs
- results_[testname].csv - Individual test scenario results (e.g., results_baseline_1s.csv)
- master_telemetry.csv - Combined dataset from all automated test runs

### *Automated Test Suite (Ubuntu Linux):*

#### 1. Prerequisites Setup:
bash
# Install required system tools
sudo apt update
sudo apt install -y tcpdump python3-pip

# Install Python packages
pip3 install pandas psutil


#### 2. Run the Comprehensive Test Suite:
bash
# Run the automated test runner (requires sudo for network simulation)
sudo python3 test_runner.py


#### 3. What the Test Runner Does on Linux:
- *Automatically configures network conditions* using Linux tc (traffic control)
- *Captures packets* automatically using tcpdump for each test scenario
- *Tests multiple scenarios*:
  - Baseline (no network impairment)
  - Packet loss (5% simulated loss)
  - Delay and jitter (100ms delay + 10ms jitter)
  - Different reporting intervals (1s, 5s, 30s)
  - Batch processing (8 and 16 readings per packet)
- *Generates comprehensive reports* with performance metrics
- *Creates master CSV* combining all test data

#### 4. Network Simulation Details:
The test runner uses Linux tc commands to simulate real-world conditions:
- *Packet Loss*: sudo tc qdisc add dev lo root netem loss 5%
- *Delay + Jitter*: sudo tc qdisc add dev lo root netem delay 100ms 10ms
- *Baseline*: sudo tc qdisc del dev lo root (clean network)

#### 5. Output Files Generated:
- **results_[testname].csv** - Individual test results
- **capture_[testname].pcap** - Packet captures for each test
- **master_telemetry.csv** - Combined dataset from all tests
- *Console summary* with delivery rates, duplicate rates, and performance metrics

#### 6. Performance Metrics Collected:
- Packet delivery rate (%)
- Duplicate packet rate  
- Gap detection count
- Bytes per reading efficiency
- CPU usage per report
- Checksum error rates
- Test duration and packet counts

#### 7. Verification Commands:
bash
# Check active network rules during tests
sudo tc qdisc show dev lo

# Monitor test progress
tail -f master_telemetry.csv

# Verify packet captures
tcpdump -r capture_baseline_1s.pcap -c 10


#### 8. Cleanup (if needed):
bash
# Remove any remaining network rules
sudo tc qdisc del dev lo root 2>/dev/null || true

# Kill any remaining processes
sudo pkill -f "python3"


## Server Features

- *Duplicate Detection*: Identifies duplicate packets using sequence numbers
- *Gap Detection*: Detects missing packets in sequence
- *Checksum Validation*: Verifies packet integrity when checksum enabled
- *CSV Logging*: Comprehensive logging of all received data
- *Real-time Statistics*: Displays reception rates and error counts
- *Dual Mode Operation*: 
  - *Manual Mode*: Individual sensor columns for easy reading
  - *Test Mode*: Compact format for automated testing

## Client Features

- *Configurable Intervals*: Adjustable reporting frequency (1s to 30s)
- *Batching Support*: Multiple readings per packet for efficiency (1-16 readings)
- *Sensor Simulation*: Realistic temperature, humidity, and voltage readings
- *Heartbeat Messages*: Periodic liveness indicators every 5 cycles
- *Network Resilience*: Continues operation despite packet loss
- *Sequence Management*: 16-bit sequence numbers with automatic wrap-around

## Testing Scenarios

The automated test suite evaluates:

1. *Baseline Performance*: Clean network conditions at different intervals
2. *Network Impairment*: Packet loss (5%), delay (100ms), and jitter (10ms)
3. *Reporting Intervals*: 1s, 5s, 30s intervals for performance comparison
4. *Batching Efficiency*: 1, 8, 16 readings per packet for bandwidth optimization
5. *Protocol Robustness*: Duplicate and gap handling under adverse conditions

## Output Analysis

### CSV Columns (Manual Mode)
- device_id: Source device identifier
- sequence: Packet sequence number
- timestamp: Device timestamp
- arrival_time: Server reception time
- message_type: DATA or HEARTBEAT
- readings_count: Number of sensor readings
- temperature, humidity, voltage: Individual sensor readings
- checksum_enabled: Whether checksum was used
- checksum_value: Actual checksum value
- checksum_valid: Checksum validation result
- packet_size_bytes: Estimated packet size
- duplicate: Whether packet was duplicate
- gap: Whether sequence gap detected

### CSV Columns (Test Mode)
- test_name: Identifier for the test scenario
- device_id: Source device identifier
- seq: Packet sequence number
- timestamp: Device timestamp
- arrival_time: Server reception time
- duplicate_flag: Whether packet was duplicate
- gap_flag: Whether sequence gap detected
- msg_type: 0=data, 1=heartbeat
- readings_count: Number of sensor readings
- checksum_flag: Whether checksum was enabled
- checksum_value: Actual checksum value
- checksum_valid: Checksum validation result
- packet_size_bytes: Estimated packet size
- sensor_data: Compact sensor readings string

## Performance Characteristics

- *Header Overhead*: 14 bytes per packet (12 header + 2 checksum)
- *Reading Size*: 12 bytes per sensor reading
- *Maximum Efficiency*: 16 readings per packet = 93% payload efficiency
- *Typical Delivery Rate*: >99% under normal conditions
- *Duplicate Rate*: <1% with 5% packet loss
- *Heartbeat Interval*: Every 5 data packets or based on reporting interval

## Protocol Limitations

- *Maximum Readings*: 16 per packet due to 1-byte counter
- *Sequence Wrap*: Every 65,536 packets (16-bit sequence)
- *No Retransmission*: Loss-tolerant design without ACK/NACK
- *UDP Only*: No connection reliability guarantees

## Troubleshooting

### Common Issues

1. *"Address already in use"*
   - Another process is using port 8888
   - Wait for previous test to complete or kill existing Python processes

2. *Permission errors on Linux*
   - Use sudo for test runner when network simulation is required
   - Ensure user has permissions for packet capture

3. *Missing dependencies*
   - Install required packages: pip install pandas psutil
   - On Linux: sudo apt install tcpdump

4. *Network simulation not working*
   - Windows: Verify Clumsy is running and configured
   - Linux: Check tc is available and run with sudo

5. *Checksum errors*
   - Verify network conditions aren't corrupting packets
   - Check that both client and server have consistent checksum settings

### Safe Shutdown
- Use Ctrl+C to safely stop the server and client
- Test runner automatically cleans up processes
- Manual cleanup: sudo pkill -f "python3"

### Performance Optimization
- Batching significantly reduces overhead for high-frequency sensors
- Heartbeat interval balances liveness detection with bandwidth
- Checksum provides integrity verification with minimal overhead

## License

This project is provided for educational and testing purposes. 
The TinyTelemV1 protocol specification and implementation are available for evaluation and development.
