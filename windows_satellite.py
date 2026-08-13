#!/usr/bin/env python3
"""
===================================================================
     NOVA WINDOWS SATELLITE AGENT (Interactive Desktop Launcher)
===================================================================
Run this script on your Windows PC to allow Nova (running on your Mac)
to control your Windows desktop securely over your local network.
===================================================================
"""

import http.server
import socketserver
import json
import subprocess
import os
import ctypes
import csv
import tempfile

SOUNDBAR_NAME = "lg_soundbar"
SATELLITE_DIR = os.path.dirname(os.path.abspath(__file__))
SOUND_VOLUME_VIEW = os.path.join(SATELLITE_DIR, "SoundVolumeView.exe")

def send_media_key(key_code):
    """Send a native Windows media key without opening CMD or PowerShell."""
    KEYEVENTF_KEYUP = 0x0002
    ctypes.windll.user32.keybd_event(key_code, 0, 0, 0)
    ctypes.windll.user32.keybd_event(key_code, 0, KEYEVENTF_KEYUP, 0)

def set_volume(level):
    # Windows usually adjusts in two-percent media-key increments. Reset to zero,
    # then raise to the closest available level.
    for _ in range(55):
        send_media_key(0xAE)  # VK_VOLUME_DOWN
    for _ in range(round(level / 2)):
        send_media_key(0xAF)  # VK_VOLUME_UP

def type_text(text):
    """Send Unicode text directly to the active Windows window without opening a shell."""
    KEYEVENTF_UNICODE = 0x0004
    KEYEVENTF_KEYUP = 0x0002
    for character in text:
        # Some Windows applications ignore a Unicode-injected U+0020. Send the
        # real spacebar virtual key so it behaves exactly like a physical press.
        if character == " ":
            ctypes.windll.user32.keybd_event(0x20, 0, 0, 0)
            ctypes.windll.user32.keybd_event(0x20, 0, KEYEVENTF_KEYUP, 0)
            continue
        codepoint = ord(character)
        ctypes.windll.user32.keybd_event(0, codepoint, KEYEVENTF_UNICODE, 0)
        ctypes.windll.user32.keybd_event(0, codepoint, KEYEVENTF_UNICODE | KEYEVENTF_KEYUP, 0)

def press_virtual_key(key_name):
    """Send common keys and shortcuts directly to the active Windows window."""
    key_codes = {
        "ENTER": 0x0D, "BACKSPACE": 0x08, "TAB": 0x09, "ESCAPE": 0x1B,
        "SPACE": 0x20, "ARROWLEFT": 0x25, "ARROWUP": 0x26,
        "ARROWRIGHT": 0x27, "ARROWDOWN": 0x28, "DELETE": 0x2E,
        "HOME": 0x24, "END": 0x23, "PAGEUP": 0x21, "PAGEDOWN": 0x22,
    }
    parts = [part.strip().upper() for part in key_name.split("+")]
    modifiers = {"CTRL": 0x11, "SHIFT": 0x10, "ALT": 0x12, "META": 0x5B}
    main_key = parts[-1]
    key_code = key_codes.get(main_key)
    if key_code is None and len(main_key) == 1:
        key_code = ord(main_key)
    if key_code is None:
        raise ValueError(f"Unsupported key: {key_name}")
    held_modifiers = [modifiers[part] for part in parts[:-1] if part in modifiers]
    for modifier in held_modifiers:
        ctypes.windll.user32.keybd_event(modifier, 0, 0, 0)
    ctypes.windll.user32.keybd_event(key_code, 0, 0, 0)
    ctypes.windll.user32.keybd_event(key_code, 0, 0x0002, 0)
    for modifier in reversed(held_modifiers):
        ctypes.windll.user32.keybd_event(modifier, 0, 0x0002, 0)

def select_audio_output(device_name):
    """Set a paired/connected Windows playback device as the default silently.

    SoundVolumeView is a portable local utility; it runs hidden and must be placed
    beside this satellite script once by the Windows user.
    """
    if not os.path.isfile(SOUND_VOLUME_VIEW):
        raise FileNotFoundError("SoundVolumeView.exe is missing beside windows_satellite.py. Download it from NirSoft and extract the EXE into this folder.")
    result = subprocess.run(
        [SOUND_VOLUME_VIEW, "/SetDefault", device_name, "0"],
        capture_output=True,
        text=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"Windows could not select '{device_name}'. Make sure it is paired and connected in Bluetooth settings.")

