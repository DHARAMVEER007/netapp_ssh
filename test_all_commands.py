#!/usr/bin/env python3
"""
Comprehensive test for all NetApp SSH commands
"""
import paramiko
import sys

def test_all_commands(host='localhost', port=22, username='admin', password='admin'):
    """Test all 13 NetApp commands"""
    
    # All commands to test
    commands = [
        ('0. System Information - uname -a', 'uname -a'),
        ('1. Storage Server / Cluster Info - version', 'version'),
        ('1. Storage Server / Cluster Info - cluster show', 'cluster show'),
        ('2. Node Information', 'system node show'),
        ('3. Network Interfaces (LIFs)', 'network interface show'),
        ('4. Physical Ports', 'network port show'),
        ('5. Disk Information', 'storage disk show'),
        ('6. Aggregate Information', 'storage aggregate show'),
        ('7. Volume Information', 'volume show'),
        ('8. LUN Information', 'lun show'),
        ('9. Fileshare Information', 'vserver cifs share show'),
        ('10. Snapshot Information', 'volume snapshot show'),
        ('11. Qtree Information', 'volume qtree show'),
        ('12. Storage Efficiency', 'volume efficiency show'),
        ('13. VServer (SVM) Information', 'vserver show'),
    ]
    
    print("=" * 70)
    print("NetApp SSH Emulator - Complete Command Test")
    print("=" * 70)
    print(f"Testing {len(commands)} commands on {host}:{port}")
    print("=" * 70)
    print()
    
    try:
        # Create SSH client
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        
        # Connect
        print(f"Connecting to {host}:{port}...")
        client.connect(
            hostname=host,
            port=port,
            username=username,
            password=password,
            look_for_keys=False,
            allow_agent=False,
            timeout=10
        )
        print("[OK] Connection successful!")
        print()
        
        success_count = 0
        fail_count = 0
        
        # Close initial connection
        client.close()
        
        # Test each command (reconnect for each)
        for idx, (description, cmd) in enumerate(commands, 1):
            print("=" * 70)
            print(f"{description}")
            print(f"Command: {cmd}")
            print("-" * 70)
            
            try:
                # Reconnect for each command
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
                
                stdin, stdout, stderr = client.exec_command(cmd)
                output = stdout.read().decode('utf-8').strip()
                error = stderr.read().decode('utf-8').strip()
                
                client.close()
                
                if output:
                    print(output)
                    success_count += 1
                    print()
                    print(f"[OK] Command {idx} successful")
                elif error:
                    print(f"[ERROR] {error}")
                    fail_count += 1
                else:
                    print("[WARNING] No output received")
                    fail_count += 1
                    
            except Exception as e:
                print(f"[ERROR] Failed to execute: {e}")
                fail_count += 1
            
            print()
        
        # Summary
        print("=" * 70)
        print("TEST SUMMARY")
        print("=" * 70)
        print(f"Total Commands:     {len(commands)}")
        print(f"Successful:         {success_count}")
        print(f"Failed:             {fail_count}")
        print(f"Success Rate:       {(success_count/len(commands)*100):.1f}%")
        print("=" * 70)
        
        if fail_count == 0:
            print("\n[SUCCESS] All commands executed successfully!")
            return 0
        else:
            print(f"\n[WARNING] {fail_count} command(s) failed")
            return 1
        
    except paramiko.ssh_exception.NoValidConnectionsError:
        print("[ERROR] Could not connect to server")
        print(f"  Make sure the server is running on port {port}")
        return 1
    except paramiko.ssh_exception.SSHException as e:
        print(f"[ERROR] SSH Error: {e}")
        return 1
    except Exception as e:
        print(f"[ERROR] {e}")
        return 1

if __name__ == "__main__":
    sys.exit(test_all_commands())

