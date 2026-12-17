class ApiConfig {
  static const String baseUrl = 'http://localhost:8000';
  static const String forgotPasswordUrl = '$baseUrl/accounts/forgot-password/';
  static const String resetPasswordUrl = '$baseUrl/accounts/reset-password/';
  static const String loginUrl = '$baseUrl/accounts/login/';
  static const String registerUrl = '$baseUrl/accounts/register/';
  static const String projectsUrl = '$baseUrl/api/projects/';
  static const String categoriesUrl = '$baseUrl/api/categories/';
  static const String skillsUrl = '$baseUrl/api/skills/';
  static const String profileUrl = '$baseUrl/api/profile/';
  static const String logoutUrl = '$baseUrl/accounts/logout/';
  static const String csrfUrl = '$baseUrl/accounts/csrf/';
  static String proposalDecisionUrl(int proposalId) =>
      '$baseUrl/api/proposals/$proposalId/decision/';
  static String submissionDecisionUrl(int submissionId) =>
      '$baseUrl/api/submissions/$submissionId/decision/';
  static const String myProposalsUrl = '$baseUrl/api/proposals/mine/';
}
