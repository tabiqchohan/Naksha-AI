# M10 Pricing Comparison

Approved baseline: Free 0/0/10, Starter 1499/7/80, Pro 4499/19/300, Architect 11999/49/1000, Studio 29999/129/3000.

| Surface | File | Baseline | Notes |
|---|---|---|---|
| Backend seed | backend/app/main.py:121-137 | Paid plans match | Free seeded as 10 credits. |
| /payments/pricing | backend/app/routers/payments.py:111-123 | Paid plans match | Free not exposed by pricing endpoint. |
| Checkout plan table | backend/app/routers/payments.py:302-307 | Paid plans match | Free excluded from checkout. |
| Landing page | frontend/src/components/LandingPage.jsx:166-170 | Discrepancy | Free shown as 3 Credits; paid plans match. |
| Buy credits modal | frontend/src/components/BuyCreditsModal.jsx:31-34 | Packs match | Matches CREDIT_PACKS, not plan pricing. |
| Mobile wallet | mobile/lib/screens/subscription_wallet_screen.dart | Uses backend | Runtime fetches /payments/pricing; no hardcoded paid plan values. |

No pricing values changed in M10. LandingPage Free-credit mismatch recorded as evidence; prompt forbids hardcoding a different price to make UI appear consistent without confirmed authoritative source.
