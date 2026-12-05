// Give the upstream canvas tests a deterministic font on hosted Linux runners.
// The B4 typography tests use the generic "sans-serif" family; relying on the
// runner's implicit font fallback made their pixel-isolation checks fail.
//
// Resolve the renderer dependency from its actual package directory. NODE_OPTIONS
// propagates this preload into child processes whose cwd may be a temp directory.
import { createRequire } from 'node:module';
import { existsSync } from 'node:fs';

const rendererPackage = new URL(
  '../../.agents/skills/directing-stickman-videos/upstream/skills/directing-stickman-videos/package.json',
  import.meta.url,
);
const require = createRequire(rendererPackage);
const { createCanvas, GlobalFonts } = require('@napi-rs/canvas');
const fontPath = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';

if (!existsSync(fontPath)) {
  throw new Error(`Required deterministic CI font is missing: ${fontPath}`);
}
if (!GlobalFonts.registerFromPath(fontPath, 'sans-serif')) {
  throw new Error(`Could not register deterministic CI font: ${fontPath}`);
}

const canvas = createCanvas(320, 96);
const context = canvas.getContext('2d');
context.lang = 'en';
context.font = 'bold 25px sans-serif';
context.fillStyle = '#fff';
context.fillText('B4 typography font check', 8, 48);
const pixels = context.getImageData(0, 0, canvas.width, canvas.height).data;
let visiblePixels = 0;
for (let i = 3; i < pixels.length; i += 4) {
  if (pixels[i] > 0) visiblePixels += 1;
}
if (visiblePixels < 100) {
  throw new Error(`Registered CI font produced too few visible pixels: ${visiblePixels}`);
}
// Keep diagnostics off stdout: upstream tests parse child-process stdout as JSON.
console.error(`Registered DejaVu Sans for deterministic B4 text tests (${visiblePixels} visible pixels).`);
