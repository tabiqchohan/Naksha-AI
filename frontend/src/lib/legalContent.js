export const LEGAL_LAST_UPDATED = '2026-11-30';
export const LEGAL_VERSION = 'm15-draft-1';
export const LEGAL_REVIEW_STATUS = 'Independent legal review pending. No qualified legal review evidence is available in this repository; these drafts must be reviewed by qualified counsel before being treated as legally approved.';

export const POLICIES = [
  { id:'terms', title:'Terms of Service', summary:'Rules for using Naksha AI.', sections:[
    ['Acceptance','By using Naksha AI, you agree to these Terms. If you do not agree, do not use the service. This draft is informational and not legal advice or regulatory compliance certification.'],
    ['Service Scope','Naksha AI provides AI-assisted preliminary architectural concept/design tools (2D/3D planning assistance, estimates, exports, compliance assistance). Outputs may contain errors and require independent verification.'],
    ['Accounts','You are responsible for account credentials, accurate information, and activity under your account.'],
    ['Closed Testing','Owner-approved closed testing: SUBSCRIPTIONS_ENABLED=false. Eligible accounts may receive a one-time 24-credit closed-testing allocation. Plan generation/variant operations cost 8 credits when charged. Paid purchases/subscription activation are disabled unless separately enabled and verified.'],
    ['Acceptable Use','You must follow the Acceptable Use Policy. We may restrict access for abuse, fraud, security risk, or violations as permitted by applicable law.'],
    ['Disclaimers & Liability','See AI Disclaimer and Engineering & Architectural Disclaimer. Service is provided "as is/as available" to the maximum extent permitted by law; no liability for unverified construction/permit/procurement decisions.'],
  ]},
  { id:'privacy', title:'Privacy Policy', summary:'Data handling based on verified implementation.', sections:[
    ['Data Collected','Based on current code: account data (email, username, full name, hashed password, verification/reset token metadata), project data (title, plot/building inputs, prompts, floor plan/CBM data, thumbnails/favorites), and billing/credit records (transactions, invoices, credit ledger/usages, subscriptions) where applicable.'],
    ['Use of Data','To authenticate users, generate/store projects, manage credits/subscriptions, provide exports/estimates/compliance assistance, security/debugging, and support requests.'],
    ['AI/Third-Party Processing','If AI provider keys are configured, prompts/project inputs may be sent to configured AI providers for generation assistance. Provider retention/training/subprocessing terms are provider-dependent and NOT VERIFIED in this repository.'],
    ['Payments','Payment integrations exist in code (Stripe/JazzCash/Easypaisa/dev), but live payment availability is not claimed during closed testing. Enabled providers process data under their own terms.'],
    ['Security & Retention','Passwords are hashed; token-based auth is used. No system is perfectly secure. See Data Retention & Deletion Policy.'],
    ['International/Pakistan','Intended for Pakistan/international users where applicable; no claim of GDPR/PDPL or other legal compliance certification.'],
  ]},
  { id:'billing', title:'Billing Policy', summary:'Pricing, closed testing, and payment-state rules.', sections:[
    ['Closed Testing','During owner-approved closed testing, purchases and subscription activations are disabled (SUBSCRIPTIONS_ENABLED=false). Catalog pricing may be shown for transparency only.'],
    ['Pricing Catalog','Backend catalog: Free Rs 0/$0 (10 credits baseline), Starter Rs 1,499/$7 (80), Pro Rs 4,499/$19 (300), Architect Rs 11,999/$49 (1000), Studio Rs 29,999/$129 (3000). Availability depends on verified deployment flags/config.'],
    ['Payments','When enabled, payments may be processed through configured providers. Live provider operation, taxes, settlement, and invoicing compliance are NOT VERIFIED unless evidenced.'],
    ['No False Claims','Naksha AI must not claim live payment acceptance or paid subscription activation without verified evidence.'],
  ]},
  { id:'refunds', title:'Refund Policy', summary:'Failure refunds and payment refund limitations.', sections:[
    ['Generation Failures','If a credit-consuming generation/variant operation fails after reservation, backend logic attempts to release/refund reserved credits through ledger compensation.'],
    ['Closed Testing','Paid purchases/subscriptions are disabled during closed testing; no paid purchase refund is promised because paid checkout is not operational by policy.'],
    ['Future Paid Purchases','Any future refund eligibility depends on verified provider capabilities, applicable law, and owner-published terms. This draft does not create automatic refund entitlement.'],
    ['Chargebacks','Chargeback handling is provider-dependent and NOT VERIFIED as operational without owner/provider evidence.'],
  ]},
  { id:'credits', title:'Credit Policy', summary:'Allocation, consumption, and refunds.', sections:[
    ['Allocation','Eligible accounts may receive one-time 24 closed-testing credits when SUBSCRIPTIONS_ENABLED=false. Distinct from Free plan catalog baseline (10 credits). No auto refill.'],
    ['Consumption','Plan generation and variant generation cost 8 credits per operation when charged. Zero-cost operations are not charged per backend cost rules.'],
    ['Reserve/Commit/Release','Operations use idempotency keys. Credits are reserved before execution, committed on success, and released/refunded on failure.'],
    ['Authoritative Balance','Backend credit ledger/balance is authoritative; UI should refresh from server responses.'],
  ]},
  { id:'aup', title:'Acceptable Use Policy', summary:'Prohibited misuse and enforcement.', sections:[
    ['Prohibited Use','No unlawful activity, fraud, infringement, malware, unauthorized access, abuse/scraping, or bypassing credit/payment/security controls.'],
    ['No Harmful Reliance','Do not represent AI outputs as certified engineering, approved construction drawings, or official compliance approval.'],
    ['Enforcement','Accounts may be suspended/restricted for violations, security risk, or legal obligations.'],
  ]},
  { id:'ai-disclaimer', title:'AI Disclaimer', summary:'AI output limitations.', sections:[
    ['Preliminary Assistance','Outputs are AI-assisted preliminary concept/design assistance and may be incomplete, inaccurate, or unsuitable for your site/jurisdiction.'],
    ['Verification Required','Independently verify dimensions, materials, costs, bylaws, structural/system design, and constructability before any use beyond concept exploration.'],
    ['No Professional Advice','Outputs are not legal, engineering, architectural, surveying, or municipal advice.'],
  ]},
  { id:'engineering-disclaimer', title:'Engineering & Architectural Disclaimer', summary:'Professional review required.', sections:[
    ['Not Certified','Naksha AI does not provide certified architectural/structural/MEP/fire/civil engineering services. Outputs are not construction documents or permit approvals.'],
    ['Professional Review','Before construction, permitting, procurement, or contractual reliance, consult qualified local architects/engineers and relevant authorities.'],
    ['Jurisdiction Variation','Codes/bylaws/zoning/setbacks/safety requirements vary by jurisdiction and change over time. Compliance assistance is informational only, not official approval.'],
  ]},
  { id:'data-retention', title:'Data Retention & Deletion Policy', summary:'Retention and deletion behavior.', sections:[
    ['Projects','Projects are stored until deleted by owner/user or through authorized administrative/system processes. Authenticated users can delete their own projects in current implementation.'],
    ['Accounts','Account records are stored for service operation. No verified self-service account deletion endpoint exists; account/data deletion requires support request.'],
    ['Billing/Credit/Audit Records','Transactions, invoices, credit ledger, and audit records may be retained for accounting, security, fraud prevention, and integrity. Ledger/audit records are designed to be immutable in code.'],
    ['Backups/Logs','Backup/log retention depends on deployment configuration and is NOT VERIFIED in this workspace.'],
  ]},
];

