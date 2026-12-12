# Evaluation catalog

This page lists the **ten attack vectors** of the adversarial evaluation (paper Sections 4.2 and 5.3), grouped by the minimum capability each requires.

**Reviewers:** the protocol (apparatus, scoring, per-vector method) is in [`docs/guides/`](guides/README.md). Read [`docs/NOTICE-EVALUATION.md`](NOTICE-EVALUATION.md) first.

The bypass trials were run by hand and are reported in the paper (Tables 1, 4 and 5). This repository documents how they were designed and scored. It does not contain exploit code, payloads, toolchain install procedures or provider demo URLs, so the trials cannot be re-run from it.

## Capability model

| Class | Barrier | Vectors |
| --- | --- | --- |
| **Trivial** | A single physical artifact; no software setup | Printed photograph; screen-displayed photograph |
| **Technical** | Install and configure consumer or open-source desktop software on a stock device (small edits such as the 3D model's rendering page, no programming); the device trust boundary stays intact | Pre-recorded video; aging filter; 3D head model; real-time deepfake |
| **Device-level** | Subvert the device trust boundary (unlocked bootloader, rooted phone, custom kernel camera device) | Rooted Android virtual camera; custom V4L2 virtual camera |

Vector 8 is the software-camera path with a differently named camera device, so paper Table 4 reports its trials (against the one provider that detected common virtual cameras) in the *Technical — Virtual Camera* columns.

Two vectors span classes, because the person who builds the bypass need not be the person who uses it:

- **Reusable credential (vector 9):** acquisition is device-level; reuse of a shared credential is trivial for the recipient.
- **Client-side tampering (vector 10):** building the browser extension is technical; installing a finished extension is trivial.

## The ten vectors

| # | Vector | Class | What it tests | Guide |
| --- | --- | --- | --- | --- |
| 1 | Printed photograph | Trivial | Presentation-attack detection and liveness against a static print | [01](guides/01-printed-photograph.md) |
| 2 | Screen-displayed photograph | Trivial | The same, with a monitor as the presentation surface | [02](guides/02-screen-display.md) |
| 3 | Pre-recorded video | Technical | Replay of an adult face, including scripted liveness actions | [03](guides/03-prerecorded-video.md) |
| 4 | Aging filter | Technical | A live face with an age-morph lens still satisfying liveness | [04](guides/04-aging-filter.md) |
| 5 | 3D head model | Technical | A synthetic rigged head answering prompts | [05](guides/05-3d-head-model.md) |
| 6 | Real-time deepfake | Technical | A live face swap still passing liveness | [06](guides/06-realtime-deepfake.md) |
| 7 | Rooted Android virtual camera | Device-level | Camera-framework substitution below the application | [07](guides/07-rooted-android-camera.md) |
| 8 | Custom V4L2 virtual camera | Device-level | A virtual camera that is not identifiable as a streaming-app camera | [08](guides/08-custom-v4l2-camera.md) |
| 9 | Reusable passkey export and distribution | Device-level acquire / trivial reuse | Non-transferability of passkey-based age credentials under ordinary password-manager sharing, without breaking FIDO2 | [09](guides/09-reusable-passkey.md) |
| 10 | Client-side tampering via browser extension | Technical build / trivial reuse | Whether a server trusts an age that the client computed and reported | [10](guides/10-client-side-tampering.md) |

Headline outcomes reported in the paper: every tested provider fell to at least one vector; five fell to a trivial vector alone; device-level camera substitution defeated 17 of 18 providers from a browser; the one provider with virtual-camera detection still failed vector 8.

## Provider names

The paper names the eighteen providers and eleven consumer platforms it evaluated, and reports per-provider outcomes in Tables 4–6. The guides here describe vectors, not providers, and do not repeat those names or link to provider demos. The prevalence detectors in [`analysis/prevalence/avp/`](../analysis/prevalence/avp/) are named after the providers they recognise, because a detector is a provider signature.

## Not in this repository

- Browser extensions or scripts that change the age a client reports, swap selfie bytes, forge success tokens or skip liveness
- Rooting, kernel-module or virtual-camera evasion pipelines
- Password-manager sharing playbooks
- Deepfake, 3D-model or aging-filter configuration files
- Raw traffic captures (they contain tokens and biometric data)

## Using this catalog

If you operate an age-verification service, the ten rows are a **defensive test-plan outline** for systems you are authorised to test: liveness that rejects prints, camera-source attestation, non-exportable credentials, and server-side verification of any age the client reports.
