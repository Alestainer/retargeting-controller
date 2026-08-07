import { createHash } from "node:crypto";
import { cp, mkdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const modelPath = path.join(root, "public/models/hand_landmarker.task");
const modelUrl = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task";
const expectedSha = "fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1";

await mkdir(path.dirname(modelPath), { recursive: true });
let model;
try {
  model = await readFile(modelPath);
} catch {
  const response = await fetch(modelUrl);
  if (!response.ok) throw new Error(`Could not download hand model: ${response.status}`);
  model = Buffer.from(await response.arrayBuffer());
  await writeFile(modelPath, model);
}
const actualSha = createHash("sha256").update(model).digest("hex");
if (actualSha !== expectedSha) {
  throw new Error(`Hand model checksum mismatch: ${actualSha}`);
}

const wasmSource = path.join(root, "node_modules/@mediapipe/tasks-vision/wasm");
const wasmTarget = path.join(root, "public/vendor/mediapipe");
await mkdir(wasmTarget, { recursive: true });
await cp(wasmSource, wasmTarget, { recursive: true, force: true });
