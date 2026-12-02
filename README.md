# Smart AI-Powered Real-Time Surveillance and Threat Detection System

A laptop-friendly academic surveillance project using Python, OpenCV, Ultralytics YOLO, Django, and MySQL.

## Features
- Webcam/video input
- YOLO object detection
- Person tracking using a lightweight centroid tracker
- Restricted-zone intrusion detection
- Simple pose-free fall heuristic for demo purposes
- Prolonged inactivity monitoring
- Rule-based threat decision engine
- Event confirmation and alert cooldown
- Audible laptop siren
- Django dashboard
- SQLite by default for zero-configuration demo; MySQL configuration included
- Event logging
- Snapshot capture for critical events
- FPS and confidence display
- Health/status APIs
- Modular structure

## Important limitation
This is an academic prototype. A normal RGB webcam cannot medically diagnose a heart attack or guarantee threat detection. Fall and inactivity are visual indicators only.

## Quick start
1. Install Python 3.10+.
2. Create and activate a virtual environment.
3. Install requirements.
4. Run migrations.
5. Start Django.
6. Open http://127.0.0.1:8000/
7. Run `python run_surveillance.py` in another terminal.

See `docs/SETUP.md` for complete Windows instructions.
