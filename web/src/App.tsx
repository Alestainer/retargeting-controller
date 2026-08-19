import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { MappingPlan, Sample } from "./core/contracts";
import { HAND_TOPOLOGY } from "./features/handTopology";
import { LandmarkGeometryExtractor } from "./features/landmarkGeometry";
import { executeMapping } from "./mapping/executor";
import { assignSourceToTarget as editMapping } from "./mapping/planEditor";
import { createRandomMapping } from "./mapping/randomMapping";
import { normalizeExpectedRanges } from "./processing/expectedRange";
import type { Landmark, LandmarkObservation } from "./recognition/landmarks";
import { syntheticHand } from "./recognition/syntheticHand";
import { VisionClient } from "./recognition/visionClient";
import { drawHand } from "./rendering/handOverlay";
import { RobotRenderer } from "./rendering/robotRenderer";
import { EMBODIMENTS, type EmbodimentId } from "./simulation/embodiments";
import { ARM_PORTS, SimulationClient } from "./simulation/simulationClient";

type RunState="loading"|"ready"|"waiting"|"running"|"paused"|"lost"|"error";
const extractor=new LandmarkGeometryExtractor(HAND_TOPOLOGY);
const synthetic=new URLSearchParams(location.search).get("synthetic")==="1";
const INITIAL_SEED=crypto.getRandomValues(new Uint32Array(1))[0]!;
const INITIAL_PLAN=createRandomMapping(extractor.schema,ARM_PORTS,INITIAL_SEED);

