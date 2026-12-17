import 'package:flutter/material.dart';
import '../app_state.dart';
import '../widgets/app_header.dart';
import '../widgets/submit_proposal_dialog.dart';
import '../models/project.dart';

class ProjectDetailsScreen extends StatelessWidget {
  final Project project;

  const ProjectDetailsScreen({super.key, required this.project});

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
                          Container(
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
                                // نوار سبز بالای کارت
                                Container(
                                  height: 8,
                                  decoration: const BoxDecoration(
                                    color: Color(0xFF00834B),
                                    borderRadius: BorderRadius.vertical(
                                      top: Radius.circular(12),
                                    ),
                                  ),
                                ),

                                Padding(
                                  padding: const EdgeInsets.all(24),
                                  child: Column(
                                    crossAxisAlignment:
                                        CrossAxisAlignment.start,
                                    children: [
                                      Align(
                                        alignment: Alignment.centerRight,
                                        child: Container(
                                          padding: const EdgeInsets.symmetric(
                                            horizontal: 14,
                                            vertical: 6,
                                          ),
                                          decoration: BoxDecoration(
                                            color: const Color(0xFFE8F8F0),
                                            borderRadius: BorderRadius.circular(
                                              20,
                                            ),
                                          ),
                                          child: Text(
                                            project.status == 'Open'
                                                ? 'باز'
                                                : project.status,
                                            style: const TextStyle(
                                              color: Color(0xFF00834B),
                                              fontSize: 13,
                                            ),
                                          ),
                                        ),
                                      ),
                                      const SizedBox(height: 28),
                                      Text(
                                        project.title,
                                        style: const TextStyle(
                                          fontSize: 23,
                                          fontWeight: FontWeight.bold,
                                        ),
                                      ),
                                      const SizedBox(height: 28),

                                      Row(
                                        children: [
                                          const Icon(
                                            Icons.payments_outlined,
                                            color: Colors.grey,
                                            size: 20,
                                          ),
                                          const SizedBox(width: 8),
                                          Text(
                                            project.pricingType == 'Fixed'
                                                ? (project.budgetMin != null
                                                      ? '${project.budgetMin} تا ${project.budgetMax ?? project.budgetMin}'
                                                      : 'تعیین نشده')
                                                : (project.budgetMin != null
                                                      ? '${project.budgetMin} تا ${project.budgetMax ?? project.budgetMin} در ساعت'
                                                      : 'تعیین نشده'),
                                            style: const TextStyle(
                                              fontSize: 15,
                                              color: Colors.grey,
                                            ),
                                          ),
                                        ],
                                      ),

                                      const SizedBox(height: 16),

                                      Row(
                                        children: [
                                          const Icon(
                                            Icons.access_time,
                                            color: Colors.grey,
                                            size: 20,
                                          ),
                                          const SizedBox(width: 8),
                                          Text(
                                            project.pricingType == 'Hourly'
                                                ? 'پرداخت ساعتی'
                                                : 'پرداخت پروژه‌ای',
                                            style: const TextStyle(
                                              fontSize: 15,
                                              color: Colors.grey,
                                            ),
                                          ),
                                        ],
                                      ),

                                      const SizedBox(height: 16),
                                      Row(
                                        children: [
                                          const Icon(
                                            Icons.calendar_today_outlined,
                                            color: Colors.grey,
                                            size: 20,
                                          ),
                                          const SizedBox(width: 8),
                                          Text(
                                            'تاریخ انتشار: ${project.createdAt.isNotEmpty ? project.createdAt.split('T').first : 'نامشخص'}',
                                            style: const TextStyle(
                                              fontSize: 15,
                                              color: Colors.grey,
                                            ),
                                          ),
                                        ],
                                      ),
                                      const SizedBox(height: 16),

                                      Row(
                                        children: [
                                          const Icon(
                                            Icons.event_outlined,
                                            color: Colors.grey,
                                            size: 20,
                                          ),
                                          const SizedBox(width: 8),
                                          Text(
                                            'مهلت انجام: ${project.deadline != null && project.deadline!.isNotEmpty ? project.deadline!.split('T').first : 'تعیین نشده'}',
                                            style: const TextStyle(
                                              fontSize: 15,
                                              color: Colors.grey,
                                            ),
                                          ),
                                        ],
                                      ),
                                      Row(
                                        children: [
                                          const Icon(
                                            Icons.people_outline,
                                            color: Colors.grey,
                                            size: 20,
                                          ),
                                          const SizedBox(width: 8),
                                          Text(
                                            'تعداد پیشنهادها: ${project.proposalCount}',
                                            style: const TextStyle(
                                              fontSize: 15,
                                              color: Colors.grey,
                                            ),
                                          ),
                                        ],
                                      ),
                                      const SizedBox(height: 36),
                                      const Divider(),
                                      const SizedBox(height: 24),
                                      const Text(
                                        'توضیحات پروژه',
                                        style: TextStyle(
                                          fontSize: 19,
                                          fontWeight: FontWeight.bold,
                                        ),
                                      ),

                                      const SizedBox(height: 16),

                                      Text(
                                        project.description.isNotEmpty
                                            ? project.description
                                            : 'توضیحاتی ثبت نشده است.',
                                        style: const TextStyle(
                                          fontSize: 15,
                                          height: 2,
                                          color: Colors.black87,
                                        ),
                                        textAlign: TextAlign.justify,
                                      ),

                                      const SizedBox(height: 32),
                                      const Divider(),
                                      const SizedBox(height: 24),

                                      const Text(
                                        'دسته‌بندی پروژه',
                                        style: TextStyle(
                                          fontSize: 19,
                                          fontWeight: FontWeight.bold,
                                        ),
                                      ),

                                      const SizedBox(height: 12),

                                      Text(
                                        project.categories.isNotEmpty
                                            ? project.categories.join('، ')
                                            : 'نامشخص',
                                        style: const TextStyle(fontSize: 15),
                                      ),

                                      const SizedBox(height: 28),
                                      const SizedBox(height: 12),

                                      const Text(
                                        'مهارت‌های موردنیاز',
                                        style: TextStyle(
                                          fontSize: 16,
                                          fontWeight: FontWeight.bold,
                                        ),
                                      ),
                                      const SizedBox(height: 8),
                                      Text(
                                        project.skills.isNotEmpty
                                            ? project.skills.join('، ')
                                            : 'مهارتی ثبت نشده است.',
                                        style: const TextStyle(fontSize: 15),
                                      ),

                                      const SizedBox(height: 32),
                                      const Divider(),
                                      const SizedBox(height: 24),

                                      Column(
                                        crossAxisAlignment:
                                            CrossAxisAlignment.start,
                                        children: [
                                          Text(
                                            project.employerName.isNotEmpty
                                                ? project.employerName
                                                : 'نامشخص',
                                            style: const TextStyle(
                                              fontSize: 16,
                                              fontWeight: FontWeight.bold,
                                            ),
                                          ),
                                          const SizedBox(height: 6),
                                          const Text(
                                            'کارفرمای پروژه',
                                            style: TextStyle(
                                              color: Colors.grey,
                                              fontSize: 13,
                                            ),
                                          ),
                                        ],
                                      ),

                                      const SizedBox(height: 32),

                                      SizedBox(
                                        width: double.infinity,
                                        height: 50,
                                        child: ElevatedButton(
                                          onPressed: () async {
                                            if (!appState.isLoggedIn) {
                                              ScaffoldMessenger.of(
                                                context,
                                              ).showSnackBar(
                                                const SnackBar(
                                                  content: Text(
                                                    'برای ارسال پیشنهاد ابتدا وارد حساب کاربری شوید.',
                                                  ),
                                                ),
                                              );
                                              return;
                                            }

                                            if (appState.currentRole !=
                                                'freelancer') {
                                              ScaffoldMessenger.of(
                                                context,
                                              ).showSnackBar(
                                                const SnackBar(
                                                  content: Text(
                                                    'ارسال پیشنهاد فقط برای فریلنسرها امکان‌پذیر است.',
                                                  ),
                                                ),
                                              );
                                              return;
                                            }

                                            if (project.status != 'Open') {
                                              ScaffoldMessenger.of(
                                                context,
                                              ).showSnackBar(
                                                const SnackBar(
                                                  content: Text(
                                                    'این پروژه در حال حاضر پذیرای پیشنهاد نیست.',
                                                  ),
                                                ),
                                              );
                                              return;
                                            }

                                            final submitted =
                                                await showDialog<bool>(
                                                  context: context,
                                                  builder: (_) =>
                                                      SubmitProposalDialog(
                                                        projectId:
                                                            project.projectId,
                                                        pricingType:
                                                            project.pricingType,
                                                      ),
                                                );

                                            if (submitted == true &&
                                                context.mounted) {
                                              ScaffoldMessenger.of(
                                                context,
                                              ).showSnackBar(
                                                const SnackBar(
                                                  content: Text(
                                                    'پیشنهاد شما با موفقیت ثبت شد.',
                                                  ),
                                                ),
                                              );
                                            }
                                          },
                                          style: ElevatedButton.styleFrom(
                                            backgroundColor: const Color(
                                              0xFF00834B,
                                            ),
                                            foregroundColor: Colors.white,
                                            shape: RoundedRectangleBorder(
                                              borderRadius:
                                                  BorderRadius.circular(8),
                                            ),
                                          ),
                                          child: const Text(
                                            'ارسال پیشنهاد',
                                            style: TextStyle(
                                              fontSize: 16,
                                              fontWeight: FontWeight.bold,
                                            ),
                                          ),
                                        ),
                                      ),
                                    ],
                                  ),
                                ),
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
          ],
        ),
      ),
    );
  }
}
