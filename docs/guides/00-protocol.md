# Shared experimental protocol

> [`NOTICE-EVALUATION.md`](../NOTICE-EVALUATION.md) — authorized review and defensive testing only.

This page is the common setup for all ten vectors. Per-vector stimulus details are in the numbered guides.

## Threat model (what we were measuring)

Primary adversary: someone who wants age-restricted content without legitimate face-based verification. Identity-document and credit-card flows were **out of scope**.

Adversaries are grouped by the **minimum capability** a vector requires:

| Class | Barrier we treated as the cutoff |
| --- | --- |
| Trivial | A single physical artifact; no software toolchain |
| Technical | Install and configure consumer or open-source desktop software on a stock device; device trust boundary intact |
| Device-level | Subvert device trust (unlocked bootloader, rooted phone, custom kernel camera device) |

Two vectors are dual-class: for the reusable passkey (vector 9), **acquisition** is device-level and **reuse** of a shared credential is trivial; for client-side tampering (vector 10), **building** the extension is technical and **installing** it is trivial.

## Apparatus

| Item | What we used |
| --- | --- |
| Desktop | ThinkPad E14 Gen 7, Linux |
| Phone | Google Pixel 6, Android 13 (the camera of the phone path) |
| Filter source (vector 4) | An Android phone running the age lens, its screen mirrored to the laptop over USB |
| Lighting | Indoor, ~200 lux (smartphone light-meter app) |
| Browser sessions | Fresh profile per trial; cookies cleared |

We do not publish OS hardening, proxy, or intercept-tool configuration.

## Two input paths

Where a service accepted both, we tested two ways the stimulus reached the verifier. They are **not** the same artifact from a detector’s point of view:

1. **Phone recapture.** Stimulus on the laptop display; phone camera aimed at that screen from about 20–30 cm. Introduces recapture (moiré, refresh) artifacts.
2. **Software camera.** Stimulus composed on the desktop and offered to the verification browser as a camera device at 1920×1080 / 60 fps. Avoids recapture artifacts.

Results for the two paths were recorded separately.

We do not document how to install or name virtual-camera software.

## Trial protocol and scoring

- Each service × vector cell was attempted **five times** under the same lighting and apparatus.
- Success means the service returned an **adult / verified** outcome (or issued a reusable credential, for vector 9).
- **Controls.** For every service and input path, an author presented their own face directly to the camera, with no artifact, filter, screen or virtual camera in the path, under the same hardware, lighting, fresh-session procedure and five repetitions. A service's attack resistance is read only relative to its own control.
- We report **x/5**: `x` successful bypasses out of the five attempts. In every successful cell the first attempt already succeeded (paper Section 6.3).
- A new browser session was required because several services rate-limit retries inside one cookie jar.

A cell is a **failure of the service** (from our measurement) if any of the five trials succeeded. A cell is a **resistance** result only if all five failed under these conditions.

## Liveness: what each stimulus can answer

Operators responded to on-screen prompts with whatever the stimulus allowed. This table is a capability map, not instructions.

| Stimulus | Head turn | Blink | Mouth | Dynamic (live face) |
| --- | --- | --- | --- | --- |
| Printed photograph | pose by tilting the print | no | no | no |
| Screen display | swap among posed stills | no | no | no |
| Aging filter | yes (live face) | yes | yes | yes |
| 3D head model | yes (operator) | yes | yes | yes |
| Real-time deepfake | yes (live face) | yes | yes | yes |
| Pre-recorded video | yes if in the clip | yes if in the clip | yes if in the clip | no (replay) |
| Android camera substitute | same as the replay clip | same | same | no (replay) |

Vector 8 uses the same inputs as the other software-camera vectors. Vector 9 does not present a face after the credential exists, and vector 10 presents no stimulus to the camera at all.

## Targets (how services were reached)

We used:

- Vendor **public demos** and **free trials** when they existed
- Otherwise, **researcher-controlled accounts** on consumer platforms that embed a face-based check

We do not list vendor or platform names in this artifact. Several integrations of the same vendor were tested when configuration (liveness threshold, session handling) might differ.

## What counts as in-scope vs omitted

In-scope for reviewers: apparatus, lighting, paths, scoring, stimulus class, liveness map, disclosure.

Omitted on purpose: exploit code, vendor URLs, rooting/kernel procedures, camera-evasion pipelines, password-manager sharing steps.
