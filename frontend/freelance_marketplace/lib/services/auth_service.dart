import '../config/api_config.dart';
import 'api_client.dart';
import '../models/profile.dart';
import '../models/skill.dart';

class AuthService {
  Future<Map<String, dynamic>> login({
    required String email,
    required String password,
  }) async {
    try {
      // دریافت CSRF Token
      final csrfResult = await apiClient.getCsrfToken();

      if (csrfResult['statusCode'] != 200) {
        throw Exception('دریافت CSRF Token ناموفق بود.');
      }

      // ارسال درخواست ورود
      final response = await apiClient.post(ApiConfig.loginUrl, {
        'email': email,
        'password': password,
      });

      final responseBody = apiClient.decodeBody(response);

      return {'statusCode': response.statusCode, 'body': responseBody};
    } catch (e) {
      rethrow;
    }
  }

  Future<Map<String, dynamic>> register({
    required String firstName,
    required String lastName,
    required String username,
    required String email,
    required String phoneNumber,
    required String password,
    required String confirmPassword,
    required String role,
  }) async {
    final csrfResult = await apiClient.getCsrfToken();

    if (csrfResult['statusCode'] != 200) {
      throw Exception('دریافت CSRF Token ناموفق بود.');
    }

    final response = await apiClient.post(ApiConfig.registerUrl, {
      'first_name': firstName,
      'last_name': lastName,
      'username': username,
      'email': email,
      'phonenumber': phoneNumber,
      'password': password,
      'confirm_password': confirmPassword,
      'role': role,
    });

    final responseBody = apiClient.decodeBody(response);

    return {'statusCode': response.statusCode, 'body': responseBody};
  }

  Future<Map<String, dynamic>> forgotPassword({required String email}) async {
    final csrfResult = await apiClient.getCsrfToken();

    if (csrfResult['statusCode'] != 200) {
      throw Exception('دریافت CSRF Token ناموفق بود.');
    }

    final response = await apiClient.post(ApiConfig.forgotPasswordUrl, {
      'email': email,
    });

    final responseBody = apiClient.decodeBody(response);

    return {'statusCode': response.statusCode, 'body': responseBody};
  }

  Future<Map<String, dynamic>> resetPassword({
    required String token,
    required String password,
    required String confirmPassword,
  }) async {
    final csrfResult = await apiClient.getCsrfToken();

    if (csrfResult['statusCode'] != 200) {
      throw Exception('دریافت CSRF Token ناموفق بود.');
    }

    final response = await apiClient.post(ApiConfig.resetPasswordUrl, {
      'token': token,
      'password': password,
      'confirm_password': confirmPassword,
    });

    final responseBody = apiClient.decodeBody(response);
    return {'statusCode': response.statusCode, 'body': responseBody};
  }

  // دریافت پروفایل کاربر واردشده
  Future<UserProfile> fetchProfile() async {
    final response = await apiClient.get(ApiConfig.profileUrl);

    if (response.statusCode == 200) {
      final data = apiClient.decodeBody(response);

      if (data is Map<String, dynamic>) {
        return UserProfile.fromJson(data);
      }

      throw Exception('ساختار اطلاعات پروفایل معتبر نیست.');
    }

    if (response.statusCode == 401 || response.statusCode == 403) {
      throw Exception('نشست کاربر معتبر نیست.');
    }

    throw Exception('دریافت پروفایل ناموفق بود.');
  }

  Future<Map<String, dynamic>> logout() async {
    final csrfResult = await apiClient.getCsrfToken();

    if (csrfResult['statusCode'] != 200) {
      throw Exception('دریافت CSRF Token ناموفق بود.');
    }

    final response = await apiClient.post(ApiConfig.logoutUrl);

    final responseBody = apiClient.decodeBody(response);

    return {'statusCode': response.statusCode, 'body': responseBody};
  }

  Future<UserProfile> updateProfile({
    required String firstName,
    required String lastName,
    required String email,
    String? companyName,
    String? companyDescription,
    String? headline,
    String? bio,
    List<int>? skills,
  }) async {
    final csrfResult = await apiClient.getCsrfToken();

    if (csrfResult['statusCode'] != 200) {
      throw Exception('دریافت CSRF Token ناموفق بود.');
    }

    final Map<String, dynamic> body = {
      'first_name': firstName,
      'last_name': lastName,
      'email': email,
    };

    if (companyName != null) {
      body['company_name'] = companyName;
    }

    if (companyDescription != null) {
      body['company_description'] = companyDescription;
    }

    if (headline != null) {
      body['headline'] = headline;
    }

    if (bio != null) {
      body['bio'] = bio;
    }

    if (skills != null) {
      body['skills'] = skills;
    }

    final response = await apiClient.patch(ApiConfig.profileUrl, body);

    final data = apiClient.decodeBody(response);

    if (response.statusCode == 200) {
      if (data is Map<String, dynamic>) {
        return UserProfile.fromJson(data);
      }

      throw Exception('ساختار پاسخ پروفایل معتبر نیست.');
    }

    if (data is Map<String, dynamic>) {
      throw Exception(data['detail'] ?? data.toString());
    }

    throw Exception('ویرایش پروفایل ناموفق بود.');
  }

  Future<List<Skill>> fetchSkills() async {
    final response = await apiClient.get(ApiConfig.skillsUrl);
    final data = apiClient.decodeBody(response);

    if (response.statusCode == 200) {
      if (data is! List) {
        throw Exception('ساختار پاسخ مهارت‌ها معتبر نیست.');
      }

      return data
          .map((item) => Skill.fromJson(Map<String, dynamic>.from(item)))
          .toList();
    }

    throw Exception(
      data is Map
          ? data['detail'] ?? 'خطا در دریافت مهارت‌ها'
          : 'خطا در دریافت مهارت‌ها',
    );
  }
}
