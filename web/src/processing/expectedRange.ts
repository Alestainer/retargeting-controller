import type { Sample, SignalFrame } from "../core/contracts";

export function normalizeExpectedRanges(
  sample: Sample<SignalFrame>,
): Sample<SignalFrame> {
  const frame = sample.value;
  const values = new Float64Array(frame.values.length);
  values.fill(Number.NaN);

  frame.schema.specs.forEach((spec, index) => {
    if (!frame.valid[index]) return;
    const [minimum, maximum] = spec.expectedRange ?? [0, 1];
    const span = Math.max(maximum - minimum, Number.EPSILON);
    values[index] = Math.min(
      1,
      Math.max(0, (frame.values[index]! - minimum) / span),
    );
  });

  return {
    ...sample,
    value: {
      ...frame,
      values,
      confidence: frame.confidence.slice(),
      valid: frame.valid.slice(),
    },
  };
}
