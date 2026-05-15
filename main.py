import socket
import logging
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
import os, re

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

BROADCAST_IP = os.environ.get("WAKEY_BROADCAST_IP", "255.255.255.255")

def extract_devices_from_env():
    devices = {}
    for key, value in os.environ.items():
        if key.startswith("WAKEY_") and key.endswith("_MAC"):
            name = key[6:-4]
            devices[name] = value
    return devices

def wake_on_lan(mac_address):
    # Strict validation: 12 hex digits, potentially separated by : or -
    clean_mac = re.sub(r'[:\-]', '', mac_address)
    if not re.match(r'^[0-9a-fA-F]{12}$', clean_mac):
        raise ValueError(f"Invalid MAC address format: {mac_address}")

    data = bytes.fromhex("FF" * 6 + clean_mac * 16)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.sendto(data, (BROADCAST_IP, 9))

    logger.info(f"Magic Packet sent to {mac_address}")

class RoutedRequestHandler(BaseHTTPRequestHandler):
    devices = {}

    def do_GET(self):
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        if path == "/_ready":
            self.send_response(200)
            self.send_header('Content-type', 'text/plain')
            self.end_headers()
            self.wfile.write("OK".encode('utf-8'))
        elif path == "/wol":
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            device_list = list(self.devices.keys())
            self.wfile.write(json.dumps(device_list).encode('utf-8'))
        else:
            self.send_error(404, "Endpoint not found")

    def do_POST(self):
        # 1. Parse URL
        path = self.path.split('?')[0]
        path_pattern = re.compile(r'^/wol/(\w*)$')
        
        path_match = path_pattern.match(path)

        if path_match:
            machine = path_match.group(1)            
            if machine in self.devices:
                try:
                    wake_on_lan(self.devices[machine])
                    self.send_response(200)
                    self.send_header('Content-type', 'text/plain')
                    self.end_headers()
                    self.wfile.write("OK".encode('utf-8'))
                except ValueError as e:
                    logger.error(f"Error sending WOL to {machine}: {e}")
                    self.send_error(400, str(e))
            else:
                self.send_error(404, "Machine not configured")            
        else:
            self.send_error(404, "Endpoint not found")

def run(port=8069):
    server_address = ('', port)
    RoutedRequestHandler.devices = extract_devices_from_env()
    httpd = ThreadingHTTPServer(server_address, RoutedRequestHandler)
    logger.info(f"Server running on port {port}...")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    httpd.server_close()

if __name__ == "__main__":
    run()