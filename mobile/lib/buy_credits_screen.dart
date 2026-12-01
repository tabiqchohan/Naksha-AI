import 'package:flutter/material.dart';
import 'services/api_service.dart';
import 'services/language_service.dart';
import 'screens/legal_support_screen.dart';

class BuyCreditsScreen extends StatefulWidget {
  const BuyCreditsScreen({super.key});

  @override
  State<BuyCreditsScreen> createState() => _BuyCreditsScreenState();
}

class _BuyCreditsScreenState extends State<BuyCreditsScreen> {
  List plans = [];
  bool loading = true;
  String? buyingId;
  String method = 'stripe';
  String status = '';

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final data = await ApiService.get('/payments/pricing');
      final packs = data['packs'] as Map? ?? {};
      final list = packs.entries.map((e) => {'credits': int.parse(e.key.toString()), ...Map<String, dynamic>.from(e.value as Map)}).toList()
        ..sort((a, b) => (a['credits'] as int).compareTo(b['credits'] as int));
      setState(() {
        plans = list;
        loading = false;
      });
    } catch (e) {
      setState(() {
        loading = false;
        status = e.toString();
        plans = [
          {'credits': 10, 'pkr': 500, 'usd': 1.8, 'name': '10 Credits'},
          {'credits': 25, 'pkr': 1000, 'usd': 3.6, 'name': '25 Credits'},
          {'credits': 50, 'pkr': 1800, 'usd': 6.5, 'name': '50 Credits'},
          {'credits': 100, 'pkr': 3000, 'usd': 10.8, 'name': '100 Credits'},
        ];
      });
    }
  }

  Future<void> _buy(Map p) async {
    final lang = LanguageScope.of(context);
    showDialog(
      context: context,
      builder: (_) => AlertDialog(
        title: Text(lang.t('Temporarily Unavailable', 'Ø¹Ø§Ø±Ø¶ÛŒ Ø·ÙˆØ± Ù¾Ø± Ø¯Ø³ØªÛŒØ§Ø¨ Ù†ÛÛŒÚº')),
        content: Text(lang.t('Closed testing: purchases/subscriptions disabled; 24 one-time credits for eligible accounts; 8 credits per generation/variant; failures release/refund credits. See Policies.', 'Ú¯ÙˆÚ¯Ù„ Ù¾Ù„Û’ Ú©Ù„ÙˆØ²Úˆ Ù¹ÛŒØ³Ù¹Ù†Ú¯ Ú©Û’ Ø¯ÙˆØ±Ø§Ù† Ø³Ø¨Ø³Ú©Ø±Ù¾Ø´Ù†Ø² Ø§ÙˆØ± Ú©Ø±ÛŒÚˆÙ¹Ø³ Ú©ÛŒ Ø®Ø±ÛŒØ¯Ø§Ø±ÛŒ Ø¹Ø§Ø±Ø¶ÛŒ Ø·ÙˆØ± Ù¾Ø± Ù…Ø¹Ø·Ù„ ÛÛ’Û”')),
        actions: [
          TextButton(onPressed: () { Navigator.pop(context); Navigator.push(context, MaterialPageRoute(builder: (_) => const LegalSupportScreen(initialTab: 'billing'))); }, child: Text(lang.t('Policies','Policies'))),
          TextButton(onPressed: () => Navigator.pop(context), child: Text(lang.t('OK', 'Ù¹Ú¾ÛŒÚ© ÛÛ’'))),
        ],
      ),
    );
  }


  @override
  Widget build(BuildContext context) {
    final lang = LanguageScope.of(context);
    return Scaffold(
      backgroundColor: const Color(0xFFF8FAFC),
      appBar: AppBar(backgroundColor: Colors.white, elevation: 0, title: Text(lang.t('Buy Credits', 'Ú©Ø±ÛŒÚˆÙ¹Ø³ Ø®Ø±ÛŒØ¯ÛŒÚº'), style: const TextStyle(color: Color(0xFF0F172A)))),
      body: loading
          ? const Center(child: CircularProgressIndicator())
          : SingleChildScrollView(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(lang.t('Choose a Plan', 'Ù¾Ù„Ø§Ù† Ù…Ù†ØªØ®Ø¨ Ú©Ø±ÛŒÚº'), style: const TextStyle(fontSize: 22, fontWeight: FontWeight.bold)),
                  const SizedBox(height: 6),
                  Text(lang.t('Backend-managed credits/payments. Manual verify is gated for production gateways.', 'Ú©Ø±ÛŒÚˆÙ¹Ø³/Ø§Ø¯Ø§Ø¦ÛŒÚ¯ÛŒØ§Úº Ø¨ÛŒÚ© Ø§ÛŒÙ†Úˆ Ø³Û’ Ù…Ù†Ø¸Ù…Û” Ù¾Ø±ÙˆÚˆÚ©Ø´Ù† Ú¯ÛŒÙ¹ ÙˆÛŒØ² Ú©Û’ Ù„ÛŒÛ’ Ù…ÛŒÙ†ÙˆØ¦Ù„ ØªØµØ¯ÛŒÙ‚ Ù…Ø´Ø±ÙˆØ· ÛÛ’Û”'), style: const TextStyle(color: Color(0xFF64748B), fontSize: 12)),
                  const SizedBox(height: 12),
                  DropdownButtonFormField<String>(
                    initialValue: method,
                    items: [
                      DropdownMenuItem(value: 'stripe', child: Text(lang.t('Stripe (card)', 'Ø§Ø³Ù¹Ø±Ø§Ø¦Ù¾ (Ú©Ø§Ø±Úˆ)'))),
                      DropdownMenuItem(value: 'jazzcash', child: Text(lang.t('JazzCash', 'Ø¬Ø§Ø² Ú©ÛŒØ´'))),
                      DropdownMenuItem(value: 'easypaisa', child: Text(lang.t('Easypaisa', 'Ø§ÛŒØ²ÛŒ Ù¾ÛŒØ³Û'))),
                      DropdownMenuItem(value: 'dev', child: Text(lang.t('Dev/test record', 'ÚˆÛŒÙˆ/Ù¹ÛŒØ³Ù¹ Ø±ÛŒÚ©Ø§Ø±Úˆ'))),
                    ],
                    onChanged: (v) => setState(() => method = v ?? 'stripe'),
                    decoration: InputDecoration(labelText: lang.t('Payment Method', 'Ø§Ø¯Ø§Ø¦ÛŒÚ¯ÛŒ Ú©Ø§ Ø·Ø±ÛŒÙ‚Û'), border: const OutlineInputBorder()),
                  ),
                  const SizedBox(height: 16),
                  ...plans.map((p) => Container(
                        margin: const EdgeInsets.only(bottom: 12),
                        padding: const EdgeInsets.all(16),
                        decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0xFFE2E8F0))),
                        child: Row(
                          children: [
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(p['name']?.toString() ?? '${p['credits']} ${lang.t('Credits', 'Ú©Ø±ÛŒÚˆÙ¹Ø³')}', style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
                                  Text('${p['credits']} ${lang.t('Credits', 'Ú©Ø±ÛŒÚˆÙ¹Ø³')} Â· \$${p['usd']}', style: const TextStyle(color: Color(0xFF64748B))),
                                ],
                              ),
                            ),
                            Column(
                              crossAxisAlignment: CrossAxisAlignment.end,
                              children: [
                                Text('Rs ${p['pkr']}', style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: Color(0xFF2563EB))),
                                const SizedBox(height: 4),
                                ElevatedButton(
                                  onPressed: buyingId == '${p['credits']}' ? null : () => _buy(Map<String, dynamic>.from(p)),
                                  style: ElevatedButton.styleFrom(backgroundColor: const Color(0xFF2563EB)),
                                  child: Text(buyingId == '${p['credits']}' ? '...' : lang.t('Buy', 'Ø®Ø±ÛŒØ¯ÛŒÚº')),
                                ),
                              ],
                            )
                          ],
                        ),
                      )),
                  if (status.isNotEmpty)
                    Container(
                      padding: const EdgeInsets.all(12),
                      decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0xFFE2E8F0))),
                      child: Text(status, style: const TextStyle(fontSize: 12, color: Color(0xFF475569))),
                    ),
                ],
              ),
            ),
    );
  }
}
