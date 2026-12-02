import cv2
import numpy as np
from pathlib import Path

def create_valid_test_video(filename="test_valid.mp4", duration_sec=2, fps=25):
    filepath = Path(filename)
    width, height = 640, 480
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(filepath), fourcc, fps, (width, height))
    
    num_frames = int(duration_sec * fps)
    for i in range(num_frames):
        # Create a simple dynamic frame with moving circle
        frame = np.zeros((height, width, 3), dtype=np.uint8)
        frame[:, :] = (40, 40, 40) # dark grey background
        cx = int((i / num_frames) * (width - 100)) + 50
        cy = 240
        cv2.circle(frame, (cx, cy), 30, (0, 255, 0), -1)
        cv2.putText(frame, f"Test Frame {i+1}", (30, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        writer.write(frame)
        
    writer.release()
    print(f"Created valid test video: {filepath.resolve()} ({filepath.stat().st_size} bytes)")

if __name__ == "__main__":
    create_valid_test_video()
