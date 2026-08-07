export interface Landmark { x: number; y: number; z: number; visibility?: number }
export interface LandmarkTopology {
  id: string;
  nodeNames: readonly string[];
  edges: readonly (readonly [number, number])[];
  angleTriplets: readonly (readonly [number, number, number])[];
  normalizedDistancePairs: readonly (readonly [number, number])[];
  normalizationEdge?: readonly [number, number];
}
export interface LandmarkObservation {
  topologyId: string;
  points: readonly Landmark[];
  confidence: Float64Array;
}

