import 'package:flutter/material.dart';

class SubmitProposalDialog extends StatefulWidget {
  const SubmitProposalDialog({super.key});

  @override
  State<SubmitProposalDialog> createState() => _SubmitProposalDialogState();
}

class _SubmitProposalDialogState extends State<SubmitProposalDialog> {
  final _formKey = GlobalKey<FormState>();

  final _amountController = TextEditingController();
  final _daysController = TextEditingController();
  final _descriptionController = TextEditingController();

  static const Color primaryGreen = Color(0xFF00834B);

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

  void submitProposal() {
    if (_formKey.currentState!.validate()) {
      Navigator.pop(context);

      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('پیشنهاد شما آماده ثبت است.')),
      );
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
                    // Header
                    Row(
                      children: [
                        IconButton(
                          onPressed: () => Navigator.pop(context),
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

                    // Amount
                    _buildLabel('مبلغ پیشنهادی شما'),
                    const SizedBox(height: 10),
                    _buildInput(
                      controller: _amountController,
                      hint: 'مثال: ۵,۰۰۰,۰۰۰',
                      unit: 'تومان',
                    ),

                    const SizedBox(height: 28),

                    // Delivery time
                    _buildLabel('زمان تحویل'),
                    const SizedBox(height: 10),
                    _buildInput(
                      controller: _daysController,
                      hint: 'مثال: ۱۰',
                      unit: 'روز',
                    ),

                    const SizedBox(height: 28),

                    // Description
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

                    // Buttons
                    Row(
                      mainAxisAlignment: MainAxisAlignment.start,
                      children: [
                        OutlinedButton(
                          onPressed: () => Navigator.pop(context),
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
                          onPressed: submitProposal,
                          icon: const Icon(Icons.send),
                          label: const Text('ثبت پیشنهاد'),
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
