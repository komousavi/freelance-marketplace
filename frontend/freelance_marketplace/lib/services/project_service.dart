import '../models/proposal.dart';
import '../config/api_config.dart';
import '../models/project.dart';
import '../models/category.dart';
import '../models/skill.dart';
import 'api_client.dart';
import '../models/message.dart';
import '../models/submission.dart';

class ProjectService {
  int unreadMessageCount = 0;

  Future<List<Project>> fetchProjects() async {
    final response = await apiClient.get(ApiConfig.projectsUrl);

    final data = apiClient.decodeBody(response);

    if (response.statusCode == 200) {
      if (data is! Map<String, dynamic>) {
        throw Exception('ساختار پاسخ پروژه‌ها معتبر نیست.');
      }

      final results = data['results'];

      if (results is! List) {
        throw Exception('فهرست پروژه‌ها معتبر نیست.');
      }

      return results.map((item) => Project.fromJson(item)).toList();
    }

    if (data is Map<String, dynamic>) {
      throw Exception(data['detail'] ?? 'خطا در دریافت پروژه‌ها');
    }

    throw Exception('دریافت پروژه‌ها ناموفق بود.');
  }

  // دریافت پروژه‌های کارفرمای فعلی
  Future<List<Project>> fetchMyProjects() async {
    final response = await apiClient.get('${ApiConfig.projectsUrl}mine/');

    final data = apiClient.decodeBody(response);

    if (response.statusCode == 200) {
      if (data is! Map<String, dynamic>) {
        throw Exception('ساختار پاسخ پروژه‌های شما معتبر نیست.');
      }

      final results = data['results'];

      if (results is! List) {
        throw Exception('فهرست پروژه‌های شما معتبر نیست.');
      }

      return results
          .map((item) => Project.fromJson(item))
          .where((project) => project.status.toLowerCase() != 'cancelled')
          .toList();
    }

    if (data is Map<String, dynamic>) {
      throw Exception(data['detail'] ?? 'خطا در دریافت پروژه‌های شما');
    }

    throw Exception('دریافت پروژه‌های شما ناموفق بود.');
  }

  // دریافت پیشنهادهای ثبت‌شده توسط فریلنسر فعلی
  Future<List<Proposal>> fetchMyProposals() async {
    final response = await apiClient.get(ApiConfig.myProposalsUrl);
    final data = apiClient.decodeBody(response);

    if (response.statusCode == 200) {
      if (data is! Map<String, dynamic> || data['results'] is! List) {
        throw Exception('ساختار پاسخ پیشنهادهای شما معتبر نیست.');
      }

      return (data['results'] as List)
          .map((item) => Proposal.fromJson(Map<String, dynamic>.from(item)))
          .toList();
    }

    if (data is Map<String, dynamic>) {
      throw Exception(data['detail'] ?? 'خطا در دریافت پیشنهادهای شما');
    }

    throw Exception('دریافت پیشنهادهای شما ناموفق بود.');
  }

  Future<List<Proposal>> fetchProjectProposals(int projectId) async {
    final response = await apiClient.get(
      '${ApiConfig.projectsUrl}$projectId/proposals/',
    );

    final data = apiClient.decodeBody(response);

    if (response.statusCode == 200) {
      if (data is! Map<String, dynamic>) {
        throw Exception('ساختار پاسخ پیشنهادها معتبر نیست.');
      }

      final results = data['results'];

      if (results is! List) {
        throw Exception('فهرست پیشنهادها معتبر نیست.');
      }

      return results
          .map((item) => Proposal.fromJson(Map<String, dynamic>.from(item)))
          .toList();
    }

    if (data is Map<String, dynamic>) {
      throw Exception(data['detail'] ?? 'خطا در دریافت پیشنهادهای پروژه');
    }

    throw Exception('دریافت پیشنهادهای پروژه ناموفق بود.');
  }

  // ثبت پیشنهاد برای پروژه
  Future<void> submitProposal(
    int projectId,
    Map<String, dynamic> proposalData,
  ) async {
    final csrfResult = await apiClient.getCsrfToken();

    if (csrfResult['statusCode'] != 200) {
      throw Exception('دریافت CSRF Token ناموفق بود.');
    }

    final response = await apiClient.post(
      '${ApiConfig.projectsUrl}$projectId/proposals/',
      proposalData,
    );

    final data = apiClient.decodeBody(response);

    if (response.statusCode == 201) {
      return;
    }

    if (data is Map<String, dynamic>) {
      throw Exception(data['detail'] ?? data.toString());
    }

    throw Exception('ثبت پیشنهاد ناموفق بود.');
  }

