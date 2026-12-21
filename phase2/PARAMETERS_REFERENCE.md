# Parameters Reference Guide

## 📋 Complete Default Values & Behavior

---

## 🖥️ **SERVER Parameters**

### **Command:**
```bash
python server.py [--host HOST] [--port PORT] [--session SESSION_NAME]
```

### **Default Values:**

| Parameter | Default | Type | Description |
|-----------|---------|------|-------------|
| `--host` | `localhost` | string | Server hostname/IP to bind to |
| `--port` | `8888` | int | UDP port to listen on |
| `--session` | `telemetry_session` | string | Session name (used for output files) |

### **Examples:**

```bash
# Use all defaults
python server.py
# → Listens on localhost:8888
# → Creates: output/telemetry_session.csv, output/telemetry_session.pcap

# Custom host and port
python server.py --host 0.0.0.0 --port 9999
# → Listens on 0.0.0.0:9999 (all interfaces)
# → Creates: output/telemetry_session.csv

# Custom session name
python server.py --session my_test_run
# → Listens on localhost:8888
# → Creates: output/my_test_run.csv, output/my_test_run.pcap
```

---

## 📱 **CLIENT Parameters**

### **Command:**
```bash
python client.py [OPTIONS]
```

### **Default Values:**

| Parameter | Default | Type | Description |
|-----------|---------|------|-------------|
| `--device-id` | `1001` | int | Unique device identifier |
| `--host` | `localhost` | string | Server hostname/IP |
| `--port` | `8888` | int | Server port |
| `--interval` | `1` | int | Reporting interval (seconds) |
| `--duration` | `0` | int | Run duration (seconds, 0=forever) |
| `--batch-size` | `8` | int | Readings per packet (if batching enabled) |
| `--no-batching` | `False` | flag | Disable batching (1 reading/packet) |
| `--loss-rate` | `0.0` | float | Packet loss % (0-100) |
| `--jitter-ms` | `0` | int | Network jitter (milliseconds) |
| `--use-netem` | `False` | flag | Use Linux tc netem (kernel-level) |

### **Parameter Details:**

#### **`--device-id`**
- **Purpose:** Unique identifier for this client
- **Range:** Any integer (typically 1001-9999)
- **Example:** `--device-id 2001`

#### **`--host`**
- **Purpose:** Where to send packets
- **Default:** `localhost` (same machine)
- **Example:** `--host 192.168.1.100` (remote server)

#### **`--port`**
- **Purpose:** Server UDP port
- **Must match:** Server's `--port` value
- **Example:** `--port 9999`

#### **`--interval`**
- **Purpose:** Time between packet sends
- **Unit:** Seconds
- **Examples:**
  - `--interval 1` → Send every 1 second
  - `--interval 30` → Send every 30 seconds

#### **`--duration`**
- **Purpose:** How long to run
- **Unit:** Seconds
- **Special:** `0` = run forever (until Ctrl+C)
- **Examples:**
  - `--duration 60` → Run for 60 seconds
  - `--duration 0` → Run indefinitely

#### **`--batch-size`**
- **Purpose:** Number of sensor readings per packet
- **Only used if:** Batching is enabled (default)
- **Range:** 1-255 (practical limit)
- **Examples:**
  - `--batch-size 8` → 8 readings per packet
  - `--batch-size 16` → 16 readings per packet

#### **`--no-batching`**
- **Purpose:** Disable batching (send 1 reading per packet)
- **Effect:** `--batch-size` is ignored
- **Use when:** You want individual readings, not batched

#### **`--loss-rate`**
- **Purpose:** Simulate packet loss
- **Unit:** Percentage (0-100)
- **Example:** `--loss-rate 5.0` → 5% of packets dropped

#### **`--jitter-ms`**
- **Purpose:** Simulate network jitter (random delay)
- **Unit:** Milliseconds
- **Example:** `--jitter-ms 50` → Random delay 0-50ms per packet

#### **`--use-netem`**
- **Purpose:** Use Linux kernel-level simulation (more realistic)
- **Platform:** Linux only
- **Requires:** sudo privileges
- **Fallback:** Automatically uses app-level on Windows/Mac

---

### **Client Examples:**

#### **Minimal (All Defaults):**
```bash
python client.py
# → Device 1001, localhost:8888, interval=1s, duration=forever
# → Batching enabled (8 readings/packet)
# → No network simulation
```

#### **Basic Custom:**
```bash
python client.py --device-id 2001 --interval 5 --duration 60
# → Device 2001, sends every 5 seconds, runs for 60 seconds
```

#### **No Batching:**
```bash
python client.py --device-id 2002 --interval 1 --duration 30 --no-batching
# → 1 reading per packet (no batching)
```

#### **With Network Simulation:**
```bash
python client.py --device-id 2003 --interval 1 --duration 60 \
    --loss-rate 10.0 --jitter-ms 50
# → 10% packet loss, 0-50ms jitter
```

#### **Kernel-Level Simulation (Linux):**
```bash
python client.py --device-id 2004 --interval 1 --duration 60 \
    --loss-rate 5.0 --use-netem
# → Uses tc netem for realistic simulation
```

---

