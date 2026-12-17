class Submission {
  final int submissionId;
  final int projectId;
  final int versionNumber;

  final String title;
  final String description;

  final String? fileUrl;
  final String? externalLink;

  final String status;
  final String submittedAt;
  final int submittedByUserId;

  final int? reviewedByUserId;
  final String? reviewedAt;
  final String? reviewFeedback;

  const Submission({
    required this.submissionId,
    required this.projectId,
    required this.versionNumber,
    required this.title,
    required this.description,
    this.fileUrl,
    this.externalLink,
    required this.status,
    required this.submittedAt,
    required this.submittedByUserId,
    this.reviewedByUserId,
    this.reviewedAt,
    this.reviewFeedback,
  });

  factory Submission.fromJson(Map<String, dynamic> json) {
    return Submission(
      submissionId: int.tryParse(
        json['submission_id']?.toString() ?? '',
      ) ??
          0,

      projectId: int.tryParse(
        json['project_id']?.toString() ?? '',
      ) ??
          0,

      versionNumber: int.tryParse(
        json['version_number']?.toString() ?? '',
      ) ??
          0,

      title: json['title']?.toString() ?? '',
      description: json['description']?.toString() ?? '',

      fileUrl: json['file_url']?.toString(),
      externalLink: json['external_link']?.toString(),

      status: json['status']?.toString() ?? '',
      submittedAt: json['submitted_at']?.toString() ?? '',

      submittedByUserId: int.tryParse(
        json['submitted_by_user_id']?.toString() ?? '',
      ) ??
          0,

      reviewedByUserId: int.tryParse(
        json['reviewed_by_user_id']?.toString() ?? '',
      ),

      reviewedAt: json['reviewed_at']?.toString(),
      reviewFeedback: json['review_feedback']?.toString(),
    );
  }
}