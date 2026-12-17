import 'package:flutter/material.dart';
import '../widgets/app_header.dart';
import '../models/proposal.dart';
import '../services/project_service.dart';

class ProposalDetailsScreen extends StatefulWidget {
  final Proposal proposal;

  const ProposalDetailsScreen({super.key, required this.proposal});

  @override
  State<ProposalDetailsScreen> createState() => _ProposalDetailsScreenState();
}

class _ProposalDetailsScreenState extends State<ProposalDetailsScreen> {
  static const Color green = Color(0xFF00834B);

  final ProjectService _projectService = ProjectService();

  bool _isSubmitting = false;
  late String _status;

  @override
  void initState() {
    super.initState();
    _status = widget.proposal.status;
  }

  Widget _infoRow(IconData icon, String title, String value) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(icon, color: green, size: 22),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                title,
                style: TextStyle(fontSize: 13, color: Colors.grey.shade600),
              ),
              const SizedBox(height: 5),
              Text(
                value,
                style: const TextStyle(
                  fontSize: 15,
                  fontWeight: FontWeight.w600,
                  color: Color(0xFF17213D),
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Future<void> _decideProposal(String action) async {
    if (_isSubmitting) return;

    setState(() {
      _isSubmitting = true;
    });

    try {
      await _projectService.decideProposal(widget.proposal.proposalId, action);

      if (!mounted) return;
      Navigator.pop(context, true);
    } catch (e) {
      if (!mounted) return;

      setState(() {
        _isSubmitting = false;
      });

      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('خطا در ثبت تصمیم: $e')));
    }
  }

  @override
  Widget build(BuildContext context) {
    return Directionality(
      textDirection: TextDirection.rtl,
      child: Scaffold(
        backgroundColor: Colors.white,
        body: Column(
          children: [
            const AppHeader(),
            Expanded(
              child: SingleChildScrollView(
                child: Center(
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 1000),
                    child: Padding(
                      padding: const EdgeInsets.all(24),
                      child: Container(
                        width: double.infinity,
                        decoration: BoxDecoration(
                          color: Colors.white,
                          borderRadius: BorderRadius.circular(12),
                          border: Border.all(color: Colors.grey.shade200),
                          boxShadow: [
                            BoxShadow(
                              color: Colors.black.withValues(alpha: 0.05),
                              blurRadius: 6,
                              offset: const Offset(0, 2),
                            ),
                          ],
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Container(
                              height: 8,
                              decoration: const BoxDecoration(
                                color: green,
                                borderRadius: BorderRadius.vertical(
                                  top: Radius.circular(12),
                                ),
                              ),
                            ),
                            Padding(
                              padding: const EdgeInsets.all(24),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Align(
                                    alignment: Alignment.centerRight,
                                    child: Container(
                                      padding: const EdgeInsets.symmetric(
                                        horizontal: 12,
                                        vertical: 6,
                                      ),
                                      decoration: BoxDecoration(
                                        color: const Color(0xFFEAF7F0),
                                        borderRadius: BorderRadius.circular(20),
                                      ),
                                      child: Text(
                                        widget.proposal.status,
                                        style: const TextStyle(
                                          color: green,
                                          fontWeight: FontWeight.w600,
                                        ),
                                      ),
                                    ),
                                  ),

                                  const SizedBox(height: 20),

                                  Text(
                                    widget
                                            .proposal
                                            .freelancerFullName
                                            .isNotEmpty
                                        ? widget.proposal.freelancerFullName
                                        : widget.proposal.username ?? 'فریلنسر',
                                    style: const TextStyle(
                                      fontSize: 23,
                                      fontWeight: FontWeight.bold,
                                      color: Color(0xFF17213D),
                                    ),
                                  ),

                                  if (widget.proposal.headline != null &&
                                      widget.proposal.headline!.isNotEmpty) ...[
                                    const SizedBox(height: 8),
                                    Text(
                                      widget.proposal.headline!,
                                      style: TextStyle(
                                        fontSize: 15,
                                        color: Colors.grey.shade700,
                                      ),
                                    ),
                                  ],

                                  const SizedBox(height: 24),

                                  if (widget.proposal.bio != null &&
                                      widget.proposal.bio!.isNotEmpty) ...[
                                    const Text(
                                      'درباره فریلنسر',
                                      style: TextStyle(
                                        fontSize: 17,
                                        fontWeight: FontWeight.bold,
                                      ),
                                    ),
                                    const SizedBox(height: 10),
                                    Text(
                                      widget.proposal.bio!,
                                      style: const TextStyle(
                                        height: 1.8,
                                        color: Color(0xFF17213D),
                                      ),
                                    ),
                                    const SizedBox(height: 24),
                                  ],

                                  const Divider(),

                                  const SizedBox(height: 16),

                                  _infoRow(
                                    Icons.payments_outlined,
                                    'مبلغ پیشنهادی',
                                    widget.proposal.proposedPrice != null
                                        ? '${widget.proposal.proposedPrice} تومان'
                                        : widget.proposal.proposedHourlyPrice !=
                                              null
                                        ? '${widget.proposal.proposedHourlyPrice} تومان / ساعت'
                                        : 'ثبت نشده',
                                  ),

                                  const SizedBox(height: 16),

                                  _infoRow(
                                    Icons.calendar_today_outlined,
                                    'مدت زمان اجرا',
                                    widget.proposal.estimatedDays != null
                                        ? '${widget.proposal.estimatedDays} روز'
                                        : 'ثبت نشده',
                                  ),

                                  const SizedBox(height: 16),

                                  _infoRow(
                                    Icons.access_time,
                                    'تاریخ ارسال',
                                    widget.proposal.submittedAt.isNotEmpty
                                        ? widget.proposal.submittedAt
                                              .split('T')
                                              .first
                                        : 'نامشخص',
                                  ),

                                  if (widget
                                      .proposal
                                      .freelancerSkills
                                      .isNotEmpty) ...[
                                    const SizedBox(height: 24),
                                    const Text(
                                      'مهارت‌ها',
                                      style: TextStyle(
                                        fontSize: 17,
                                        fontWeight: FontWeight.bold,
                                      ),
                                    ),
                                    const SizedBox(height: 12),
                                    Wrap(
                                      spacing: 8,
                                      runSpacing: 8,
                                      children: widget.proposal.freelancerSkills
                                          .map((skill) {
                                            return Container(
                                              padding:
                                                  const EdgeInsets.symmetric(
                                                    horizontal: 12,
                                                    vertical: 7,
                                                  ),
                                              decoration: BoxDecoration(
                                                color: const Color(0xFFEAF7F0),
                                                borderRadius:
                                                    BorderRadius.circular(20),
                                              ),
                                              child: Text(
                                                skill,
                                                style: const TextStyle(
                                                  color: green,
                                                  fontSize: 13,
                                                ),
                                              ),
                                            );
                                          })
                                          .toList(),
                                    ),
                                  ],

                                  const SizedBox(height: 24),

                                  const Divider(),

                                  const SizedBox(height: 16),

                                  const Text(
                                    'متن پیشنهاد',
                                    style: TextStyle(
                                      fontSize: 18,
                                      fontWeight: FontWeight.bold,
                                      color: Color(0xFF17213D),
                                    ),
                                  ),

                                  const SizedBox(height: 12),
                                  Text(
                                    widget.proposal.coverLetter?.isNotEmpty ==
                                            true
                                        ? widget.proposal.coverLetter!
                                        : 'متنی برای پیشنهاد ثبت نشده است.',
                                    textAlign: TextAlign.justify,
                                    style: const TextStyle(
                                      fontSize: 15,
                                      height: 2,
                                      color: Color(0xFF17213D),
                                    ),
                                  ),
                                  const SizedBox(height: 32),

                                  if (_status == 'Pending') ...[
                                    Row(
                                      children: [
                                        Expanded(
                                          child: ElevatedButton(
                                            onPressed: () =>
                                                _decideProposal('accept'),
                                            style: ElevatedButton.styleFrom(
                                              backgroundColor: green,
                                              foregroundColor: Colors.white,
                                              padding:
                                                  const EdgeInsets.symmetric(
                                                    vertical: 14,
                                                  ),
                                            ),
                                            child: const Text('تأیید پیشنهاد'),
                                          ),
                                        ),
                                        const SizedBox(width: 12),
                                        Expanded(
                                          child: OutlinedButton(
                                            onPressed: () =>
                                                _decideProposal('reject'),
                                            style: OutlinedButton.styleFrom(
                                              foregroundColor: Colors.red,
                                              side: const BorderSide(
                                                color: Colors.red,
                                              ),
                                              padding:
                                                  const EdgeInsets.symmetric(
                                                    vertical: 14,
                                                  ),
                                            ),
                                            child: const Text('رد پیشنهاد'),
                                          ),
                                        ),
                                      ],
                                    ),
                                  ],
                                ],
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
