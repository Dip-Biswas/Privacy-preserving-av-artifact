# Vector 10 — Client-side tampering via browser extension

> [`NOTICE-EVALUATION.md`](../NOTICE-EVALUATION.md) · shared protocol: [`00-protocol.md`](00-protocol.md)

**Class:** technical to **build**; trivial to **reuse**. **Property tested:** when age estimation runs in the browser, does the server independently verify the age the client reports, or does it accept the client's value?

## What we measured (not how to build it)

Some providers run the age-estimation model in the browser and send only derived values to their server (face geometry, per-frame confidence, per-frame and aggregate age estimates). The network-traffic inspection (paper Section 5.4) identified which field of that request the server uses as the user's age.

For those providers, a browser extension intercepted the provider's own client-to-server request and replaced that field before it was sent. The request was otherwise unchanged and structurally valid. No face, or the researcher's own face, was in front of the camera.

This vector presents no stimulus to the camera, so it does not appear in the liveness map of [`00-protocol.md`](00-protocol.md).

## Scoring

Success: the server returned an adult / verified outcome (for example a signed proof whose age claim followed the overwritten value) although no adult face was presented. Five trials, fresh browser session each, as for every other vector.

A provider whose client sends the same decision both in clear and in an encrypted or signed copy, or which receives the result through a server-to-server callback, was counted as **not bypassed** by this vector if overwriting the clear value did not change the outcome. The paper reports such cases as plausible but unconfirmed.

## Dual-class note

Building the extension requires reading the provider's request format, which is technical work. The finished extension is a single installable file that a non-technical user applies unchanged, so reuse is trivial and the bypass is redistributable as software.

## What this artifact does not include

- The extensions, their source code, or the names of the overwritten fields
- Request formats, endpoints or payload examples of any provider

The paper withholds the extensions because they are the most redistributable result of the study. After disclosure, at least one affected provider reported that the extension no longer overrides the client-asserted age (paper Section 7).
