class Skill {
  final int skillId;
  final String skillName;

  const Skill({
    required this.skillId,
    required this.skillName,
  });

  factory Skill.fromJson(Map<String, dynamic> json) {
    return Skill(
      skillId: int.tryParse(
        json['skill_id']?.toString() ?? '',
      ) ??
          0,
      skillName: json['skill_name']?.toString() ?? '',
    );
  }
}