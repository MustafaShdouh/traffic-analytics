// Owned by Adam (F3). Route: /admin/videos/:videoId/calibrate. First frame + CalibrationCanvas.
import { useParams } from "react-router";

import { Placeholder } from "@/components/Placeholder";

export function CalibratePage() {
  const { videoId } = useParams();
  return <Placeholder title={`Calibrate video #${videoId}`} owner="Adam" feature="F3 (FR-9)" />;
}