  // تأیید یا رد پیشنهاد
  Future<void> decideProposal(int proposalId, String action) async {
    if (action != 'accept' && action != 'reject') {
      throw ArgumentError('عملیات نامعتبر است.');
    }

    // دریافت CSRF Token
    final csrfResult = await apiClient.getCsrfToken();

    if (csrfResult['statusCode'] != 200) {
      throw Exception('دریافت CSRF Token ناموفق بود.');
    }

    // ارسال تصمیم کارفرما
    final response = await apiClient.post(
      ApiConfig.proposalDecisionUrl(proposalId),
      {'action': action},
    );

    final data = apiClient.decodeBody(response);

    if (response.statusCode == 200) {
      return;
    }

    if (data is Map<String, dynamic>) {
      throw Exception(data['detail'] ?? 'ثبت تصمیم ناموفق بود.');
    }

    throw Exception('ثبت تصمیم ناموفق بود.');
  }

  // ساخت پروژه به‌صورت پیش‌نویس
  Future<Project> createProject(Map<String, dynamic> projectData) async {
    // دریافت CSRF Token
    final csrfResult = await apiClient.getCsrfToken();

    if (csrfResult['statusCode'] != 200) {
      throw Exception('دریافت CSRF Token ناموفق بود.');
    }

    // ارسال اطلاعات پروژه
    final response = await apiClient.post(ApiConfig.projectsUrl, {
      'title': projectData['title'],
      'description': projectData['description'],
      'categories': [projectData['categoryId']],
      'skills': projectData['skillIds'],
      'pricing_type': projectData['payment'],
      'budget_min': projectData['minBudget'],
      'budget_max': projectData['maxBudget'],
    });

    final data = apiClient.decodeBody(response);

    if (response.statusCode == 201) {
      return Project.fromJson(Map<String, dynamic>.from(data));
    }

    if (data is Map<String, dynamic>) {
      throw Exception(data['detail'] ?? data.toString());
    }

    throw Exception('ساخت پروژه ناموفق بود.');
  }

  // حذف پروژه (نیازمند پشتیبانی DELETE در بک‌اند)
  Future<void> deleteProject(int projectId) async {
    final csrfResult = await apiClient.getCsrfToken();

    if (csrfResult['statusCode'] != 200) {
      throw Exception('دریافت CSRF Token ناموفق بود.');
    }

    final response = await apiClient.delete(
      '${ApiConfig.projectsUrl}$projectId/',
    );
    final data = apiClient.decodeBody(response);

    if (response.statusCode == 200 || response.statusCode == 204) {
      return;
    }

    if (data is Map<String, dynamic>) {
      throw Exception(data['detail'] ?? data.toString());
    }

    throw Exception('حذف پروژه ناموفق بود.');
  }

  // انتشار پروژه ذخیره‌شده به‌صورت پیش‌نویس
  Future<void> publishProject(int projectId) async {
    // دریافت CSRF Token
    final csrfResult = await apiClient.getCsrfToken();

    if (csrfResult['statusCode'] != 200) {
      throw Exception('دریافت CSRF Token ناموفق بود.');
    }

    // ارسال درخواست انتشار
    final response = await apiClient.post(
      '${ApiConfig.projectsUrl}$projectId/publish/',
      {},
    );

    final data = apiClient.decodeBody(response);

    if (response.statusCode == 200) {
      if (data is Map<String, dynamic> && data['status'] == 'Open') {
        return;
      }

      throw Exception('وضعیت پروژه پس از انتشار معتبر نیست.');
    }

    if (data is Map<String, dynamic>) {
      throw Exception(data['detail'] ?? data.toString());
    }

    throw Exception('انتشار پروژه ناموفق بود.');
  }

