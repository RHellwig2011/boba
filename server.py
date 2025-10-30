from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO, emit
import pyautogui
import mss
import base64
import io
from PIL import Image
import time
import secrets
import json

app = Flask(__name__)
app.config['SECRET_KEY'] = secrets.token_hex(32)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Simple password protection
PASSWORD = "claude123"

# Disable PyAutoGUI fail-safe
pyautogui.FAILSAFE = False

# Get screen size
screen_width, screen_height = pyautogui.size()

@app.route('/')
def index():
    return render_template('claude_control.html')

@app.route('/api/auth', methods=['POST'])
def authenticate():
    """Authenticate API requests"""
    data = request.json
    if data.get('password') == PASSWORD:
        return jsonify({'success': True, 'token': 'authenticated'})
    return jsonify({'success': False, 'error': 'Invalid password'}), 401

@app.route('/api/screen', methods=['GET'])
def get_screen():
    """Get current screen capture"""
    try:
        with mss.mss() as sct:
            monitor = sct.monitors[1]
            screenshot = sct.grab(monitor)
            img = Image.frombytes('RGB', screenshot.size, screenshot.rgb)

            # Resize for efficiency
            img.thumbnail((1280, 720), Image.Resampling.LANCZOS)

            buffer = io.BytesIO()
            img.save(buffer, format='JPEG', quality=70)
            img_str = base64.b64encode(buffer.getvalue()).decode()

            return jsonify({
                'success': True,
                'image': img_str,
                'width': img.width,
                'height': img.height,
                'original_width': screen_width,
                'original_height': screen_height
            })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/execute', methods=['POST'])
def execute_command():
    """Execute AI commands on the computer"""
    try:
        data = request.json
        command = data.get('command')
        params = data.get('params', {})

        result = {'success': True, 'command': command}

        if command == 'mouse_move':
            x, y = int(params['x']), int(params['y'])
            pyautogui.moveTo(x, y)
            result['message'] = f'Moved mouse to ({x}, {y})'

        elif command == 'mouse_click':
            button = params.get('button', 'left')
            x = params.get('x')
            y = params.get('y')

            if x is not None and y is not None:
                pyautogui.click(int(x), int(y), button=button)
                result['message'] = f'Clicked {button} at ({x}, {y})'
            else:
                pyautogui.click(button=button)
                result['message'] = f'Clicked {button}'

        elif command == 'mouse_double_click':
            x = params.get('x')
            y = params.get('y')
            if x is not None and y is not None:
                pyautogui.doubleClick(int(x), int(y))
            else:
                pyautogui.doubleClick()
            result['message'] = 'Double clicked'

        elif command == 'mouse_drag':
            x1, y1 = int(params['x1']), int(params['y1'])
            x2, y2 = int(params['x2']), int(params['y2'])
            duration = params.get('duration', 0.5)
            pyautogui.moveTo(x1, y1)
            pyautogui.drag(x2 - x1, y2 - y1, duration=duration)
            result['message'] = f'Dragged from ({x1}, {y1}) to ({x2}, {y2})'

        elif command == 'scroll':
            amount = int(params.get('amount', 0))
            pyautogui.scroll(amount)
            result['message'] = f'Scrolled {amount}'

        elif command == 'type_text':
            text = params.get('text', '')
            interval = params.get('interval', 0.01)
            pyautogui.write(text, interval=interval)
            result['message'] = f'Typed: {text}'

        elif command == 'press_key':
            key = params.get('key')
            pyautogui.press(key)
            result['message'] = f'Pressed key: {key}'

        elif command == 'hotkey':
            keys = params.get('keys', [])
            pyautogui.hotkey(*keys)
            result['message'] = f'Pressed hotkey: {"+".join(keys)}'

        elif command == 'screenshot':
            # Return a fresh screenshot
            return get_screen()

        elif command == 'get_screen_size':
            result['width'] = screen_width
            result['height'] = screen_height
            result['message'] = f'Screen size: {screen_width}x{screen_height}'

        elif command == 'get_mouse_position':
            pos = pyautogui.position()
            result['x'] = pos[0]
            result['y'] = pos[1]
            result['message'] = f'Mouse position: ({pos[0]}, {pos[1]})'

        else:
            result['success'] = False
            result['error'] = f'Unknown command: {command}'
            return jsonify(result), 400

        return jsonify(result)

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/batch_execute', methods=['POST'])
def batch_execute():
    """Execute multiple commands in sequence"""
    try:
        data = request.json
        commands = data.get('commands', [])
        results = []

        for cmd in commands:
            command = cmd.get('command')
            params = cmd.get('params', {})

            # Execute each command
            response = execute_command_internal(command, params)
            results.append(response)

            # Optional delay between commands
            delay = cmd.get('delay', 0)
            if delay > 0:
                time.sleep(delay)

        return jsonify({'success': True, 'results': results})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

def execute_command_internal(command, params):
    """Internal command execution"""
    try:
        result = {'success': True, 'command': command}

        if command == 'mouse_move':
            x, y = int(params['x']), int(params['y'])
            pyautogui.moveTo(x, y)

        elif command == 'mouse_click':
            button = params.get('button', 'left')
            x = params.get('x')
            y = params.get('y')
            if x is not None and y is not None:
                pyautogui.click(int(x), int(y), button=button)
            else:
                pyautogui.click(button=button)

        elif command == 'type_text':
            text = params.get('text', '')
            pyautogui.write(text, interval=0.01)

        elif command == 'press_key':
            key = params.get('key')
            pyautogui.press(key)

        elif command == 'hotkey':
            keys = params.get('keys', [])
            pyautogui.hotkey(*keys)

        elif command == 'scroll':
            amount = int(params.get('amount', 0))
            pyautogui.scroll(amount)

        return result

    except Exception as e:
        return {'success': False, 'error': str(e)}

@app.route('/api/info', methods=['GET'])
def get_system_info():
    """Get system information"""
    return jsonify({
        'screen_width': screen_width,
        'screen_height': screen_height,
        'platform': 'linux',
        'available_commands': [
            'mouse_move', 'mouse_click', 'mouse_double_click', 'mouse_drag',
            'scroll', 'type_text', 'press_key', 'hotkey', 'screenshot',
            'get_screen_size', 'get_mouse_position'
        ]
    })

if __name__ == '__main__':
    print("=" * 70)
    print(" CLAUDE AI COMPUTER CONTROL SERVER")
    print("=" * 70)
    print(f" Password: {PASSWORD}")
    print(" Server: http://0.0.0.0:5000")
    print(" ")
    print(" This server allows Claude AI to control your computer.")
    print(" Make sure you trust the AI and monitor its actions!")
    print("=" * 70)
    print()

    socketio.run(app, host='0.0.0.0', port=5000, debug=False, allow_unsafe_werkzeug=True)
