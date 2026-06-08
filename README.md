# Roborock RC

A browser-based remote control interface for the **Roborock Z70 (Saros)** robot vacuum, built with FastAPI and WebSockets.

Control your robot in real time from any browser — drive it around, trigger arm actions, and send it back to its dock.

## Features

- Live remote control via keyboard or on-screen gamepad
- WebSocket-driven movement (velocity + angular speed)
- Arm grab/retract commands
- Return-to-dock button
- Two-step email verification support

## Requirements

- Python 3.11+
- A Roborock account with a Z70/Saros device

## Setup

1. Clone the repo:
   ```bash
   git clone https://github.com/YOUR_USERNAME/roborock-rc.git
   cd roborock-rc
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and fill in your credentials:
   ```bash
   cp .env.example .env
   ```
   ```
   ROBOROCK_EMAIL=your@email.com
   ROBOROCK_PASSWORD=yourpassword
   ```

## Running

```bash
python app.py
```

Then open [http://localhost:8080](http://localhost:8080) in your browser.

## Tests

```bash
pytest
```

## Notes

- If your account has two-step verification enabled, the server will prompt you for a code in the terminal on first start.
- The arm command names in `robot.py` (`ARM_ACTIONS`) may need to be updated to match your specific device firmware.