  // دریافت جزئیات یک پروژه
  Future<Project> fetchProjectById(int projectId) async {
    final response = await apiClient.get('${ApiConfig.projectsUrl}$projectId/');

    final data = apiClient.decodeBody(response);

    if (response.statusCode == 200) {
      if (data is! Map<String, dynamic>) {
        throw Exception('ساختار اطلاعات پروژه معتبر نیست.');
      }

      return Project.fromJson(data);
    }

    if (data is Map<String, dynamic>) {
      throw Exception(data['detail'] ?? 'خطا در دریافت جزئیات پروژه');
    }

    throw Exception('دریافت جزئیات پروژه ناموفق بود.');
  }

  // دریافت دسته‌بندی‌ها
  Future<List<Category>> fetchCategories() async {
    final response = await apiClient.get(ApiConfig.categoriesUrl);
    final data = apiClient.decodeBody(response);

    if (response.statusCode == 200) {
      if (data is! List) {
        throw Exception('ساختار پاسخ دسته‌بندی‌ها معتبر نیست.');
      }

      return data
          .map((item) => Category.fromJson(Map<String, dynamic>.from(item)))
          .toList();
    }

    throw Exception(
      data is Map
          ? data['detail'] ?? 'خطا در دریافت دسته‌بندی‌ها'
          : 'خطا در دریافت دسته‌بندی‌ها',
    );
  }

  // دریافت مهارت‌ها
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

  // دریافت پیام‌های فضای کاری پروژه
  Future<List<Message>> fetchProjectMessages(int projectId) async {
    final response = await apiClient.get(
      '${ApiConfig.projectsUrl}$projectId/messages/',
    );

    final data = apiClient.decodeBody(response);

    if (response.statusCode == 200) {
      if (data is! Map<String, dynamic> || data['results'] is! List) {
        throw Exception('ساختار پاسخ پیام‌ها معتبر نیست.');
      }
      unreadMessageCount =
          int.tryParse(data['unread_count']?.toString() ?? '0') ?? 0;

      return (data['results'] as List)
          .map((item) => Message.fromJson(Map<String, dynamic>.from(item)))
          .toList();
    }

    if (data is Map<String, dynamic>) {
      throw Exception(data['detail'] ?? 'خطا در دریافت پیام‌ها');
    }

    throw Exception('دریافت پیام‌ها ناموفق بود.');
  }

  Future<int> fetchUnreadMessageCount(int projectId) async {
    final response = await apiClient.get(
      '${ApiConfig.projectsUrl}$projectId/messages/',
    );

    final data = apiClient.decodeBody(response);

    if (response.statusCode != 200 || data is! Map<String, dynamic>) {
      throw Exception('دریافت تعداد پیام‌های خوانده‌نشده ناموفق بود.');
    }

    return int.tryParse(data['unread_count']?.toString() ?? '0') ?? 0;
  }

  // دریافت تحویل‌های پروژه
  Future<List<Submission>> fetchProjectSubmissions(int projectId) async {
    final response = await apiClient.get(
      '${ApiConfig.projectsUrl}$projectId/submissions/',
    );

    final data = apiClient.decodeBody(response);

    if (response.statusCode == 200) {
      if (data is! Map<String, dynamic> || data['results'] is! List) {
        throw Exception('ساختار پاسخ تحویل‌ها معتبر نیست.');
      }

      return (data['results'] as List)
          .map((item) => Submission.fromJson(Map<String, dynamic>.from(item)))
          .toList();
    }

    if (data is Map<String, dynamic>) {
      throw Exception(data['detail'] ?? 'خطا در دریافت تحویل‌های پروژه');
    }

    throw Exception('دریافت تحویل‌های پروژه ناموفق بود.');
  }

  Future<void> decideSubmission(
    int submissionId,
    String action, {
    String? feedback,
  }) async {
    if (action != 'approve' && action != 'request_revision') {
      throw ArgumentError('عملیات نامعتبر است.');
    }

    if (action == 'request_revision' &&
        (feedback == null || feedback.trim().isEmpty)) {
      throw Exception('لطفاً دلیل درخواست اصلاح را وارد کنید.');
    }

    final csrfResult = await apiClient.getCsrfToken();

    if (csrfResult['statusCode'] != 200) {
      throw Exception('دریافت CSRF Token ناموفق بود.');
    }

    final response = await apiClient.post(
      ApiConfig.submissionDecisionUrl(submissionId),
      {'action': action, if (feedback != null) 'feedback': feedback.trim()},
    );

    final data = apiClient.decodeBody(response);

    if (response.statusCode == 200) return;

    if (data is Map<String, dynamic>) {
      throw Exception(data['detail'] ?? 'ثبت تصمیم ناموفق بود.');
    }

    throw Exception('ثبت تصمیم ناموفق بود.');
  }

