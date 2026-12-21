# TinyTelemV1 Protocol - Complete Guide



---

## 🎯 Quick Start

```bash
# Run complete test suite
python test_runner.py

# Output:
# - output/test_session.csv
# - output/test_session.pcap
# - output/plots/ (5 PNG files)
```

---

## 📐 Architecture

### **server.py** - THE SMART SERVER ⭐
- Receives packets from all clients
- Captures to **1 unified CSV** and **1 PCAP**
- On shutdown: Analyzes data + generates **5 plots** automatically
- Handles graceful shutdown (Ctrl+C)

### **test_runner.py** - SIMPLE ORCHESTRATOR
- Starts 1 server
- Starts 7 clients with different configs
- Waits for completion
- That's it! (~200 lines)

### **client.py** - IOT SENSOR SIMULATOR
- Sends telemetry data (temperature, humidity, voltage)
- Supports batching
- **NEW:** Network simulation (loss, jitter)

---

## 🌐 Network Simulation (Application-Level)

### **Client Parameters:**

```bash
python client.py --device-id 1001 \
  --loss-rate 5.0 \      # Simulate 5% packet loss
  --jitter-ms 10 \       # Simulate 10ms network jitter
  --interval 1 \
  --duration 60
```

### **How It Works:**

**Packet Loss (`--loss-rate`):**
- Client randomly drops packets before sending
- Server sees gaps in sequence numbers
- Triggers duplicate detection when client retransmits
- **Example:** 5% loss means ~1 in 20 packets dropped

**Jitter (`--jitter-ms`):**
- Adds random delay (0 to specified ms) before each send
- Causes packets to arrive out-of-order
- Tests server's timestamp-based reordering
- **Example:** 10ms jitter adds 0-10ms random delay

### **Why Application-Level?**
✅ Works on **any OS** (Windows, Linux, Mac)  
✅ No sudo/admin required  
✅ **Different conditions per client simultaneously**  
✅ Simple to use  

---

## 📊 Generated Plots (All 5)

### **1. packets_per_device.png**
- Bar chart of packet counts per device
- Verifies all clients worked correctly

### **2. temperature_over_time.png**
- Line graph of sensor readings
- One line per device
- Shows sensor behavior patterns

### **3. quality_metrics.png**
- Duplicate rate per device (left)
- Gap rate per device (right)
- Identifies network/protocol issues

### **4. bytes_per_report_vs_interval.png** ⭐
- Shows protocol efficiency across intervals
- Demonstrates batching benefits
- Lower = more efficient

### **5. duplicate_rate_vs_loss.png** ⭐
- Shows duplicate detection vs loss level
- Validates protocol's robustness
- Should be near-zero even with loss

---

## 🧪 Default Test Suite

`python test_runner.py` runs **7 clients simultaneously**:

| Device | Interval | Batching | Loss | Jitter | Purpose |
|--------|----------|----------|------|--------|---------|
| 1001 | 1s | No | 0% | 0ms | Baseline fast |
| 1002 | 5s | No | 0% | 0ms | Baseline medium |
| 1003 | 30s | No | 0% | 0ms | Baseline slow |
| 1004 | 30s | batch=8 | 0% | 0ms | Batching test |
| 1005 | 30s | batch=16 | 0% | 0ms | Batching test |
| 1006 | 1s | No | **5%** | 0ms | **Loss simulation** |
| 1007 | 5s | No | 0% | **10ms** | **Jitter simulation** |

**Duration:** 60 seconds  
**Runtime:** ~65 seconds total  
**Output:** 1 CSV, 1 PCAP, 5 plots  

**All 5 plots generated!** Different intervals + different loss rates = complete analysis.

---

## 📁 Output Structure

```
output/
├── test_session.csv                        # ALL data (unified)
├── test_session.pcap                       # ALL packets
└── plots/
    ├── packets_per_device.png
    ├── temperature_over_time.png
    ├── quality_metrics.png
    ├── bytes_per_report_vs_interval.png    ⭐
    └── duplicate_rate_vs_loss.png          ⭐
```

---

## 🎮 Usage Examples

### **Automated Test Suite:**
```bash
python test_runner.py
# Runs all 7 clients, generates all 5 plots
```

### **Custom Session & Duration:**
```bash
python test_runner.py --session experiment_001 --duration 120
```

### **Manual Mode:**
```bash
# Start server only
python test_runner.py --manual

# Start clients yourself
python client.py --device-id 2001 --interval 1 --duration 60
python client.py --device-id 2002 --loss-rate 10.0 --interval 1 --duration 60

# Ctrl+C on server → Analysis + all plots
```

