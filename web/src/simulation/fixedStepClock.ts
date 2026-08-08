export interface FixedStepAdvance {
  steps: number;
  remainderSeconds: number;
}

export function advanceFixedStepClock(
  remainderSeconds: number,
  elapsedSeconds: number,
  timestepSeconds: number,
  maximumElapsedSeconds = 0.1,
): FixedStepAdvance {
  const elapsed = Math.min(
    Math.max(elapsedSeconds, 0),
    maximumElapsedSeconds,
  );
  const accumulated = remainderSeconds + elapsed;
  const steps = Math.floor(
    (accumulated + timestepSeconds * Number.EPSILON * 8) / timestepSeconds,
  );
  return {
    steps,
    remainderSeconds: accumulated - steps * timestepSeconds,
  };
}