  Future<Submission> submitProjectSubmission({
    required int projectId,
    required String title,
    required String description,
    String? fileUrl,
    String? externalLink,
  }) async {
    if ((fileUrl == null || fileUrl.trim().isEmpty) &&
        (externalLink == null || externalLink.trim().isEmpty)) {
      throw Exception('لطفاً لینک فایل یا لینک خارجی وارد کن.');
    }

    final csrfResult = await apiClient.getCsrfToken();

    if (csrfResult['statusCode'] != 200) {
      throw Exception('دریافت CSRF Token ناموفق بود.');
    }

    final response = await apiClient
        .post('${ApiConfig.projectsUrl}$projectId/submissions/', {
          'title': title.trim(),
          'description': description.trim(),
          if (fileUrl?.trim().isNotEmpty == true) 'file_url': fileUrl!.trim(),
          if (externalLink?.trim().isNotEmpty == true)
            'external_link': externalLink!.trim(),
        });

    final data = apiClient.decodeBody(response);

    if (response.statusCode == 201) {
      return Submission.fromJson(Map<String, dynamic>.from(data));
    }

    if (data is Map<String, dynamic>) {
      throw Exception(data['detail'] ?? data.toString());
    }

    throw Exception('ارسال تحویل ناموفق بود.');
  }

  // ارسال پیام در فضای کاری پروژه
  Future<Message> sendProjectMessage(int projectId, String messageText) async {
    final csrfResult = await apiClient.getCsrfToken();

    if (csrfResult['statusCode'] != 200) {
      throw Exception('دریافت CSRF Token ناموفق بود.');
    }

    final response = await apiClient.post(
      '${ApiConfig.projectsUrl}$projectId/messages/',
      {'message_text': messageText},
    );

    final data = apiClient.decodeBody(response);

    if (response.statusCode == 201) {
      return Message.fromJson(Map<String, dynamic>.from(data));
    }

    if (data is Map<String, dynamic>) {
      throw Exception(data['detail'] ?? data.toString());
    }
    throw Exception('ارسال پیام ناموفق بود.');
  }

  Future<void> markProjectMessagesRead(int projectId) async {
    final csrfResult = await apiClient.getCsrfToken();

    if (csrfResult['statusCode'] != 200) {
      throw Exception('دریافت CSRF Token ناموفق بود.');
    }

    final response = await apiClient.post(
      '${ApiConfig.projectsUrl}$projectId/messages/read/',
    );

    final data = apiClient.decodeBody(response);

    if (response.statusCode == 200) return;

    if (data is Map<String, dynamic>) {
      throw Exception(data['detail'] ?? 'علامت‌گذاری پیام‌ها ناموفق بود.');
    }

    throw Exception('علامت‌گذاری پیام‌ها ناموفق بود.');
  }

  Future<Project> updateProject(
    int projectId,
    Map<String, dynamic> projectData,
  ) async {
    final csrfResult = await apiClient.getCsrfToken();

    if (csrfResult['statusCode'] != 200) {
      throw Exception('دریافت CSRF Token ناموفق بود.');
    }

    final response = await apiClient.patch(
      '${ApiConfig.projectsUrl}$projectId/',
      {
        'title': projectData['title'],
        'description': projectData['description'],
        'categories': [projectData['categoryId']],
        'skills': projectData['skillIds'],
        'pricing_type': projectData['payment'],
        'budget_min': projectData['minBudget'],
        'budget_max': projectData['maxBudget'],
      },
    );

    final data = apiClient.decodeBody(response);
    if (response.statusCode == 200) {
      return Project.fromJson(Map<String, dynamic>.from(data));
    }

    if (data is Map<String, dynamic>) {
      throw Exception(data['detail'] ?? data.toString());
    }

    throw Exception('ویرایش پروژه ناموفق بود.');
  }
}
