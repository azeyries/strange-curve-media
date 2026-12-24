# Phase 1 findings (verified 10 Dec 2026)

| Component | Verdict | Evidence / limits |
|---|---|---|
| HyperFrames (HeyGen) | **Used** for rendering | Apache 2.0, "no per-render fees or commercial-use thresholds"; renders HTML/canvas to MP4 via headless Chrome + FFmpeg. Tested here: 1080x1920 30 fps renders. Telemetry disabled. |
| Kokoro-82M (kokoro-onnx 0.4.9) | **Used** for narration | Apache 2.0 weights and voices. CPU-only, ~1 min per video. Voices `af_heart` and `am_michael`, alternating per Short (owner's choice). |
| FFmpeg | **Used** | mux, loudness, QC probes. |
| GSAP | bundled with HyperFrames | GSAP "Standard no-charge licence" (commercial use allowed). |
| Agnes AI video | **Not used** | Free API exists but no published commercial-use terms; Video 2.0 free offer ended; output 1152x768 landscape (poor for 9:16). Re-check later. |
| Higgsfield | **Not usable at $0** | Free plan has no credit allowance and outputs carry a visible watermark. |
| Free AI *video* in general | **Blocking at $0** | No free, commercial, watermark-free, API-accessible text-to-video found; free GitHub runners have no GPU. Substitute: real footage/photos + AI stills animated in the renderer. |
| Cloudflare Workers AI, FLUX.1 schnell | **Planned** (needs owner account) | 10,000 neurons/day free, requests blocked (not billed) on the free plan beyond that; ~60 neurons per 768x1344 image, so ~150 images/day. Apache 2.0 model. |
| NASA Image and Video Library | **Used** | No key. NASA media generally not copyrighted; no logos/endorsement. |
| Wikimedia Commons | **Used** | Only PD/CC0/CC BY accepted (SA/NC/ND rejected). Rate-limits shared IPs (429 seen in the build sandbox); uses standard thumbnail sizes and backoff. |
| Pexels API | **Planned** (needs owner key) | Free; 200 req/h, 20k/month; commercial use OK; credit Pexels + creator. |
| Pollinations | Not used | Anonymous tier adds a logo; ToS unclear on commercial use. |
| YouTube Data API | **Integration written** | `videos.insert` costs 1 unit of a dedicated upload quota (100/day). Google has required an API compliance audit to lift the private-only lock on uploads from unverified projects created after 28 Jul 2020; Treat uploads as private-only until the owner's project passes the free audit; the uploader reads back the privacy YouTube actually applied and logs it. |
| Instagram Graph API (Reels) | **Integration written** | Needs IG professional account linked to the FB Page, `instagram_content_publish`; Standard Access works for a business the owner manages (no App Review). 100 API posts / 24 h. |
| Facebook Page Reels | **Integration written** | Graph API `video_reels` with rupload; Page token from the owner's Meta app. |
| TikTok Content Posting API | **Private-only until audit** | "All content posted by unaudited clients will be restricted to private viewing mode." The system posts SELF_ONLY and logs `private_draft`; owner flips to public in the app, or applies for audit. |
| GitHub Actions | **Used** | Private repo: 2,000 free minutes/month; render ~15-25 min/video on a 2-core runner, about 600-750 min/month at 1/day. |
| Claude scheduled tasks | **Used** for the editor/analyst | Runs in the cloud on the owner's Claude plan usage; not an API key. |
