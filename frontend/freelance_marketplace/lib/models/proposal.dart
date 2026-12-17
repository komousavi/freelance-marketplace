class Proposal {
  final int proposalId;

  // Project information
  final int? projectId;
  final String? projectTitle;

  // Freelancer information
  final int? freelancerId;
  final String? username;
  final String? firstName;
  final String? lastName;
  final String? headline;
  final String? bio;
  final List<String> freelancerSkills;

  // Proposal information
  final double? proposedPrice;
  final double? proposedHourlyPrice;
  final String? coverLetter;
  final int? estimatedDays;
  final String submittedAt;
  final String status;

  const Proposal({
    required this.proposalId,
    this.projectId,
    this.projectTitle,
    this.freelancerId,
    this.username,
    this.firstName,
    this.lastName,
    this.headline,
    this.bio,
    this.freelancerSkills = const [],
    this.proposedPrice,
    this.proposedHourlyPrice,
    this.coverLetter,
    this.estimatedDays,
    required this.submittedAt,
    required this.status,
  });

  String get freelancerFullName =>
      '${firstName ?? ''} ${lastName ?? ''}'.trim();

  factory Proposal.fromJson(Map<String, dynamic> json) {
    final freelancer = json['freelancer'] is Map
        ? json['freelancer'] as Map
        : {};

    final skills = freelancer['skills'] is List
        ? freelancer['skills'] as List
        : [];

    return Proposal(
      proposalId: int.tryParse(
        json['proposal_id']?.toString() ?? '',
      ) ??
          0,

      projectId: int.tryParse(
        json['project_id']?.toString() ?? '',
      ),

      projectTitle: json['project_title']?.toString(),

      freelancerId: int.tryParse(
        freelancer['user_id']?.toString() ?? '',
      ),

      username: freelancer['username']?.toString(),
      firstName: freelancer['first_name']?.toString(),
      lastName: freelancer['last_name']?.toString(),
      headline: freelancer['headline']?.toString(),
      bio: freelancer['bio']?.toString(),

      freelancerSkills: skills
          .map((item) => item.toString())
          .toList(),

      proposedPrice: double.tryParse(
        json['proposed_price']?.toString() ?? '',
      ),

      proposedHourlyPrice: double.tryParse(
        json['proposed_hourly_price']?.toString() ?? '',
      ),

      coverLetter: json['cover_letter']?.toString(),

      estimatedDays: int.tryParse(
        json['estimated_days']?.toString() ?? '',
      ),

      submittedAt: json['submitted_at']?.toString() ?? '',
      status: json['status']?.toString() ?? '',
    );
  }
}