import 'package:flutter/material.dart';
import '../services/project_service.dart';

class SubmitProposalDialog extends StatefulWidget {
  final int projectId;
  final String pricingType;

  const SubmitProposalDialog({
    super.key,
    required this.projectId,
    required this.pricingType,
  });

  @override
  State<SubmitProposalDialog> createState() => _SubmitProposalDialogState();
}

class _SubmitProposalDialogState extends State<SubmitProposalDialog> {
  final _formKey = GlobalKey<FormState>();

  final _amountController = TextEditingController();
  final _daysController = TextEditingController();
  final _descriptionController = TextEditingController();

  final _projectService = ProjectService();

  bool _isSubmitting = false;

  static const Color primaryGreen = Color(0xFF00834B);

  bool get isHourly => widget.pricingType.toLowerCase() == 'hourly';

  @override
  void dispose() {
    _amountController.dispose();
    _daysController.dispose();
    _descriptionController.dispose();
    super.dispose();
  }

  String? validatePositiveNumber(String? value) {
    if (value == null || value.trim().isEmpty) {
      return 'این فیلد الزامی است';
    }

    final number = int.tryParse(value.trim());

    if (number == null || number <= 0) {
      return 'یک عدد معتبر و بزرگ‌تر از صفر وارد کنید';
    }

    return null;
  }

  Future<void> submitProposal() async {
    if (!_formKey.currentState!.validate()) return;

    final amount = int.parse(_amountController.text.trim());
    final days = int.parse(_daysController.text.trim());

    final proposalData = <String, dynamic>{
      'estimated_days': days,
      'cover_letter': _descriptionController.text.trim(),
      if (isHourly)
        'proposed_hourly_price': amount
      else
        'proposed_price': amount,
    };

    setState(() {
      _isSubmitting = true;
    });

    try {
      await _projectService.submitProposal(widget.projectId, proposalData);

      if (mounted) {
        Navigator.pop(context, true);
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(e.toString().replaceFirst('Exception: ', ''))),
        );
      }
    } finally {
      if (mounted) {
        setState(() {
          _isSubmitting = false;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Directionality(
      textDirection: TextDirection.rtl,
      child: Dialog(
        backgroundColor: Colors.white,
        insetPadding: const EdgeInsets.symmetric(horizontal: 24, vertical: 24),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 850),
          child: SingleChildScrollView(
            child: Padding(
              padding: const EdgeInsets.all(32),
              child: Form(
                key: _formKey,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Row(
                      children: [
                        IconButton(
                          onPressed: _isSubmitting
                              ? null
                              : () => Navigator.pop(context),
                          icon: const Icon(
                            Icons.close,
                            color: Colors.blueGrey,
                            size: 28,
                          ),
                        ),
                        const Spacer(),
                        const Text(
                          'ارسال پیشنهاد',
                          style: TextStyle(
                            fontSize: 23,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                      ],
                    ),
                    const Divider(height: 32),

                    _buildLabel(
                      isHourly ? 'نرخ ساعتی پیشنهادی شما' : 'مبلغ پیشنهادی شما',
                    ),
                    const SizedBox(height: 10),
                    _buildInput(
                      controller: _amountController,
                      hint: 'مبلغ پیشنهادی را وارد کنید',
                      unit: isHourly ? 'تومان در ساعت' : 'تومان',
                    ),

                    const SizedBox(height: 28),

                    _buildLabel('زمان تحویل'),
                    const SizedBox(height: 10),
                    _buildInput(
                      controller: _daysController,
                      hint: 'مثال: ۱۰',
                      unit: 'روز',
                    ),

                    const SizedBox(height: 28),

                    _buildLabel('توضیحات پیشنهاد شما'),
                    const SizedBox(height: 10),
                    TextFormField(
                      controller: _descriptionController,
                      maxLines: 5,
                      maxLength: 1000,
                      validator: (value) {
                        if (value == null || value.trim().isEmpty) {
                          return 'توضیحات پیشنهاد را وارد کنید';
                        }
                        return null;
                      },
                      decoration: _inputDecoration(
                        hint: 'لطفاً توضیحات کامل پیشنهاد خود را بنویسید...',
                      ),
                    ),

                    const Divider(height: 32),

                    Row(
                      children: [
                        OutlinedButton(
                          onPressed: _isSubmitting
                              ? null
                              : () => Navigator.pop(context),
                          style: OutlinedButton.styleFrom(
                            foregroundColor: primaryGreen,
                            side: const BorderSide(color: primaryGreen),
                            padding: const EdgeInsets.symmetric(
                              horizontal: 35,
                              vertical: 16,
                            ),
                            shape: RoundedRectangleBorder(
                              borderRadius: BorderRadius.circular(12),
                            ),
                          ),
                          child: const Text('لغو'),
                        ),
                        const SizedBox(width: 12),
                        ElevatedButton.icon(
                          onPressed: _isSubmitting ? null : submitProposal,
                          icon: _isSubmitting
                              ? const SizedBox(
                                  width: 18,
                                  height: 18,
                                  child: CircularProgressIndicator(
                                    strokeWidth: 2,
                                    color: Colors.white,
                                  ),
                                )
                              : const Icon(Icons.send),
                          label: Text(
                            _isSubmitting ? 'در حال ثبت...' : 'ثبت پیشنهاد',
                          ),
                          style: ElevatedButton.styleFrom(
                            backgroundColor: primaryGreen,
                            foregroundColor: Colors.white,
                            padding: const EdgeInsets.symmetric(
                              horizontal: 28,
                              vertical: 16,
                            ),
                            shape: RoundedRectangleBorder(
                              borderRadius: BorderRadius.circular(12),
                            ),
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildLabel(String title) {
    return Text(
      '$title *',
      style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
    );
  }

  Widget _buildInput({
    required TextEditingController controller,
    required String hint,
    required String unit,
  }) {
    return TextFormField(
      controller: controller,
      keyboardType: TextInputType.number,
      validator: validatePositiveNumber,
      decoration: _inputDecoration(hint: hint, suffix: unit),
    );
  }

  InputDecoration _inputDecoration({required String hint, String? suffix}) {
    return InputDecoration(
      hintText: hint,
      suffixText: suffix,
      filled: true,
      fillColor: const Color(0xFFFAFBFD),
      contentPadding: const EdgeInsets.symmetric(horizontal: 20, vertical: 18),
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: Color(0xFFD9DFE8)),
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: Color(0xFFD9DFE8)),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: primaryGreen, width: 1.5),
      ),
    );
  }
}
