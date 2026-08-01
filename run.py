"""
Smart Attendance System - Production Local Server Launcher
Executes the local Flask + SocketIO application server accessible over Local WiFi / LAN.
"""
import socket
import sys
from app import create_app
from extensions import db, socketio

def get_local_ip():
    """Retrieve primary Local WiFi / LAN IP address of this machine."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.5)
        # Does not actually transmit data, used to resolve local interface IP
        s.connect(('10.254.254.254', 1))
        local_ip = s.getsockname()[0]
        s.close()
        return local_ip
    except Exception:
        try:
            return socket.gethostbyname(socket.gethostname())
        except Exception:
            return '127.0.0.1'

app = create_app()

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        from app.models import User
        if not User.query.first():
            from seed import seed_database
            seed_database()
        
    local_ip = get_local_ip()
    port = 5000
    
    print("\n" + "=" * 70)
    print("           SMART ATTENDANCE SYSTEM - LOCAL SERVER ONLINE")
    print("=" * 70)
    print(f"  [+] Local Server PC Access  : http://localhost:{port}")
    print(f"  [+] WiFi / LAN Devices URL   : http://{local_ip}:{port}")
    print("=" * 70)
    print("  Students & Faculty can connect using their phone/laptop browser.")
    print("  Make sure all devices are connected to the SAME Local WiFi network.")
    print("=" * 70 + "\n")
    
    # Run server on all network interfaces (0.0.0.0)
    socketio.run(app, host='0.0.0.0', port=port, debug=False, allow_unsafe_werkzeug=True)