## 📁 **CSV File Behavior**

### **Important: CSV Files are OVERWRITTEN on Each Run**

#### **How It Works:**

1. **Server Startup:**
   ```python
   # Line 56 in server.py
   with open(self.csv_filename, 'w', newline='') as f:  # 'w' = OVERWRITE
       writer.writerow([...])  # Write headers
   ```
   - Opens file in **write mode** (`'w'`)
   - **Overwrites** any existing file
   - Writes CSV headers

2. **During Runtime:**
   ```python
   # Line 121 in server.py
   with open(self.csv_filename, 'a', newline='') as f:  # 'a' = APPEND
       writer.writerow([...])  # Append data rows
   ```
   - Opens file in **append mode** (`'a'`)
   - **Appends** new data rows
   - Preserves existing data in the same session

3. **Next Server Run:**
   - **Overwrites** the entire file again
   - Starts fresh with new headers

### **File Naming:**

| Session Name | CSV File | PCAP File |
|--------------|----------|-----------|
| `telemetry_session` (default) | `output/telemetry_session.csv` | `output/telemetry_session.pcap` |
| `my_test` | `output/my_test.csv` | `output/my_test.pcap` |
| `test_session` | `output/test_session.csv` | `output/test_session.pcap` |

### **Example Timeline:**

```bash
# Run 1
python server.py --session test1
# → Creates: output/test1.csv (empty, just headers)
# → Client sends data → Appends to test1.csv

# Run 2 (same session name)
python server.py --session test1
# → OVERWRITES output/test1.csv (old data lost!)
# → Creates fresh file with headers
# → Client sends data → Appends to test1.csv

# Run 3 (different session name)
python server.py --session test2
# → Creates: output/test2.csv (test1.csv is preserved)
# → Both files exist: test1.csv and test2.csv
```

### **⚠️ Important Notes:**

1. **Each server run = New CSV file** (overwrites if same session name)
2. **To preserve data:** Use different `--session` names
3. **During a run:** Data is appended (not overwritten)
4. **PCAP files:** Also overwritten (same behavior)

### **How to Preserve Multiple Runs:**

#### **Option 1: Different Session Names**
```bash
python server.py --session run_2024_01_15_10_00
python server.py --session run_2024_01_15_11_00
python server.py --session run_2024_01_15_12_00
# → Creates 3 separate CSV files
```

#### **Option 2: Timestamp in Session Name**
```bash
python server.py --session test_$(date +%Y%m%d_%H%M%S)
# → Creates: output/test_20241212_143022.csv
```

#### **Option 3: Manual Backup**
```bash
# Before new run
cp output/test_session.csv output/test_session_backup.csv

# Run server
python server.py --session test_session
# → New data in test_session.csv
# → Old data preserved in test_session_backup.csv
```

---

## 🔄 **Complete Default Behavior Summary**

### **Server:**
- **Host:** `localhost`
- **Port:** `8888`
- **Session:** `telemetry_session`
- **CSV:** `output/telemetry_session.csv` (overwritten each run)
- **PCAP:** `output/telemetry_session.pcap` (overwritten each run)

### **Client:**
- **Device ID:** `1001`
- **Host:** `localhost`
- **Port:** `8888`
- **Interval:** `1` second
- **Duration:** `0` (forever)
- **Batching:** Enabled (8 readings/packet)
- **Loss Rate:** `0.0%` (no loss)
- **Jitter:** `0ms` (no jitter)
- **netem:** Disabled (app-level simulation)

---

## 📊 **Quick Reference Table**

### **Server Defaults:**
```
python server.py
= python server.py --host localhost --port 8888 --session telemetry_session
```

### **Client Defaults:**
```
python client.py
= python client.py --device-id 1001 --host localhost --port 8888 \
    --interval 1 --duration 0 --batch-size 8 --loss-rate 0.0 --jitter-ms 0
```

---

## 🎯 **Common Use Cases**

### **Quick Test (All Defaults):**
```bash
# Terminal 1
python server.py

# Terminal 2
python client.py
# → Runs forever, sends every 1 second
```

### **60-Second Test:**
```bash
# Terminal 1
python server.py --session quick_test

# Terminal 2
python client.py --device-id 2001 --duration 60 --no-batching
```

### **Multiple Clients:**
```bash
# Terminal 1
python server.py --session multi_client

# Terminal 2
python client.py --device-id 3001 --interval 1 --duration 60 &
python client.py --device-id 3002 --interval 5 --duration 60 &
python client.py --device-id 3003 --interval 30 --duration 60 --batch-size 16 &
```

### **Network Simulation Test:**
```bash
# Terminal 1
python server.py --session network_test

# Terminal 2
python client.py --device-id 4001 --interval 1 --duration 60 \
    --loss-rate 10.0 --jitter-ms 50 --no-batching
```

---

## ✅ **Summary**

- **Server CSV:** **OVERWRITTEN** on each new run (same session name)
- **Server PCAP:** **OVERWRITTEN** on each new run (same session name)
- **During run:** Data is **APPENDED** to CSV
- **To preserve:** Use different `--session` names for each run
- **All defaults:** Work out of the box for quick testing


