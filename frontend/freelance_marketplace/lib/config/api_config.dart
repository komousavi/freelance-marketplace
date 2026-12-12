class ApiConfig {
  //static const String baseUrl = 'http://100.91.20.25:8000';

  static const String baseUrl = 'http://localhost:8000';
  static const String forgotPasswordUrl = '$baseUrl/accounts/forgot-password/';
  static const String resetPasswordUrl = '$baseUrl/accounts/reset-password/';
  static const String loginUrl = '$baseUrl/accounts/login/';
  static const String registerUrl = '$baseUrl/accounts/register/';

  static const String projectsUrl = '$baseUrl/api/projects/';
  static const String categoriesUrl = '$baseUrl/api/categories/';
  static const String skillsUrl = '$baseUrl/api/skills/';
}