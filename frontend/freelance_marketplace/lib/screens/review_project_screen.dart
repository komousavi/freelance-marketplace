import 'package:flutter/material.dart';
import '../widgets/app_header.dart';
import '../services/project_service.dart';

class ReviewProjectScreen extends StatefulWidget {
  final Map<String, dynamic> projectData;
  final int? projectId;
  const ReviewProjectScreen({
    super.key,
    required this.projectData,
    this.projectId,
  });

  @override
  State<ReviewProjectScreen> createState() => _ReviewProjectScreenState();
}

class _ReviewProjectScreenState extends State<ReviewProjectScreen> {
  bool isSubmitting = false;

  Future<void> _submitProject() async {
    setState(() {
      isSubmitting = true;
    });

    try {
      final projectService = ProjectService();

      if (widget.projectId == null) {
        await projectService.createProject(widget.projectData);
      } else {
        await projectService.updateProject(
          widget.projectId!,
          widget.projectData,
        );
      }

      if (!mounted) return;

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            widget.projectId == null
                ? 'پروژه با موفقیت به‌صورت پیش‌نویس ذخیره شد.'
                : 'پروژه با موفقیت ویرایش شد.',
          ),
        ),
      );

      Navigator.pop(context, true);
    } catch (e) {
      if (!mounted) return;

      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('ذخیره پروژه ناموفق بود: $e')));
    } finally {
      if (mounted) {
        setState(() {
          isSubmitting = false;
        });
      }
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
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Text(
                            'بررسی اطلاعات پروژه',
                            style: TextStyle(
                              fontSize: 26,
                              fontWeight: FontWeight.bold,
                            ),
                          ),

                          const SizedBox(height: 12),

                          const Text(
                            'قبل از انتشار، اطلاعات واردشده را بررسی کنید.',
                            style: TextStyle(fontSize: 15, color: Colors.grey),
                          ),

                          const SizedBox(height: 32),

                          _buildInfoCard(
                            'عنوان پروژه',
                            widget.projectData['title'],
                          ),

                          _buildInfoCard(
                            'توضیحات پروژه',
                            widget.projectData['description'],
                          ),

                          _buildInfoCard(
                            'دسته‌بندی',
                            widget.projectData['category'],
                          ),

                          _buildInfoCard(
                            'مهارت‌های موردنیاز',
                            (widget.projectData['skills'] as List).join('، '),
                          ),

                          _buildInfoCard(
                            'نوع پرداخت',
                            widget.projectData['payment'] == 'Fixed'
                                ? 'پرداخت ثابت'
                                : 'پرداخت ساعتی',
                          ),

                          _buildInfoCard(
                            widget.projectData['payment'] == 'Hourly'
                                ? 'نرخ ساعتی'
                                : 'محدوده بودجه',
                            widget.projectData['payment'] == 'Hourly'
                                ? '${widget.projectData['minBudget']} تومان در ساعت'
                                : '${widget.projectData['minBudget']} تا '
                                      '${widget.projectData['maxBudget']} تومان',
                          ),

                          const SizedBox(height: 32),

                          Row(
                            children: [
                              Expanded(
                                child: OutlinedButton(
                                  onPressed: () {
                                    Navigator.pop(context);
                                  },
                                  style: OutlinedButton.styleFrom(
                                    foregroundColor: const Color(0xFF00834B),
                                    padding: const EdgeInsets.symmetric(
                                      vertical: 18,
                                    ),
                                  ),
                                  child: const Text('بازگشت و ویرایش'),
                                ),
                              ),

                              const SizedBox(width: 16),

                              Expanded(
                                child: ElevatedButton(
                                  onPressed: isSubmitting
                                      ? null
                                      : _submitProject,
                                  style: ElevatedButton.styleFrom(
                                    backgroundColor: const Color(0xFF00834B),
                                    foregroundColor: Colors.white,
                                    elevation: 0,
                                    padding: const EdgeInsets.symmetric(
                                      vertical: 18,
                                    ),
                                  ),
                                  child: isSubmitting
                                      ? const SizedBox(
                                          height: 20,
                                          width: 20,
                                          child: CircularProgressIndicator(
                                            strokeWidth: 2,
                                            color: Colors.white,
                                          ),
                                        )
                                      : Text(
                                          widget.projectId == null
                                              ? 'تأیید و ذخیره پیش‌نویس'
                                              : 'تأیید و ذخیره تغییرات',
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
          ],
        ),
      ),
    );
  }

  Widget _buildInfoCard(String title, String value) {
    return Container(
      width: double.infinity,
      margin: const EdgeInsets.only(bottom: 16),
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: const Color(0xFFF9FAFB),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: const Color(0xFFE5E7EB)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(title, style: const TextStyle(fontSize: 14, color: Colors.grey)),
          const SizedBox(height: 8),
          Text(
            value,
            style: const TextStyle(
              fontSize: 16,
              fontWeight: FontWeight.w600,
              height: 1.7,
            ),
          ),
        ],
      ),
    );
  }
}