export default function App(){
 const videoRef=useRef<HTMLVideoElement>(null),overlayRef=useRef<HTMLCanvasElement>(null),robotRef=useRef<HTMLCanvasElement>(null),visionRef=useRef<VisionClient|undefined>(undefined),simulationRef=useRef<SimulationClient|undefined>(undefined),rendererRef=useRef<RobotRenderer|undefined>(undefined),streamRef=useRef<MediaStream|undefined>(undefined),cameraFrameRef=useRef(0),sequenceRef=useRef(0),planRef=useRef<MappingPlan>(INITIAL_PLAN),pausedRef=useRef(false),highlightedSourceRef=useRef<string|undefined>(undefined),latestPointsRef=useRef<readonly Landmark[]>([]);
 const [state,setState]=useState<RunState>("loading"),[detail,setDetail]=useState("Loading browser runtimes…"),[seed,setSeed]=useState(INITIAL_SEED),[plan,setPlan]=useState(INITIAL_PLAN),[paused,setPaused]=useState(false),[physicsReady,setPhysicsReady]=useState(false),[physicsError,setPhysicsError]=useState<string|undefined>(undefined),[cameraStarted,setCameraStarted]=useState(synthetic),[cameraStarting,setCameraStarting]=useState(false),[embodiment,setEmbodiment]=useState<EmbodimentId>("arm"),[draggedSource,setDraggedSource]=useState<string|undefined>(undefined),[hoverTarget,setHoverTarget]=useState<string|undefined>(undefined);
 const selected=useMemo(()=>ARM_PORTS.map(port=>{const assignment=plan.assignments.find(candidate=>candidate.targetId===port.id)!;return{assignment,spec:extractor.schema.specs[extractor.schema.indexById.get(assignment.sourceId)!]!,port};}),[plan]);

 const consume=useCallback((timestampMs:number,points:Landmark[])=>{if(points.length!==21){setState("lost");setDetail("Show one hand to the camera");return;}latestPointsRef.current=points;const observation:LandmarkObservation={topologyId:HAND_TOPOLOGY.id,points,confidence:new Float64Array(21).fill(1)},sample:Sample<LandmarkObservation>={timestampMs,sequence:sequenceRef.current++,value:observation};const normalized=normalizeExpectedRanges(extractor.extract(sample));drawHand(overlayRef.current!,points,extractor.schema,planRef.current!.assignments,highlightedSourceRef.current);if(pausedRef.current){setState("paused");setDetail("Control held — press Space to resume");return;}const command=executeMapping(normalized.value,planRef.current!,ARM_PORTS);simulationRef.current?.command(command.values);setState("running");setDetail("Hand detected · controlling robot");},[]);

 useEffect(()=>{const simulation=new SimulationClient();simulationRef.current=simulation;simulation.onState=q=>{setPhysicsReady(true);setPhysicsError(undefined);rendererRef.current?.setJoints(q);};simulation.onError=message=>{setPhysicsReady(false);setPhysicsError(message);};if(!synthetic){const vision=new VisionClient();visionRef.current=vision;vision.onResult=consume;vision.onError=message=>{setState("error");setDetail(`Vision: ${message}`);};void vision.initialize();}return()=>{cancelAnimationFrame(cameraFrameRef.current);visionRef.current?.dispose();simulation.dispose();streamRef.current?.getTracks().forEach(track=>track.stop());};},[consume]);

 useEffect(()=>{if(!robotRef.current)return;rendererRef.current?.dispose();rendererRef.current=new RobotRenderer(robotRef.current,plan.assignments,embodiment);return()=>rendererRef.current?.dispose();},[plan,embodiment]);
 useEffect(()=>{const currentTarget=plan.assignments.find(assignment=>assignment.sourceId===draggedSource)?.targetId;rendererRef.current?.setHighlight(hoverTarget??currentTarget);},[draggedSource,hoverTarget,plan]);
 useEffect(()=>{highlightedSourceRef.current=draggedSource;if(latestPointsRef.current.length===21&&overlayRef.current)drawHand(overlayRef.current,latestPointsRef.current,extractor.schema,plan.assignments,draggedSource);},[draggedSource,plan]);

 useEffect(()=>{if(!synthetic)return;let frame=0;const loop=(now:number)=>{consume(now,syntheticHand(now));frame=requestAnimationFrame(loop);};frame=requestAnimationFrame(loop);return()=>cancelAnimationFrame(frame);},[consume]);

 const startCamera=async()=>{if(cameraStarting||cameraStarted)return;try{setCameraStarting(true);setState("waiting");setDetail("Requesting camera permission…");const stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:"user",width:{ideal:1280},height:{ideal:720}},audio:false});streamRef.current=stream;const video=videoRef.current!;video.srcObject=stream;await video.play();setCameraStarted(true);setState("waiting");setDetail("Show one hand to control the robot");let lastVideoTime=-1;const loop=(now:number)=>{if(video.readyState>=2&&video.currentTime!==lastVideoTime){lastVideoTime=video.currentTime;visionRef.current?.detect(video,now);}cameraFrameRef.current=requestAnimationFrame(loop);};cameraFrameRef.current=requestAnimationFrame(loop);}catch(error){setState("error");setDetail(error instanceof Error?error.message:String(error));}finally{setCameraStarting(false);}};
 const remap=useCallback(()=>{const next=crypto.getRandomValues(new Uint32Array(1))[0]!;const nextPlan=createRandomMapping(extractor.schema,ARM_PORTS,next);planRef.current=nextPlan;setSeed(next);setPlan(nextPlan);simulationRef.current?.reset();setDetail(cameraStarted?"New mapping · move your hand":"New mapping ready");},[cameraStarted]);
 const assignSourceToTarget=useCallback((sourceId:string,targetId:string)=>{setPlan(current=>{const next=editMapping(current,sourceId,targetId);planRef.current=next;return next;});},[]);
 const finishDrag=()=>{highlightedSourceRef.current=undefined;setDraggedSource(undefined);setHoverTarget(undefined);};
 const changeEmbodiment=(id:EmbodimentId)=>{setEmbodiment(id);setPhysicsReady(false);setPhysicsError(undefined);simulationRef.current?.load(id);};
 const togglePause=useCallback(()=>setPaused(value=>{pausedRef.current=!value;return !value;}),[]);
 useEffect(()=>{const keys=(event:KeyboardEvent)=>{if(event.repeat)return;if(event.key.toLowerCase()==="r")remap();else if(event.code==="Space"){event.preventDefault();togglePause();}};addEventListener("keydown",keys);return()=>removeEventListener("keydown",keys);},[remap,togglePause]);
 useEffect(()=>{if(state==="loading"){const timer=setInterval(()=>{if(simulationRef.current?.ready&&(synthetic||visionRef.current?.ready)){setState("ready");setDetail(synthetic?"Synthetic source loaded":"Camera and runtimes ready");}},100);return()=>clearInterval(timer);}},[state]);

 return <main className="shell">
  <header className="intro"><div><h1>Hand → Robot</h1><p className="lede">Bend your fingers. Seven of fifteen finger bends are paired with the robot joints. Matching colors show each connection.</p><p className="byline">Weekend experiment: what if we can have sort of a universal controller for anything with just a webcam?</p></div><div className="runtime"><span>RUNS LOCALLY</span><strong>7 joints · MuJoCo</strong></div></header>
  <section className="stage">
   <article className="panel source"><PanelTop index="01" title="Your hand" tag={synthetic?"SYNTHETIC":"MEDIAPIPE"}/><div className="viewport camera"><video ref={videoRef} muted playsInline/><canvas ref={overlayRef}/>{!synthetic&&!cameraStarted&&<div className="camera-gate"><p>Camera input is off</p><button className="start" disabled={cameraStarting} onClick={startCamera}>{cameraStarting?"Requesting access…":"Enable camera"} <span>↗</span></button><small>Your video stays on this device.</small></div>}{synthetic&&<div className="synthetic-label">GENERATED LANDMARK STREAM</div>}<Status state={state} detail={detail}/></div>
   </article>
   <div className="bridge"><span>7×</span><i>→</i><small>RANDOM<br/>MAPPING</small></div>
   <article className="panel target"><PanelTop index="02" title="Robot" tag="MUJOCO WASM"/><div className="viewport robot"><canvas ref={robotRef}/><label className="embodiment-picker">Embodiment<select value={embodiment} onChange={event=>changeEmbodiment(event.target.value as EmbodimentId)}>{EMBODIMENTS.map(option=><option key={option.id} value={option.id}>{option.label}</option>)}</select></label><div className="axes">Z<br/>↑&nbsp;&nbsp; Y →</div><Status state={physicsError?"error":physicsReady?"running":"loading"} detail={physicsError??(physicsReady?"Physics ready for commands":"Downloading and compiling physics (first load is about 10 MB)")}/></div></article>
  </section>
  <section className="mapping"><div className="mapping-head"><div><h2>Mapping</h2><p>Drag a hand signal onto another robot joint to swap their connections.</p></div><div className="seed">SEED <code>{seed.toString(16).toUpperCase().padStart(8,"0")}</code></div></div><div className="mapping-grid">{selected.map(({assignment,spec,port},index)=><div className={`map-row ${draggedSource===assignment.sourceId?"drag-source":""}`} key={port.id} style={{"--signal":assignment.color} as React.CSSProperties}><span className="map-number">{String(index+1).padStart(2,"0")}</span><span className="swatch"/><div className="source-chip" draggable onDragStart={event=>{event.dataTransfer.effectAllowed="move";event.dataTransfer.setData("text/plain",assignment.sourceId);highlightedSourceRef.current=assignment.sourceId;setDraggedSource(assignment.sourceId);}} onDragEnd={finishDrag}><strong>{spec.label}</strong><small>{spec.unit} · drag me</small></div><span className="direction">{assignment.inverted?"←":"→"}</span><div className={`target-chip ${hoverTarget===port.id?"drop-target":""}`} onDragEnter={event=>{event.preventDefault();setHoverTarget(port.id);}} onDragOver={event=>{event.preventDefault();event.dataTransfer.dropEffect="move";}} onDrop={event=>{event.preventDefault();const sourceId=event.dataTransfer.getData("text/plain")||draggedSource;if(sourceId)assignSourceToTarget(sourceId,port.id);finishDrag();}}><strong>{port.label}</strong><small>{port.minimum.toFixed(1)}…{port.maximum.toFixed(1)} rad</small></div></div>)}</div></section>
  <details className="guide">
   <summary>What you are looking at</summary>
   <div>
    <p>The left box is you: your webcam picture, with colored lines drawn over your fingers. Nothing is recorded or uploaded, and the picture never leaves your computer.</p>
    <p>The right box is the robot, a simulated arm with seven bending points. The small menu switches between two shapes, a regular arm or a floppy tentacle. The arrow between the boxes is there because your fingers are what move it.</p>
    <p>The list below has seven lines, one per bending point. Each line says which finger bend controls which part. The pairings start out random, so bending your index finger might twist the robot&rsquo;s elbow, but you can drag one line onto another to trade them and build the mapping you want.</p>
    <p>Every pairing has a color, and that color shows up on your finger on the left and on the robot part on the right, so you can see which goes with which.</p>
    <p>One button shuffles all the pairings into a fresh random set. The other pauses, so the robot freezes and stops reacting to your hand. If your hand leaves the frame, the robot stops where it is and waits.</p>
   </div>
  </details>
  <footer><div className="controls"><button onClick={remap}><kbd>R</kbd> New mapping</button><button onClick={togglePause}><kbd>Space</kbd> {paused?"Resume":"Pause"}</button></div><p>No video leaves this device. Recognition and physics run locally. <a href="https://github.com/Alestainer/retargeting-controller" target="_blank" rel="noreferrer">Source on GitHub</a> — contributions welcome.</p></footer>
 </main>;
}
function PanelTop({index,title,tag}:{index:string;title:string;tag:string}){return <div className="panel-top"><span>{index}</span><h2>{title}</h2><small>{tag}</small></div>;}
function Status({state,detail}:{state:RunState;detail:string}){return <div className={`status ${state}`}><span/><div><strong>{state.replace("lost","tracking lost")}</strong><small>{detail}</small></div></div>;}
