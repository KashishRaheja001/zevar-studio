# Hybrid Image Pipeline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** AI draws every studio picture, a strict check compares it with the customer's photo, and the exact-pixel cut-out is the option and the fallback.

**Architecture:** Hybrid turns on only when a Gemini key, the check and a generative renderer are all available; otherwise behaviour is unchanged. The routing lives in `engine.generate`, the strict check in `qa.verify`, and the charge adjustment in `credits.keep_only`. The image model is picked first, with a comparison script run on the owner's photos.

**Tech Stack:** FastAPI, SQLAlchemy 2.0, Alembic, Pillow, httpx, Gemini REST API, Next.js 16, React 19.

**Spec:** `docs/superpowers/specs/2026-12-23-hybrid-image-quality-design.md`

## Global Constraints

- A picture that fails the check is never delivered as a success.
- Standard: at most 2 AI renders per job. Premium: at most 4.
- A cut-out replacing a failed AI picture costs the customer 1 credit; Premium gets 1 back.
- Without an AI key the app behaves as it does now.
- No new looks, no change to credit prices or packs.
- Gehna Photo is inspiration only: none of their images, wording or brand.
- 2K output by default.
- Never print or commit API keys or customer photos.
- Run API tests from `apps/api` with `python -m pytest -q` (baseline: 150 passed). Run web checks from `apps/web` with `npm run typecheck` and `npm run build`.
- The branch `fix/image-pipeline` holds uncommitted security fixes. Commit those first, on their own, with the owner's OK.
- Before editing web code, read `apps/web/AGENTS.md`.
- A local SQLite database made before Task 3 lacks the new columns: run `alembic upgrade head` or use a new `DATA_DIR`.

## Review Focus

1. AI service down or wrong model name: customer gets the cut-out, pays 1, and is told. Test in Task 4.
2. Check returns broken JSON or missing answers: counts as unavailable, never as a pass. Test in Task 1.
3. Job re-run after a server restart: the 1 credit goes back once only. Test in Task 3.
4. Exact piece asked for a look with a person: refused before any charge. Test in Task 5.
5. An unreadable file in the samples folder: skipped with a message, the run continues. Test in Task 2.

---

### Task 1: Strict check

**Files:** Modify `apps/api/app/pipeline/qa.py`. Test `apps/api/tests/test_verify.py` (new).

**Interfaces:**
- Produces: `class CheckUnavailable(RuntimeError)`
- Produces: `verify(reference_jpeg: bytes, output: bytes, *, extra_references: list[bytes] | None = None) -> QAResult`
- `inspect` stays as it is (used when hybrid is off).

The model is asked for JSON: `{"score": 0-10, "stone_count": a, "stone_colour": a, "metal_colour": a, "shape": a, "parts": a, "clean": a, "issues": [...]}` where each `a` is `"yes"`, `"no"` or `"unsure"` and `"yes"` means it matches. `parts` = nothing missing or added. `clean` = no stand, tag, stray hand, extra finger, text or watermark.

Pass rule: `score >= settings.qa_min_score`, no answer is `"no"`, and no answer except `stone_count` is `"unsure"`. Images are sent at up to 2048 px.

