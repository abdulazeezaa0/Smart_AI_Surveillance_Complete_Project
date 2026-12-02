# Test Plan

| ID | Scenario | Expected result |
|---|---|---|
| T01 | Start camera | Camera opens |
| T02 | Camera unavailable | Clear error |
| T03 | Person visible | Person detected |
| T04 | Multiple people | Multiple boxes/IDs |
| T05 | Low confidence | Detection filtered |
| T06 | Enter restricted zone | High-severity event |
| T07 | Possible fall | Fall event after confirmation |
| T08 | Low movement | Inactivity event after threshold |
| T09 | Repeated alert | Cooldown prevents spam |
| T10 | Siren | Local alarm activates |
| T11 | Dashboard | Loads successfully |
| T12 | Events page | Events listed |
| T13 | Database | Events persist |
| T14 | Camera disconnect | System stops cleanly |
| T15 | Model unavailable | Clear model error |

Record actual values for precision, recall, mAP, FPS and latency only after measurement.
