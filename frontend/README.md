# ReturnTrust AI — frontend

React 19 + TypeScript + Vite + Tailwind CSS 4. See the [root README](../README.md) for full setup.

```powershell
npm install
Copy-Item .env.example .env     # VITE_API_URL=http://localhost:8000
npm run dev                     # http://localhost:5173
npm test                        # unit + component tests (Vitest, jsdom)
npm run typecheck ; npm run build
```

- `src/api/` one service module per backend area; `client.ts` adds the Bearer token and signs you out on a 401.
- `src/routes/nav.ts` is the single source for the sidebar and route permissions; permissions themselves come from `GET /api/auth/me`.
- `src/pages/` the 14 pages; `src/components/ui` design system; `src/components/domain` risk-specific pieces (SHAP bars, badges, score ring, network graph).
- Integration test (needs a running backend): `$env:VITE_API_URL="http://localhost:8000"; npm run test:integration`
- Browser tests: `python e2e/ui_workflow.py` and `python e2e/ui_admin_tools.py` (see the root README).
