class Review {
  final int reviewId;
  final int projectId;

  final int reviewerUserId;
  final String reviewerUsername;

  final int revieweeUserId;
  final String revieweeUsername;

  final int rating;
  final String comment;
  final String createdAt;

  const Review({
    required this.reviewId,
    required this.projectId,
    required this.reviewerUserId,
    required this.reviewerUsername,
    required this.revieweeUserId,
    required this.revieweeUsername,
    required this.rating,
    required this.comment,
    required this.createdAt,
  });

  factory Review.fromJson(Map<String, dynamic> json) {
    return Review(
      reviewId: int.tryParse(
        json['review_id']?.toString() ?? '',
      ) ??
          0,

      projectId: int.tryParse(
        json['project_id']?.toString() ?? '',
      ) ??
          0,

      reviewerUserId: int.tryParse(
        json['reviewer_user_id']?.toString() ?? '',
      ) ??
          0,

      reviewerUsername:
      json['reviewer_username']?.toString() ?? '',

      revieweeUserId: int.tryParse(
        json['reviewee_user_id']?.toString() ?? '',
      ) ??
          0,

      revieweeUsername:
      json['reviewee_username']?.toString() ?? '',

      rating: int.tryParse(
        json['rating']?.toString() ?? '',
      ) ??
          0,

      comment: json['comment']?.toString() ?? '',
      createdAt: json['created_at']?.toString() ?? '',
    );
  }
}