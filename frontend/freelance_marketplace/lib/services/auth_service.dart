import 'dart:convert';
import 'package:http/http.dart' as http;
import '../config/api_config.dart';
import 'api_client.dart';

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

      final responseBody = response.body.isNotEmpty
          ? jsonDecode(response.body)
          : {};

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

    final responseBody = response.body.isNotEmpty
        ? jsonDecode(response.body)
        : {};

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

    final responseBody = response.body.isNotEmpty
        ? jsonDecode(response.body)
        : {};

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

    final responseBody = response.body.isNotEmpty
        ? jsonDecode(response.body)
        : {};

    return {'statusCode': response.statusCode, 'body': responseBody};
  }
}