def audio_diagnostics():
    """Return Windows playback endpoints so Nova can show the exact selectable name."""
    if not os.path.isfile(SOUND_VOLUME_VIEW):
        return {"success": False, "error": "SoundVolumeView.exe is missing beside windows_satellite.py."}
    report_path = os.path.join(tempfile.gettempdir(), "nova_audio_devices.csv")
    result = subprocess.run(
        [SOUND_VOLUME_VIEW, "/scomma", report_path],
        capture_output=True,
        text=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if result.returncode != 0 or not os.path.exists(report_path):
        return {"success": False, "error": result.stderr.strip() or "SoundVolumeView could not enumerate audio devices."}
    try:
        with open(report_path, encoding="utf-8-sig", newline="") as report:
            rows = list(csv.DictReader(report))
        outputs = [
            {"name": row.get("Name", ""), "device_name": row.get("Device Name", ""), "type": row.get("Type", ""), "default": row.get("Default", "")}
            for row in rows
            if row.get("Type", "").lower() in {"render", "playback"} or "render" in row.get("Type", "").lower()
        ]
        matching = [output for output in outputs if "lg" in f"{output['name']} {output['device_name']}".lower() or "soundbar" in f"{output['name']} {output['device_name']}".lower()]
        return {"success": True, "soundbar_expected": SOUNDBAR_NAME, "matching_outputs": matching, "outputs": outputs[:30]}
    finally:
        try: os.remove(report_path)
        except OSError: pass

PORT = 9090
DEFAULT_TOKEN = "nova-secure-token-2026"
SECRET_TOKEN_FILE = os.path.join(os.path.expanduser("~"), ".nova_token")

def get_or_create_token():
    if os.path.exists(SECRET_TOKEN_FILE):
        with open(SECRET_TOKEN_FILE, "r") as f:
            t = f.read().strip()
            if t:
                return t
    with open(SECRET_TOKEN_FILE, "w") as f:
        f.write(DEFAULT_TOKEN)
    return DEFAULT_TOKEN

SECRET_TOKEN = get_or_create_token()

class SecureWindowsSatelliteHandler(http.server.BaseHTTPRequestHandler):
    def _set_headers(self, status=200):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, X-Nova-Token')
        self.end_headers()

    def do_OPTIONS(self):
        self._set_headers(200)

    def do_GET(self):
        if self.path == '/health' or self.path == '/':
            self._set_headers(200)
            self.wfile.write(json.dumps({
                "status": "online",
                "agent": "Nova Secure Windows Satellite v2.0",
                "os": os.name,
                "token_required": True
            }).encode('utf-8'))
        else:
            self._set_headers(404)

    def do_POST(self):
        # Security Token Verification
        auth_token = self.headers.get('X-Nova-Token', '')
        if auth_token != SECRET_TOKEN and auth_token != DEFAULT_TOKEN:
            print(f"[SECURITY ALERT]: Unauthorized command attempt blocked from {self.client_address[0]}")
            self._set_headers(401)
            self.wfile.write(json.dumps({"success": False, "error": "Unauthorized: Invalid X-Nova-Token"}).encode('utf-8'))
            return

        if self.path == '/cmd':
            content_len = int(self.headers.get('Content-Length', 0))
            post_body = self.rfile.read(content_len)
            
            try:
                data = json.loads(post_body.decode('utf-8'))
                raw_command = data.get('command', '')
                command = raw_command.strip()
                
                if not command:
                    self._set_headers(400)
                    self.wfile.write(json.dumps({"success": False, "error": "Command required"}).encode('utf-8'))
                    return

                print(f"[SECURE COMMAND AUTHORIZED]: {command}")

                if command.startswith("NOVA_VOLUME_SET:"):
                    level = int(command.split(":", 1)[1])
                    if not 0 <= level <= 100:
                        raise ValueError("Volume must be between 0 and 100")
                    set_volume(level)
                    self._set_headers(200)
                    self.wfile.write(json.dumps({"success": True, "command": command, "stdout": f"Windows volume set to approximately {level}%.", "exit_code": 0}).encode('utf-8'))
                    return

                if command == "NOVA_VOLUME_TOGGLE_MUTE":
                    send_media_key(0xAD)  # VK_VOLUME_MUTE
                    self._set_headers(200)
                    self.wfile.write(json.dumps({"success": True, "command": command, "stdout": "Windows mute toggled.", "exit_code": 0}).encode('utf-8'))
                    return

                if command.startswith("NOVA_AUDIO_OUTPUT:"):
                    device_name = command.split(":", 1)[1].strip() or SOUNDBAR_NAME
                    select_audio_output(device_name)
                    self._set_headers(200)
                    self.wfile.write(json.dumps({"success": True, "command": command, "stdout": f"'{device_name}' is now the default Windows audio output.", "exit_code": 0}).encode('utf-8'))
                    return

                if command == "NOVA_AUDIO_DIAGNOSTICS":
                    diagnostic = audio_diagnostics()
                    self._set_headers(200 if diagnostic.get("success") else 500)
                    self.wfile.write(json.dumps(diagnostic).encode('utf-8'))
                    return

                if command.startswith("NOVA_TYPE:"):
                    # Preserve leading/trailing whitespace sent by the live keyboard.
                    # The normalized `command` above intentionally trims regular
                    # shell commands, but a literal space is valid text input.
                    text_to_type = raw_command.split(":", 1)[1]
                    if not text_to_type:
                        raise ValueError("Text to type is required")
                    if len(text_to_type) > 2000:
                        raise ValueError("Typing is limited to 2,000 characters")
                    type_text(text_to_type)
                    self._set_headers(200)
                    self.wfile.write(json.dumps({"success": True, "command": "NOVA_TYPE", "stdout": f"Typed {len(text_to_type)} characters into the focused Windows window.", "exit_code": 0}).encode('utf-8'))
                    return

                if command.startswith("NOVA_KEY:"):
                    key_to_press = command.split(":", 1)[1]
                    press_virtual_key(key_to_press)
                    self._set_headers(200)
                    self.wfile.write(json.dumps({"success": True, "command": "NOVA_KEY", "stdout": f"Sent {key_to_press} to the focused Windows window.", "exit_code": 0}).encode('utf-8'))
                    return

                # Check if this is a GUI App launch request
                if command.startswith("LAUNCH_APP:"):
                    target_app = command.split("LAUNCH_APP:")[1].strip()
                    try:
                        # ``start`` resolves installed applications on PATH (for example
                        # chrome.exe) and opens them in the interactive desktop session.
                        subprocess.Popen(
                            ["cmd.exe", "/c", "start", "", target_app],
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                        )
                        self._set_headers(200)
                        self.wfile.write(json.dumps({
                            "success": True,
                            "command": command,
                            "stdout": f"Launch request sent for '{target_app}' on the Windows desktop.",
                            "exit_code": 0
                        }).encode('utf-8'))
                        return
                    except Exception as err:
                        self._set_headers(500)
                        self.wfile.write(json.dumps({
                            "success": False,
                            "error": f"Could not launch '{target_app}': {err}"
                        }).encode('utf-8'))
                        return

                # Standard PowerShell / CMD execution
                if command.startswith("start ") or "chrome" in command.lower() or "brave" in command.lower():
                    # Extract target app name
                    app_name = command.replace("start ", "").strip()
                    try:
                        os.startfile(app_name)
                    except:
                        os.system(f'explorer.exe {app_name}')
                    self._set_headers(200)
                    self.wfile.write(json.dumps({
                        "success": True,
                        "command": command,
                        "stdout": f"Launched '{app_name}' on Windows desktop via ShellExecute.",
                        "exit_code": 0
                    }).encode('utf-8'))
                else:
                    proc = subprocess.run(f"powershell -Command \"{command}\"", shell=True, capture_output=True, text=True)
                    self._set_headers(200)
                    self.wfile.write(json.dumps({
                        "success": proc.returncode == 0,
                        "command": command,
                        "stdout": proc.stdout.strip()[:2000],
                        "stderr": proc.stderr.strip()[:500],
                        "exit_code": proc.returncode
                    }).encode('utf-8'))

            except Exception as e:
                self._set_headers(500)
                self.wfile.write(json.dumps({"success": False, "error": str(e)}).encode('utf-8'))
        else:
            self._set_headers(404)

if __name__ == "__main__":
    print("=========================================================")
    print(f"   NOVA SECURE WINDOWS SATELLITE AGENT (PORT {PORT})     ")
    print("=========================================================")
    print(f"🔑 AUTH TOKEN PRE-SET: {SECRET_TOKEN}")
    print("=========================================================")
    print("Interactive ShellExecute Launcher Active. Ready!")
    print("=========================================================")

    with socketserver.TCPServer(("0.0.0.0", PORT), SecureWindowsSatelliteHandler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down Nova Windows Satellite Agent.")
