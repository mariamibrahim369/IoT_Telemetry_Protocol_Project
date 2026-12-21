# Network Setup Guide: Server & Client on Different Machines

## 🌐 Running Server and Client Across Network

This guide shows how to run the server on one machine and connect clients from other laptops on the same network.

---

## 📋 **Step-by-Step Instructions**

### **Step 1: Find Your Server's IP Address**

#### **On Windows:**
```powershell
# Method 1: PowerShell
ipconfig

# Look for "IPv4 Address" under your active network adapter
# Example: 192.168.1.100

# Method 2: Quick command
ipconfig | findstr IPv4
```

#### **On Linux/Mac:**
```bash
# Method 1: ifconfig
ifconfig

# Method 2: ip command (Linux)
ip addr show

# Method 3: hostname (simpler)
hostname -I  # Linux
ipconfig getifaddr en0  # Mac (WiFi)
ipconfig getifaddr en1  # Mac (Ethernet)

# Look for your local network IP (usually 192.168.x.x or 10.x.x.x)
```

#### **Common IP Ranges:**
- `192.168.1.x` - Most home routers
- `192.168.0.x` - Some routers
- `10.0.0.x` - Corporate networks
- `172.16.x.x` - Some networks

---

### **Step 2: Start Server on Your Machine**

#### **Option A: Bind to All Interfaces (Recommended)**
```bash
# Server will accept connections from any network interface
python server.py --host 0.0.0.0 --port 8888 --session network_test
```

**Why `0.0.0.0`?**
- `localhost` or `127.0.0.1` → Only accepts local connections
- `0.0.0.0` → Accepts connections from any network interface (LAN, WiFi, etc.)

#### **Option B: Bind to Specific Interface**
```bash
# If you know your IP address
python server.py --host 192.168.1.100 --port 8888 --session network_test
```

#### **Verify Server is Running:**
```bash
# You should see:
======================================================================
TELEMETRY SERVER STARTED
======================================================================
Host: 0.0.0.0:8888
Session: network_test
CSV: output/network_test.csv
PCAP: output/network_test.pcap
======================================================================
Waiting for incoming packets...
```

---

### **Step 3: Configure Firewall (IMPORTANT!)**

#### **Windows Firewall:**

**Method 1: Allow Python through Firewall**
```powershell
# Run PowerShell as Administrator
New-NetFirewallRule -DisplayName "Python Server" -Direction Inbound -LocalPort 8888 -Protocol UDP -Action Allow
```

**Method 2: Windows Defender Firewall GUI**
1. Open "Windows Defender Firewall"
2. Click "Advanced settings"
3. Click "Inbound Rules" → "New Rule"
4. Select "Port" → Next
5. Select "UDP" → Specific local ports: `8888` → Next
6. Select "Allow the connection" → Next
7. Check all profiles → Next
8. Name: "Python Telemetry Server" → Finish

#### **Linux Firewall (ufw):**
```bash
# Allow UDP port 8888
sudo ufw allow 8888/udp

# Check status
sudo ufw status
```

#### **Linux Firewall (iptables):**
```bash
# Allow UDP port 8888
sudo iptables -A INPUT -p udp --dport 8888 -j ACCEPT

# Save rules (varies by distro)
sudo iptables-save
```

#### **Mac Firewall:**
1. System Preferences → Security & Privacy → Firewall
2. Click "Firewall Options"
3. Add Python or allow incoming connections for Python

---

### **Step 4: Connect Client from Another Laptop**

#### **On the Other Laptop:**

1. **Find the Server's IP Address** (from Step 1)
   - Example: `192.168.1.100`

2. **Test Connectivity** (Optional but Recommended):
   ```bash
   # On Windows
   ping 192.168.1.100
   
   # On Linux/Mac
   ping 192.168.1.100
   ```

3. **Run Client:**
   ```bash
   python client.py \
       --device-id 5001 \
       --host 192.168.1.100 \
       --port 8888 \
       --interval 1 \
       --duration 60 \
       --no-batching
   ```

   **Replace `192.168.1.100` with your server's actual IP!**

#### **Client Output:**
```
✓ Initialized sensor client: device_id=5001, server=192.168.1.100:8888
  Simulation method: application-level (Python)
Starting client: interval=1s, duration=60s, batching=False, batch_size=8
✓ Sent seq=0, readings=1, size=26B
✓ Sent seq=1, readings=1, size=26B
...
```

#### **Server Output (on your machine):**
```
Received packet from ('192.168.1.105', 54321)  # Client's IP and port
Device 5001: seq=0, readings=1, size=26B
Received packet from ('192.168.1.105', 54321)
Device 5001: seq=1, readings=1, size=26B
...
```

---

## 🔍 **Troubleshooting**

### **Problem: Client Can't Connect**

#### **Check 1: Server IP Address**
```bash
# On server machine, verify IP
ipconfig  # Windows
ifconfig  # Linux/Mac

# Make sure client uses the correct IP
```

#### **Check 2: Server is Listening**
```bash
# On server machine
netstat -an | findstr 8888  # Windows
netstat -an | grep 8888      # Linux/Mac

# Should show: UDP    0.0.0.0:8888
```

