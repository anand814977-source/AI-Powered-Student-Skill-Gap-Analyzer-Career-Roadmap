# n8n Automation Workflows

## Included Workflow Definitions (`n8n/workflows/`)
1. `01_assessment_completion_notification.json` — Notifies students after submitting an assessment and posts a delivery callback to `/api/integrations/n8n/webhook`.
2. `02_skill_gap_analysis_trigger.json` — Emails a summary when a skill gap report is generated.
3. `03_roadmap_generation_trigger.json` — Sends confirmation when a personalized roadmap is saved.
4. `04_learning_progress_notification.json` — Sends milestone progress alerts when roadmap tasks are completed.

## How to Import & Activate
1. Open your n8n instance and click **Workflows -> Import from File**.
2. Import each JSON file from `n8n/workflows/`.
3. Configure Header Auth credential (`X-N8N-Webhook-Secret`) matching `N8N_WEBHOOK_SECRET` in `.env`.
4. Configure your SMTP / email node credentials in n8n and toggle **Active**.
5. Set `N8N_WEBHOOK_URL` in `.env` to the active n8n production webhook URL.

## Security & Status
- Outbound payloads are signed with `X-N8N-Webhook-Secret` and HMAC-SHA256 `X-SkillGap-Signature`.
- Inbound callbacks to `POST /api/integrations/n8n/webhook` reject unauthorized requests with `401 Unauthorized`.
- If `N8N_WEBHOOK_URL` is unset, triggers safely return `status: "NOT_CONFIGURED"` and log the status.
