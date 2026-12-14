# OpenClaw AI Workflow Integration

## Role in Architecture
OpenClaw serves as an optional autonomous weekly career mentor workflow (`backend/app/integrations/openclaw_service.py`) triggered via `POST /api/integrations/openclaw/run`. It transforms a student's weak/missing skills and roadmap progress into structured coaching digests (`OpenClawWorkflowOutput`).

## Installation & Configuration
1. Install OpenClaw globally (when running locally):
   ```bash
   npm install -g openclaw
   openclaw onboard
   ```
2. Configure environment variables in `.env`:
   ```env
   OPENCLAW_ENABLED=true
   OPENCLAW_GATEWAY_URL=http://localhost:18789
   OPENCLAW_API_TOKEN=your-openclaw-gateway-token
   OPENCLAW_CLI_PATH=openclaw
   ```
3. Output validation & logging:
   - Responses from OpenClaw Gateway or CLI (`openclaw agent --message ... --json`) are validated with `OpenClawWorkflowOutput`.
   - Every attempt (`SUCCESS`, `FAILED`, or `NOT_CONFIGURED`) is logged to `ai_usage_logs`.
   - The application remains 100% functional without OpenClaw installed and reports `status: "NOT_CONFIGURED"` in `/api/integrations/status`.
