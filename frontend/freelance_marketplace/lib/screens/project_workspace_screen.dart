import 'package:flutter/material.dart';
import '../app_state.dart';
import '../models/project.dart';
import '../models/message.dart';
import '../services/project_service.dart';
import '../widgets/app_header.dart';
import '../models/submission.dart';
import 'package:file_picker/file_picker.dart';
import '../models/proposal.dart';

class ProjectWorkspaceScreen extends StatefulWidget {
  final Project project;
  final bool isFreelancer;

  const ProjectWorkspaceScreen({
    super.key,
    required this.project,
    this.isFreelancer = false,
  });

  @override
  State<ProjectWorkspaceScreen> createState() => _ProjectWorkspaceScreenState();
}

class _ProjectWorkspaceScreenState extends State<ProjectWorkspaceScreen> {
  static const Color green = Color(0xFF00834B);
  static const Color textColor = Color(0xFF17213D);
  static const Color lightGreen = Color(0xFFEAF7F0);
  static const Color borderColor = Color(0xFFE2E6ED);

  final ProjectService _projectService = ProjectService();
  final TextEditingController _messageController = TextEditingController();

  late Future<List<Message>> _messagesFuture;
  late Future<List<Submission>> _submissionsFuture;
  late Future<Proposal?> _acceptedProposalFuture;

  int _selectedTab = 0;
  bool _isSending = false;

  @override
  void initState() {
    super.initState();
    _loadMessages();
    _acceptedProposalFuture = _loadAcceptedProposal();
    _submissionsFuture = _projectService.fetchProjectSubmissions(
      widget.project.projectId,
    );
  }

  @override
  void dispose() {
    _messageController.dispose();
    super.dispose();
  }

  void _loadMessages() {
    _messagesFuture = _fetchMessagesAndMarkRead();
  }

  Future<List<Message>> _fetchMessagesAndMarkRead() async {
    final messages = await _projectService.fetchProjectMessages(
      widget.project.projectId,
    );

    await _projectService.markProjectMessagesRead(widget.project.projectId);

    return messages;
  }

