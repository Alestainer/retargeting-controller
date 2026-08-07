import { FilesetResolver, HandLandmarker } from "@mediapipe/tasks-vision";
import type { Landmark } from "./landmarks";

export class VisionClient {
  private landmarker?: HandLandmarker;
  ready = false;
  onResult?: (timestampMs: number, landmarks: Landmark[]) => void;
  onError?: (message: string) => void;

  async initialize() {
    try {
      const files = await FilesetResolver.forVisionTasks(
        new URL("vendor/mediapipe/", document.baseURI).href,
      );
      this.landmarker = await HandLandmarker.createFromOptions(files, {
        baseOptions: {
          modelAssetPath: new URL(
            "models/hand_landmarker.task",
            document.baseURI,
          ).href,
        },
        runningMode: "VIDEO",
        numHands: 1,
        minHandDetectionConfidence: 0.4,
        minHandPresenceConfidence: 0.35,
        minTrackingConfidence: 0.35,
      });
      this.ready = true;
    } catch (error) {
      this.ready = false;
      this.onError?.(error instanceof Error ? error.message : String(error));
    }
  }

  detect(video: HTMLVideoElement, timestampMs: number) {
    if (!this.landmarker || !this.ready) return;
    try {
      const result = this.landmarker.detectForVideo(video, timestampMs);
      const landmarks =
        result.landmarks[0]?.map((point) => ({
          x: point.x,
          y: point.y,
          z: point.z,
        })) ?? [];
      this.onResult?.(timestampMs, landmarks);
    } catch (error) {
      this.ready = false;
      this.onError?.(error instanceof Error ? error.message : String(error));
    }
  }

  dispose() {
    this.landmarker?.close();
  }
}
