#!/usr/bin/env python3
"""
Remote NetApp SSH Scanner
Run this from ANY laptop to scan the NetApp SSH emulator
"""
import paramiko
import sys
from datetime import datetime

def scan_netapp_remote(host, port=22, username='admin', password='admin'):
    """
    Scan remote NetApp SSH emulator
    
    Args:
        host: IP address or hostname of the NetApp emulator
        port: SSH port (default: 22)
        username: SSH username (default: admin)
        password: SSH password (default: admin)
    """
    
    # All NetApp discovery commands
    probe_commands = [
        ('System Info', 'uname -a'),
        ('Version Info', 'version'),
        ('Cluster Info', 'cluster show'),
        ('Node Info', 'system node show'),
        ('Network Interfaces', 'network interface show'),
        ('Network Ports', 'network port show'),
        ('Storage Disks', 'storage disk show'),
        ('Storage Aggregates', 'storage aggregate show'),
        ('Volumes', 'volume show'),
        ('Volume Snapshots', 'volume snapshot show'),
        ('Volume Qtrees', 'volume qtree show'),
        ('Volume Efficiency', 'volume efficiency show'),
        ('LUNs', 'lun show'),
        ('CIFS Shares', 'vserver cifs share show'),
        ('VServers', 'vserver show'),
    ]
    
    print("="*80)
    print("NetApp SSH Remote Scanner")
    print("="*80)
    print(f"Target Host: {host}:{port}")
    print(f"Username: {username}")
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80)
    print()
    
    # Test connection first
    print(f"[1/2] Testing connection to {host}:{port}...")
    try:
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        client.connect(
            hostname=host,
            port=port,
            username=username,
            password=password,
            look_for_keys=False,
            allow_agent=False,
            timeout=10
        )
        client.close()
        print(f"[OK] Connection successful!")
        print()
    except Exception as e:
        print(f"[ERROR] Cannot connect to {host}:{port}")
        print(f"Error: {e}")
        print()
        print("Troubleshooting:")
        print("  1. Is the NetApp SSH emulator running on the target machine?")
        print("  2. Is port 22 open in the firewall?")
        print("  3. Can you ping the target host?")
        print(f"     Try: ping {host}")
        return 1
    
    # Run all commands
    print(f"[2/2] Scanning NetApp device...")
    print()
    
    success_count = 0
    results = []
    
    for section_name, command in probe_commands:
        try:
            client = paramiko.SSHClient()
            client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            client.connect(
                hostname=host,
                port=port,
                username=username,
                password=password,
                look_for_keys=False,
                allow_agent=False,
                timeout=10
            )
            
            stdin, stdout, stderr = client.exec_command(command)
            output = stdout.read().decode('utf-8').strip()
            error = stderr.read().decode('utf-8').strip()
            
            client.close()
            
            if output:
                results.append(f"\n{'='*80}")
                results.append(f"{section_name}")
                results.append(f"Command: {command}")
                results.append(f"{'-'*80}")
                results.append(output)
                results.append(f"{'='*80}")
                print(f"  [OK] {section_name}")
                success_count += 1
            elif error:
                print(f"  [ERROR] {section_name}: {error}")
            else:
                print(f"  [WARNING] {section_name}: No output")
                
        except Exception as e:
            print(f"  [ERROR] {section_name}: {e}")
    
    # Summary
    print()
    print("="*80)
    print("SCAN SUMMARY")
    print("="*80)
    print(f"Target: {host}:{port}")
    print(f"Total Commands: {len(probe_commands)}")
    print(f"Successful: {success_count}")
    print(f"Failed: {len(probe_commands) - success_count}")
    print(f"Success Rate: {(success_count/len(probe_commands)*100):.1f}%")
    print("="*80)
    print()
    
    # Display results
    if results:
        print("\n" + "\n".join(results))
        print()
    
    if success_count == len(probe_commands):
        print("[SUCCESS] All NetApp commands executed successfully!")
        return 0
    else:
        print(f"[WARNING] {len(probe_commands) - success_count} command(s) failed")
        return 1

if __name__ == "__main__":
    print()
    print("*" * 80)
    print("NetApp SSH Remote Scanner")
    print("Scan NetApp SSH emulator from ANY laptop on the network")
    print("*" * 80)
    print()
    
    # Get target host from command line or use default
    if len(sys.argv) > 1:
        target_host = sys.argv[1]
    else:
        print("Usage: python scan_remote_netapp.py <target_ip>")
        print()
        print("Example:")
        print("  python scan_remote_netapp.py 192.168.56.1")
        print("  python scan_remote_netapp.py 10.0.0.50")
        print()
        sys.exit(1)
    
    # Optional: port as second argument
    target_port = 22
    if len(sys.argv) > 2:
        target_port = int(sys.argv[2])
    
    exit_code = scan_netapp_remote(target_host, target_port)
    
    print()
    print("*" * 80)
    if exit_code == 0:
        print("SCAN COMPLETED SUCCESSFULLY")
    else:
        print("SCAN COMPLETED WITH ERRORS")
    print("*" * 80)
    print()
    
    sys.exit(exit_code)