export const FAQ_ITEMS = [
  { q:'Is Naksha AI construction-ready?', a:'No. Outputs are preliminary AI-assisted concept/design artifacts. Verify with qualified local professionals and authorities before construction or permit submission.' },
  { q:'Are paid purchases available during closed testing?', a:'No. During owner-approved closed testing, SUBSCRIPTIONS_ENABLED=false and purchases/subscription activations are disabled by policy.' },
  { q:'How many credits do I get in closed testing?', a:'Eligible accounts may receive a one-time 24-credit closed-testing allocation, distinct from the Free plan catalog baseline (10 credits). No auto refill.' },
  { q:'How many credits does generation cost?', a:'Plan generation and variant generation cost 8 credits per operation when charged by backend rules.' },
  { q:'What happens if generation fails?', a:'Credits reserved for the operation are released/refunded by backend credit logic when the operation fails.' },
  { q:'Can I delete my projects or account data?', a:'Project deletion is available for authenticated owners. Account/data deletion requires a support request because no self-service account deletion endpoint is verified.' },
  { q:'Does compliance assistance mean approval?', a:'No. Compliance checks are informational assistance based on configured rules/project data and are not official authority approval.' },
];

export const SUPPORT_INFO = {
  channelStatus: 'NOT VERIFIED',
  supportEmail: '',
  bugReportUrl: '',
  feedbackUrl: '',
  ownerDependency: 'Owner must provide and verify an operational support contact/channel (email/helpdesk/ticketing) before support can be marked PASS.',
};
