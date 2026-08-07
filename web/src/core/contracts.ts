export interface Sample<T> {
  timestampMs: number;
  sequence: number;
  value: T;
}

export interface SourceVisualBinding {
  pointIndices?: readonly number[];
  edges?: readonly (readonly [number, number])[];
  centroid?: boolean;
  boundingBox?: boolean;
}

export interface SignalSpec {
  id: string;
  label: string;
  unit: string;
  expectedRange?: readonly [number, number];
  cyclicPeriod?: number;
  visualBinding?: SourceVisualBinding;
  selectable?: boolean;
}

export interface SignalSchema {
  specs: readonly SignalSpec[];
  indexById: ReadonlyMap<string, number>;
}

export interface SignalFrame {
  schema: SignalSchema;
  values: Float64Array;
  confidence: Float64Array;
  valid: Uint8Array;
}

export interface TargetVisualBinding { elementNames: readonly string[] }
export interface ControlPort {
  id: string;
  label: string;
  mode: "position" | "velocity" | "delta" | "torque" | "discrete";
  minimum: number;
  maximum: number;
  unit: string;
  maxRate?: number;
  visualBinding?: TargetVisualBinding;
}

export interface CommandFrame {
  portIds: readonly string[];
  values: Float64Array;
  valid: Uint8Array;
}

export interface Assignment {
  sourceId: string;
  targetId: string;
  inverted: boolean;
  color: string;
}

export interface MappingPlan { seed: number; assignments: readonly Assignment[] }

export interface Processor<T> {
  reset(): void;
  process(sample: Sample<T>): Sample<T>;
}

export function createSchema(specs: readonly SignalSpec[]): SignalSchema {
  const indexById = new Map(specs.map((spec, index) => [spec.id, index]));
  if (indexById.size !== specs.length) throw new Error("Signal IDs must be unique");
  return { specs, indexById };
}

