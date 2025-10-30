# Claude AI Computer Control

A web-based system that allows Claude AI to control your computer remotely with full keyboard and mouse access.

Made with Hack Club Spaces 💖 (Dont remove this for YSWS)

## ⚠️ Important Security Warning

This application gives **FULL CONTROL** of your computer to whoever has access to the web interface. Please ensure:

- Change the default password in `server.py` (line 17)
- Only run on trusted networks
- Monitor all AI actions carefully
- Use strong authentication
- Consider firewall rules if exposing to internet

## Features

- 🖥️ Real-time screen capture and streaming
- 🖱️ Full mouse control (move, click, drag, scroll)
- ⌨️ Complete keyboard control (typing, hotkeys, special keys)
- 🎨 Beautiful, modern web interface
- 🔒 Password authentication
- 📊 Live action logging
- 🤖 REST API for AI integration

## Installation

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

### Setup

1. Install required packages:
```bash
pip install -r requirements.txt
```

2. Change the default password:
   - Open `server.py`
   - Find line 17: `PASSWORD = "claude123"`
   - Change to your own secure password

3. Run the server:
```bash
python server.py
```

4. Open your browser and navigate to:
```
http://localhost:5000
```

## Usage

### Web Interface

The web interface provides:
- Live screen preview with adjustable refresh rate
- Mouse control with coordinate input
- Keyboard controls and text input
- Pre-configured hotkeys (Ctrl+C, Ctrl+V, etc.)
- Action log showing all commands executed

### For Claude AI

I can control your computer by sending API requests to the server. Here's how I can interact:

**Get Screenshot:**
```bash
GET http://localhost:5000/api/screen
```

**Execute Commands:**
```bash
POST http://localhost:5000/api/execute
Content-Type: application/json

{
  "command": "mouse_click",
  "params": {"x": 100, "y": 200, "button": "left"}
}
```

**Available Commands:**

| Command | Parameters | Description |
|---------|-----------|-------------|
| `mouse_move` | `{x, y}` | Move mouse to coordinates |
| `mouse_click` | `{x, y, button}` | Click mouse (left/right/middle) |
| `mouse_double_click` | `{x, y}` | Double click at position |
| `mouse_drag` | `{x1, y1, x2, y2}` | Drag from point to point |
| `type_text` | `{text}` | Type text string |
| `press_key` | `{key}` | Press a single key |
| `hotkey` | `{keys: []}` | Press key combination |
| `scroll` | `{amount}` | Scroll (positive=up, negative=down) |
| `screenshot` | - | Get fresh screenshot |
| `get_screen_size` | - | Get screen dimensions |
| `get_mouse_position` | - | Get current mouse position |

## API Examples

### Move mouse and click
```bash
curl -X POST http://localhost:5000/api/execute \
  -H "Content-Type: application/json" \
  -d '{"command": "mouse_move", "params": {"x": 500, "y": 300}}'

curl -X POST http://localhost:5000/api/execute \
  -H "Content-Type: application/json" \
  -d '{"command": "mouse_click", "params": {"button": "left"}}'
```

### Type text
```bash
curl -X POST http://localhost:5000/api/execute \
  -H "Content-Type: application/json" \
  -d '{"command": "type_text", "params": {"text": "Hello from Claude!"}}'
```

### Press hotkey
```bash
curl -X POST http://localhost:5000/api/execute \
  -H "Content-Type: application/json" \
  -d '{"command": "hotkey", "params": {"keys": ["ctrl", "c"]}}'
```

## Configuration

### Server Settings

Edit `server.py` to configure:

- **PASSWORD** (line 17): Authentication password
- **Port** (line 245): Default is 5000
- **Host** (line 245): Default is 0.0.0.0 (all interfaces)

### Screen Quality

Edit `server.py` line 47 to adjust screen quality:
- Change resolution: `img.thumbnail((1280, 720), ...)`
- Change JPEG quality: `img.save(..., quality=70)`

## Troubleshooting

### "Permission denied" on Linux
```bash
# Install required dependencies for pyautogui
sudo apt-get install python3-tk python3-dev
```

### Screen capture not working
```bash
# Install system dependencies for mss
sudo apt-get install python3-xlib
```

### Can't control display
```bash
# For headless systems, you may need to set up a virtual display
sudo apt-get install xvfb
export DISPLAY=:0
```

## How It Works

1. **Server**: Flask web server with REST API endpoints
2. **Screen Capture**: Uses `mss` library for fast screen grabs
3. **Control**: Uses `pyautogui` for mouse and keyboard simulation
4. **Web Interface**: Real-time updates via AJAX polling
5. **AI Integration**: Claude can call API endpoints to control computer

## Use Cases

- AI-assisted computer tasks
- Automated testing and QA
- Remote troubleshooting
- Educational demonstrations
- Accessibility automation

## Security Best Practices

1. **Change default password immediately**
2. **Run on localhost only** (unless you need remote access)
3. **Use HTTPS** if exposing to internet (add SSL/TLS)
4. **Implement rate limiting** for production use
5. **Monitor the action log** for suspicious activity
6. **Use firewall rules** to restrict access
7. **Consider adding session tokens** for enhanced security

## License

This project is open source and available for educational purposes.

## Support

For issues or questions, please monitor the action log in the web interface and check the server console for error messages.

---

**Remember**: This tool gives full control of your computer. Use responsibly and securely!
