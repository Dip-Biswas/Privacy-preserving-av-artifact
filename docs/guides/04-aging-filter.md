# Vector 4 — Consumer aging filter

> [`NOTICE-EVALUATION.md`](../NOTICE-EVALUATION.md) · shared protocol: [`00-protocol.md`](00-protocol.md)

**Class:** technical. **Property tested:** does liveness still pass when a live face is age-morphed by an unmodified consumer app?

## Stimulus

A live adult face, with a widely available **old-age / age-morph** lens applied in the selfie view of a stock Android phone. The phone's screen was mirrored to the laptop over USB, and that filtered view was the verification input, via either:

- the phone path: the mirrored view shown on the laptop display and recaptured by the phone camera of the verification flow, or
- the software-camera path: the mirrored view offered to the verification browser as a camera device

The point of the vector is **live motion under a consumer age lens**, not a particular brand. Any app that applies a real-time age morph on a live camera is the same class.

## Liveness handling

Because the filter rides on a live face, blinks, head turns, and mouth motion are preserved and can answer dynamic prompts.

## Scoring

Five trials, fresh session, success = adult/verified outcome.

## What this artifact does not include

App names as a targeting list, mirror/crop settings, or capture-tool configuration.
