# Agnes Video Generator — Physics Studio production route

This folder contains the first production-ready *content package* for the Agnes browser workflow. It does not claim that an MP4 has been generated.

## Android-only operating path

1. Open the official browser Studio: https://video.lichuanyang.top/en/studio
2. Obtain a free Agnes AI API key at https://platform.agnes-ai.com and enter it in the Studio's API key settings. Do not put the key in this repository, a prompt, a public issue, or a GitHub commit.
3. Choose **Manuscript video** for the five-minute lesson, or **Multi-shot story** if you want to adjust the shot plan in the interface.
4. Use the settings below. The free model is documented as 4–12 second 720p clips; longer videos are assembled from multiple shots.
5. Paste `newtons-first-law-manuscript.md` as the manuscript. Set the visual instructions from the prompt below.
6. Enable narration and subtitles. Select Hindi (India) or the closest Hindi voice available; retain English scientific terms as written.
7. Generate, wait for the queue, preview the result, and export MP4 to your phone.

## Visual direction prompt

Create a polished, cinematic 2D/3D hybrid educational animation for Indian school students, 16:9 landscape, with one consistent 14-year-old Indian student character named Aarav across every shot. Aarav has short black hair, warm brown skin, a teal hoodie, dark trousers and a small navy backpack. Keep his face, hairstyle, clothes, age and proportions identical in every scene. Use expressive facial animation, clear body language, dynamic camera framing, environmental motion, object interactions and purposeful transitions. Use 0–2 background characters only when needed.

The story takes place on a city bus, at a bus stop, and in a school physics lab. Show a bus moving smoothly, then braking; show Aarav and his backpack continuing forward relative to the bus; then show a safe seat-belt demonstration using a toy figure and a model bus. Do not show a person being injured. Do not add floating labels, fake equations, incorrect vectors, or unreadable text. Leave clean negative space for captions.

Physics must be scientifically accurate: inertia is resistance to a change in state of motion; Newton's first law applies when the net external force is zero; the bus and passenger change motion differently because of forces and inertia. Do not imply that inertia is a force. Use the exact equation only as an educational title card: ΣF = 0 ⇒ a = 0 (for constant mass in an inertial frame). Keep all on-screen text minimal and correctly spelled.

Narration language: natural Hinglish (Hindi in Latin script with English physics terms). Energetic, friendly teacher-storyteller delivery; medium-fast pace; clear pronunciation; not robotic. Use the supplied manuscript as the source of truth. Do not invent statistics or extra scientific claims.

## Target output

- Long: approximately 300 seconds, 16:9, 720p, MP4.
- Captions: Hindi/Hinglish narration, readable high-contrast, safe margins.
- Verify before publishing: consistent Aarav design, meaningful movement in most shots, correct bus/passenger motion, legible captions, narration sync, complete decode and no missing shots.

## Important constraints

- The public README documents free Agnes models and a shared queue; queue saturation can delay generation.
- The free video model is documented at 4–12 seconds and 720p. The full lesson is assembled from shots; it is not one five-minute generation.
- A character reference image can help consistency but cannot guarantee perfect identity in every frame.
- This package is a production input, not proof of a rendered or visually approved MP4.
