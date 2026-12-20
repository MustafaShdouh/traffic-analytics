// Live webcam preview (F9, FR-34). Owned by Mustafa. Route: /admin/live.
// Gets a 60-second token, then shows the MJPEG stream from the API in an <img>.
import { Play, Square } from "lucide-react";
import { useState } from "react";

import { previewPreviewToken } from "@/client";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { API_URL, errorMessage } from "@/lib/api";

export function LivePreviewPage() {
  const [src, setSrc] = useState<string | null>(null);
  const [camera, setCamera] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function start() {
    setBusy(true);
    setError(null);
    const { data, error } = await previewPreviewToken();
    setBusy(false);
    if (error || !data) {
      setError(errorMessage(error, "Could not start the preview"));
      return;
    }
    setSrc(`${API_URL}/api/v1/preview/stream?token=${encodeURIComponent(data.token)}&camera=${camera}`);
  }

  return (
    <div className="flex flex-col gap-4">
      <Card>
        <CardHeader>
          <CardTitle>Live preview</CardTitle>
          <CardDescription>
            Detection, tracking and counting on a live webcam. People and vehicles crossing the
            red line are counted by direction. Nothing is recorded or stored.
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap items-center gap-3">
          <label className="text-sm">
            Camera{" "}
            <select className="ml-1 rounded-md border px-2 py-1" value={camera}
              onChange={(e) => setCamera(Number(e.target.value))} disabled={src !== null}>
              {[0, 1, 2].map((i) => <option key={i} value={i}>{i}</option>)}
            </select>
          </label>
          {src === null ? (
            <Button onClick={start} disabled={busy}><Play /> Start</Button>
          ) : (
            <Button variant="outline" onClick={() => setSrc(null)}><Square /> Stop</Button>
          )}
          {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
        </CardContent>
      </Card>
      {src && (
        <img src={src} alt="Live detection stream" className="w-full max-w-5xl rounded-xl border"
          onError={() => { setSrc(null); setError("The stream stopped. Is the camera free and the cv group installed?"); }} />
      )}
    </div>
  );
}
