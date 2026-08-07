/// <reference lib="webworker" />
import { FilesetResolver, HandLandmarker } from "@mediapipe/tasks-vision";

let landmarker: HandLandmarker | undefined;
self.onmessage=async(event:MessageEvent<{type:string;wasmBase?:string;modelUrl?:string;bitmap?:ImageBitmap;timestampMs?:number}>)=>{
  const message=event.data;
  try {
    if(message.type==="init"){
      const files=await FilesetResolver.forVisionTasks(message.wasmBase!);
      landmarker=await HandLandmarker.createFromOptions(files,{baseOptions:{modelAssetPath:message.modelUrl!},runningMode:"VIDEO",numHands:1,minHandDetectionConfidence:.45,minHandPresenceConfidence:.4,minTrackingConfidence:.4});
      self.postMessage({type:"ready"});
    } else if(message.type==="frame"&&message.bitmap&&landmarker){
      const result=landmarker.detectForVideo(message.bitmap,message.timestampMs!);
      message.bitmap.close();
      const landmarks=result.landmarks[0]?.map(point=>({x:point.x,y:point.y,z:point.z}))??[];
      self.postMessage({type:"result",timestampMs:message.timestampMs,landmarks});
    }
  }catch(error){message.bitmap?.close();self.postMessage({type:"error",message:error instanceof Error?error.message:String(error)});}
};