#### **Check 3: Firewall**
```bash
# Temporarily disable firewall to test
# If it works, firewall is blocking - configure it properly
```

#### **Check 4: Network Connectivity**
```bash
# From client laptop, ping server
ping 192.168.1.100

# If ping fails, network issue (not Python)
```

#### **Check 5: Port Already in Use**
```bash
# If you see "Address already in use"
# Another process is using port 8888
# Solution: Use different port
python server.py --host 0.0.0.0 --port 9999
python client.py --host 192.168.1.100 --port 9999
```

---

### **Problem: Connection Works But No Data**

#### **Check Server Logs:**
- Server should show "Received packet from..."
- If not, check firewall rules

#### **Check Client Logs:**
- Client should show "✓ Sent seq=..."
- If not, check network connectivity

---

## 📊 **Complete Example**

### **Setup:**

**Machine 1 (Server):**
- IP: `192.168.1.100`
- OS: Windows
- Running: Server

**Machine 2 (Client):**
- IP: `192.168.1.105`
- OS: Linux
- Running: Client

---

### **Step-by-Step:**

#### **1. On Machine 1 (Server):**
```bash
# Find IP address
ipconfig
# Result: IPv4 Address: 192.168.1.100

# Configure firewall (PowerShell as Admin)
New-NetFirewallRule -DisplayName "Python Server" -Direction Inbound -LocalPort 8888 -Protocol UDP -Action Allow

# Start server
python server.py --host 0.0.0.0 --port 8888 --session network_test
```

**Output:**
```
======================================================================
TELEMETRY SERVER STARTED
======================================================================
Host: 0.0.0.0:8888
Session: network_test
======================================================================
Waiting for incoming packets...
```

#### **2. On Machine 2 (Client):**
```bash
# Test connectivity
ping 192.168.1.100
# Should get replies

# Start client
python client.py \
    --device-id 5001 \
    --host 192.168.1.100 \
    --port 8888 \
    --interval 1 \
    --duration 60 \
    --no-batching
```

**Output:**
```
✓ Initialized sensor client: device_id=5001, server=192.168.1.100:8888
Starting client: interval=1s, duration=60s, batching=False, batch_size=8
✓ Sent seq=0, readings=1, size=26B
✓ Sent seq=1, readings=1, size=26B
...
```

#### **3. Verify on Server:**
```
Received packet from ('192.168.1.105', 54321)
Device 5001: seq=0, readings=1, size=26B
Received packet from ('192.168.1.105', 54321)
Device 5001: seq=1, readings=1, size=26B
...
```

---

## 🎯 **Quick Reference Commands**

### **Server (Your Machine):**
```bash
# Find your IP
ipconfig | findstr IPv4  # Windows
hostname -I              # Linux

# Start server (replace with your IP or use 0.0.0.0)
python server.py --host 0.0.0.0 --port 8888 --session network_test
```

### **Client (Other Laptop):**
```bash
# Replace SERVER_IP with actual server IP
python client.py \
    --device-id 5001 \
    --host SERVER_IP \
    --port 8888 \
    --interval 1 \
    --duration 60
```

---

## 🔐 **Security Notes**

### **For Testing (Local Network):**
- `0.0.0.0` is fine for local network testing
- Firewall should allow UDP port 8888

### **For Production:**
- Consider binding to specific interface instead of `0.0.0.0`
- Use firewall rules to restrict access
- Consider authentication/encryption for sensitive data

---

## 📱 **Multiple Clients from Different Machines**

You can run multiple clients from different laptops:

```bash
# Laptop 1
python client.py --device-id 5001 --host 192.168.1.100 --port 8888

# Laptop 2
python client.py --device-id 5002 --host 192.168.1.100 --port 8888

# Laptop 3
python client.py --device-id 5003 --host 192.168.1.100 --port 8888
```

All will connect to the same server!

---

## ✅ **Checklist**

Before connecting:
- [ ] Server IP address identified
- [ ] Server started with `--host 0.0.0.0` (or specific IP)
- [ ] Firewall configured to allow UDP port 8888
- [ ] Client has correct server IP address
- [ ] Client has correct port (8888)
- [ ] Both machines on same network
- [ ] Ping test successful

---

## 🐛 **Common Issues**

### **"Connection refused" or "No route to host"**
- **Cause:** Firewall blocking or wrong IP
- **Fix:** Check firewall, verify IP address

### **"Address already in use"**
- **Cause:** Port 8888 already in use
- **Fix:** Use different port or kill existing process

### **Client sends but server doesn't receive**
- **Cause:** Firewall blocking incoming UDP
- **Fix:** Configure firewall to allow UDP port 8888

### **"Name or service not known"**
- **Cause:** Invalid hostname/IP
- **Fix:** Use IP address instead of hostname

---

## 🎓 **Summary**

1. **Find server IP:** `ipconfig` (Windows) or `hostname -I` (Linux)
2. **Start server:** `python server.py --host 0.0.0.0 --port 8888`
3. **Configure firewall:** Allow UDP port 8888
4. **Start client:** `python client.py --host SERVER_IP --port 8888`

That's it! The client will connect and start sending data. 🚀


