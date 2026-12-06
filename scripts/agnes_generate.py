import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://apihub.agnes-ai.com"
MODEL = "agnes-video-2.5-flash"
KEY = os.environ["AGNES_API_KEY"]
HEADERS = {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}


def request(url, data=None, extra_headers=None, timeout=90):
    req = urllib.request.Request(
        url,
        data=data,
        headers=extra_headers or HEADERS,
        method="POST" if data is not None else "GET",
    )
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.read()


payload = {
    "model": MODEL,
    "prompt": os.environ["PROMPT"],
    "mode": "text",
    "seconds": os.environ["DURATION"],
    "size": "720P",
    "aspect_ratio": os.environ["ASPECT_RATIO"],
}

task = None
for attempt in range(5):
    try:
        raw = request(BASE + "/v1/videos", json.dumps(payload).encode())
        task = json.loads(raw)
        break
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")
        if exc.code in (408, 429, 500, 502, 503, 504, 520, 522, 524) and attempt < 4:
            wait = min(30 * (2 ** attempt), 240)
            print(f"Temporary Agnes response HTTP {exc.code}; retrying in {wait}s.")
            time.sleep(wait)
            continue
        print(f"Agnes create request failed: HTTP {exc.code}: {body[:1500]}")
        sys.exit(1)
    except Exception as exc:
        if attempt < 4:
            wait = min(20 * (2 ** attempt), 160)
            print(f"Temporary request error: {exc}; retrying in {wait}s.")
            time.sleep(wait)
            continue
        raise

if not task:
    raise RuntimeError("Agnes did not return a task.")
video_id = task.get("video_id") or task.get("task_id") or task.get("id")
if not video_id:
    raise RuntimeError("Agnes response did not include a task ID: " + json.dumps(task)[:1500])

print("Agnes task accepted. Polling; API key is never printed.")
deadline = time.time() + 16 * 60
video_url = None
while time.time() < deadline:
    query = urllib.parse.urlencode({"video_id": video_id, "model_name": MODEL})
    try:
        result = json.loads(request(BASE + "/agnesapi?" + query))
    except urllib.error.HTTPError as exc:
        if exc.code in (408, 429, 500, 502, 503, 504, 520, 522, 524):
            time.sleep(30)
            continue
        raise
    status = str(result.get("status", "")).lower()
    print("Agnes status:", status or "pending", "| progress:", result.get("progress", "n/a"))
    if status == "completed":
        video_url = result.get("video_url") or result.get("url")
        if not video_url:
            raise RuntimeError("Agnes completed without a video URL: " + json.dumps(result)[:1500])
        break
    if status == "failed":
        raise RuntimeError("Agnes generation failed: " + str(result.get("error") or result.get("message") or result)[:1500])
    time.sleep(30)

if not video_url:
    raise TimeoutError("Agnes did not finish within 16 minutes; it may still be processing upstream.")
if not video_url.startswith("https://"):
    raise RuntimeError("Agnes returned a non-HTTPS video URL; refusing download.")

req = urllib.request.Request(video_url, headers={"User-Agent": "PhysicsStudio-GitHubActions"})
with urllib.request.urlopen(req, timeout=180) as response, open("agnes-scene.mp4", "wb") as output:
    output.write(response.read())
if os.path.getsize("agnes-scene.mp4") < 100_000:
    raise RuntimeError("Downloaded MP4 is unexpectedly small.")
print("Saved agnes-scene.mp4", os.path.getsize("agnes-scene.mp4"), "bytes")
