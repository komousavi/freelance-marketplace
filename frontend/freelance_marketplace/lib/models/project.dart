class Project {
  final int projectId;
  final String title;
  final String description;
  final List<String> categories;
  final List<String> skills;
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
    return Project(
      projectId: json['project_id'],
      title: json['title'] ?? '',
      description: json['description'] ?? '',
      categories: (json['categories'] as List? ?? [])
          .map((item) => item['category_name'] as String)
          .toList(),
      skills: (json['skills'] as List? ?? [])
          .map((item) => item['skill_name'] as String)
          .toList(),
      pricingType: json['pricing_type'] ?? '',
      budgetMin: double.tryParse(json['budget_min']?.toString() ?? ''),
      budgetMax: double.tryParse(json['budget_max']?.toString() ?? ''),
      deadline: json['deadline'],
      createdAt: json['created_at'] ?? '',
      status: json['status'] ?? '',
      employerName: [
        json['employer']?['first_name'],
        json['employer']?['last_name'],
      ].where((name) => name != null && name.toString().isNotEmpty).join(' '),
      proposalCount: json['proposal_count'] ?? 0,
    );
  }
}