### **Direct Server Usage:**
```bash
# Terminal 1: Server
python server.py --session my_experiment

# Terminal 2+: Clients with different conditions
python client.py --device-id 3001 --interval 1 --duration 60 &
python client.py --device-id 3002 --interval 5 --batch-size 8 --duration 60 &
python client.py --device-id 3003 --loss-rate 5.0 --interval 1 --duration 60 &

# Terminal 1: Ctrl+C → Automatic analysis + 5 plots
```

---

## 📊 CSV Format

**Unified CSV** (`output/{session}.csv`):

```csv
timestamp,device_id,seq,packet_time,arrival_time,duplicate_flag,gap_flag,msg_type,readings_count,checksum_flag,checksum_value,checksum_valid,packet_size_bytes,temperature,humidity,voltage,processing_delay_ms
```

**Key features:**
- One row per sensor reading (data packets expanded)
- All devices in one file (filter by `device_id`)
- Heartbeat packets have NULL sensor values
- Complete metadata for analysis

---

## 🔧 Advanced Features

### **Simulate Packet Loss:**
```bash
python client.py --device-id 1001 --loss-rate 5.0
# Client drops ~5% of packets randomly
# Server detects gaps, potential duplicates
```

### **Simulate Network Jitter:**
```bash
python client.py --device-id 1002 --jitter-ms 20
# Adds 0-20ms random delay per packet
# Server sees out-of-order arrival
```

### **Combine Both:**
```bash
python client.py --device-id 1003 --loss-rate 5.0 --jitter-ms 10
# Realistic network simulation
```

### **Batching for Efficiency:**
```bash
python client.py --device-id 1004 --batch-size 16 --interval 30
# Sends 16 readings in one packet every 30 seconds
# Reduces overhead from 26 to ~15 bytes per reading
```

---

## 📈 Automatic Analysis

When server stops (Ctrl+C), it prints:

```
======================================================================
ANALYZING DATA AND GENERATING VISUALIZATIONS
======================================================================

----------------------------------------------------------------------
DATA STATISTICS
----------------------------------------------------------------------
Total packets: 1234
Unique devices: 7
Data packets: 1100
Heartbeat packets: 134

----------------------------------------------------------------------
PER-DEVICE STATISTICS
----------------------------------------------------------------------
Device 1001:
  Packets: 180
  Duplicates: 2 (1.11%)
  Gaps: 1

... (all devices)

----------------------------------------------------------------------
SENSOR STATISTICS
----------------------------------------------------------------------
Temperature: min=15.23°C, max=24.87°C, avg=20.05°C
Humidity: min=30.12%, max=69.88%, avg=50.03%
Voltage: min=2.81V, max=3.79V, avg=3.30V

Generating plots...
  ✓ packets_per_device.png
  ✓ temperature_over_time.png
  ✓ quality_metrics.png
  ✓ bytes_per_report_vs_interval.png
  ✓ duplicate_rate_vs_loss.png

✓ All plots saved to output/plots/
```

---

## ✅ Verification Checklist

After running `python test_runner.py`:

- [ ] `output/test_session.csv` exists
- [ ] `output/test_session.pcap` exists (Linux/Mac)
- [ ] `output/plots/packets_per_device.png` exists
- [ ] `output/plots/temperature_over_time.png` exists
- [ ] `output/plots/quality_metrics.png` exists
- [ ] `output/plots/bytes_per_report_vs_interval.png` exists ⭐
- [ ] `output/plots/duplicate_rate_vs_loss.png` exists ⭐
- [ ] Console shows complete statistics
- [ ] All 7 clients completed successfully

---

## 🎉 Summary of New Features

✅ **Network Simulation:**
- Application-level packet loss (`--loss-rate`)
- Application-level jitter (`--jitter-ms`)
- Works on all operating systems
- Different conditions per client simultaneously

✅ **Advanced Plots:**
- bytes_per_report_vs_interval.png (efficiency analysis)
- duplicate_rate_vs_loss.png (protocol validation)
- Auto-generated on server shutdown

✅ **Simplified Architecture:**
- Single CSV file (all data)
- Single PCAP file (all packets)
- Analysis in server (automatic)
- Orchestration in test_runner (simple)

✅ **Complete Automation:**
- Start → Run → Stop → Analyze → Plot
- Zero manual steps
- Professional visualizations

---

## 🚀 You're All Set!

Run this to test everything:
```bash
python test_runner.py --duration 30
```

Check `output/plots/` for all 5 plots! 🎨


