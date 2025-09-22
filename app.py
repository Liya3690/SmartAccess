from flask import Flask, render_template, request, jsonify
import qrcode
import base64
import random
import threading
import time
import os
import socket
from io import BytesIO
import sys

app = Flask(__name__)

# Global variables for application state
login_successful = False
last_heartbeat = time.time()
session_timeout_seconds = 10  # Seconds of inactivity before logout
current_token = ""
correct_code = ""

# Function to get the local IP address
def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('1.1.1.1', 1))
        IP = s.getsockname()[0]
    except Exception:
        IP = '127.0.0.1'  # Fallback to localhost
    finally:
        s.close()
    return IP

@app.route('/')
def index():
    global login_successful
    if login_successful:
        return render_template('welcome.html')
    
    # Logic to render the login page with QR code
    global current_token, correct_code
    current_token = f"{random.randint(100000, 999999)}"
    login_url = f"http://{get_local_ip()}:5000/login?token={current_token}"
    qr_img = qrcode.make(login_url)
    buffered = BytesIO()
    qr_img.save(buffered, format="PNG")
    qr_base64 = base64.b64encode(buffered.getvalue()).decode("ascii")
    correct_code = str(random.randint(100, 999))
    return render_template('index.html', qr_code=qr_base64, correct_code=correct_code)

@app.route('/login')
def login_page():
    token = request.args.get('token')
    if token != current_token:
        return "Invalid or expired token.", 403
    
    phone_codes = [
        str(random.randint(100, 999)),
        str(random.randint(100, 999)),
        str(random.randint(100, 999))
    ]
    if correct_code not in phone_codes:
        phone_codes[random.randint(0, 2)] = correct_code
    random.shuffle(phone_codes)
    return render_template('login.html', phone_codes=phone_codes)

@app.route('/verify', methods=['POST'])
def verify_code():
    global login_successful, last_heartbeat
    user_code = request.form.get('code')
    if user_code == correct_code:
        login_successful = True
        last_heartbeat = time.time()
        return "Login successful! You can now use the desktop."
    else:
        return "Login failed. Incorrect code."

@app.route('/heartbeat')
def heartbeat():
    global last_heartbeat
    if login_successful:
        last_heartbeat = time.time()
        return "OK", 200
    return "Not logged in", 403

@app.route('/status')
def status():
    return jsonify({'logged_in': login_successful})

def check_timeout():
    global login_successful
    while True:
        if login_successful and (time.time() - last_heartbeat > session_timeout_seconds):
            print("Session timed out. Reverting to login page...")
            login_successful = False # The only action is to change the state
        time.sleep(1)

if __name__ == '__main__':
    timeout_thread = threading.Thread(target=check_timeout, daemon=True)
    timeout_thread.start()
    app.run(host='0.0.0.0', port=5000)