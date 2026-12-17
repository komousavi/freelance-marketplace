import 'package:flutter/material.dart';
import '../widgets/app_header.dart';
import 'review_project_screen.dart';
import '../models/category.dart';
import '../models/skill.dart';
import '../services/project_service.dart';
import '../models/project.dart';

class CreateProjectScreen extends StatefulWidget {
  final Project? project;

  const CreateProjectScreen({super.key, this.project});

  @override
  State<CreateProjectScreen> createState() => _CreateProjectScreenState();
}

class _CreateProjectScreenState extends State<CreateProjectScreen> {
  final _formKey = GlobalKey<FormState>();

  final ProjectService _projectService = ProjectService();

  List<Category> categories = [];
  List<Skill> skills = [];

  bool isLoadingOptions = true;
  String? optionsError;

  final titleController = TextEditingController();
  final descriptionController = TextEditingController();
  final minBudgetController = TextEditingController();
  final maxBudgetController = TextEditingController();

  int? selectedCategoryId;
  String? selectedPayment;

  final List<int> selectedSkillIds = [];

  Future<void> continueToReview() async {
    if (titleController.text.trim().isEmpty ||
        descriptionController.text.trim().isEmpty ||
        selectedCategoryId == null ||
        selectedSkillIds.isEmpty ||
        selectedPayment == null ||
        minBudgetController.text.trim().isEmpty ||
        (selectedPayment == 'Fixed' &&
            maxBudgetController.text.trim().isEmpty)) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('لطفاً تمام اطلاعات پروژه را تکمیل کنید.'),
        ),
      );
      return;
    }

    final minBudget = int.tryParse(minBudgetController.text);
    final maxBudget = selectedPayment == 'Fixed'
        ? int.tryParse(maxBudgetController.text)
        : null;

    if (minBudget == null ||
        minBudget <= 0 ||
        (selectedPayment == 'Fixed' &&
            (maxBudget == null || maxBudget <= 0 || minBudget > maxBudget))) {
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(const SnackBar(content: Text('مبلغ واردشده معتبر نیست.')));
      return;
    }

    final projectData = {
      'title': titleController.text.trim(),
      'description': descriptionController.text.trim(),
      'categoryId': selectedCategoryId!,
      'category': categories
          .firstWhere((category) => category.categoryId == selectedCategoryId)
          .categoryName,
      'skillIds': selectedSkillIds.toList(),
      'skills': skills
          .where((skill) => selectedSkillIds.contains(skill.skillId))
          .map((skill) => skill.skillName)
          .toList(),
      'payment': selectedPayment!,
      'minBudget': minBudget,
      'maxBudget': maxBudget,
    };

    final result = await Navigator.push<bool>(
      context,
      MaterialPageRoute(
        builder: (context) => ReviewProjectScreen(
          projectData: projectData,
          projectId: widget.project?.projectId,
        ),
      ),
    );

    if (result == true && mounted) {
      Navigator.pop(context, true);
    }
  }

  @override
  void initState() {
    super.initState();
    _loadOptions();
  }

  Future<void> _loadOptions() async {
    try {
      final fetchedCategories = await _projectService.fetchCategories();

      final fetchedSkills = await _projectService.fetchSkills();

      if (!mounted) return;

      setState(() {
        categories = fetchedCategories;
        skills = fetchedSkills;
        if (widget.project != null) {
          final project = widget.project!;

          titleController.text = project.title;
          descriptionController.text = project.description;

          minBudgetController.text =
              project.budgetMin?.toStringAsFixed(0) ?? '';

          maxBudgetController.text =
              project.budgetMax?.toStringAsFixed(0) ?? '';

          selectedCategoryId = project.categoryIds.isNotEmpty
              ? project.categoryIds.first
              : null;

          selectedSkillIds
            ..clear()
            ..addAll(project.skillIds);

          selectedPayment = project.pricingType;
        }
        isLoadingOptions = false;
      });
    } catch (e) {
      if (!mounted) return;

      setState(() {
        optionsError = e.toString();
        isLoadingOptions = false;
      });
    }
  }

  @override
  void dispose() {
    titleController.dispose();
    descriptionController.dispose();
    minBudgetController.dispose();
    maxBudgetController.dispose();
    super.dispose();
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
                      child: Form(
                        key: _formKey,
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              widget.project == null
                                  ? 'ثبت پروژه جدید'
                                  : 'ویرایش پروژه',
                              style: TextStyle(
                                fontSize: 26,
                                fontWeight: FontWeight.bold,
                              ),
                            ),

                            const SizedBox(height: 12),

                            const Text(
                              'اطلاعات پروژه خود را وارد کنید تا فریلنسرها بتوانند برای آن پیشنهاد ارسال کنند.',
                              style: TextStyle(
                                fontSize: 15,
                                color: Colors.grey,
                                height: 1.8,
                              ),
                            ),

                            const SizedBox(height: 32),

                            // عنوان پروژه
                            const Text(
                              'عنوان پروژه',
                              style: TextStyle(
                                fontSize: 16,
                                fontWeight: FontWeight.w600,
                              ),
                            ),

                            const SizedBox(height: 12),

                            TextFormField(
                              controller: titleController,
                              decoration: InputDecoration(
                                hintText: 'مثلاً طراحی وب‌سایت فروشگاهی',
                                hintStyle: const TextStyle(
                                  color: Colors.grey,
                                  fontSize: 14,
                                ),
                                filled: true,
                                fillColor: const Color(0xFFF9FAFB),
                                contentPadding: const EdgeInsets.symmetric(
                                  horizontal: 16,
                                  vertical: 18,
                                ),
                                border: OutlineInputBorder(
                                  borderRadius: BorderRadius.circular(10),
                                  borderSide: const BorderSide(
                                    color: Color(0xFFE5E7EB),
                                  ),
                                ),
                                enabledBorder: OutlineInputBorder(
                                  borderRadius: BorderRadius.circular(10),
                                  borderSide: const BorderSide(
                                    color: Color(0xFFE5E7EB),
                                  ),
                                ),
                                focusedBorder: OutlineInputBorder(
                                  borderRadius: BorderRadius.circular(10),
                                  borderSide: const BorderSide(
                                    color: Color(0xFF00834B),
                                    width: 1.5,
                                  ),
                                ),
                              ),
                            ),
                            const SizedBox(height: 28),

                            const Text(
                              'توضیحات پروژه',
                              style: TextStyle(
                                fontSize: 16,
                                fontWeight: FontWeight.w600,
                              ),
                            ),

                            const SizedBox(height: 12),

                            TextFormField(
                              controller: descriptionController,
                              maxLines: 6,
                              decoration: InputDecoration(
                                hintText:
                                    'توضیح دهید چه کاری باید انجام شود و چه انتظاراتی از فریلنسر دارید...',
                                hintStyle: const TextStyle(
                                  color: Colors.grey,
                                  fontSize: 14,
                                  height: 1.8,
                                ),
                                filled: true,
                                fillColor: const Color(0xFFF9FAFB),
                                contentPadding: const EdgeInsets.all(16),
                                border: OutlineInputBorder(
                                  borderRadius: BorderRadius.circular(10),
                                  borderSide: const BorderSide(
                                    color: Color(0xFFE5E7EB),
                                  ),
                                ),
                                enabledBorder: OutlineInputBorder(
                                  borderRadius: BorderRadius.circular(10),
                                  borderSide: const BorderSide(
                                    color: Color(0xFFE5E7EB),
                                  ),
                                ),
                                focusedBorder: OutlineInputBorder(
                                  borderRadius: BorderRadius.circular(10),
                                  borderSide: const BorderSide(
                                    color: Color(0xFF00834B),
                                    width: 1.5,
                                  ),
                                ),
                              ),
                            ),
                            const SizedBox(height: 28),
                            if (isLoadingOptions)
                              const Center(
                                child: Padding(
                                  padding: EdgeInsets.all(16),
                                  child: CircularProgressIndicator(),
                                ),
                              )
                            else if (optionsError != null)
                              Column(
                                children: [
                                  Text(
                                    'دریافت دسته‌بندی‌ها و مهارت‌ها ناموفق بود.',
                                    style: TextStyle(color: Colors.red),
                                  ),
                                  TextButton(
                                    onPressed: () {
                                      setState(() {
                                        isLoadingOptions = true;
                                        optionsError = null;
                                      });
                                      _loadOptions();
                                    },
                                    child: const Text('تلاش مجدد'),
                                  ),
                                ],
                              ),
                            // دسته‌بندی پروژه
                            const Text(
                              'دسته‌بندی پروژه',
                              style: TextStyle(
                                fontSize: 16,
                                fontWeight: FontWeight.w600,
                              ),
                            ),

                            const SizedBox(height: 12),

                            DropdownButtonFormField<int>(
                              value: selectedCategoryId,
                              decoration: InputDecoration(
                                hintText: 'دسته‌بندی مناسب را انتخاب کنید',
                                filled: true,
                                fillColor: const Color(0xFFF9FAFB),
                                contentPadding: const EdgeInsets.symmetric(
                                  horizontal: 16,
                                  vertical: 16,
                                ),
                                border: OutlineInputBorder(
                                  borderRadius: BorderRadius.circular(10),
                                  borderSide: const BorderSide(
                                    color: Color(0xFFE5E7EB),
                                  ),
                                ),
                                enabledBorder: OutlineInputBorder(
                                  borderRadius: BorderRadius.circular(10),
                                  borderSide: const BorderSide(
                                    color: Color(0xFFE5E7EB),
                                  ),
                                ),
                              ),
                              items: categories.map((category) {
                                return DropdownMenuItem<int>(
                                  value: category.categoryId,
                                  child: Text(category.categoryName),
                                );
                              }).toList(),
                              onChanged: isLoadingOptions
                                  ? null
                                  : (value) {
                                      setState(() {
                                        selectedCategoryId = value;
                                      });
                                    },
                            ),

                            const SizedBox(height: 28),

                            // مهارت‌های موردنیاز
                            const Text(
                              'مهارت‌های موردنیاز',
                              style: TextStyle(
                                fontSize: 16,
                                fontWeight: FontWeight.w600,
                              ),
                            ),

                            const SizedBox(height: 8),

                            const Text(
                              'مهارت‌هایی که فریلنسر برای انجام پروژه باید داشته باشد انتخاب کنید.',
                              style: TextStyle(
                                fontSize: 13,
                                color: Colors.grey,
                              ),
                            ),

                            const SizedBox(height: 12),
                            Wrap(
                              spacing: 10,
                              runSpacing: 10,
                              children: skills.map((skill) {
                                return FilterChip(
                                  label: Text(skill.skillName),
                                  selected: selectedSkillIds.contains(
                                    skill.skillId,
                                  ),
                                  onSelected: (selected) {
                                    setState(() {
                                      if (selected) {
                                        if (selectedSkillIds.length < 15) {
                                          selectedSkillIds.add(skill.skillId);
                                        }
                                      } else {
                                        selectedSkillIds.remove(skill.skillId);
                                      }
                                    });
                                  },
                                  selectedColor: const Color(0xFFE3F3EA),
                                  checkmarkColor: const Color(0xFF00834B),
                                  side: const BorderSide(
                                    color: Color(0xFFE5E7EB),
                                  ),
                                );
                              }).toList(),
                            ),
                            const SizedBox(height: 32),

                            const Text(
                              'نوع پرداخت',
                              style: TextStyle(
                                fontSize: 16,
                                fontWeight: FontWeight.w600,
                              ),
                            ),

                            const SizedBox(height: 12),

                            DropdownButtonFormField<String>(
                              value: selectedPayment,
                              decoration: InputDecoration(
                                hintText: 'نوع پرداخت را انتخاب کنید',
                                filled: true,
                                fillColor: const Color(0xFFF9FAFB),
                                contentPadding: const EdgeInsets.symmetric(
                                  horizontal: 16,
                                  vertical: 16,
                                ),
                                border: OutlineInputBorder(
                                  borderRadius: BorderRadius.circular(10),
                                  borderSide: const BorderSide(
                                    color: Color(0xFFE5E7EB),
                                  ),
                                ),
                                enabledBorder: OutlineInputBorder(
                                  borderRadius: BorderRadius.circular(10),
                                  borderSide: const BorderSide(
                                    color: Color(0xFFE5E7EB),
                                  ),
                                ),
                              ),
                              items: const [
                                DropdownMenuItem(
                                  value: 'Fixed',
                                  child: Text('پرداخت ثابت (Fixed)'),
                                ),
                                DropdownMenuItem(
                                  value: 'Hourly',
                                  child: Text('پرداخت ساعتی (Hourly)'),
                                ),
                              ],
                              onChanged: (value) {
                                setState(() {
                                  selectedPayment = value;
                                });
                              },
                            ),

                            const SizedBox(height: 28),

                            Text(
                              selectedPayment == 'Hourly'
                                  ? 'نرخ ساعتی (تومان)'
                                  : 'محدوده بودجه (تومان)',
                              style: const TextStyle(
                                fontSize: 16,
                                fontWeight: FontWeight.w600,
                              ),
                            ),

                            const SizedBox(height: 8),

                            Text(
                              selectedPayment == 'Hourly'
                                  ? 'نرخ هر ساعت کار را مشخص کنید.'
                                  : 'حداقل و حداکثر مبلغ پیشنهادی پروژه را مشخص کنید.',
                              style: TextStyle(
                                fontSize: 13,
                                color: Colors.grey,
                              ),
                            ),

                            const SizedBox(height: 12),

                            Row(
                              children: [
                                Expanded(
                                  child: TextFormField(
                                    controller: minBudgetController,
                                    keyboardType: TextInputType.number,
                                    decoration: InputDecoration(
                                      hintText: 'حداقل بودجه',
                                      filled: true,
                                      fillColor: const Color(0xFFF9FAFB),
                                      contentPadding:
                                          const EdgeInsets.symmetric(
                                            horizontal: 16,
                                            vertical: 16,
                                          ),
                                      border: OutlineInputBorder(
                                        borderRadius: BorderRadius.circular(10),
                                        borderSide: const BorderSide(
                                          color: Color(0xFFE5E7EB),
                                        ),
                                      ),
                                    ),
                                  ),
                                ),

                                if (selectedPayment == 'Fixed') ...[
                                  const SizedBox(width: 16),
                                  Expanded(
                                    child: TextFormField(
                                      controller: maxBudgetController,
                                      keyboardType: TextInputType.number,
                                      decoration: InputDecoration(
                                        hintText: 'حداکثر بودجه',
                                        filled: true,
                                        fillColor: const Color(0xFFF9FAFB),
                                        contentPadding:
                                            const EdgeInsets.symmetric(
                                              horizontal: 16,
                                              vertical: 16,
                                            ),
                                        border: OutlineInputBorder(
                                          borderRadius: BorderRadius.circular(
                                            10,
                                          ),
                                          borderSide: const BorderSide(
                                            color: Color(0xFFE5E7EB),
                                          ),
                                        ),
                                      ),
                                    ),
                                  ),
                                ],
                              ],
                            ),

                            const SizedBox(height: 36),

                            // دکمه‌های فرم
                            Row(
                              children: [
                                Expanded(
                                  child: ElevatedButton(
                                    onPressed: continueToReview,
                                    style: ElevatedButton.styleFrom(
                                      backgroundColor: const Color(0xFF00834B),
                                      foregroundColor: Colors.white,
                                      elevation: 0,
                                      padding: const EdgeInsets.symmetric(
                                        vertical: 18,
                                      ),
                                      shape: RoundedRectangleBorder(
                                        borderRadius: BorderRadius.circular(10),
                                      ),
                                    ),
                                    child: const Text('ادامه و بررسی اطلاعات'),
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
            ),
          ],
        ),
      ),
    );
  }
}
