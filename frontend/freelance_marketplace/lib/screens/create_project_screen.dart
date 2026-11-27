import 'package:flutter/material.dart';
import '../widgets/app_header.dart';
import 'review_project_screen.dart';

class CreateProjectScreen extends StatefulWidget {
  const CreateProjectScreen({super.key});

  @override
  State<CreateProjectScreen> createState() => _CreateProjectScreenState();
}

class _CreateProjectScreenState extends State<CreateProjectScreen> {
  final _formKey = GlobalKey<FormState>();

  final titleController = TextEditingController();
  final descriptionController = TextEditingController();
  final minBudgetController = TextEditingController();
  final maxBudgetController = TextEditingController();

  String? selectedCategory;
  String? selectedPayment;

  final List<String> selectedSkills = [];

  void continueToReview() {
    if (titleController.text.trim().isEmpty ||
        descriptionController.text.trim().isEmpty ||
        selectedCategory == null ||
        selectedSkills.isEmpty ||
        selectedPayment == null ||
        minBudgetController.text.isEmpty ||
        maxBudgetController.text.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('لطفاً تمام اطلاعات پروژه را تکمیل کنید.'),
        ),
      );
      return;
    }

    final minBudget = int.tryParse(minBudgetController.text);
    final maxBudget = int.tryParse(maxBudgetController.text);

    if (minBudget == null ||
        maxBudget == null ||
        minBudget <= 0 ||
        maxBudget <= 0 ||
        minBudget > maxBudget) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('محدوده بودجه واردشده معتبر نیست.')),
      );
      return;
    }

    final projectData = {
      'title': titleController.text.trim(),
      'description': descriptionController.text.trim(),
      'category': selectedCategory!,
      'skills': selectedSkills.toList(),
      'payment': selectedPayment!,
      'minBudget': minBudget,
      'maxBudget': maxBudget,
    };

    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (context) => ReviewProjectScreen(projectData: projectData),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Directionality(
      textDirection: TextDirection.rtl,
      child: Scaffold(
        backgroundColor: Colors.white,
        body: Column(
          children: [
            const AppHeader(isLoggedIn: true),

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
                            'ثبت پروژه جدید',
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

                          // دسته‌بندی پروژه
                          const Text(
                            'دسته‌بندی پروژه',
                            style: TextStyle(
                              fontSize: 16,
                              fontWeight: FontWeight.w600,
                            ),
                          ),

                          const SizedBox(height: 12),

                          DropdownButtonFormField<String>(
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
                            items:
                                [
                                      'طراحی و گرافیک',
                                      'برنامه‌نویسی',
                                      'تولید محتوا',
                                      'بازاریابی',
                                    ]
                                    .map(
                                      (category) => DropdownMenuItem(
                                        value: category,
                                        child: Text(category),
                                      ),
                                    )
                                    .toList(),
                            onChanged: (value) {
                              setState(() {
                                selectedCategory = value;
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
                            style: TextStyle(fontSize: 13, color: Colors.grey),
                          ),

                          const SizedBox(height: 12),
                          Wrap(
                            spacing: 10,
                            runSpacing: 10,
                            children:
                                [
                                  'Flutter',
                                  'Dart',
                                  'Python',
                                  'Django',
                                  'UI/UX',
                                  'Figma',
                                  'HTML',
                                  'CSS',
                                ].map((skill) {
                                  return FilterChip(
                                    label: Text(skill),
                                    selected: selectedSkills.contains(skill),
                                    onSelected: (selected) {
                                      setState(() {
                                        if (selected) {
                                          if (selectedSkills.length < 15) {
                                            selectedSkills.add(skill);
                                          }
                                        } else {
                                          selectedSkills.remove(skill);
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

                          const Text(
                            'محدوده بودجه (تومان)',
                            style: TextStyle(
                              fontSize: 16,
                              fontWeight: FontWeight.w600,
                            ),
                          ),

                          const SizedBox(height: 8),

                          const Text(
                            'حداقل و حداکثر مبلغ پیشنهادی برای انجام پروژه را مشخص کنید.',
                            style: TextStyle(fontSize: 13, color: Colors.grey),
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
                                  ),
                                ),
                              ),

                              const SizedBox(width: 16),

                              Expanded(
                                child: TextFormField(
                                  controller: maxBudgetController,
                                  keyboardType: TextInputType.number,
                                  decoration: InputDecoration(
                                    hintText: 'حداکثر بودجه',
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
                                  ),
                                ),
                              ),
                            ],
                          ),

                          const SizedBox(height: 36),

                          // دکمه‌های فرم
                          Row(
                            children: [
                              Expanded(
                                child: OutlinedButton(
                                  onPressed: () {},
                                  style: OutlinedButton.styleFrom(
                                    foregroundColor: const Color(0xFF00834B),
                                    side: const BorderSide(
                                      color: Color(0xFF00834B),
                                    ),
                                    padding: const EdgeInsets.symmetric(
                                      vertical: 18,
                                    ),
                                    shape: RoundedRectangleBorder(
                                      borderRadius: BorderRadius.circular(10),
                                    ),
                                  ),
                                  child: const Text('ذخیره پیش‌نویس'),
                                ),
                              ),

                              const SizedBox(width: 16),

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
          ],
        ),
      ),
    );
  }
}
