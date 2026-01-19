import socket
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse
import os, re

BROADCAST_IP="255.255.255.255"

def extract_devices_from_env():
    devices = {}
    for key, value in os.environ.items():
        if key.startswith("WAKEY_") and key.endswith("_MAC"):
            name = key[6:-4]
            devices[name] = value
    return devices

def wake_on_lan(mac_address):
    formatted_mac = mac_address.replace(":", "").replace("-", "")
    
    if len(formatted_mac) != 12:
        raise ValueError("Invalid MAC address format.")

    data = bytes.fromhex("FF" * 6 + formatted_mac * 16)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.sendto(data, (BROADCAST_IP, 9))

    print(f"Magic Packet sent to {mac_address}")

class RoutedRequestHandler(BaseHTTPRequestHandler):
    devices = {}

    def do_GET(self):
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        if path == "/_ready":
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write("OK".encode('utf-8'))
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
                wake_on_lan(self.devices[machine])
                self.send_response(200)
                self.send_header('Content-type', 'text/html')
                self.end_headers()
                self.wfile.write("OK".encode('utf-8'))
            else:
                self.send_error(404, "Machine not configured")            
        else:
            self.send_error(404, "Endpoint not found")

def run(port=8069):
    server_address = ('', port)
    RoutedRequestHandler.devices = extract_devices_from_env()
    httpd = HTTPServer(server_address, RoutedRequestHandler)
    print(f"Server running on port {port}...")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    httpd.server_close()

if __name__ == "__main__":
    run()