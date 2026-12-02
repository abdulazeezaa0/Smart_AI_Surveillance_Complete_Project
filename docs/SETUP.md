# Complete Windows Setup

## 1. Open the project
Open this folder in VS Code.

## 2. Create virtual environment

```powershell
python -m venv venv
venv\Scripts\activate
```

## 3. Install packages

```powershell
pip install --upgrade pip
pip install -r requirements.txt
```

For the default SQLite demo, no MySQL Python driver is needed.

## 4. Create environment file

Copy `.env.example` to `.env`.

PowerShell:

```powershell
Copy-Item .env.example .env
```

## 5. Django migrations

```powershell
cd backend
python manage.py makemigrations
python manage.py migrate
cd ..
```

## 6. Optional admin user

```powershell
cd backend
python manage.py createsuperuser
cd ..
```

## 7. Start the dashboard

Terminal 1:

```powershell
cd backend
python manage.py runserver
```

Open:

http://127.0.0.1:8000/

## 8. Start AI surveillance

Terminal 2:

```powershell
python run_surveillance.py
```

The first YOLO run may download the model automatically if the configured model is not already present.

Press `q` in the OpenCV window to stop.

The dashboard also has a **Use this device** camera preview. It can show a laptop webcam or a phone camera after browser permission is granted. Browser camera access works on `localhost` or over HTTPS.

To view the AI stream from another device on the same Wi-Fi network, open the dashboard using the laptop's local IP address, for example `http://192.168.1.20:8000/`. The AI stream listens on port `8001`; allow Python through Windows Firewall if prompted. Set `CAMERA_SOURCE=1` when the desired webcam is not device `0`.

## 9. MySQL option

Create a database:

```sql
CREATE DATABASE surveillance_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

Install the MySQL driver if required:

```powershell
pip install mysqlclient
```

Set these in `.env`:

```text
DB_ENGINE=mysql
DB_NAME=surveillance_db
DB_USER=root
DB_PASSWORD=your_password
DB_HOST=127.0.0.1
DB_PORT=3306
```

Then:

```powershell
cd backend
python manage.py migrate
```

## 10. Camera/video source

Default:

```text
CAMERA_SOURCE=0
```

For another webcam:

```text
CAMERA_SOURCE=1
```

For a video file:

```text
CAMERA_SOURCE=C:/path/to/video.mp4
```

## 11. Tuning

Edit `.env`:

```text
CONFIDENCE_THRESHOLD=0.45
ALERT_COOLDOWN_SECONDS=30
INACTIVITY_SECONDS=30
FALL_CONFIRM_FRAMES=8
```

Start with the defaults. Lowering confidence can increase false positives.

## 12. Common problems

### Camera does not open
Close other applications using the webcam. Try `CAMERA_SOURCE=1`.

### YOLO installation error
Check Python and PyTorch compatibility, then update pip.

### Slow FPS
Use a smaller model, reduce frame size, or use an NVIDIA GPU if available.

### Siren does not sound
Windows uses `winsound`. On other systems the project falls back to a terminal bell/message.

### MySQL connection error
Verify that MySQL Server is running and `.env` credentials are correct.

## Architecture

```text
Webcam
  ↓
OpenCV
  ↓
YOLO
  ↓
Tracking
  ↓
Zone + Behavior Analysis
  ↓
Decision Engine
  ↓
Alert Manager
  ↓
Django / MySQL
  ↓
Dashboard
```
