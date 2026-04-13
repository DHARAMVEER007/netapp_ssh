#!/usr/bin/env python3
"""
Test client for NetApp SSH Emulator
"""
import paramiko
import sys

def test_ssh_connection(host='localhost', port=22, username='admin', password='admin'):
    """Test SSH connection and run some commands"""
    
    print(f"Connecting to {host}:{port}...")
    
    try:
        # Create SSH client
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        
        # Connect
        client.connect(
            hostname=host,
            port=port,
            username=username,
            password=password,
            look_for_keys=False,
            allow_agent=False,
            timeout=10
        )
        
        print("[OK] Connection successful!\n")
        
        # Test commands
        commands = [
            'version',
            'cluster show',
            'system node show',
            'network interface show',
            'storage disk show',
            'volume show',
            'vserver show'
        ]
        
        for cmd in commands:
            print(f"{'='*60}")
            print(f"Command: {cmd}")
            print(f"{'='*60}")
            
            stdin, stdout, stderr = client.exec_command(cmd)
            output = stdout.read().decode('utf-8')
            error = stderr.read().decode('utf-8')
            
            if output:
                print(output)
            if error:
                print(f"ERROR: {error}", file=sys.stderr)
            
            print()
        
        # Close connection
        client.close()
        print("[OK] All tests completed successfully!")
        
    except paramiko.ssh_exception.NoValidConnectionsError:
        print("[ERROR] Could not connect to server")
        print("  Make sure the server is running on port 22")
        sys.exit(1)
    except paramiko.ssh_exception.SSHException as e:
        print(f"[ERROR] SSH Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"[ERROR] {e}")
        sys.exit(1)

def test_interactive_shell(host='localhost', port=22, username='admin', password='admin'):
    """Test interactive shell mode"""
    
    print(f"\nTesting interactive shell mode...")
    print(f"Connecting to {host}:{port}...")
    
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
        
        # Invoke shell
        channel = client.invoke_shell()
        
        # Read welcome message
        import time
        time.sleep(1)
        if channel.recv_ready():
            welcome = channel.recv(4096).decode('utf-8')
            print("\nWelcome message:")
            print(welcome)
        
        # Send a command
        channel.send('version\n')
        time.sleep(0.5)
        
        if channel.recv_ready():
            response = channel.recv(4096).decode('utf-8')
            print("\nResponse to 'version' command:")
            print(response)
        
        # Close
        channel.send('exit\n')
        time.sleep(0.5)
        
        client.close()
        print("\n[OK] Interactive shell test completed!")
        
    except Exception as e:
        print(f"[ERROR] Interactive shell error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    print("="*60)
    print("NetApp SSH Emulator - Test Client")
    print("="*60)
    print()
    
    # Test exec commands
    test_ssh_connection()
    
    # Test interactive shell
    test_interactive_shell()
    
    print("\n" + "="*60)
    print("All tests passed!")
    print("="*60)

