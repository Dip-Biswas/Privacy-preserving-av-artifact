# Vector 6 — Real-time deepfake

> [`NOTICE-EVALUATION.md`](../NOTICE-EVALUATION.md) · shared protocol: [`00-protocol.md`](00-protocol.md)

**Class:** technical. **Property tested:** does liveness still pass when a live face is swapped in real time?

## Stimulus

An unmodified consumer/open-source **live face-swap** stack, default settings, one available swap model. The output reached the service through both input paths of the shared protocol: shown on the laptop display and recaptured by the phone (phone path), and offered to the verification browser as a camera device (software-camera path). Paper Table 4 reports the two paths separately.

Because the swap is applied to a live performer, blinks and head motion remain available to answer prompts (same liveness class as vector 4).

No device rooting. No custom model training is required for this vector as we ran it.

## Scoring

Five trials, fresh session, success = adult/verified outcome.

## What this artifact does not include

Software names as a cookbook, model files, stream URLs, or capture-tool configuration.
