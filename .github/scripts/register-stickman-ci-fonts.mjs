// Give the upstream canvas tests deterministic, locally installed font faces.
// Register regular and bold condensed DejaVu Sans under the generic family so
// canvas uses stable glyph metrics in both parent and spawned test processes.
import { createRequire } from 'node:module';
import { existsSync } from 'node:fs';

const rendererPackage = new URL(
  '../../.agents/skills/directing-stickman-videos/upstream/skills/directing-stickman-videos/package.json',
  import.meta.url,
);
const require = createRequire(rendererPackage);
const { createCanvas, GlobalFonts } = require('@napi-rs/canvas');
const fontPaths = [
  '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf',
  '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf',
];

for (const fontPath of fontPaths) {
  if (!existsSync(fontPath)) {
    throw new Error(`Required deterministic CI font is missing: ${fontPath}`);
  }
  if (!GlobalFonts.registerFromPath(fontPath, 'sans-serif')) {
    throw new Error(`Could not register deterministic CI font: ${fontPath}`);
  }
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
console.error(`Registered DejaVu Sans Condensed regular/bold for deterministic B4 text tests (${visiblePixels} visible pixels).`);
