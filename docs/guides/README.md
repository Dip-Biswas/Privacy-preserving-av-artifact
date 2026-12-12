# Evaluation guides (reviewer protocol)

> Read [`docs/NOTICE-EVALUATION.md`](../NOTICE-EVALUATION.md) first. These pages document experimental protocol. They are not lab manuals for bypassing age gates.

Each guide answers: **what we presented**, **how we scored it**, and **what liveness the stimulus can answer**. None of them ship exploit code.

| Guide | Vector | Class |
| --- | --- | --- |
| [00-protocol](00-protocol.md) | Shared apparatus, input paths, scoring | — |
| [01-printed-photograph](01-printed-photograph.md) | Printed photograph | Trivial |
| [02-screen-display](02-screen-display.md) | Screen-displayed photograph | Trivial |
| [03-prerecorded-video](03-prerecorded-video.md) | Pre-recorded video | Technical |
| [04-aging-filter](04-aging-filter.md) | Aging filter | Technical |
| [05-3d-head-model](05-3d-head-model.md) | 3D head model | Technical |
| [06-realtime-deepfake](06-realtime-deepfake.md) | Real-time deepfake | Technical |
| [07-rooted-android-camera](07-rooted-android-camera.md) | Rooted Android virtual camera | Device-level |
| [08-custom-v4l2-camera](08-custom-v4l2-camera.md) | Custom V4L2 virtual camera | Device-level |
| [09-reusable-passkey](09-reusable-passkey.md) | Reusable passkey distribution | Device-level acquire / trivial reuse |
| [10-client-side-tampering](10-client-side-tampering.md) | Client-side tampering via browser extension | Technical build / trivial reuse |

Catalog of properties (no protocol): [`docs/ATTACKS.md`](../ATTACKS.md).
