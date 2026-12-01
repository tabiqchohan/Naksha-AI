import 'package:flutter/material.dart';
import '../services/language_service.dart';

class LegalSupportScreen extends StatefulWidget {
  final String initialTab;
  const LegalSupportScreen({super.key, this.initialTab = 'terms'});

  @override
  State<LegalSupportScreen> createState() => _LegalSupportScreenState();
}

class _LegalSupportScreenState extends State<LegalSupportScreen> {
  late String tab;
  static const String lastUpdated = '2026-11-30';
  static const String legalReview = 'Independent legal review pending. No qualified legal review evidence is available in this repository; drafts must be reviewed by qualified counsel before being treated as legally approved.';

  static final Map<String, Map<String, Object>> policies = {
    'terms': {'title':'Terms of Service','sections':[
      ['Acceptance','By using Naksha AI, you agree to these Terms. Informational draft; not legal advice or regulatory compliance certification.'],
      ['Service Scope','AI-assisted preliminary architectural concept/design tools. Outputs may contain errors and require independent verification.'],
      ['Closed Testing','Owner-approved closed testing: SUBSCRIPTIONS_ENABLED=false. Eligible accounts may receive one-time 24 closed-testing credits. Generation/variant cost 8 credits when charged. Paid purchases/subscription activation disabled unless separately enabled and verified.'],
      ['Disclaimers','See AI and Engineering/Architectural disclaimers. No certified engineering, legal, municipal, or construction approval.'],
    ]},
    'privacy': {'title':'Privacy Policy','sections':[
      ['Data Collected','Account, project, and billing/credit records as described in web policy; no secrets logged.'],
      ['Use','Authentication, project generation/storage, credits/subscriptions, exports/estimates/compliance assistance, security/debugging, support.'],
      ['AI/Third-Party','If AI provider keys configured, inputs may be sent to configured providers. Provider retention/training/subprocessing terms are provider-dependent and NOT VERIFIED.'],
      ['Security','Passwords hashed; token auth used. No system perfectly secure. Production config NOT VERIFIED in this workspace.'],
    ]},
    'billing': {'title':'Billing Policy','sections':[
      ['Closed Testing','Purchases/subscription activations disabled while SUBSCRIPTIONS_ENABLED=false. Catalog pricing may be shown for transparency only.'],
      ['Catalog','Free Rs0/USD0 (10), Starter Rs1499/USD7 (80), Pro Rs4499/USD19 (300), Architect Rs11999/USD49 (1000), Studio Rs29999/USD129 (3000). Availability depends on verified deployment flags/config.'],
      ['No False Claims','No live payment acceptance or paid activation claimed without verified evidence.'],
    ]},
    'refunds': {'title':'Refund Policy','sections':[
      ['Generation Failures','Failed credit-consuming generation/variant operations release/refund reserved credits by backend ledger logic.'],
      ['Closed Testing','Paid purchases/subscriptions disabled; no paid purchase refund promised because paid checkout is not operational by policy.'],
      ['Chargebacks','Provider-dependent and NOT VERIFIED as operational without owner/provider evidence.'],
    ]},
    'credits': {'title':'Credit Policy','sections':[
      ['Allocation','One-time 24 closed-testing credits for eligible accounts when SUBSCRIPTIONS_ENABLED=false; distinct from Free catalog baseline (10). No auto refill.'],
      ['Consumption','Plan generation/variant generation cost 8 credits when charged.'],
      ['Reserve/Commit/Release','Idempotency keys used; reserve before execution, commit on success, release/refund on failure. Backend ledger/balance is authoritative.'],
    ]},
    'aup': {'title':'Acceptable Use Policy','sections':[
      ['Prohibited','No unlawful activity, fraud, infringement, malware, unauthorized access, abuse, or bypassing credit/payment/security controls.'],
      ['No Harmful Reliance','Do not represent outputs as certified engineering, approved construction drawings, or official compliance approval.'],
    ]},
    'ai-disclaimer': {'title':'AI Disclaimer','sections':[
      ['Preliminary','AI-assisted preliminary concept/design assistance; may be incomplete, inaccurate, or unsuitable.'],
      ['Verification','Independently verify dimensions, materials, costs, bylaws, structural/system design, constructability before use beyond concept exploration.'],
    ]},
    'engineering-disclaimer': {'title':'Engineering & Architectural Disclaimer','sections':[
      ['Not Certified','Not certified architectural/structural/MEP/fire/civil engineering services. Outputs are not construction documents or permit approvals.'],
      ['Professional Review','Consult qualified local architects/engineers and authorities before construction, permitting, procurement, or contractual reliance.'],
    ]},
    'data-retention': {'title':'Data Retention & Deletion Policy','sections':[
      ['Projects','Authenticated owners can delete their own projects. Projects stored until deleted or removed through authorized processes.'],
      ['Account/Data Deletion','No verified self-service account deletion endpoint; request through support. Identity verification may be required.'],
      ['Records','Transactions/invoices/credit ledger/audit records may be retained for accounting, security, fraud prevention, integrity. Ledger/audit designed immutable in code.'],
    ]},
  };

