import 'package:flutter/material.dart';
import '../app_state.dart';
import '../models/message.dart';
import '../models/project.dart';
import '../models/proposal.dart';
import '../services/project_service.dart';
import '../screens/project_workspace_screen.dart';

class NotificationsButton extends StatefulWidget {
  const NotificationsButton({super.key});

  @override
  State<NotificationsButton> createState() => _NotificationsButtonState();
}

class _NotificationsButtonState extends State<NotificationsButton> {
  final ProjectService _projectService = ProjectService();

  Future<List<_NotificationItem>> _loadNotifications() async {
    final userId = appState.currentUserId;
    final role = appState.currentRole;

    if (!appState.isLoggedIn || userId == null) {
      return [];
    }

    List<Project> projects = [];

    if (role == 'client') {
      // فقط پروژه‌های در حال انجام کارفرما
      final myProjects = await _projectService.fetchMyProjects();

      projects = myProjects
          .where((project) => project.status.toLowerCase() == 'in progress')
          .toList();
    } else if (role == 'freelancer') {
      // فقط پروژه‌هایی که پیشنهادشان پذیرفته شده است
      final proposals = await _projectService.fetchMyProposals();

      final acceptedProjectIds = proposals
          .where((proposal) => proposal.status.toLowerCase() == 'accepted')
          .map((proposal) => proposal.projectId)
          .whereType<int>()
          .toSet();

      projects = await Future.wait(
        acceptedProjectIds.map(
          (projectId) => _projectService.fetchProjectById(projectId),
        ),
      );
    } else {
      return [];
    }

    // دریافت پیام‌های پروژه‌ها
    final results = await Future.wait(
      projects.map((project) async {
        final messages = await _projectService.fetchProjectMessages(
          project.projectId,
        );

        return messages
            .where(
              (message) =>
                  message.senderUserId != userId && message.readAt == null,
            )
            .map(
              (message) =>
                  _NotificationItem(project: project, message: message),
            )
            .toList();
      }),
    );

    final notifications = results.expand((items) => items).toList();

    // مرتب‌سازی از جدیدترین پیام به قدیمی‌ترین
    notifications.sort((a, b) {
      final dateA = DateTime.tryParse(a.message.sentAt);
      final dateB = DateTime.tryParse(b.message.sentAt);

      if (dateA == null && dateB == null) return 0;
      if (dateA == null) return 1;
      if (dateB == null) return -1;

      return dateB.compareTo(dateA);
    });

    return notifications;
  }

  String _formatDate(String value) {
    final date = DateTime.tryParse(value);

    if (date == null) return '';

    final localDate = date.toLocal();

    final day = localDate.day.toString().padLeft(2, '0');
    final month = localDate.month.toString().padLeft(2, '0');
    final hour = localDate.hour.toString().padLeft(2, '0');
    final minute = localDate.minute.toString().padLeft(2, '0');

    return '$day/$month/${localDate.year} - $hour:$minute';
  }

  void _showNotifications() {
    final notificationsFuture = _loadNotifications();

    showDialog<void>(
      context: context,
      builder: (dialogContext) {
        return AlertDialog(
          title: const Row(
            children: [
              Icon(Icons.notifications_none),
              SizedBox(width: 8),
              Text('اعلان‌ها'),
            ],
          ),
          content: SizedBox(
            width: 420,
            child: FutureBuilder<List<_NotificationItem>>(
              future: notificationsFuture,
              builder: (context, snapshot) {
                if (snapshot.connectionState == ConnectionState.waiting) {
                  return const SizedBox(
                    height: 120,
                    child: Center(child: CircularProgressIndicator()),
                  );
                }

                if (snapshot.hasError) {
                  return SizedBox(
                    height: 120,
                    child: Center(
                      child: Text(
                        'دریافت اعلان‌ها ناموفق بود:\n${snapshot.error}',
                        textAlign: TextAlign.center,
                      ),
                    ),
                  );
                }

                final notifications = snapshot.data ?? [];

                if (notifications.isEmpty) {
                  return const SizedBox(
                    height: 120,
                    child: Center(
                      child: Text(
                        'اعلان خوانده‌نشده‌ای ندارید.',
                        textAlign: TextAlign.center,
                      ),
                    ),
                  );
                }

                return SizedBox(
                  height: 350,
                  child: ListView.separated(
                    shrinkWrap: true,
                    itemCount: notifications.length,
                    separatorBuilder: (_, _) => const Divider(height: 1),
                    itemBuilder: (context, index) {
                      final item = notifications[index];

                      return ListTile(
                        contentPadding: const EdgeInsets.symmetric(
                          horizontal: 4,
                          vertical: 6,
                        ),
                        leading: const CircleAvatar(
                          backgroundColor: Color(0xFFEAF7F0),
                          child: Icon(
                            Icons.markunread,
                            color: Color(0xFF00834B),
                          ),
                        ),
                        title: Text(
                          item.project.title,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontWeight: FontWeight.bold),
                        ),
                        subtitle: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              'پیام از ${item.message.senderUsername}',
                              style: const TextStyle(fontSize: 12),
                            ),
                            const SizedBox(height: 4),
                            Text(
                              item.message.messageText,
                              maxLines: 2,
                              overflow: TextOverflow.ellipsis,
                            ),
                            const SizedBox(height: 4),
                            Text(
                              _formatDate(item.message.sentAt),
                              style: const TextStyle(
                                fontSize: 11,
                                color: Colors.grey,
                              ),
                            ),
                          ],
                        ),
                        onTap: () {
                          Navigator.pop(dialogContext);

                          Navigator.push(
                            context,
                            MaterialPageRoute(
                              builder: (_) => ProjectWorkspaceScreen(
                                project: item.project,
                                isFreelancer:
                                    appState.currentRole == 'freelancer',
                              ),
                            ),
                          );
                        },
                      );
                    },
                  ),
                );
              },
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(dialogContext),
              child: const Text('بستن'),
            ),
          ],
        );
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    if (!appState.isLoggedIn) {
      return const SizedBox.shrink();
    }

    return IconButton(
      tooltip: 'اعلان‌ها',
      onPressed: _showNotifications,
      icon: const Icon(Icons.notifications_none),
    );
  }
}

class _NotificationItem {
  final Project project;
  final Message message;

  const _NotificationItem({required this.project, required this.message});
}
