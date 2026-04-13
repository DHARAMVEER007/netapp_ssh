import socket
import threading
import paramiko
import sys
import time
import logging
import re
from typing import Optional

# =========================
# Config
# =========================
SSH_HOST = "0.0.0.0"
SSH_PORT = 22                   # Standard SSH port 22
HOST_KEY_PATH = "host_netapp.key"   # Auto-generated if missing

# Configure logging
logging.basicConfig(
    level=logging.INFO, 
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

# Suppress paramiko's verbose logging
logging.getLogger("paramiko").setLevel(logging.WARNING)

# =========================
# Host key (generate if absent)
# =========================
def _load_or_create_host_key(path: str) -> paramiko.RSAKey:
    try:
        return paramiko.RSAKey(filename=path)
    except FileNotFoundError:
        logger.info(f"Generating new host key: {path}")
        key = paramiko.RSAKey.generate(2048)
        key.write_private_key_file(path)
        return key
    except Exception as e:
        logger.error(f"Error loading host key: {e}")
        key = paramiko.RSAKey.generate(2048)
        key.write_private_key_file(path)
        return key

HOST_KEY = _load_or_create_host_key(HOST_KEY_PATH)

# =========================
# Paramiko server interface
# =========================
class SSHHandler(paramiko.ServerInterface):
    def __init__(self):
        self.event = threading.Event()
        self.exec_command = None
        self.is_exec_request = False

    def check_auth_password(self, username, password):
        logger.debug(f"Password auth attempt: username={username}")
        return paramiko.AUTH_SUCCESSFUL

    def check_auth_none(self, username):
        logger.debug(f"No-auth attempt: username={username}")
        return paramiko.AUTH_SUCCESSFUL

    def get_allowed_auths(self, username):
        return "password,none"

    def check_channel_request(self, kind, chanid):
        logger.debug(f"Channel request: kind={kind}, chanid={chanid}")
        return paramiko.OPEN_SUCCEEDED if kind == "session" else paramiko.OPEN_FAILED_ADMINISTRATIVELY_PROHIBITED

    def check_channel_shell_request(self, channel):
        logger.debug("Shell request received")
        self.is_exec_request = False
        self.event.set()
        return True

    def check_channel_exec_request(self, channel, command):
        logger.info(f"Exec request: {command}")
        self.exec_command = command.decode('utf-8') if isinstance(command, bytes) else command
        self.is_exec_request = True
        self.event.set()
        return True

    def check_channel_pty_request(self, channel, term, width, height, pixelwidth, pixelheight, modes):
        logger.debug(f"PTY request: term={term}")
        return True

# =========================
# NetApp command responses
# =========================
def get_netapp_responses():
    """
    Return command-response mappings for NetApp storage system
    """
    return {
        # 0. System Information
        'uname -a': '''NetApp VIRIMA-NETAPP-CLUSTER 9.12.1P3 NetApp Release 9.12.1P3: Tue Mar 28 02:30:23 UTC 2023 x86_64''',
        'uname': '''NetApp''',
        'uname -s': '''NetApp''',
        'os=`uname -s`': '''NetApp''',
        
        # 1. Storage Server / Cluster Info
        'version': '''NetApp Release 9.12.1P3: Tue Mar 28 02:30:23 UTC 2023''',
        
        'cluster show': '''
Cluster Name: VIRIMA-NETAPP-CLUSTER
Cluster UUID: 8c1a6e64-2a45-11ee-b2f4-005056a23b9b
Cluster Serial Number: 7000123456
Cluster Location: Bangalore DC
Cluster Contact: storage-admin@virima.com''',

        # 2. Node Information
        'system node show': '''
Node            Health  Eligibility  Model     Serial Number  Uptime
--------------- ------- ------------ --------- -------------- -----------
node01          true    true          AFF-A400  7020123456     45 days
node02          true    true          AFF-A400  7020123457     45 days
2 entries were displayed.''',

        # 3. Network Interfaces (LIFs)
        'network interface show': '''
Logical Interface  Role         Status  Address         Home Node  Home Port
------------------ ------------ ------- --------------- ---------- ----------
cluster_mgmt       cluster-mgmt up      10.1.10.5       node01     e0c
data_nfs01         data         up      10.1.20.10      node01     e0d
data_nfs02         data         up      10.1.20.11      node02     e0d
intercluster01     intercluster up      10.1.30.5       node01     e0e
intercluster02     intercluster up      10.1.30.6       node02     e0e''',

        # 4. Physical Ports
        'network port show': '''
Node     Port  Link  Speed  MTU  Role        Health
-------- ----- ----- ------ ---- ----------- ------
node01   e0a   up    25Gb   9000 data        healthy
node01   e0b   up    25Gb   9000 data        healthy
node02   e0a   up    25Gb   9000 data        healthy
node02   e0b   up    25Gb   9000 data        healthy''',

        # 5. Disk Information
        'storage disk show': '''
Disk      Size   Type   RPM   Owner  Container Type
---------- ------ ------ ----- ------ ----------------
0a.01.0    894GB  SSD    N/A   node01 aggregate aggr_data01
0a.02.0    894GB  SSD    N/A   node01 aggregate aggr_data01
0b.01.0    894GB  SSD    N/A   node02 aggregate aggr_data02
0b.02.0    894GB  SSD    N/A   node02 aggregate aggr_data02''',

        # 6. Aggregate Information
        'storage aggregate show': '''
Aggregate    State    Status       Total     Used     Available  RAID Type
------------ -------- ------------- -------- -------- ----------- ----------
aggr_data01  online   normal        1.6TB     800GB    800GB      RAID-DP
aggr_data02  online   normal        1.6TB     700GB    900GB      RAID-DP''',

        # 7. Volume Information
        'volume show': '''
Vserver   Volume       Aggregate    State  Type  Size   Available  Used%
--------- ------------ ------------ ------ ----- ------ ---------- -----
svm_data1 vol_nfs01    aggr_data01  online RW    800GB  200GB      75%
svm_data1 vol_nfs02    aggr_data01  online RW    600GB  300GB      50%
svm_iscsi vol_lun01    aggr_data02  online RW    1TB    600GB      40%''',

        'volume show -fields vserver,volume,aggregate,state,type,size,available': '''
vserver   volume       aggregate    state  type  size   available
--------- ------------ ------------ ------ ----- ------ ----------
svm_data1 vol_nfs01    aggr_data01  online RW    800GB  200GB
svm_data1 vol_nfs02    aggr_data01  online RW    600GB  300GB
svm_iscsi vol_lun01    aggr_data02  online RW    1TB    600GB
3 entries were displayed.''',

        # 8. LUN Information
        'lun show': '''
Vserver   Path                   Size   Mapped   Protocol
--------- ---------------------- ------ -------- ----------
svm_iscsi /vol/vol_lun01/lun01   500GB  true     iSCSI
svm_iscsi /vol/vol_lun01/lun02   500GB  false    FCP''',

        # 9. Fileshare Information
        'vserver cifs share show': '''
Vserver   Share Name   Path            ACL
--------- ------------ ---------------- -------------------------------------
svm_data1 share_docs   /vol/vol_nfs01  Everyone / Full Control
svm_data1 share_media  /vol/vol_nfs02  Domain Users / Read''',

        # 10. Snapshot Information
        'volume snapshot show': '''
Vserver   Volume      Snapshot Name  Created                    Size
--------- ----------- -------------- -------------------------- -----
svm_data1 vol_nfs01   daily.2025-10-13 2025-10-13 00:00:02      1GB
svm_data1 vol_nfs02   weekly.2025-10-07 2025-10-07 02:00:00     3GB''',

        # 11. Qtree Information
        'volume qtree show': '''
Vserver   Volume     Qtree       Security Style  Oplocks  Status
--------- ---------- ------------ --------------- -------- -------
svm_data1 vol_nfs01  project1     UNIX            enabled  normal
svm_data1 vol_nfs02  media        NTFS            enabled  normal''',

        # 12. Storage Efficiency
        'volume efficiency show': '''
Vserver   Volume     State    Compression  Deduplication  Compaction  Space Saved
--------- ---------- -------- ------------ --------------- ----------- ------------
svm_data1 vol_nfs01  active   true         true            true        45%
svm_data1 vol_nfs02  active   true         false           true        30%''',

        # 13. VServer (SVM) Information
        'vserver show': '''
Vserver   Type     State   Root Volume   Allowed Protocols
--------- -------- ------- ------------- -----------------
svm_data1 data     running vol_nfs01     nfs,cifs
svm_iscsi data     running vol_lun01     iscsi,fcp''',

        # Common system commands
        'hostname': 'VIRIMA-NETAPP-CLUSTER',
        'date': 'Mon Oct 13 12:34:56 UTC 2025',
        'uptime': ' 12:34:56 up 45 days,  4:11,  1 user,  load average: 0.15, 0.10, 0.08',
        
        # Exit commands
        'exit': '',
        'quit': '',
        'logout': '',
    }

# =========================
# Shell Script Interpreter
# =========================
def execute_shell_script(script: str) -> str:
    """
    Execute a shell script and return simulated output
    Handles NetApp discovery probe scripts
    """
    responses = get_netapp_responses()
    output_lines = []
    
    # Check if this is the NetApp probe script
    if 'NetApp ONTAP SSH Discovery Probe' in script or 'netapp_ssh_probe' in script:
        logger.info("Executing NetApp discovery probe script")
        
        # Parse and execute each NetApp command from the script
        output_lines.append("FORMAT NetApp")
        output_lines.append(" ")
        
        # Extract command patterns and execute them
        command_patterns = [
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
        
        for section, cmd in command_patterns:
            output_lines.append(f"--- START {section} ---")
            output_lines.append(f"NetApp.Command=> {cmd}")
            if cmd in responses:
                output_lines.append(responses[cmd].strip())
            else:
                output_lines.append(f"Error: Command not found: {cmd}")
            output_lines.append(f"--- END {section} ---")
            output_lines.append("")
        
        output_lines.append("THE OUTPUT BEGINS:")
        output_lines.append(" ")
        for section, cmd in command_patterns:
            output_lines.append(f"--- START {section} ---")
            output_lines.append(f"NetApp.Command=> {cmd}")
            if cmd in responses:
                output_lines.append(responses[cmd].strip())
            output_lines.append(f"--- END {section} ---")
            output_lines.append("")
        output_lines.append("THE END OF OUTPUT")
        
        return "\n".join(output_lines)
    
    # Handle simple scripts (e.g., uname -s, kernel extraction)
    elif 'uname -s' in script and 'uname -r' in script:
        logger.info("Executing simple system info script")
        # Extract the echo pattern if present
        if 'echo' in script and 'os' in script and 'kernal' in script:
            return '{"os":"NetApp","kernal":"9.12.1P3"}'
        return "NetApp"
    
    # Handle uname -s assignment
    elif 'os=`uname -s`' in script or 'uname -s' in script:
        logger.info("Executing uname script")
        if 'echo' in script:
            # Try to extract the echo pattern
            if '"os"' in script or '$os' in script:
                return '{"os":"NetApp"}'
        return "NetApp"
    
    # Default: try to extract and execute individual commands
    else:
        logger.info("Executing generic shell script")
        lines = script.split('\n')
        for line in lines:
            line = line.strip()
            # Skip comments, empty lines, and shell directives
            if not line or line.startswith('#') or line.startswith('export') or '=' in line:
                continue
            # Try to find matching command
            if line in responses:
                output_lines.append(responses[line])
        
        return "\n".join(output_lines) if output_lines else "Script executed successfully"

# =========================
# Command lookup
# =========================
def find_command_output(command: str) -> str:
    """
    Look up command and return appropriate NetApp response
    """
    responses = get_netapp_responses()
    clean_command = command.strip()
    
    # Handle shell scripts (multi-line commands starting with #!/bin/sh)
    if clean_command.startswith('#!/bin/sh') or '\n' in clean_command:
        logger.info("Detected shell script, executing script interpreter")
        return execute_shell_script(clean_command)
    
    # Try exact match first
    if clean_command in responses:
        logger.info(f"Found exact NetApp response for '{clean_command}'")
        return responses[clean_command]
    
    # Try case-insensitive match
    clean_lower = clean_command.lower()
    for cmd, output in responses.items():
        if cmd.lower() == clean_lower:
            logger.info(f"Found case-insensitive match for '{clean_command}'")
            return output
    
    # Try partial match for complex commands
    for cmd, output in responses.items():
        if cmd in clean_command or clean_command in cmd:
            logger.info(f"Found partial match for '{clean_command}'")
            return output
    
    # Handle echo commands
    if clean_command.startswith('echo'):
        m = re.search(r'echo\s+["\']?([^"\']+)["\']?', clean_command)
        if m:
            return m.group(1)
        return clean_command.replace('echo ', '').strip('"\'')
    
    logger.warning(f"No response found for command: '{clean_command}'")
    return f"Error: Command not found: {clean_command}"

# =========================
# Handle exec command
# =========================
def handle_exec_command(channel, command):
    """Handle a single exec command and return the result"""
    logger.info(f"Processing exec command: {command[:100]}...")
    try:
        result = find_command_output(command)
        channel.send(result.encode('utf-8'))
        if not result.endswith('\n'):
            channel.send(b'\n')
        channel.send_exit_status(0)
    except Exception as e:
        logger.error(f"Error handling exec command: {e}")
        error_msg = f"Error processing command: {e}\n"
        channel.send(error_msg.encode('utf-8'))
        channel.send_exit_status(1)
    finally:
        try:
            channel.close()
        except:
            pass
        logger.debug(f"Exec command completed: {command[:50]}...")

# =========================
# Handle interactive shell
# =========================
def handle_interactive_shell(channel):
    """Handle interactive shell session"""
    logger.info("Starting interactive shell session")
    try:
        welcome_msg = (
            "NetApp Release 9.12.1P3: Tue Mar 28 02:30:23 UTC 2023\r\n"
            "Connected to VIRIMA-NETAPP-CLUSTER\r\n"
            "Type 'exit' to close the session.\r\n\r\n"
        )
        channel.send(welcome_msg.encode('utf-8'))

        while True:
            try:
                channel.send(b"VIRIMA-NETAPP-CLUSTER::> ")
                cmd = ""
                start_time = time.time()

                while not cmd.endswith("\n") and not cmd.endswith("\r\n"):
                    if time.time() - start_time > 300:
                        logger.warning("Interactive command input timeout")
                        return
                    if channel.recv_ready():
                        chunk = channel.recv(1024)
                        if not chunk:
                            logger.info("Client disconnected from interactive shell")
                            return
                        cmd += chunk.decode(errors="replace")
                    else:
                        time.sleep(0.1)

                cmd = cmd.strip()
                if not cmd:
                    continue

                logger.info(f"Interactive command: {cmd}")

                if cmd.lower() in ("exit", "quit", "logout", "bye"):
                    channel.send(b"Goodbye!\r\n")
                    break

                result = find_command_output(cmd)
                channel.send((result + "\r\n").encode('utf-8'))

            except Exception as e:
                logger.error(f"Error in interactive command loop: {e}")
                break

    except Exception as e:
        logger.error(f"Error in interactive shell: {e}")
    finally:
        try:
            channel.close()
        except:
            pass
        logger.info("Interactive shell session ended")

# =========================
# Client handler
# =========================
def handle_client(client_socket, client_addr):
    logger.info(f"New connection from {client_addr}")
    try:
        client_socket.settimeout(60)
        client_socket.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)

        transport = paramiko.Transport(client_socket)
        transport.add_server_key(HOST_KEY)
        transport.set_subsystem_handler('sftp', paramiko.SFTPServer)

        server = SSHHandler()

        try:
            logger.debug("Starting SSH server transport")
            transport.start_server(server=server)

            logger.debug("Waiting for channel")
            channel = transport.accept(30)
            if not channel:
                logger.warning("No channel established")
                return

            logger.debug("Channel established, waiting for shell/exec request")
            server.event.wait(30)

            if not server.event.is_set():
                logger.warning("No shell/exec request received")
                return

            logger.info("SSH session established successfully")

            if server.is_exec_request and server.exec_command:
                handle_exec_command(channel, server.exec_command)
            else:
                handle_interactive_shell(channel)

        except Exception as e:
            logger.error(f"SSH transport error: {e}")
        finally:
            try:
                transport.close()
            except Exception as e:
                logger.debug(f"Error closing transport: {e}")

    except Exception as e:
        logger.error(f"Client handler error: {e}")
    finally:
        try:
            client_socket.close()
        except Exception as e:
            logger.debug(f"Error closing client socket: {e}")
        logger.debug(f"Connection from {client_addr} closed")

# =========================
# Server bootstrap
# =========================
def start_ssh_server():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
        sock.bind((SSH_HOST, SSH_PORT))
    except OSError as e:
        logger.error(f"Failed to bind to {SSH_HOST}:{SSH_PORT} ({e})")
        print(
            f"Failed to bind to {SSH_HOST}:{SSH_PORT} ({e}). "
            f"Try a different port (e.g., set SSH_PORT = 2222).",
            file=sys.stderr,
        )
        sys.exit(1)

    sock.listen(100)
    logger.info(f"NetApp SSH Emulator running on {SSH_HOST}:{SSH_PORT}")
    print(f"NetApp SSH Emulator running on {SSH_HOST}:{SSH_PORT}")
    print("Press Ctrl+C to stop the server")
    print("Configured to return NetApp storage discovery data")
    print("")
    print("Available commands:")
    print("  - version")
    print("  - cluster show")
    print("  - system node show")
    print("  - network interface show")
    print("  - network port show")
    print("  - storage disk show")
    print("  - storage aggregate show")
    print("  - volume show")
    print("  - lun show")
    print("  - vserver cifs share show")
    print("  - volume snapshot show")
    print("  - volume qtree show")
    print("  - volume efficiency show")
    print("  - vserver show")

    try:
        while True:
            try:
                client, addr = sock.accept()
                logger.debug(f"Accepted connection from {addr}")
                threading.Thread(
                    target=handle_client,
                    args=(client, addr),
                    daemon=True,
                    name=f"SSH-{addr[0]}:{addr[1]}"
                ).start()
            except Exception as e:
                logger.error(f"Error accepting connection: {e}")
                time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Server shutdown requested")
    finally:
        sock.close()
        logger.info("Server socket closed")

if __name__ == "__main__":
    try:
        start_ssh_server()
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Server error: {e}")
        sys.exit(1)

