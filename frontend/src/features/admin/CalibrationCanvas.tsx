// Owned by Adam (F3). Shared interface: contract section 6.5. Keep this signature.
// Draw the line p1 -> p2 with an arrow, label the left side A and the right side B,
// let the admin click a stop-zone polygon and pick the reachable direction.
// All coordinates are normalised 0..1 (contract section 4.3).
export type Point = [number, number];
export type Calibration = {
  line: { p1: Point; p2: Point };
  reachable_direction: "a_to_b" | "b_to_a" | "both";
  stop_zone: Point[] | null;
};

export function CalibrationCanvas(props: {
  imageUrl: string;
  value: Calibration | null;
  onChange: (c: Calibration) => void;
}) {
  return <img src={props.imageUrl} alt="First frame" className="max-w-full rounded-md border" />;
}
