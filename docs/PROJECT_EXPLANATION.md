# Project Explanation

## Problem
Traditional CCTV systems depend heavily on continuous human monitoring.

## Proposed solution
The project adds computer vision and deep learning to automatically identify predefined events and generate alerts.

## Core distinction
OpenCV handles video and image processing. YOLO performs deep-learning object detection. Tracking maintains approximate identities. Behavior analysis interprets selected visual patterns. The decision engine determines severity. Django provides the web dashboard and MySQL/SQLite stores events.

## Modules
1. Camera input
2. Detection
3. Tracking
4. Restricted zone
5. Behavior analysis
6. Decision engine
7. Alert manager
8. Django backend
9. Database
10. Dashboard
11. Logging/testing

## Safety and accuracy
A normal RGB camera cannot see completely occluded objects reliably. Lighting, camera angle, blur, object size, training data and hardware affect results. Fall/inactivity are visual indicators, not medical diagnoses.

## Suggested viva statement
"The system uses a deep-learning object detector for real-time visual detection and combines tracking and predefined event rules to reduce dependence on manual CCTV monitoring. Confirmed high-severity events can activate a local siren and be stored for later review."

## Future scope
- Better pose-based activity recognition
- Custom threat dataset
- Multi-camera processing
- Edge deployment
- Mobile notifications
- WebSockets
- stronger tracking
- privacy-preserving storage
