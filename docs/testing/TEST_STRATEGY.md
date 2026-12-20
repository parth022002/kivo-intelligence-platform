# KIVO — Testing & AI Evaluation Strategy

## Test Layers
1. **Backend Unit & API Integration (`apps/api/tests/`):**
   - `test_health.py` — Health endpoint & HTTP security headers (`X-Content-Type-Options`, `X-Frame-Options`, `X-Request-ID`).
   - `test_auth_and_isolation.py` — Real RS256 JWKS JWT verification, expired token, wrong `azp`, and cross-tenant IDOR negative suite (`SEC-T01`).
   - `test_upload_security.py` — Filename traversal, MIME mismatch, rights confirmation, spoofed PDF signature, macro `vbaProject.bin` block, real PDF/DOCX/PPTX coordinate extraction, and scanned page `LOW_TEXT_LAYER_NEEDS_OCR` warning (`AT-02`–`AT-04`, `SEC-T04`).
   - `test_learn_heuristics_and_flow.py` — PDRD mastery gate (`<5 attempts` / `<2 sessions`), priority weight renormalization, UTC spaced review intervals, misconception classifier, Citation Resolver stripping fabricated `[S99]`, prompt-injection delimiter escaping, log redaction, HMAC job signing, and full upload → LangGraph tutor → abstention → PDF/DOCX export → delete lifecycle (`AT-10`, `AT-11`, `AT-15`, `AT-17`, `AT-18`).
2. **PostgreSQL RLS Integration (requires Docker/Neon):** Run `alembic upgrade head`, connect as `kivo_app` (`NOBYPASSRLS`), verify zero rows when `app.user_id` is unset/malformed (`SEC-T02`), and verify cross-workspace queries return zero rows.
3. **Frontend Static & Build Checks:** `eslint`, `tsc --noEmit`, `next build`.
4. **End-to-End & AI Red-Team (Pilot Gate G4):** Playwright journeys across desktop/mobile, WCAG 2.2 AA contrast & keyboard checks, and a 50–100 task human-reviewed golden RAG evaluation corpus.
