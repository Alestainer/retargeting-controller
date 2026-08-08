export type EmbodimentId = "arm" | "tentacle";
export type Vector3Tuple = readonly [number, number, number];

export interface EmbodimentDefinition {
  id: EmbodimentId;
  label: string;
  description: string;
  firstJointPosition: Vector3Tuple;
  axes: readonly Vector3Tuple[];
  links: readonly Vector3Tuple[];
  toolOffset: Vector3Tuple;
  cameraPosition: Vector3Tuple;
  cameraTarget: Vector3Tuple;
  contextPosition: Vector3Tuple;
}

export const EMBODIMENTS: readonly EmbodimentDefinition[] = [
  {
    id: "arm",
    label: "Articulated arm",
    description: "Mixed-axis industrial arm",
    firstJointPosition: [0, 0, 0.12],
    axes: [[0,0,1],[0,1,0],[1,0,0],[0,1,0],[1,0,0],[0,1,0],[1,0,0]],
    links: [[0,0,.2],[0,0,.2],[.18,0,0],[.18,0,0],[.14,0,0],[.12,0,0],[.1,0,0]],
    toolOffset: [.12,0,0],
    cameraPosition: [1.35,-1.35,1.15],
    cameraTarget: [.25,0,.35],
    contextPosition: [.45,.28,.055],
  },
  {
    id: "tentacle",
    label: "Tentacle",
    description: "Seven-link alternating-axis chain",
    firstJointPosition: [0, 0, 0.16],
    axes: [[0,0,1],[0,1,0],[0,0,1],[0,1,0],[0,0,1],[0,1,0],[0,0,1]],
    links: [[.14,0,0],[.14,0,0],[.14,0,0],[.14,0,0],[.14,0,0],[.14,0,0],[.14,0,0]],
    toolOffset: [.14,0,0],
    cameraPosition: [1.2,-1.25,.92],
    cameraTarget: [.42,0,.24],
    contextPosition: [.56,.24,.055],
  },
] as const;

export function embodimentById(id: EmbodimentId): EmbodimentDefinition {
  const embodiment = EMBODIMENTS.find((candidate) => candidate.id === id);
  if (!embodiment) throw new Error(`Unknown embodiment: ${id}`);
  return embodiment;
}

