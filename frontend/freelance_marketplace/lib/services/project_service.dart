import 'dart:convert';

import '../config/api_config.dart';
import '../models/project.dart';
import 'api_client.dart';

class ProjectService {
  Future<List<Project>> fetchProjects() async {
    final response = await apiClient.get(ApiConfig.projectsUrl);

    final data = jsonDecode(response.body);

    if (response.statusCode == 200) {
      final List results = data['results'] ?? [];

      return results
          .map((item) => Project.fromJson(item))
          .toList();
    }

    throw Exception(
      data['detail'] ?? 'خطا در دریافت پروژه‌ها',
    );
  }
  Future<List<String>> fetchCategories() async {
    final response = await apiClient.get(ApiConfig.categoriesUrl);
    final data = jsonDecode(response.body);

    if (response.statusCode == 200) {
      final List results = data['results'] ?? [];

      return results
          .map((item) => item['category_name'] as String)
          .toList();
    }

    throw Exception(data['detail'] ?? 'خطا در دریافت دسته‌بندی‌ها');
  }

  Future<List<String>> fetchSkills() async {
    final response = await apiClient.get(ApiConfig.skillsUrl);
    final data = jsonDecode(response.body);

    if (response.statusCode == 200) {
      final List results = data['results'] ?? [];

      return results
          .map((item) => item['skill_name'] as String)
          .toList();
    }

    throw Exception(data['detail'] ?? 'خطا در دریافت مهارت‌ها');
  }

}
