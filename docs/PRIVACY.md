# Privacy / network measurement

How the network-traffic inspection of the paper (Sections 5.4 and 6.4, Table 6, Appendix B) was done, as a checklist for repeating it on a service you are authorised to test.

This repository does **not** include captures from live sessions: they contain session tokens and biometric payloads. Store your own traces privately.

## How traffic was recorded in the paper

- **Proxy.** The verification flows ran through Burp Suite as an intercepting proxy.
- **HTTP.** The Logger++ extension recorded every request and response, including request bodies, so that uploads of images or video could be identified.
- **WebSockets.** A WebSocket traffic monitor and exporter extension saved the frames of every WebSocket channel, so that frame streaming and pushed results could be read after the session.
- **Exception.** For one provider (Veriff) a HAR export from the browser (DevTools → Network → preserve log → export HAR) was used instead of the proxy recording.
- **Client-side age gates.** Browser developer tools were used to check whether a consumer platform's age gate is enforced by the server or only hidden in the page.

## What was measured for each flow

| Axis | Question | Where to look |
| --- | --- | --- |
| Where estimation runs | Is the age estimated on the device, or is the face sent to a server? | Model files downloaded by the page; requests that carry image or video data |
| How data is sent | Single image, several images or a stream; base64 in JSON or a multipart upload; encrypted before upload or not | Request bodies and `Content-Type`; WebSocket frames |
| Real-time streaming | Are camera frames streamed over a WebSocket while the user is on camera? | WebSocket channels opened during capture and the size of their frames |
| Whether the verdict is exposed | Does the client receive an age value, a confidence score or a pass/fail flag it could alter, or only an opaque or signed result that the relying party checks? | Responses and pushed frames after the upload; how the result reaches the relying party (redirect, `postMessage`, server callback) |
| Retention | Does the service appear to keep the image or video after the check? | Media URLs returned to the client and whether they still resolve later |
| Third parties | Are analytics, fingerprinting or IP-geolocation services contacted, and are they disclosed? | Hostnames of all requests during the flow, compared with the privacy policy |
| Access control | Are uploaded media or result channels reachable without authentication? | Whether a media URL or a WebSocket channel works with only an identifier |

Attackers who never present a real face do not pay these privacy costs; honest users do.

## Repeating the measurement

1. Use a demo, a free trial or a site **you are authorised to test**.
2. Record the flow through an intercepting proxy as above, or export a HAR from the browser. Export WebSocket frames separately.
3. Redact cookies, tokens and image bytes before sharing anything.
4. Classify each host as first party, CDN, analytics or biometric processor, and answer the questions in the table.

Do not replay captured success tokens against production sites; that is out of scope for this artifact.

## Reading a HAR without extra tools

A HAR is JSON. After redaction you can list hostnames:

```bash
python -c "import json,sys; h=json.load(open(sys.argv[1]));
print(sorted({e['request']['url'].split('/')[2] for e in h['log']['entries']}))" capture.har
```
