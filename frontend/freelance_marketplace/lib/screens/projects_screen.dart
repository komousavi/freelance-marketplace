import 'package:flutter/material.dart';
import '../widgets/project_item.dart';
import '../widgets/app_header.dart';
import '../models/project.dart';
import '../services/project_service.dart';
import '../models/category.dart';
import '../models/skill.dart';

class ProjectsScreen extends StatefulWidget {
  const ProjectsScreen({super.key});

  @override
  State<ProjectsScreen> createState() => _ProjectsScreenState();
}

class _ProjectsScreenState extends State<ProjectsScreen> {
  final Color primaryColor = const Color(0xFF2E8B57);
  final ProjectService _projectService = ProjectService();

  List<Project> apiProjects = [];
  List<Category> categories = [];
  List<Skill> skills = [];

  bool isLoading = true;
  String? errorMessage;
  int selectedProjectType = 1;

  String selectedCategory = 'همه';
  String selectedSkill = 'همه';
  String selectedPaymentType = 'همه';
  String selectedSort = 'جدیدترین';

  final TextEditingController searchController = TextEditingController();

  @override
  void dispose() {
    searchController.dispose();
    super.dispose();
  }

  Widget buildDropdown({
    required String label,
    required String value,
    required List<String> items,
    required ValueChanged<String?> onChanged,
  }) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: const TextStyle(fontSize: 13)),
        const SizedBox(height: 8),
        DropdownButtonFormField<String>(
          value: value,
          isExpanded: true,
          decoration: const InputDecoration(
            border: OutlineInputBorder(),
            contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 8),
            filled: true,
            fillColor: Colors.white,
          ),
          items: items.map((item) {
            return DropdownMenuItem(
              value: item,
              alignment: AlignmentDirectional.centerStart,
              child: Text(
                item,
                textAlign: TextAlign.right,
                style: const TextStyle(fontSize: 13),
              ),
            );
          }).toList(),
          onChanged: onChanged,
        ),
      ],
    );
  }

  @override
  void initState() {
    super.initState();
    _loadData();
  }

  Future<void> _loadData() async {
    try {
      final fetchedProjects = await _projectService.fetchProjects();
      final fetchedCategories = await _projectService.fetchCategories();
      final fetchedSkills = await _projectService.fetchSkills();

      if (!mounted) return;

      setState(() {
        apiProjects = fetchedProjects;
        categories = fetchedCategories;
        skills = fetchedSkills;
      });
    } catch (e) {
      if (!mounted) return;

      setState(() {
        errorMessage = e.toString();
      });
    } finally {
      if (mounted) {
        setState(() {
          isLoading = false;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final searchQuery = searchController.text.trim().toLowerCase();

    final filteredProjects = apiProjects.where((project) {
      final matchesStatus =
          selectedProjectType == 0 || project.status == 'Open';

      final matchesSearch = project.title.toLowerCase().contains(searchQuery);

      final matchesCategory =
          selectedCategory == 'همه' ||
          project.categories.contains(selectedCategory);

      final matchesSkill =
          selectedSkill == 'همه' ||
          project.skills.any(
            (skill) =>
                skill.toLowerCase().contains(selectedSkill.toLowerCase()),
          );

      final matchesPaymentType =
          selectedPaymentType == 'همه' ||
          project.pricingType == selectedPaymentType;

      return matchesStatus &&
          matchesSearch &&
          matchesCategory &&
          matchesSkill &&
          matchesPaymentType;
    }).toList();

    filteredProjects.sort((a, b) {
      final dateA = DateTime.parse(a.createdAt);
      final dateB = DateTime.parse(b.createdAt);

      if (selectedSort == 'جدیدترین') {
        return dateB.compareTo(dateA);
      } else {
        return dateA.compareTo(dateB);
      }
    });

    return Directionality(
      textDirection: TextDirection.rtl,
      child: Scaffold(
        backgroundColor: Colors.white,
        body: Column(
          children: [
            const AppHeader(),
            if (isLoading)
              const Center(child: CircularProgressIndicator())
            else if (errorMessage != null)
              Center(
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Text(errorMessage!),
                    const SizedBox(height: 12),
                    ElevatedButton(
                      onPressed: () {
                        setState(() {
                          isLoading = true;
                          errorMessage = null;
                        });
                        _loadData();
                      },
                      child: const Text('تلاش مجدد'),
                    ),
                  ],
                ),
              )
            else
              Expanded(
                child: SingleChildScrollView(
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 900),
                    child: Padding(
                      padding: const EdgeInsets.all(24),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const SizedBox(height: 20),
                          const Text(
                            'پروژه‌ها',
                            style: TextStyle(
                              fontSize: 24,
                              fontWeight: FontWeight.bold,
                            ),
                          ),

                          const SizedBox(height: 32),
                          // Search and Project Status
                          Row(
                            children: [
                              Expanded(
                                child: Autocomplete<String>(
                                  optionsBuilder: (TextEditingValue value) {
                                    final query = value.text
                                        .trim()
                                        .toLowerCase();

                                    if (query.length < 2) {
                                      return const Iterable<String>.empty();
                                    }

                                    return apiProjects
                                        .map((project) => project.title)
                                        .where(
                                          (title) => title
                                              .toLowerCase()
                                              .contains(query),
                                        )
                                        .toSet()
                                        .take(7);
                                  },
                                  onSelected: (title) {
                                    searchController.text = title;
                                    setState(() {});
                                  },
                                  fieldViewBuilder:
                                      (
                                        context,
                                        controller,
                                        focusNode,
                                        onFieldSubmitted,
                                      ) {
                                        return TextField(
                                          controller: controller,
                                          focusNode: focusNode,
                                          textAlign: TextAlign.right,
                                          onChanged: (value) {
                                            searchController.text = value;
                                            setState(() {});
                                          },
                                          decoration: const InputDecoration(
                                            hintText: 'جستجو در پروژه‌ها',
                                            prefixIcon: Icon(Icons.search),
                                            border: OutlineInputBorder(),
                                            contentPadding:
                                                EdgeInsets.symmetric(
                                                  vertical: 12,
                                                  horizontal: 12,
                                                ),
                                          ),
                                        );
                                      },
                                ),
                              ),
                              const SizedBox(width: 12),
                              ToggleButtons(
                                isSelected: [
                                  selectedProjectType == 0,
                                  selectedProjectType == 1,
                                ],
                                onPressed: (index) {
                                  setState(() {
                                    selectedProjectType = index;
                                  });
                                },
                                borderRadius: BorderRadius.circular(6),
                                selectedColor: primaryColor,
                                fillColor: primaryColor.withValues(alpha: 0.08),
                                borderColor: Colors.grey.shade300,
                                selectedBorderColor: primaryColor,
                                constraints: const BoxConstraints(
                                  minHeight: 48,
                                  minWidth: 90,
                                ),
                                children: const [
                                  Text('همه پروژه‌ها'),
                                  Text('پروژه‌های باز'),
                                ],
                              ),
                            ],
                          ),

                          const SizedBox(height: 20),

                          // Filters
                          Row(
                            children: [
                              Expanded(
                                child: buildDropdown(
                                  label: 'دسته‌بندی',
                                  value: selectedCategory,
                                  items: [
                                    'همه',
                                    ...categories.map(
                                      (category) => category.categoryName,
                                    ),
                                  ],
                                  onChanged: (value) {
                                    setState(() {
                                      selectedCategory = value!;
                                    });
                                  },
                                ),
                              ),
                              const SizedBox(width: 12),
                              Expanded(
                                child: buildDropdown(
                                  label: 'مهارت‌ها',
                                  value: selectedSkill,
                                  items: [
                                    'همه',
                                    ...skills.map((skill) => skill.skillName),
                                  ],
                                  onChanged: (value) {
                                    setState(() {
                                      selectedSkill = value!;
                                    });
                                  },
                                ),
                              ),
                              const SizedBox(width: 12),
                              Expanded(
                                child: buildDropdown(
                                  label: 'نوع پرداخت',
                                  value: selectedPaymentType,
                                  items: ['همه', 'Fixed', 'Hourly'],
                                  onChanged: (value) {
                                    setState(() {
                                      selectedPaymentType = value!;
                                    });
                                  },
                                ),
                              ),
                            ],
                          ),

                          const SizedBox(height: 16),

                          // Results and Sorting
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Text(
                                'تعداد یافته‌ها: ${filteredProjects.length} پروژه',
                                style: const TextStyle(fontSize: 13),
                              ),
                              SizedBox(
                                width: 150,
                                child: buildDropdown(
                                  label: 'مرتب‌سازی',
                                  value: selectedSort,
                                  items: ['جدیدترین', 'قدیمی‌ترین'],
                                  onChanged: (value) {
                                    setState(() {
                                      selectedSort = value!;
                                    });
                                  },
                                ),
                              ),
                            ],
                          ),

                          const Divider(height: 20),

                          if (isLoading)
                            const Padding(
                              padding: EdgeInsets.symmetric(vertical: 60),
                              child: Center(child: CircularProgressIndicator()),
                            )
                          else if (errorMessage != null)
                            Padding(
                              padding: const EdgeInsets.symmetric(vertical: 60),
                              child: Center(
                                child: Text(
                                  errorMessage!,
                                  style: const TextStyle(color: Colors.red),
                                  textAlign: TextAlign.center,
                                ),
                              ),
                            )
                          else if (filteredProjects.isEmpty)
                            const Padding(
                              padding: EdgeInsets.symmetric(vertical: 60),
                              child: Center(
                                child: Column(
                                  children: [
                                    Icon(
                                      Icons.search_off,
                                      size: 50,
                                      color: Colors.grey,
                                    ),
                                    SizedBox(height: 12),
                                    Text(
                                      'پروژه‌ای با این مشخصات پیدا نشد.',
                                      style: TextStyle(
                                        fontSize: 15,
                                        color: Colors.grey,
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                            )
                          else
                            ListView.builder(
                              shrinkWrap: true,
                              physics: const NeverScrollableScrollPhysics(),
                              itemCount: filteredProjects.length,
                              itemBuilder: (context, index) {
                                return ProjectItem(
                                  project: filteredProjects[index],
                                );
                              },
                            ),
                        ],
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
