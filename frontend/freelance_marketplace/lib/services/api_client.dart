import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:http/browser_client.dart';
import '../config/api_config.dart';

class ApiClient {
  final BrowserClient _client = BrowserClient()..withCredentials = true;

  String? _csrfToken;

  Future<Map<String, dynamic>> getCsrfToken() async {
    final response = await _client.get(
      Uri.parse('${ApiConfig.baseUrl}/accounts/csrf/'),
      headers: {
        'Accept': 'application/json',
      },
    );

    final data = jsonDecode(response.body);

    if (response.statusCode == 200) {
      _csrfToken = data['csrfToken'];
    }

    return {
      'statusCode': response.statusCode,
      'body': data,
    };
  }

  Map<String, String> get headers => {
    'Content-Type': 'application/json',
    'Accept': 'application/json',
    if (_csrfToken != null) 'X-CSRFToken': _csrfToken!,
  };

  Future<http.Response> get(String url) async {
    return await _client.get(
      Uri.parse(url),
      headers: headers,
    );
  }

  Future<http.Response> post(
      String url,
      Map<String, dynamic> body,
      ) async {
    return await _client.post(
      Uri.parse(url),
      headers: headers,
      body: jsonEncode(body),
    );
  }

  void dispose() {
    _client.close();
  }
}

final ApiClient apiClient = ApiClient();