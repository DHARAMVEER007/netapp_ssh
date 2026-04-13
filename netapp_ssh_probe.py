#!/usr/bin/env python3
"""
NetApp ONTAP SSH Discovery Probe - Python Version
This probe collects comprehensive information from NetApp storage systems
Simulates the shell script probe for testing
"""
import paramiko
import sys
from datetime import datetime
import time

def run_netapp_probe(host='localhost', port=22, username='admin', password='admin'):
    """Run the complete NetApp SSH discovery probe"""
    
    # Commands to run with their section markers
    probe_commands = [
        ('system_info', 'uname -a'),
        ('version_info', 'version'),
        ('cluster_info', 'cluster show'),
        ('node_info', 'system node show'),
        ('network_interface_info', 'network interface show'),
        ('network_port_info', 'network port show'),
        ('storage_disk_info', 'storage disk show'),
        ('storage_aggregate_info', 'storage aggregate show'),
        ('volume_info', 'volume show'),
        ('volume_snapshot_info', 'volume snapshot show'),
        ('volume_qtree_info', 'volume qtree show'),
        ('volume_efficiency_info', 'volume efficiency show'),
        ('lun_info', 'lun show'),
        ('vserver_cifs_share_info', 'vserver cifs share show'),
        ('vserver_info', 'vserver show'),
    ]
    
    print("="*80)
    print("NetApp ONTAP SSH Discovery Probe")
    print("="*80)
    print(f"Target: {host}:{port}")
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80)
    print()
    
    # Output format directive
    print("FORMAT NetApp")
    print()
    
    # Initialize timestamp for output file simulation
    now = datetime.now().strftime("%m-%d-%H%M%S")
    output_file = f"/tmp/netapp_ssh_probe.{now}.log"
    
    print(f"Output file: {output_file}")
    print(" ")
    print()
    
    all_output = []
    all_output.append(" ")
    
    try:
        success_count = 0
        
        for section_name, command in probe_commands:
            print(f"[INFO] Running section: {section_name}")
            print(f"[INFO] Command: {command}")
            
            try:
                # Create new SSH connection for each command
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
                
                # Execute command
                stdin, stdout, stderr = client.exec_command(command)
                output = stdout.read().decode('utf-8')
                error = stderr.read().decode('utf-8')
                
                client.close()
                
                # Format output with section markers
                all_output.append(f"--- START {section_name} ---")
                all_output.append(f"NetApp.Command=> {command}")
                
                if output:
                    all_output.append(output.strip())
                    print(f"[OK] {section_name} completed successfully")
                    success_count += 1
                elif error:
                    all_output.append(f"ERROR: {error}")
                    print(f"[ERROR] {section_name} failed: {error}")
                else:
                    all_output.append("No output")
                    print(f"[WARNING] {section_name} returned no output")
                
                all_output.append(f"--- END {section_name} ---")
                all_output.append("")
                
            except Exception as e:
                print(f"[ERROR] Failed to execute {section_name}: {e}")
                all_output.append(f"--- START {section_name} ---")
                all_output.append(f"NetApp.Command=> {command}")
                all_output.append(f"ERROR: {str(e)}")
                all_output.append(f"--- END {section_name} ---")
                all_output.append("")
            
            # Small delay between commands
            time.sleep(0.1)
        
        print()
        print("="*80)
        print("PROBE EXECUTION SUMMARY")
        print("="*80)
        print(f"Total sections: {len(probe_commands)}")
        print(f"Successful: {success_count}")
        print(f"Failed: {len(probe_commands) - success_count}")
        print("="*80)
        print()
        
        # Output the complete probe result
        print("THE OUTPUT BEGINS:")
        print("\n".join(all_output))
        print("THE END OF OUTPUT")
        print()
        
        print(f"[INFO] Output would be saved to: {output_file}")
        print(f"[INFO] Output would be cleaned up: rm -rf {output_file}")
        
        return 0 if success_count == len(probe_commands) else 1
        
    except KeyboardInterrupt:
        print("\n[INFO] Probe interrupted by user")
        return 1
    except Exception as e:
        print(f"[ERROR] Probe execution failed: {e}")
        return 1

if __name__ == "__main__":
    print()
    print("*" * 80)
    print("NetApp ONTAP SSH Discovery Probe Simulator")
    print("Simulates the shell script probe for testing NetApp SSH emulator")
    print("*" * 80)
    print()
    
    exit_code = run_netapp_probe()
    
    print()
    print("*" * 80)
    if exit_code == 0:
        print("PROBE COMPLETED SUCCESSFULLY")
    else:
        print("PROBE COMPLETED WITH ERRORS")
    print("*" * 80)
    
    sys.exit(exit_code)