  Future<void> _sendMessage() async {
    final messageText = _messageController.text.trim();

    if (messageText.isEmpty || _isSending) return;

    setState(() {
      _isSending = true;
    });

    try {
      await _projectService.sendProjectMessage(
        widget.project.projectId,
        messageText,
      );

      if (!mounted) return;

      _messageController.clear();

      setState(() {
        _loadMessages();
      });
    } catch (e) {
      if (!mounted) return;

      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('ارسال پیام ناموفق بود: $e')));
    } finally {
      if (mounted) {
        setState(() {
          _isSending = false;
        });
      }
    }
  }

  Future<Proposal?> _loadAcceptedProposal() async {
    final proposals = widget.isFreelancer
        ? await _projectService.fetchMyProposals()
        : await _projectService.fetchProjectProposals(widget.project.projectId);

    try {
      return proposals.firstWhere(
        (proposal) =>
            proposal.status.toLowerCase() == 'accepted' &&
            (!widget.isFreelancer ||
                proposal.projectId == widget.project.projectId),
      );
    } catch (_) {
      return null;
    }
  }

  Widget _buildSubmissionsList() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (widget.isFreelancer) ...[
          Row(
            children: [
              const Expanded(
                child: Text(
                  'نسخه‌های ارسال‌شده',
                  style: TextStyle(
                    color: textColor,
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ),
              ElevatedButton.icon(
                onPressed: _showSubmissionForm,
                icon: const Icon(Icons.upload_file, size: 18),
                label: const Text('ارسال نسخه جدید'),
                style: ElevatedButton.styleFrom(
                  backgroundColor: green,
                  foregroundColor: Colors.white,
                ),
              ),
            ],
          ),
          const SizedBox(height: 16),
        ],
        Expanded(
          child: FutureBuilder<List<Submission>>(
            future: _submissionsFuture,
            builder: (context, snapshot) {
              if (snapshot.connectionState == ConnectionState.waiting) {
                return const Center(
                  child: CircularProgressIndicator(color: green),
                );
              }

              if (snapshot.hasError) {
                return Center(
                  child: Text(
                    'دریافت تحویل‌ها ناموفق بود:\n${snapshot.error}',
                    textAlign: TextAlign.center,
                  ),
                );
              }

              final submissions = snapshot.data ?? [];

              if (submissions.isEmpty) {
                return const Center(
                  child: Text(
                    'هنوز تحویلی برای این پروژه ثبت نشده است.',
                    style: TextStyle(color: Colors.blueGrey),
                  ),
                );
              }

              return ListView.separated(
                itemCount: submissions.length,
                padding: const EdgeInsets.only(bottom: 12),
                separatorBuilder: (_, _) => const SizedBox(height: 12),
                itemBuilder: (context, index) {
                  return _buildSubmissionCard(submissions[index]);
                },
              );
            },
          ),
        ),
      ],
    );
  }

  Future<void> _approveSubmission(Submission submission) async {
    try {
      await _projectService.decideSubmission(
        submission.submissionId,
        'approve',
      );

      if (!mounted) return;

      setState(() {
        _submissionsFuture = _projectService.fetchProjectSubmissions(
          widget.project.projectId,
        );
      });

      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('تحویل با موفقیت تأیید شد.')),
      );
    } catch (e) {
      if (!mounted) return;

      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('خطا: $e')));
    }
  }

  Future<void> _requestRevision(Submission submission) async {
    final controller = TextEditingController();

    final feedback = await showDialog<String>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('درخواست اصلاح'),
        content: TextField(
          controller: controller,
          autofocus: true,
          maxLines: 4,
          decoration: const InputDecoration(
            hintText: 'توضیحات و موارد موردنیاز برای اصلاح...',
            border: OutlineInputBorder(),
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext),
            child: const Text('انصراف'),
          ),
          ElevatedButton(
            onPressed: () {
              if (controller.text.trim().isNotEmpty) {
                Navigator.pop(dialogContext, controller.text.trim());
              }
            },
            child: const Text('ارسال درخواست'),
          ),
        ],
      ),
    );

    controller.dispose();

    if (feedback == null || feedback.isEmpty) return;

    try {
      await _projectService.decideSubmission(
        submission.submissionId,
        'request_revision',
        feedback: feedback,
      );

      if (!mounted) return;

      setState(() {
        _submissionsFuture = _projectService.fetchProjectSubmissions(
          widget.project.projectId,
        );
      });

      ScaffoldMessenger.of(
        context,
      ).showSnackBar(const SnackBar(content: Text('درخواست اصلاح ثبت شد.')));
    } catch (e) {
      if (!mounted) return;

      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('خطا: $e')));
    }
  }

  Widget _buildSubmissionCard(Submission submission) {
    final isSubmitted = submission.status == 'Submitted';
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: borderColor),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  submission.title,
                  style: const TextStyle(
                    color: textColor,
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ),
              _buildStatusTag(submission.status),
            ],
          ),
          const SizedBox(height: 10),
          Text(
            'نسخه ${submission.versionNumber}',
            style: const TextStyle(color: green, fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 8),
          Text(
            submission.description,
            style: const TextStyle(color: Colors.blueGrey, height: 1.7),
          ),
          const SizedBox(height: 12),
          _buildInfoItem(
            Icons.calendar_today_outlined,
            'تاریخ ارسال',
            submission.submittedAt,
          ),
          if (submission.fileUrl?.isNotEmpty == true) ...[
            const SizedBox(height: 12),
            _buildLinkInfo('فایل تحویل', submission.fileUrl!),
          ],
          if (submission.externalLink?.isNotEmpty == true) ...[
            const SizedBox(height: 12),
            _buildLinkInfo('لینک خارجی', submission.externalLink!),
          ],
          if (submission.reviewFeedback?.isNotEmpty == true) ...[
            const SizedBox(height: 14),
            const Divider(color: borderColor),
            const Text(
              'بازخورد کارفرما',
              style: TextStyle(color: textColor, fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 6),
            Text(submission.reviewFeedback!),
          ],
          if (isSubmitted && !widget.isFreelancer) ...[
            const SizedBox(height: 18),
            const Divider(color: borderColor),
            const SizedBox(height: 12),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton(
                    onPressed: () => _requestRevision(submission),
                    child: const Text('درخواست اصلاح'),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: ElevatedButton(
                    onPressed: () => _approveSubmission(submission),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: green,
                      foregroundColor: Colors.white,
                    ),
                    child: const Text('تأیید تحویل'),
                  ),
                ),
              ],
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildLinkInfo(String label, String url) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Icon(Icons.link, color: green, size: 19),
        const SizedBox(width: 8),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                label,
                style: const TextStyle(
                  color: textColor,
                  fontWeight: FontWeight.bold,
                  fontSize: 12,
                ),
              ),
              const SizedBox(height: 4),
              SelectableText(
                url,
                style: const TextStyle(color: green, fontSize: 12),
              ),
            ],
          ),
        ),
      ],
    );
  }

  String _formatBudget() {
    final project = widget.project;

    if (project.budgetMin == null && project.budgetMax == null) {
      return 'تعیین نشده';
    }

    if (project.budgetMin != null && project.budgetMax != null) {
      return '${project.budgetMin} تا ${project.budgetMax}';
    }

    return (project.budgetMin ?? project.budgetMax).toString();
  }

  String _formatDate(String? date) {
    if (date == null || date.isEmpty) {
      return 'تعیین نشده';
    }
    return date;
  }

  @override
  Widget build(BuildContext context) {
    return Directionality(
      textDirection: TextDirection.rtl,
      child: Scaffold(
        backgroundColor: const Color(0xFFF8F9FC),
        body: Column(
          children: [
            const AppHeader(),
            Expanded(
              child: Center(
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 1000),
                  child: Padding(
                    padding: const EdgeInsets.all(24),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        _buildProjectInfo(),
                        const SizedBox(height: 20),

                        _buildTabs(),
                        const SizedBox(height: 16),

                        Expanded(
                          child: _selectedTab == 0
                              ? _buildMessagesList()
                              : _buildSubmissionsList(),
                        ),

                        if (_selectedTab == 0) ...[
                          const SizedBox(height: 16),
                          _buildMessageComposer(),
                        ],
                      ],
                    ),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildTabs() {
    return Container(
      padding: const EdgeInsets.all(5),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: borderColor),
      ),
      child: Row(
        children: [
          _buildTabButton('گفت‌وگو', 0, Icons.chat_outlined),
          _buildTabButton('تحویل‌ها', 1, Icons.assignment_outlined),
        ],
      ),
    );
  }

  Widget _buildTabButton(String title, int index, IconData icon) {
    final isSelected = _selectedTab == index;

    return Expanded(
      child: InkWell(
        borderRadius: BorderRadius.circular(9),
        onTap: () {
          setState(() {
            _selectedTab = index;
          });
        },
        child: Container(
          padding: const EdgeInsets.symmetric(vertical: 13),
          decoration: BoxDecoration(
            color: isSelected ? lightGreen : Colors.transparent,
            borderRadius: BorderRadius.circular(9),
          ),
          child: Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Icon(icon, size: 18, color: isSelected ? green : Colors.blueGrey),
              const SizedBox(width: 8),
              Text(
                title,
                style: TextStyle(
                  color: isSelected ? green : Colors.blueGrey,
                  fontWeight: FontWeight.bold,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildProjectInfo() {
    final project = widget.project;
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: borderColor),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  project.title,
                  style: const TextStyle(
                    fontSize: 21,
                    fontWeight: FontWeight.bold,
                    color: textColor,
                  ),
                ),
              ),
              _buildStatusTag(project.status),
            ],
          ),
          const SizedBox(height: 14),
          Text(
            project.description,
            maxLines: 3,
            overflow: TextOverflow.ellipsis,
            style: const TextStyle(
              fontSize: 14,
              height: 1.7,
              color: Colors.blueGrey,
            ),
          ),
          const SizedBox(height: 18),
          const Divider(color: borderColor),
          const SizedBox(height: 12),
          Wrap(
            spacing: 24,
            runSpacing: 14,
            children: [
              _buildInfoItem(
                Icons.person_outline,
                'کارفرما',
                project.employerName.isEmpty ? 'نامشخص' : project.employerName,
              ),
              _buildInfoItem(
                Icons.payments_outlined,
                'نوع قیمت‌گذاری',
                project.pricingType,
              ),
              _buildInfoItem(
                Icons.account_balance_wallet_outlined,
                'بودجه',
                _formatBudget(),
              ),
              _buildInfoItem(
                Icons.calendar_today_outlined,
                'مهلت انجام',
                _formatDate(project.deadline),
              ),
              _buildInfoItem(
                Icons.people_outline,
                'تعداد پیشنهادها',
                project.proposalCount.toString(),
              ),
            ],
          ),
          FutureBuilder<Proposal?>(
            future: _acceptedProposalFuture,
            builder: (context, snapshot) {
              if (snapshot.connectionState == ConnectionState.waiting) {
                return const Padding(
                  padding: EdgeInsets.only(top: 16),
                  child: LinearProgressIndicator(),
                );
              }

              if (snapshot.hasError || snapshot.data == null) {
                return const SizedBox.shrink();
              }

              final proposal = snapshot.data!;

              final freelancerName = widget.isFreelancer
                  ? (appState.currentUsername ?? 'فریلنسر')
                  : (proposal.freelancerFullName.isNotEmpty
                        ? proposal.freelancerFullName
                        : proposal.username ?? 'نامشخص');

              return Padding(
                padding: const EdgeInsets.only(top: 18),
                child: Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: lightGreen,
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'اعضای پروژه',
                        style: TextStyle(
                          color: textColor,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      const SizedBox(height: 12),

                      _buildInfoItem(
                        Icons.business_outlined,
                        'کارفرما',
                        widget.project.employerName.isEmpty
                            ? 'نامشخص'
                            : widget.project.employerName,
                      ),

                      const SizedBox(height: 12),

                      const Text(
                        'فریلنسر منتخب',
                        style: TextStyle(
                          color: textColor,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      const SizedBox(height: 8),

                      Row(
                        children: [
                          const Icon(Icons.person, color: green),
                          const SizedBox(width: 8),
                          Expanded(
                            child: Text(
                              freelancerName,
                              style: const TextStyle(
                                color: textColor,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                          ),
                        ],
                      ),

                      if (!widget.isFreelancer &&
                          (proposal.headline?.isNotEmpty ?? false)) ...[
                        const SizedBox(height: 6),
                        Text(
                          proposal.headline!,
                          style: const TextStyle(color: Colors.blueGrey),
                        ),
                      ],

                      const Divider(height: 24),

                      _buildInfoItem(
                        Icons.badge_outlined,
                        'نقش شما در پروژه',
                        widget.isFreelancer ? 'فریلنسر' : 'کارفرما',
                      ),
                    ],
                  ),
                ),
              );
            },
          ),
          if (project.categories.isNotEmpty) ...[
            const SizedBox(height: 16),
            const Text(
              'دسته‌بندی‌ها',
              style: TextStyle(fontWeight: FontWeight.bold, color: textColor),
            ),
            const SizedBox(height: 8),
            _buildChips(project.categories),
          ],
          if (project.skills.isNotEmpty) ...[
            const SizedBox(height: 14),
            const Text(
              'مهارت‌های موردنیاز',
              style: TextStyle(fontWeight: FontWeight.bold, color: textColor),
            ),
            const SizedBox(height: 8),
            _buildChips(project.skills),
          ],
        ],
      ),
    );
  }

  Widget _buildStatusTag(String status) {
    final normalizedStatus = status.trim().toLowerCase();

    String label;
    Color backgroundColor;
    Color foregroundColor;

    switch (normalizedStatus) {
      case 'submitted':
        label = 'ارسال‌شده';
        backgroundColor = Colors.blue.shade50;
        foregroundColor = Colors.blue.shade800;
        break;

      case 'revision requested':
        label = 'نیازمند اصلاح';
        backgroundColor = Colors.orange.shade50;
        foregroundColor = Colors.orange.shade800;
        break;

      case 'approved':
        label = 'تأییدشده';
        backgroundColor = Colors.green.shade50;
        foregroundColor = Colors.green.shade800;
        break;

      default:
        label = status;
        backgroundColor = lightGreen;
        foregroundColor = green;
    }

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
      decoration: BoxDecoration(
        color: backgroundColor,
        borderRadius: BorderRadius.circular(20),
      ),
      child: Text(
        label,
        style: TextStyle(
          color: foregroundColor,
          fontSize: 12,
          fontWeight: FontWeight.bold,
        ),
      ),
    );
  }

  Widget _buildInfoItem(IconData icon, String label, String value) {
    return SizedBox(
      width: 170,
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, size: 19, color: green),
          const SizedBox(width: 8),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  label,
                  style: const TextStyle(fontSize: 12, color: Colors.blueGrey),
                ),
                const SizedBox(height: 4),
                Text(
                  value,
                  style: const TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w600,
                    color: textColor,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildChips(List<String> items) {
    return Wrap(
      spacing: 8,
      runSpacing: 8,
      children: items.map((item) {
        return Container(
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
          decoration: BoxDecoration(
            color: lightGreen,
            borderRadius: BorderRadius.circular(8),
          ),
          child: Text(item, style: const TextStyle(color: green, fontSize: 12)),
        );
      }).toList(),
    );
  }

  Widget _buildMessagesList() {
    return FutureBuilder<List<Message>>(
      future: _messagesFuture,
      builder: (context, snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return const Center(child: CircularProgressIndicator(color: green));
        }

        if (snapshot.hasError) {
          return Center(
            child: Text(
              'دریافت پیام‌ها ناموفق بود:\n${snapshot.error}',
              textAlign: TextAlign.center,
            ),
          );
        }

        final messages = snapshot.data ?? [];

        if (messages.isEmpty) {
          return const Center(
            child: Text(
              'هنوز پیامی در این پروژه ثبت نشده است.',
              style: TextStyle(color: Colors.blueGrey),
            ),
          );
        }

        return ListView.separated(
          itemCount: messages.length,
          padding: const EdgeInsets.symmetric(vertical: 12),
          separatorBuilder: (context, index) => const SizedBox(height: 16),
          itemBuilder: (context, index) {
            final message = messages[index];

            final isMine = message.senderUsername == appState.currentUsername;

            return Align(
              alignment: isMine ? Alignment.centerRight : Alignment.centerLeft,
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 650),
                child: Container(
                  width: MediaQuery.of(context).size.width * 0.75,
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: isMine ? lightGreen : Colors.white,
                    borderRadius: BorderRadius.circular(14),
                    border: Border.all(color: borderColor),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        isMine ? 'شما' : message.senderUsername,
                        style: const TextStyle(
                          color: green,
                          fontWeight: FontWeight.bold,
                          fontSize: 13,
                        ),
                      ),
                      const SizedBox(height: 8),
                      Text(
                        message.messageText,
                        style: const TextStyle(
                          color: textColor,
                          fontSize: 14,
                          height: 1.6,
                        ),
                      ),
                      const SizedBox(height: 8),
                      Align(
                        alignment: Alignment.centerLeft,
                        child: Text(
                          message.sentAt,
                          style: const TextStyle(
                            color: Colors.blueGrey,
                            fontSize: 10,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            );
          },
        );
      },
    );
  }

  Widget _buildMessageComposer() {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: borderColor),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.end,
        children: [
          Expanded(
            child: TextField(
              controller: _messageController,
              minLines: 1,
              maxLines: 4,
              textDirection: TextDirection.rtl,
              keyboardType: TextInputType.multiline,
              decoration: const InputDecoration(
                hintText: 'پیام خود را بنویسید...',
                hintStyle: TextStyle(color: Colors.blueGrey, fontSize: 14),
                border: InputBorder.none,
                contentPadding: EdgeInsets.symmetric(
                  horizontal: 8,
                  vertical: 10,
                ),
              ),
            ),
          ),
          const SizedBox(width: 8),
          SizedBox(
            height: 46,
            width: 46,
            child: ElevatedButton(
              onPressed: _isSending ? null : _sendMessage,
              style: ElevatedButton.styleFrom(
                backgroundColor: green,
                foregroundColor: Colors.white,
                disabledBackgroundColor: Colors.grey,
                padding: EdgeInsets.zero,
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(12),
                ),
              ),
              child: _isSending
                  ? const SizedBox(
                      width: 20,
                      height: 20,
                      child: CircularProgressIndicator(
                        color: Colors.white,
                        strokeWidth: 2,
                      ),
                    )
                  : const Icon(Icons.send_rounded),
            ),
          ),
        ],
      ),
    );
  }

  Future<void> _showSubmissionForm() async {
    final titleController = TextEditingController();
    final descriptionController = TextEditingController();
    final externalLinkController = TextEditingController();
    final fileUrlController = TextEditingController();

    PlatformFile? selectedFile;

    await showDialog(
      context: context,
      builder: (dialogContext) {
        return StatefulBuilder(
          builder: (context, setDialogState) {
            return AlertDialog(
              title: const Text('ارسال نسخه جدید پروژه'),
              content: SingleChildScrollView(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    TextField(
                      controller: titleController,
                      decoration: const InputDecoration(
                        labelText: 'عنوان نسخه',
                        hintText: 'مثلاً نسخه اول',
                        border: OutlineInputBorder(),
                      ),
                    ),
                    const SizedBox(height: 14),
                    TextField(
                      controller: descriptionController,
                      maxLines: 4,
                      decoration: const InputDecoration(
                        labelText: 'توضیحات تحویل',
                        hintText: 'توضیحاتی درباره فایل ارسالی...',
                        border: OutlineInputBorder(),
                      ),
                    ),
                    const SizedBox(height: 14),
                    OutlinedButton.icon(
                      onPressed: () async {
                        final result = await FilePicker.pickFiles(
                          type: FileType.any,
                        );

                        if (result != null && result.files.isNotEmpty) {
                          setDialogState(() {
                            selectedFile = result.files.first;
                          });
                        }
                      },
                      icon: const Icon(Icons.attach_file),
                      label: const Text('انتخاب فایل پروژه'),
                    ),
                    if (selectedFile != null) ...[
                      const SizedBox(height: 8),
                      Text(
                        'فایل انتخاب‌شده: ${selectedFile!.name}',
                        style: const TextStyle(color: green, fontSize: 12),
                      ),
                    ],
                    TextField(
                      controller: fileUrlController,
                      decoration: const InputDecoration(
                        labelText: 'لینک فایل تحویل',
                        hintText: 'https://...',
                        border: OutlineInputBorder(),
                      ),
                    ),
                    const SizedBox(height: 14),
                    TextField(
                      controller: externalLinkController,
                      decoration: const InputDecoration(
                        labelText: 'لینک خارجی (اختیاری)',
                        hintText: 'https://...',
                        border: OutlineInputBorder(),
                      ),
                    ),
                    const SizedBox(height: 12),
                    const Text(
                      'اتصال ارسال واقعی فایل پس از دریافت قرارداد API انجام می‌شود.',
                      style: TextStyle(color: Colors.blueGrey, fontSize: 12),
                    ),
                  ],
                ),
              ),
              actions: [
                TextButton(
                  onPressed: () => Navigator.pop(dialogContext),
                  child: const Text('انصراف'),
                ),
                ElevatedButton(
                  onPressed: () async {
                    if (titleController.text.trim().isEmpty ||
                        descriptionController.text.trim().isEmpty) {
                      ScaffoldMessenger.of(context).showSnackBar(
                        const SnackBar(
                          content: Text('عنوان و توضیحات را وارد کن.'),
                        ),
                      );
                      return;
                    }

                    final link = externalLinkController.text.trim();

                    if (link.isEmpty) {
                      ScaffoldMessenger.of(context).showSnackBar(
                        const SnackBar(
                          content: Text(
                            'لطفاً لینک فایل یا لینک خارجی را وارد کن.',
                          ),
                        ),
                      );
                      return;
                    }

                    final messenger = ScaffoldMessenger.of(context);
                    final navigator = Navigator.of(dialogContext);

                    try {
                      await _projectService.submitProjectSubmission(
                        projectId: widget.project.projectId,
                        title: titleController.text,
                        description: descriptionController.text,
                        fileUrl: fileUrlController.text.trim().isEmpty
                            ? null
                            : fileUrlController.text.trim(),
                        externalLink: link,
                      );

                      if (!mounted) return;

                      setState(() {
                        _submissionsFuture = _projectService
                            .fetchProjectSubmissions(widget.project.projectId);
                      });

                      navigator.pop();

                      messenger.showSnackBar(
                        const SnackBar(
                          content: Text('تحویل پروژه با موفقیت ارسال شد.'),
                        ),
                      );
                    } catch (e) {
                      if (!mounted) return;

                      messenger.showSnackBar(
                        SnackBar(content: Text('ارسال تحویل ناموفق بود: $e')),
                      );
                    }
                  },
                  style: ElevatedButton.styleFrom(
                    backgroundColor: green,
                    foregroundColor: Colors.white,
                  ),
                  child: const Text('ارسال تحویل'),
                ),
              ],
            );
          },
        );
      },
    );

    titleController.dispose();
    descriptionController.dispose();
    externalLinkController.dispose();
  }
}
