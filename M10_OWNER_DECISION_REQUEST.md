# M10 Owner Decision — APPROVED

**Status:** APPROVED  
**Approval recorded:** 2026-11-28  
**Authority:** `prompts/prompts14.md` (owner policy approval & execution authorization)  
**Prior checkpoint:** `prompts/prompts13.md:217-230`, `NAKSHA_AI_FINAL_IMPLEMENTATION_ROADMAP_DRAFT.md:233`

## Approved closed-testing policy

The product owner explicitly approved:

- `SUBSCRIPTIONS_ENABLED=false` must remain in effect.
- Each eligible user receives **24 one-time closed-testing credits**.
- Allocation is granted only once per eligible account.
- One generation or variant operation costs **8 credits** per approved roadmap.
- Maximum successful generation capacity from initial allocation: 3 operations.
- Successful generation: commit reserved 8 credits.
- Failed generation: release/refund the complete reservation.
- Duplicate requests must never cause duplicate charges.
- Concurrent requests must never overspend available balance.
- No automatic monthly credit refill.
- Paid subscription checkout and paid credit purchases remain disabled during closed testing.
- Preserve existing PKR/USD pricing plans and provider integrations for future activation.
- No live payment activation or real-money transactions authorized.

## Implementation constraints

- Do not enable `SUBSCRIPTIONS_ENABLED`.
- No production env/secret/DB/migration/deploy/git-destructive actions.
- No arbitrary IP restrictions, device fingerprinting, invasive identity collection, or destructive account controls; document remaining account-abuse limitations.
- Preserve existing legitimate paid balances and historical ledger entries; do not silently convert/delete existing credits.
- Keep closed-testing 24-credit allocation clearly distinguished from permanent Free plan entitlement.
