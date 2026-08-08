import type { MappingPlan } from "../core/contracts";

export function assignSourceToTarget(
  plan: MappingPlan,
  sourceId: string,
  targetId: string,
): MappingPlan {
  const source = plan.assignments.find(
    (assignment) => assignment.sourceId === sourceId,
  );
  const occupiedTarget = plan.assignments.find(
    (assignment) => assignment.targetId === targetId,
  );
  if (!source || !occupiedTarget || source.targetId === targetId) return plan;

  return {
    ...plan,
    assignments: plan.assignments.map((assignment) => {
      if (assignment.sourceId === sourceId) return { ...assignment, targetId };
      if (assignment.sourceId === occupiedTarget.sourceId) {
        return { ...assignment, targetId: source.targetId };
      }
      return assignment;
    }),
  };
}

