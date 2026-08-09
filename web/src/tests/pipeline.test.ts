import { describe, expect, it } from "vitest";
import { HAND_TOPOLOGY } from "../features/handTopology";
import { LandmarkGeometryExtractor } from "../features/landmarkGeometry";
import { executeMapping } from "../mapping/executor";
import { assignSourceToTarget } from "../mapping/planEditor";
import { createRandomMapping } from "../mapping/randomMapping";
import { CalibratedRangeNormalizer } from "../processing/calibration";
import { normalizeExpectedRanges } from "../processing/expectedRange";
import type { LandmarkObservation } from "../recognition/landmarks";
import { syntheticHand } from "../recognition/syntheticHand";
import { advanceFixedStepClock } from "../simulation/fixedStepClock";
import { ARM_PORTS } from "../simulation/simulationClient";

describe("generic retargeting pipeline",()=>{
 it("extracts a reusable schema from landmark topology",()=>{const extractor=new LandmarkGeometryExtractor(HAND_TOPOLOGY),observation:LandmarkObservation={topologyId:HAND_TOPOLOGY.id,points:syntheticHand(500),confidence:new Float64Array(21).fill(1)},frame=extractor.extract({timestampMs:500,sequence:0,value:observation}).value;expect(frame.schema.specs.length).toBe(53);expect([...frame.valid].every(Boolean)).toBe(true);});
 it("builds deterministic unique seven-to-seven mappings",()=>{const schema=new LandmarkGeometryExtractor(HAND_TOPOLOGY).schema,a=createRandomMapping(schema,ARM_PORTS,42),b=createRandomMapping(schema,ARM_PORTS,42);expect(a).toEqual(b);expect(new Set(a.assignments.map(x=>x.sourceId)).size).toBe(7);expect(new Set(a.assignments.map(x=>x.targetId)).size).toBe(7);});
 it("offers exactly fifteen finger bends for mapping",()=>{const schema=new LandmarkGeometryExtractor(HAND_TOPOLOGY).schema,selectable=schema.specs.filter(spec=>spec.selectable!==false),plan=createRandomMapping(schema,ARM_PORTS,9);expect(selectable).toHaveLength(15);for(const assignment of plan.assignments)expect(assignment.sourceId).toContain(".bend.");});
 it("advances 240 Hz physics four steps per 60 Hz render tick",()=>{const result=advanceFixedStepClock(0,1/60,1/240);expect(result.steps).toBe(4);expect(result.remainderSeconds).toBeCloseTo(0);});
 it("swaps one-to-one targets when a source is dragged",()=>{const schema=new LandmarkGeometryExtractor(HAND_TOPOLOGY).schema,plan=createRandomMapping(schema,ARM_PORTS,42),first=plan.assignments[0]!,second=plan.assignments[1]!,edited=assignSourceToTarget(plan,first.sourceId,second.targetId);expect(edited.assignments.find(item=>item.sourceId===first.sourceId)?.targetId).toBe(second.targetId);expect(edited.assignments.find(item=>item.sourceId===second.sourceId)?.targetId).toBe(first.targetId);expect(new Set(edited.assignments.map(item=>item.targetId)).size).toBe(7);});
 it("calibrates, normalizes, and clamps commands",()=>{const extractor=new LandmarkGeometryExtractor(HAND_TOPOLOGY),normalizer=new CalibratedRangeNormalizer(100,3);let output;for(let i=0;i<8;i++){const observation:LandmarkObservation={topologyId:HAND_TOPOLOGY.id,points:syntheticHand(i*37),confidence:new Float64Array(21).fill(1)};output=normalizer.process(extractor.extract({timestampMs:i*25,sequence:i,value:observation}));}expect(normalizer.ready).toBe(true);const plan=createRandomMapping(output!.value.schema,ARM_PORTS,7),command=executeMapping(output!.value,plan,ARM_PORTS);command.values.forEach((value,i)=>expect(value).toBeGreaterThanOrEqual(ARM_PORTS[i]!.minimum));command.values.forEach((value,i)=>expect(value).toBeLessThanOrEqual(ARM_PORTS[i]!.maximum));});
 it("can normalize immediately from declared signal ranges",()=>{const extractor=new LandmarkGeometryExtractor(HAND_TOPOLOGY),observation:LandmarkObservation={topologyId:HAND_TOPOLOGY.id,points:syntheticHand(700),confidence:new Float64Array(21).fill(1)},frame=normalizeExpectedRanges(extractor.extract({timestampMs:700,sequence:0,value:observation})).value;frame.values.forEach((value,index)=>{if(frame.valid[index]){expect(value).toBeGreaterThanOrEqual(0);expect(value).toBeLessThanOrEqual(1);}});});
});
