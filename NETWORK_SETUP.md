# NetApp SSH Emulator - Network Setup Guide

## 🌐 Scanning from Other Laptops

### Your Server Details:
- **IP Address:** `192.168.56.1`
- **Port:** `22`
- **Username:** `admin` (any username works)
- **Password:** `admin` (any password works)

---

## 📋 Setup Steps

### **On the SERVER Machine (where netapp.py runs):**

#### Step 1: Add Firewall Rule (Run as Administrator)
```powershell
New-NetFirewallRule -DisplayName "NetApp SSH Emulator" -Direction Inbound -LocalPort 22 -Protocol TCP -Action Allow
```

#### Step 2: Verify Server is Running
```powershell
netstat -an | Select-String ":22"
```
You should see: `TCP    0.0.0.0:22    ...    LISTENING`

#### Step 3: Test Locally First
```powershell
python scan_remote_netapp.py 192.168.56.1
```

---

### **On OTHER Laptops (scanning machines):**

#### Step 1: Install Python and Paramiko
```powershell
pip install paramiko
```

#### Step 2: Copy the Scanner Script
Copy `scan_remote_netapp.py` to the other laptop

#### Step 3: Run the Scanner
```powershell
python scan_remote_netapp.py 192.168.56.1
```

Or using SSH directly:
```powershell
ssh admin@192.168.56.1 "version"
ssh admin@192.168.56.1 "cluster show"
ssh admin@192.168.56.1 "volume show"
```

---

## 🔧 Troubleshooting

### Can't Connect from Other Laptop?

1. **Test Network Connectivity:**
   ```powershell
   ping 192.168.56.1
   ```

2. **Test Port 22 is Open:**
   ```powershell
   Test-NetConnection -ComputerName 192.168.56.1 -Port 22
   ```

3. **Check Firewall on Server:**
   ```powershell
   Get-NetFirewallRule -DisplayName "NetApp SSH Emulator"
   ```

4. **Verify Server is Running:**
   - On server machine, check: `netstat -an | Select-String ":22"`

5. **Try Different Network:**
   - Make sure both laptops are on the same network
   - Check if corporate firewall is blocking port 22

---

## 📝 Quick Test Commands

### From Any Laptop on Network:

```powershell
# Full scan (all 14 commands)
python scan_remote_netapp.py 192.168.56.1

# Quick SSH tests
ssh admin@192.168.56.1 "version"
ssh admin@192.168.56.1 "cluster show"
ssh admin@192.168.56.1 "system node show"
```

---

## 🌍 Using Different IP Address

If your server has a different IP (like 10.x.x.x or 172.x.x.x):

1. **Find your actual IP:**
   ```powershell
   ipconfig | Select-String "IPv4"
   ```

2. **Use that IP in the scanner:**
   ```powershell
   python scan_remote_netapp.py YOUR_ACTUAL_IP
   ```

---

## 🔒 Security Notes

- This emulator accepts ANY username/password (for testing only)
- Port 22 will be open on your machine
- Disable the firewall rule after testing:
  ```powershell
  Remove-NetFirewallRule -DisplayName "NetApp SSH Emulator"
  ```

---

## ✅ Verification Checklist

- [ ] NetApp SSH emulator running (`python netapp.py`)
- [ ] Firewall rule added for port 22
- [ ] Can ping server IP from other laptop
- [ ] Port 22 is accessible from other laptop
- [ ] Both machines on same network
- [ ] Paramiko installed on scanning laptop
- [ ] Scanner script copied to scanning laptop

---

## 📞 Quick Reference

| Item | Value |
|------|-------|
| Server IP | `192.168.56.1` |
| SSH Port | `22` |
| Username | `admin` (any) |
| Password | `admin` (any) |
| Server Script | `netapp.py` |
| Scanner Script | `scan_remote_netapp.py` |

---

## 🎯 Example Scan Output

```
Target Host: 192.168.56.1:22
Username: admin

[1/2] Testing connection to 192.168.56.1:22...
[OK] Connection successful!

[2/2] Scanning NetApp device...
  [OK] Version Info
  [OK] Cluster Info
  [OK] Node Info
  [OK] Network Interfaces
  ...
  
SCAN SUMMARY
Total Commands: 14
Successful: 14
Failed: 0
Success Rate: 100.0%

[SUCCESS] All NetApp commands executed successfully!
```