  static const List<List<String>> faq = [
    ['Is Naksha AI construction-ready?','No. Preliminary AI-assisted concept/design artifacts only. Verify with qualified local professionals and authorities before construction or permit submission.'],
    ['Are paid purchases available during closed testing?','No. SUBSCRIPTIONS_ENABLED=false; purchases/subscription activations disabled by policy.'],
    ['How many closed-testing credits?','Eligible accounts may receive one-time 24 credits, distinct from Free catalog baseline (10). No auto refill.'],
    ['How much does generation cost?','Plan generation/variant generation cost 8 credits per operation when charged.'],
    ['What if generation fails?','Reserved credits are released/refunded by backend credit logic on failure.'],
    ['Can I delete my data?','Project deletion is available in-app for owned projects. Account/data deletion requires support request; no verified self-service account deletion endpoint.'],
  ];

  @override
  void initState() { super.initState(); tab = widget.initialTab; }

  @override
  Widget build(BuildContext context) {
    final lang = LanguageScope.of(context);
    final tabs = [...policies.keys, 'faq', 'support'];
    return Scaffold(
      appBar: AppBar(title: Text(lang.t('Legal, Policies & Support', 'Legal, Policies & Support'))),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Text('Version m15-draft-1 | Last updated $lastUpdated', style: const TextStyle(fontSize: 12, color: Color(0xFF64748B))),
          const SizedBox(height: 8),
          Container(padding: const EdgeInsets.all(12), decoration: BoxDecoration(color: const Color(0xFFFFFBEB), border: Border.all(color: const Color(0xFFFDE68A)), borderRadius: BorderRadius.circular(10)), child: const Text(legalReview, style: TextStyle(fontSize: 12, color: Color(0xFF92400E)))),
          const SizedBox(height: 12),
          Wrap(spacing: 8, runSpacing: 8, children: tabs.map((k) {
            final selected = tab == k;
            final label = k == 'faq' ? 'FAQ' : k == 'support' ? lang.t('Support','Support') : (policies[k]!['title'] as String);
            return ChoiceChip(label: Text(label), selected: selected, onSelected: (_) => setState(() => tab = k));
          }).toList()),
          const SizedBox(height: 16),
          if (tab == 'faq') ...[
            Text('FAQ', style: Theme.of(context).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.bold)),
            const SizedBox(height: 8),
            ...faq.map((e) => Card(child: Padding(padding: const EdgeInsets.all(12), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [Text(e[0], style: const TextStyle(fontWeight: FontWeight.w600)), const SizedBox(height: 4), Text(e[1], style: const TextStyle(color: Color(0xFF475569)))])))),
          ] else if (tab == 'support') ...[
            Text(lang.t('Support, Bug Reporting & Feedback','Support, Bug Reporting & Feedback'), style: Theme.of(context).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.bold)),
            const SizedBox(height: 8),
            _supportCard('Channel status', 'NOT VERIFIED. Owner must provide and verify an operational support contact/channel (email/helpdesk/ticketing) before support can be marked PASS.', true),
            _supportCard('Bug report', 'Include summary, reproduction steps, expected/actual, device/browser, project ID, screenshots. Do not send secrets.', false),
            _supportCard('Feedback', 'Share usability/workflow feedback. Do not include unnecessary sensitive personal data.', false),
            _supportCard('Billing & credits', 'Closed testing: purchases disabled. For discrepancies include account email, operation time, project ID, ledger details.', false),
            _supportCard('Account/data deletion', 'Project deletion available in-app for owned projects. Account/data deletion requires support request; no verified self-service account deletion endpoint.', false),
          ] else ...[
            Text(policies[tab]!['title'] as String, style: Theme.of(context).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.bold)),
            const SizedBox(height: 8),
            ...((policies[tab]!['sections'] as List<List<String>>).map((s) => Card(child: Padding(padding: const EdgeInsets.all(12), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [Text(s[0], style: const TextStyle(fontWeight: FontWeight.w600)), const SizedBox(height: 4), Text(s[1], style: const TextStyle(color: Color(0xFF475569)))]))))),
          ],
          const SizedBox(height: 16),
          const Text('Outputs are preliminary AI-assisted concept/design artifacts. Independent legal/professional verification required before construction, permitting, procurement, or contractual reliance.', style: TextStyle(fontSize: 12, color: Color(0xFF64748B))),
        ],
      ),
    );
  }

  Widget _supportCard(String title, String body, bool warn) {
    return Card(color: warn ? const Color(0xFFFFFBEB) : null, child: Padding(padding: const EdgeInsets.all(12), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [Text(title, style: const TextStyle(fontWeight: FontWeight.w600)), const SizedBox(height: 4), Text(body, style: const TextStyle(color: Color(0xFF475569)))])));
  }
}
