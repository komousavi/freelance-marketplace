class Project {
  final int projectId;
  final String title;
  final String description;

  // نام دسته‌بندی‌ها و مهارت‌ها برای نمایش در UI
  final List<String> categories;
  final List<String> skills;

  // شناسه‌ها برای ارسال به بک‌اند
  final List<int> categoryIds;
  final List<int> skillIds;

  final String pricingType;
  final double? budgetMin;
  final double? budgetMax;
  final String? deadline;
  final String createdAt;
  final String status;
  final String employerName;
  final int proposalCount;

  Project({
    required this.projectId,
    required this.title,
    required this.description,
    required this.categories,
    required this.skills,
    required this.categoryIds,
    required this.skillIds,
    required this.pricingType,
    this.budgetMin,
    this.budgetMax,
    this.deadline,
    required this.createdAt,
    required this.status,
    required this.employerName,
    required this.proposalCount,
  });

  factory Project.fromJson(Map<String, dynamic> json) {
    final categoryList = json['categories'] is List
        ? json['categories'] as List
        : [];

    final skillList = json['skills'] is List
        ? json['skills'] as List
        : [];

    final employer = json['employer'] is Map
        ? json['employer'] as Map
        : {};

    final firstName = employer['first_name']?.toString() ?? '';
    final lastName = employer['last_name']?.toString() ?? '';

    return Project(
      projectId: int.tryParse(
        json['project_id']?.toString() ?? '',
      ) ??
          0,

      title: json['title']?.toString() ?? '',
      description: json['description']?.toString() ?? '',

      categories: categoryList
          .whereType<Map>()
          .map((item) => item['category_name']?.toString() ?? '')
          .where((name) => name.isNotEmpty)
          .toList(),

      skills: skillList
          .whereType<Map>()
          .map((item) => item['skill_name']?.toString() ?? '')
          .where((name) => name.isNotEmpty)
          .toList(),

      categoryIds: categoryList
          .whereType<Map>()
          .map((item) => int.tryParse(
        item['category_id']?.toString() ?? '',
      ))
          .whereType<int>()
          .toList(),

      skillIds: skillList
          .whereType<Map>()
          .map((item) => int.tryParse(
        item['skill_id']?.toString() ?? '',
      ))
          .whereType<int>()
          .toList(),

      pricingType: json['pricing_type']?.toString() ?? '',

      budgetMin: double.tryParse(
        json['budget_min']?.toString() ?? '',
      ),

      budgetMax: double.tryParse(
        json['budget_max']?.toString() ?? '',
      ),

      deadline: json['deadline']?.toString(),

      createdAt: json['created_at']?.toString() ?? '',
      status: json['status']?.toString() ?? '',

      employerName: '$firstName $lastName'.trim(),

      proposalCount: int.tryParse(
        json['proposal_count']?.toString() ?? '',
      ) ??
          0,
    );
  }
}
