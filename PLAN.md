# vCon Box — Project Plan

A self-contained appliance that captures in-room conversations through a 360°
camera array and a multi-microphone array, then produces a structured **vCon**
(Virtual Conversation) record with analytics.

---

## 1. Goals

- **Capture** every speaker in a room with full 360° video and spatial audio.
- **Diarize** who spoke when, where they were sitting, and what they said.
- **Analyze** the conversation: sentiment, topics, talk-time balance, action
  items, questions/answers, interruptions.
- **Emit** an [IETF vCon](https://datatracker.ietf.org/doc/draft-ietf-vcon-vcon-container/)
  JSON record per session (parties, dialog, analysis, attachments).
- **Local-first**: usable in an air-gapped meeting room; cloud sync is optional.

## 2. Non-Goals (v1)

- Real-time translation / live captions UI.
- Multi-room federation.
- PSTN / SIP bridging (vCon supports it; deferred to v2).
- Face recognition of unknown persons (privacy; opt-in only).

---

## 3. Hardware

### 3.1 Enclosure
- Tabletop puck, ~180 mm diameter × 90 mm tall, machined aluminum top plate
  for thermal dissipation, acoustically transparent fabric skirt.
- Status LED ring (recording / muted / processing / error).
- Physical mute button + privacy shutter on the camera.

### 3.2 Camera
- **Primary:** dual fish-eye 360° module (e.g. two 200° sensors, back-to-back),
  4K per sensor, hardware-stitched to equirectangular.
- Global shutter preferred; rolling shutter acceptable with motion-comp.
- IR cut filter + low-light mode for dim rooms.

### 3.3 Microphone Array
- **8-channel circular MEMS array** (e.g. 8× ICS-52000 or equivalent), 60 mm
  radius, 48 kHz / 24-bit synchronous capture.
- Optional **expansion port** for an additional ceiling/lapel mic over PoE.
- AEC reference channel (loopback from speaker, if room speakers are present).

### 3.4 Compute
- SoM with NPU for on-device inference (e.g. NVIDIA Jetson Orin NX 16 GB or
  Hailo-8 + Rockchip RK3588). Target: ≥ 20 TOPS INT8.
- 256 GB NVMe for rolling capture buffer.
- Gigabit Ethernet + Wi-Fi 6; PoE+ powered (single cable install).
- TPM 2.0 for at-rest key storage.

### 3.5 BOM Targets
- Unit cost ≤ $900 at 1k volume.
- Power ≤ 25 W steady-state (PoE+ headroom).

---

## 4. Software Architecture

```
            ┌───────────────────────────────────────────────┐
            │                  vCon Box                     │
            │                                               │
   audio ──▶│  capture ──▶ DSP ──▶ ASR ──▶ diarization ──┐  │
   video ──▶│  capture ──▶ stitch ──▶ tracker ──▶ ID ────┤  │
            │                                            ▼  │
            │                                   fusion + vCon
            │                                            │  │
            │                              analytics ◀───┤  │
            │                                            ▼  │
            │                              local store / sync
            └───────────────────────────────────────────────┘
```

### 4.1 Capture Layer
- **Audio:** ALSA → ring buffer → per-channel timestamps locked to PTP/PHC.
- **Video:** V4L2 → GPU stitch (CUDA/OpenGL) → equirectangular H.265 stream.
- **Sync:** single monotonic clock; A/V drift < 10 ms over 1 hr.

### 4.2 DSP / Front-End
- Acoustic Echo Cancellation (AEC), noise suppression (RNNoise / DeepFilterNet).
- **Beamforming:** MVDR or GSC steered by DOA estimates.
- **DOA estimation:** SRP-PHAT or GCC-PHAT across the 8-mic array → bearing
  per active speaker, updated at 25 Hz.

### 4.3 Speech Pipeline
- **VAD:** Silero or WebRTC VAD per beam.
- **ASR:** Whisper-large-v3 (or distilled) on NPU; streaming partials + final
  segments. Language auto-detect.
- **Diarization:** pyannote-style embedding clustering, **fused with DOA**:
  same bearing + same voice embedding ⇒ same party.
- **Punctuation / casing:** post-ASR model.

### 4.4 Vision Pipeline
- Person detection + tracking (YOLO + ByteTrack) on the 360° frame.
- Bearing of each track relative to the box → matched to audio DOA.
- Optional face embedding (opt-in only) for cross-meeting party identity.
- Active-speaker detection cross-check (lip-motion ↔ audio).

### 4.5 Fusion
- A **Party** is created when an audio cluster and a visual track agree on
  bearing for ≥ 2 s.
- Each ASR segment is attributed to the party whose bearing matches at the
  segment midpoint; ambiguous segments stay unattributed.
- Confidence score per attribution stored on the dialog entry.

### 4.6 Analytics
- Talk-time per party, interruption count, longest monologue.
- Sentiment (utterance-level) + arc over time.
- Topic segmentation + per-topic summary (small LLM, on-device).
- Action items, decisions, open questions (LLM extractor with strict schema).
- Question-response pairing.

### 4.7 vCon Output
- Conforms to the IETF vCon JSON container.
- `parties[]` — name (if known), role, bearing, embedding ref.
- `dialog[]` — recordings (audio+video URIs), text transcript with speaker
  refs and timestamps.
- `analysis[]` — diarization, sentiment, summary, action items; each entry
  cites the model and version.
- `attachments[]` — equirectangular MP4, per-party isolated audio (optional),
  raw JSONL transcript.
- Signed (JWS) with the box's TPM-resident key; optionally encrypted (JWE).

### 4.8 Storage & Sync
- Local SQLite index + on-disk vCon files.
- Retention policy configurable; default 7 days local.
- Optional push to S3-compatible bucket or webhook on session end.

---

## 5. Privacy & Security

- **Consent prompt** announced over speaker / shown on companion app at start.
- Hardware mute + camera shutter cut power to the respective subsystems
  (verifiable by LED state, not software-only).
- All inference on-device by default; cloud features behind explicit toggle.
- vCon records signed; tamper-evident.
- PII redaction pass available before export (names, phone numbers, emails).
- GDPR: each party can request deletion ⇒ removes audio/video, keeps
  hashed analytics if user opts in.

---

## 6. APIs

- **Local REST + WebSocket** on the box:
  - `POST /sessions` start, `POST /sessions/:id/stop`
  - `GET  /sessions/:id/vcon` download signed vCon
  - `WS   /sessions/:id/live` partial transcripts + analytics events
- **Webhook:** `session.completed` with vCon URL + signature.
- **MQTT** topic for fleet telemetry (health, temperature, disk).

---

## 7. Milestones

| # | Milestone                          | Exit criteria                                          |
|---|------------------------------------|--------------------------------------------------------|
| 0 | Dev rig on desktop                 | USB mic array + USB 360 cam producing synced capture   |
| 1 | Audio pipeline                     | DOA + beamform + ASR on a 4-person meeting, WER < 15%  |
| 2 | Vision pipeline                    | Stable person tracks with bearing on 360° stream       |
| 3 | Fusion + diarization               | Speaker attribution accuracy ≥ 90% in 4-party tests    |
| 4 | vCon emit                          | Signed vCon validates against IETF schema              |
| 5 | Analytics                          | Talk-time, sentiment, action items in vCon `analysis`  |
| 6 | Hardware EVT                       | Custom PCB + enclosure, PoE power, thermals stable     |
| 7 | Pilot                              | 5 customer rooms, 30-day uptime ≥ 99%                  |

## 8. Open Questions

- Which vCon revision do we target? (track current IETF draft.)
- LLM choice for on-device summarization — Phi-4-mini vs Llama 3.2 3B?
- Do we ship with face-ID disabled by default in all jurisdictions?
- How do we handle remote participants joining via Zoom/Meet — capture room
  audio only, or bridge the call into the same vCon?

## 9. Risks

- **Acoustics:** untreated rooms degrade DOA → mitigate with adaptive
  beamforming and a ceiling-mic accessory.
- **Compute headroom:** ASR + vision + LLM on one SoM is tight; budget
  carefully and allow graceful degradation (e.g. defer summarization).
- **Privacy regulation:** two-party consent states / EU works councils may
  block deployment; need an admin policy layer.
- **Thermals:** 25 W in a sealed puck on a warm conference table — verify
  with thermal sim before EVT.
