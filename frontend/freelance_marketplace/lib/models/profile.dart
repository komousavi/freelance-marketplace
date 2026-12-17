class UserProfile {
  final int userId;
  final String username;
  final String firstName;
  final String lastName;
  final String email;
  final String role;

  // Freelancer fields
  final String? headline;
  final String? bio;
  final List<int> skills;

  // Client fields
  final String? companyName;
  final String? companyDescription;

  const UserProfile({
    required this.userId,
    required this.username,
    required this.firstName,
    required this.lastName,
    required this.email,
    required this.role,
    this.headline,
    this.bio,
    this.skills = const [],
    this.companyName,
    this.companyDescription,
  });

  String get fullName => '$firstName $lastName'.trim();

  factory UserProfile.fromJson(Map<String, dynamic> json) {
    final skillList = json['skills'] is List
        ? json['skills'] as List
        : [];

    return UserProfile(
      userId: int.tryParse(
        json['user_id']?.toString() ?? '',
      ) ??
          0,
      username: json['username']?.toString() ?? '',
      firstName: json['first_name']?.toString() ?? '',
      lastName: json['last_name']?.toString() ?? '',
      email: json['email']?.toString() ?? '',
      role: json['role']?.toString() ?? '',

      headline: json['headline']?.toString(),
      bio: json['bio']?.toString(),

      skills: skillList
          .map((item) => int.tryParse(item.toString()))
          .whereType<int>()
          .toList(),

      companyName: json['company_name']?.toString(),
      companyDescription:
      json['company_description']?.toString(),
    );
  }
}