# UML / Diagrams

## Use Case

```mermaid
flowchart LR
Admin --> Dashboard
Operator --> Dashboard
Camera --> AIEngine
AIEngine --> AlertManager
AIEngine --> Database
AlertManager --> Operator
```

## Sequence

```mermaid
sequenceDiagram
Camera->>OpenCV: Video frame
OpenCV->>YOLO: Frame
YOLO->>Tracker: Detections
Tracker->>Behavior: Tracked objects
Behavior->>Decision: Events
Decision->>Alert: Confirmed threat
Decision->>Database: Save event
Database->>Dashboard: Event history
```

## Activity

```mermaid
flowchart TD
A[Start] --> B[Capture frame]
B --> C[Detect objects]
C --> D[Track people]
D --> E[Analyze events]
E --> F{Threat confirmed?}
F -- No --> B
F -- Yes --> G[Trigger alert]
G --> H[Store event]
H --> B
```