- [ ] **Step 1: Write the failing tests** (mock `httpx.post` to return the JSON inside Gemini's `candidates[0].content.parts[0].text`)

```python
ALL_YES = dict(score=9, stone_count="yes", stone_colour="yes", metal_colour="yes", shape="yes", parts="yes", clean="yes", issues=[])

def test_all_yes_passes():                      assert run(ALL_YES).passed
def test_unsure_stone_count_alone_passes():     assert run({**ALL_YES, "stone_count": "unsure"}).passed
@pytest.mark.parametrize("key", ["stone_colour", "metal_colour", "shape", "parts", "clean"])
def test_unsure_or_no_elsewhere_fails(key):
    assert not run({**ALL_YES, key: "unsure"}).passed
    assert not run({**ALL_YES, key: "no"}).passed
def test_stone_count_no_fails():                assert not run({**ALL_YES, "stone_count": "no"}).passed
def test_low_score_fails():                     assert not run({**ALL_YES, "score": 6}).passed
def test_missing_answer_is_unavailable():       # reply without "shape"  -> pytest.raises(qa.CheckUnavailable)
def test_non_json_and_http_error_are_unavailable():  # -> pytest.raises(qa.CheckUnavailable)
def test_blank_output_fails_without_calling_the_model():  # score 0, passed False, httpx.post not called
```

Also assert the failed result's `issues` names the failed questions (they feed the retry prompt).

- [ ] **Step 2:** `python -m pytest tests/test_verify.py -q` → fails, `verify` does not exist.
- [ ] **Step 3:** Implement `verify`. Every transport, HTTP or parsing problem raises `CheckUnavailable`.
- [ ] **Step 4:** Run the whole suite → all pass.
- [ ] **Step 5:** Commit `feat(qa): strict per-question match check`.

### Task 2: Model comparison script, then the owner's choice

**Files:** Create `scripts/compare_models.py`. Modify `.gitignore` (add `samples/`). Test `apps/api/tests/test_compare_models.py`.

**Interfaces:**
- Consumes: `qa.verify`, `prompts.build_prompt`, `preprocess.prepare`, the `gemini` provider (switch models by setting `settings.gemini_image_model`).
- Produces: `python scripts/compare_models.py samples --models ID [ID...] [--styles white macro flatlay closeup] [--price ID=USD] [--out out/compare]`
- Produces: `python scripts/compare_models.py --score out/compare/results.csv`
- Functions: `jewellery_type_for(name: str) -> str | None` (file name prefix, e.g. `ring_01.jpg`, `necklace_set_2.jpg`; longest matching key wins) and `score_labels(rows: list[dict]) -> tuple[int, float]` returning (changed pieces the check passed, share of good pieces it rejected).

Output: `index.html` (original beside each result, check score, seconds, price) and `results.csv` with columns `photo,model,style,check_passed,score,seconds,price_usd,verdict`. The owner fills `verdict` with `same` or `changed`. Photos upright and readable only; anything else is skipped with a printed line.

- [ ] **Step 1: Failing tests**

```python
def test_type_from_name():
    assert jewellery_type_for("necklace_set_2.jpg") == "necklace_set"
    assert jewellery_type_for("necklace_1.jpg") == "necklace"
    assert jewellery_type_for("IMG_1234.jpg") is None

def test_score_labels():
    rows = [dict(verdict="changed", check_passed="True"), dict(verdict="same", check_passed="False"),
            dict(verdict="same", check_passed="True"), dict(verdict="", check_passed="True")]
    assert score_labels(rows) == (1, 0.5)

def test_bad_file_is_skipped(tmp_path, monkeypatch, capsys):  # one corrupt ring_1.jpg and one good ring_2.jpg,
    ...  # fake provider and verify: exit code 0, "skipped ring_1.jpg" printed, one result row
```

- [ ] **Step 2:** Run → fails. **Step 3:** Implement. A file with no type prefix is skipped with the naming rule printed. **Step 4:** Run → passes. **Step 5:** Commit `feat(scripts): compare image models on real photos`.

- [ ] **Step 6: Owner gate (stop here).** Needs `GEMINI_API_KEY` in `.env` and 5 to 10 photos in `samples/`.
  1. `python scripts/check_provider.py` lists the image models on the key.
  2. Run the script with the current `gemini-2.5-flash-image`, the newest Flash image model and the newest Pro image model, with prices from Google's pricing page.
  3. The owner opens `index.html`, fills `verdict`, picks a model. `--score` must show 0 changed pieces passed and at most 0.15 good pieces rejected; if not, tune the check's wording and re-run.
  4. Write the model, measured cost per job and both numbers into the spec. If no model keeps pieces faithful enough, stop and revisit the design.
  5. Make the choice the default: `GEMINI_IMAGE_MODEL` and `GEMINI_IMAGE_SIZE=2K` in `apps/api/app/config.py` and `.env.example`. Commit `chore(config): chosen image model at 2K`.

### Task 3: Job fields and the partial refund

**Files:** Modify `apps/api/app/db/models.py`, `apps/api/app/credits.py`. Create `apps/api/alembic/versions/0004_exact_piece.py` (`down_revision = "0003_lookup_indexes"`). Test `apps/api/tests/test_hybrid_credits.py`.

**Interfaces:**
- Produces: `Job.exact_piece`, `Job.exact_fallback` (Integer, not null, default 0).
- Produces: `credits.keep_only(job_id: str, keep: int, *, session: Session) -> int`: lowers `Job.credits_used` to `keep`, returns the difference to the user, writes ledger reason `fallback_refund`; returns 0 and does nothing if `credits_used <= keep` or the job is already refunded.

- [ ] **Step 1: Failing tests**

```python
def test_premium_fallback_returns_one_credit_once(client, user):  # job charged 2
    assert keep(job_id, 1) == 1
    assert keep(job_id, 1) == 0
    assert balance(user) == start - 1
def test_standard_job_returns_nothing(client, user):   assert keep(job_id, 1) == 0
def test_later_full_refund_returns_only_what_was_kept(client, user):  # keep then credits.refund_job -> balance == start
```

- [ ] **Step 2:** Run → fails. **Step 3:** Implement; guard with `UPDATE ... WHERE credits_used > keep AND refunded = 0` and act only when one row changed. **Step 4:** Run the suite; then on a throwaway database `alembic upgrade head`, `alembic downgrade 0003_lookup_indexes`, `alembic upgrade head`, `alembic check` → no new operations. **Step 5:** Commit `feat(db): exact piece fields and fallback refund`.

### Task 4: Hybrid routing

**Files:** Modify `apps/api/app/pipeline/engine.py`, `apps/api/app/pipeline/providers/__init__.py`. Test `apps/api/tests/test_hybrid.py`.

**Interfaces:**
- Consumes: `qa.verify`, `qa.CheckUnavailable`, `providers.reconstruction_chain()` (already returns only available generative providers).
- Produces: `providers.hybrid_active() -> bool`: `bool(settings.gemini_api_key and settings.qa_enabled and reconstruction_chain())`.
- Produces: `providers.exact_available(style_key: str) -> bool`: the cut-out provider is available and supports the style.
- Produces: `providers.supports_style` also returns True when hybrid is active.
- Produces: `generate(..., exact_piece: bool = False)` and `GenerationResult.exact_fallback: bool = False`.
- Changes: `_render_once(..., chain: list | None = None)`; `None` keeps today's chain.

Routing:
1. `exact_piece`: cut-out only, local sanity check.
2. Hybrid off: today's code path, untouched.
3. Hybrid on: up to `min(settings.max_attempts, 2)` rounds of `QUALITY[quality]["candidates"]` AI renders. Each is checked with `verify`; on `CheckUnavailable` call it once more, then treat as failed. Deliver the highest-scoring render that passed. The second round's prompt carries the first round's issues. A provider failure counts as a failed render.
4. Nothing passed: if `exact_available(style)`, render the cut-out and set `exact_fallback=True`; a cut-out error raises its own customer message. Otherwise raise `PipelineError` ("We could not reproduce this piece faithfully, so no credit was charged. Try a sharper photo with the piece clearly visible, or another look.").

`QA_FAIL_FLOOR` no longer applies to hybrid. Cache: `CACHE_VERSION = "v4"`, key includes `exact_piece` and `hybrid_active()`, fallback results are not cached.

- [ ] **Step 1: Failing tests** (fake AI and cut-out providers that count renders; fake `verify`; `CACHE_DIR` set to `tmp_path`)

```python
def test_pass_first_time():               # 1 AI render, 0 cut-out, exact_fallback False
def test_fail_then_pass():                # 2 AI renders; second prompt contains the first issue
def test_two_fails_use_cutout():          # 2 AI renders, 1 cut-out, exact_fallback True, nothing cached
def test_model_look_fails_with_refund_message():      # style="bridal" -> PipelineError "no credit was charged"
def test_score_six_is_never_delivered():  # verify returns score 6, passed False, both rounds -> cut-out
def test_check_unavailable_retries_once_then_fails(): # 2 verify calls per render, ends in cut-out
def test_ai_service_down_uses_cutout():   # AI render raises ProviderError -> exact_fallback True
def test_premium_is_at_most_four_renders():           # max_attempts=5, all fail -> exactly 4 AI renders
def test_exact_piece_skips_ai():          # 0 AI renders
def test_no_key_behaves_as_before():      # gemini_api_key="" , provider="mock" -> provider == "mock"
```

- [ ] **Step 2:** Run → fails. **Step 3:** Implement; keep hybrid routing in its own function beside `generate`. **Step 4:** Whole suite passes. **Step 5:** Commit `feat(pipeline): AI first with checked fallback to cut-out`.

### Task 5: API and job runner

**Files:** Modify `apps/api/app/routers/jobs.py`, `apps/api/app/jobs.py`, `apps/api/app/routers/public.py`. Test `apps/api/tests/test_hybrid_api.py`.

**Interfaces:**
- Consumes: Task 3 and Task 4 names.
- Produces: `CreateJob.exact_piece: bool = False`; job JSON gains `exact_piece: bool`, `exact_fallback: bool`; `/api/config` gains `exact_piece_styles: list[str]` (scene looks where `exact_available`, empty when hybrid is off).

`process_job` passes `exact_piece`; on success with `result.exact_fallback` it sets `exact_fallback=1` and calls `credits.keep_only(job_id, 1, session=session)` in the same transaction that marks the job completed.

- [ ] **Step 1: Failing tests**

```python
def test_exact_piece_on_person_look_is_refused_without_charge():  # 422 "Exact piece works only for looks without a person.", balance unchanged
def test_fallback_job_charges_one_credit():      # premium, fake generate returns exact_fallback=True -> credits_used 1, balance start-1
def test_exact_piece_is_passed_to_generate():
def test_config_lists_exact_piece_styles():      # hybrid on: includes "white", not "bridal"; off: []
```

- [ ] **Step 2:** Run → fails. **Step 3:** Implement. **Step 4:** Suite passes. **Step 5:** Commit `feat(api): exact piece option and fallback charge`.

### Task 6: Studio screens

**Files:** Modify `apps/web/lib/types.ts`, `lib/schemas.ts`, `lib/api.ts`, `lib/studio.tsx` (`Selection.exact: boolean`), `components/studio/Create.tsx`, `components/studio/PhotoDetail.tsx`.

**Interfaces:** Consumes Task 5 JSON.

Copy, exactly:
- Checkbox on the looks step, shown only when the chosen look is in `exact_piece_styles`: **Exact piece**, "Keeps your own photo's pixels on a clean background. Nothing is redrawn."
- Result and detail pages when `exact_fallback`: "Our AI version did not match your piece closely enough, so this is your exact piece on a clean background. It cost 1 credit."
- Under the upload area when `exact_piece_styles` is not empty: "Photos are sent to Google's AI to make your picture, unless you choose Exact piece."

Regenerate must send the job's `exact_piece`. Choosing a look without Exact piece clears the box.

- [ ] **Step 1:** Make the changes. **Step 2:** `npm run typecheck` and `npm run build` → clean.
- [ ] **Step 3:** In the browser with fake providers, check: box appears and hides, fallback notice shows, balance is right. **Step 4:** Commit `feat(web): exact piece option and fallback notice`.

There is no privacy page in the app (sign-up links to one). The owner must publish a policy that names Google; this plan adds only the notice above.

### Task 7: Look recipes

**Files:** Modify `apps/api/app/catalog.py`, `apps/api/app/prompts.py`. Test `apps/api/tests/test_recipes.py`.

- [ ] **Step 1: Failing tests**

```python
def test_single_photo_keeps_the_viewing_angle():
    assert "same viewing angle" in build_prompt("ring", "white", "square", num_references=1)
    assert "same viewing angle" not in build_prompt("ring", "white", "square", num_references=2)
    assert "three-quarter hero angle" not in default_scene("white")
def test_recipes():
    assert "black" in default_scene("macro").lower() and "edge light" in default_scene("macro").lower()
    assert "ivory silk" in default_scene("flatlay").lower()
    assert "reflection" in default_scene("white").lower()
    assert all(w in default_scene("closeup").lower() for w in ("neck", "ear", "hand"))
```

- [ ] **Step 2:** Run → fails. **Step 3:** Rewrite the four scenes; add the angle sentence to `build_prompt`. **Step 4:** Suite passes.
- [ ] **Step 5:** Re-run `compare_models.py` with the chosen model; the owner approves the pictures. **Step 6:** Commit `feat(prompts): new recipes for four looks`.

### Task 8: One button for four pictures

**Files:** Modify `apps/web/components/studio/Create.tsx`.

A button "Make all four (4 credits)" creates one job per look `white`, `macro`, `flatlay`, `closeup` for the current photo, with `quality: "standard"`, using the existing `api.createJob` and `startRun`. Include only looks marked `available`; the label shows the real count. Disabled when the balance is below that count or when more than one photo is queued outside multi-angle mode. If one request fails, keep the jobs already started and show the error. The before/after slider already exists on results (`Compare`), so nothing to add there.

- [ ] **Step 1:** Implement. **Step 2:** `npm run typecheck`, `npm run build` → clean.
- [ ] **Step 3:** In the browser: 4 cards appear and 4 credits are spent; with 2 credits the button is disabled. **Step 4:** Commit `feat(web): one photo to a set of four`.
