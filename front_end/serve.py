#!/usr/bin/env python3
"""
Simple HTTP Server for Lumir Frontend
Serves the frontend application independently from the backend
"""

import os
import sys
import http.server
import socketserver
from pathlib import Path

# Configuration
DEFAULT_PORT = 3000
FRONTEND_DIR = Path(__file__).parent

class CORSRequestHandler(http.server.SimpleHTTPRequestHandler):
    """HTTP Request Handler with CORS support"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(FRONTEND_DIR), **kwargs)
    
    def end_headers(self):
        """Add CORS headers to all responses"""
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate')
        super().end_headers()
    
    def do_OPTIONS(self):
        """Handle OPTIONS requests for CORS preflight"""
        self.send_response(200)
        self.end_headers()
    
    def log_message(self, format, *args):
        """Custom log format"""
        print(f"[{self.log_date_time_string()}] {format % args}")

def load_env():
    """Load environment variables from .env file"""
    env_file = FRONTEND_DIR / '.env'
    if env_file.exists():
        with open(env_file, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key.strip()] = value.strip()
        print(f"✓ Loaded environment variables from {env_file}")
    else:
        print(f"⚠ No .env file found at {env_file}")
        print(f"  Using default configuration")

def get_port():
    """Get port from environment or use default"""
    try:
        return int(os.environ.get('FRONTEND_PORT', DEFAULT_PORT))
    except ValueError:
        return DEFAULT_PORT

def main():
    """Start the frontend server"""
    # Load environment variables
    load_env()
    
    # Get port
    port = get_port()
    
    # Check if port is available
    try:
        with socketserver.TCPServer(("", port), CORSRequestHandler) as httpd:
            print("\n" + "="*60)
            print("🚀 Lumir Frontend Server")
            print("="*60)
            print(f"📁 Serving from: {FRONTEND_DIR}")
            print(f"🌐 Server running at: http://localhost:{port}")
            print(f"📡 API Base URL: {os.environ.get('API_BASE_URL', 'https://composition-moon-recognized-five.trycloudflare.com/')}")
            print("\n💡 Tips:")
            print("   - Press Ctrl+C to stop the server")
            print("   - Open http://localhost:{} in your browser".format(port))
            print("   - Make sure backend API is running on the configured port")
            print("="*60 + "\n")
            
            try:
                httpd.serve_forever()
            except KeyboardInterrupt:
                print("\n\n👋 Shutting down server...")
                httpd.shutdown()
                print("✓ Server stopped successfully")
                
    except OSError as e:
        if e.errno == 48 or e.errno == 98:  # Address already in use
            print(f"\n❌ Error: Port {port} is already in use")
            print(f"   Try a different port by setting FRONTEND_PORT in .env")
            print(f"   Or stop the process using port {port}\n")
            sys.exit(1)
        else:
            raise

if __name__ == "__main__":
    main()

