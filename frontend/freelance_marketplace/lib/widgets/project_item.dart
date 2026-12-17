import 'package:flutter/material.dart';
import 'package:freelance_marketplace/screens/project_details_screen.dart';
import '../models/project.dart';

class ProjectItem extends StatelessWidget {
  final Project project;

  const ProjectItem({super.key, required this.project});

  static const Color primaryColor = Color(0xFF2E8B57);

  String formatRelativeDate(String dateString) {
    final date = DateTime.parse(dateString);
    final difference = DateTime.now().difference(date);

    if (difference.isNegative) {
      return 'به‌زودی';
    } else if (difference.inMinutes < 1) {
      return 'لحظاتی پیش';
    } else if (difference.inHours < 1) {
      return '${difference.inMinutes} دقیقه پیش';
    } else if (difference.inDays < 1) {
      return '${difference.inHours} ساعت پیش';
    } else {
      return '${difference.inDays} روز پیش';
    }
  }

  String get budget {
    if (project.budgetMin == null && project.budgetMax == null) {
      return 'توافقی';
    }

    if (project.budgetMin != null && project.budgetMax != null) {
      return '${project.budgetMin!.toStringAsFixed(0)} تا ${project.budgetMax!.toStringAsFixed(0)}';
    }

    if (project.budgetMin != null) {
      return 'از ${project.budgetMin!.toStringAsFixed(0)}';
    }

    return 'تا ${project.budgetMax!.toStringAsFixed(0)}';
  }

  @override
  Widget build(BuildContext context) {
    final details = <String, String>{
      'title': project.title,
      'description': project.description,
      'skills': project.skills.join('، '),
      'budget': budget,
      'date': project.createdAt,
      'proposals': '${project.proposalCount} پیشنهاد',
      'status': project.status,
      'payment': project.pricingType,
      'category': project.categories.join('، '),
      'employer': project.employerName,
    };

    return Container(
      padding: const EdgeInsets.symmetric(vertical: 20),
      decoration: BoxDecoration(
        border: Border(bottom: BorderSide(color: Colors.grey.shade200)),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(
            flex: 3,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  project.title,
                  style: const TextStyle(
                    color: primaryColor,
                    fontSize: 17,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                const SizedBox(height: 10),
                Text(
                  project.description,
                  style: const TextStyle(
                    fontSize: 14,
                    height: 1.8,
                    color: Colors.black87,
                  ),
                ),
                const SizedBox(height: 12),
                Text(
                  'مهارت‌ها: ${project.skills.join('، ')}',
                  style: TextStyle(fontSize: 12, color: Colors.grey.shade600),
                ),
                const SizedBox(height: 10),

                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    if (project.categories.isNotEmpty)
                      Chip(
                        label: Text(
                          'دسته‌بندی: ${project.categories.join('، ')}',
                        ),
                      ),

                    Chip(
                      label: Text(
                        project.pricingType == 'Fixed'
                            ? 'پرداخت ثابت'
                            : project.pricingType == 'Hourly'
                            ? 'پرداخت ساعتی'
                            : project.pricingType,
                      ),
                    ),

                    if (project.employerName.isNotEmpty)
                      Chip(label: Text('کارفرما: ${project.employerName}')),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(width: 30),
          Expanded(
            flex: 1,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  budget,
                  style: const TextStyle(
                    fontSize: 14,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                const SizedBox(height: 12),
                Text(
                  formatRelativeDate(project.createdAt),
                  style: const TextStyle(fontSize: 12),
                ),
                const SizedBox(height: 8),
                Text(
                  '${project.proposalCount} پیشنهاد',
                  style: const TextStyle(fontSize: 12),
                ),
                const SizedBox(height: 16),
                OutlinedButton(
                  onPressed: () {
                    Navigator.push(
                      context,
                      MaterialPageRoute(
                        builder: (context) =>
                            ProjectDetailsScreen(project: project),
                      ),
                    );
                  },
                  style: OutlinedButton.styleFrom(
                    foregroundColor: primaryColor,
                    side: const BorderSide(color: primaryColor),
                  ),
                  child: const Text('مشاهده پروژه'),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
