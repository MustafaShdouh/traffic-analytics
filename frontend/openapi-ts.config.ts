import { defineConfig } from "@hey-api/openapi-ts";

// Generates src/client from openapi.json. Never edit src/client by hand.
// Refresh the schema first:  cd ../backend && uv run python -m app.scripts.export_openapi
export default defineConfig({
  input: "./openapi.json",
  output: { path: "./src/client" },
  plugins: ["@hey-api/client-fetch", "@hey-api/typescript", { name: "@hey-api/sdk" }],
});
