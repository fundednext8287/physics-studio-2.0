# First Physics video render

This workflow builds a review-only Class 9 Short about inertia and Newton's First Law.

It uses an original fixed Hinglish lesson script, free Edge TTS narration with a gTTS fallback, measured word-boundary captions when Edge supplies them, and duration-based estimated phrase captions on fallback, original Pillow-drawn 2-D character poses and props, and the pinned Stickman B1 renderer. The artifact includes the MP4, narration, script, project manifest and character assets.

This is a technical candidate, not an approved channel release. It does not bypass the renderer's independent visual/audio review or user-approval gates. The prototype character art is not claimed to match the approved Ryan V4 B1 reference. This run does not test Gemini quota or AI script generation.

The workflow records measured narration and timeline duration. It fails rather than padding a short read into a fake 60-second video.


## Quality iteration 2

The second iteration uses an explicit +8% Edge TTS rate by default (override with --rate), a revised bus/inertia explanation that distinguishes the student's motion relative to the accelerating bus from a real backward force, and scene-by-scene visual directions. It also moves the headline above the actor to reduce text/character collision. Caption timing falls back to estimated phrase timing whenever the number of Edge word-boundary events does not exactly match the narration token count; this avoids silently misassigning scene captions. The report records the requested rate and whether captions are measured or estimated.
