import 'dart:async';
import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:http/browser_client.dart';
import '../config/api_config.dart';

class ApiClient {
  final BrowserClient _client = BrowserClient()..withCredentials = true;

  String? _csrfToken;

  static const Duration _timeout = Duration(seconds: 15);

  // دریافت CSRF Token
  Future<Map<String, dynamic>> getCsrfToken() async {
    final response = await _send(
      _client.get(
        Uri.parse(ApiConfig.csrfUrl),
        headers: {'Accept': 'application/json'},
      ),
    );

    dynamic data;

    try {
      data = jsonDecode(response.body);
    } catch (_) {
      data = {'raw': response.body};
    }

    if (response.statusCode == 200 && data is Map) {
      _csrfToken = data['csrfToken']?.toString();
    }

    return {'statusCode': response.statusCode, 'body': data};
  }

  // هدرهای عمومی درخواست‌ها
  Map<String, String> get headers => {
    'Content-Type': 'application/json',
    'Accept': 'application/json',
    if (_csrfToken != null) 'X-CSRFToken': _csrfToken!,
  };

  // مدیریت Timeout و خطاهای اتصال
  Future<http.Response> _send(Future<http.Response> request) async {
    try {
      return await request.timeout(_timeout);
    } on TimeoutException {
      throw Exception('زمان انتظار برای پاسخ سرور به پایان رسید.');
    } on http.ClientException {
      throw Exception('ارتباط با سرور برقرار نشد.');
    }
  }

  // تبدیل امن پاسخ سرور به JSON
  dynamic decodeBody(http.Response response) {
    if (response.body.trim().isEmpty) {
      return <String, dynamic>{};
    }

    try {
      return jsonDecode(response.body);
    } on FormatException {
      throw Exception(
        'پاسخ دریافتی از سرور معتبر نیست. '
        'کد وضعیت: ${response.statusCode}',
      );
    }
  }

  // GET
  Future<http.Response> get(String url) async {
    return _send(_client.get(Uri.parse(url), headers: headers));
  }

  // POST با بدنه اختیاری
  Future<http.Response> post(String url, [Map<String, dynamic>? body]) async {
    return _send(
      _client.post(
        Uri.parse(url),
        headers: headers,
        body: body == null ? null : jsonEncode(body),
      ),
    );
  }

  // PATCH
  Future<http.Response> patch(String url, Map<String, dynamic> body) async {
    return _send(
      _client.patch(Uri.parse(url), headers: headers, body: jsonEncode(body)),
    );
  }

  // DELETE
  Future<http.Response> delete(String url) async {
    return _send(_client.delete(Uri.parse(url), headers: headers));
  }

  // بستن ارتباط
  void dispose() {
    _client.close();
  }
}

final ApiClient apiClient = ApiClient();
