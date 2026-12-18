import 'package:flutter/material.dart';
import '../widgets/app_header.dart';
import '../app_state.dart';
import '../services/project_service.dart';
import '../models/project.dart';
import 'create_project_screen.dart';
import '../models/proposal.dart';
import 'proposal_details_screen.dart';
import 'project_workspace_screen.dart';
import '../services/auth_service.dart';
import '../models/profile.dart';

class EmployerDashboardScreen extends StatefulWidget {
  final int initialSection;

  const EmployerDashboardScreen({super.key, this.initialSection = 0});

  @override
  State<EmployerDashboardScreen> createState() =>
      _EmployerDashboardScreenState();
}

class _EmployerDashboardScreenState extends State<EmployerDashboardScreen> {
  static const Color green = Color(0xFF00834B);
  static const Color lightGreen = Color(0xFFEAF7F0);
  static const Color borderColor = Color(0xFFE2E6ED);
  static const Color textColor = Color(0xFF17213D);

  late int selectedSection = widget.initialSection;

  final ProjectService _projectService = ProjectService();

  late Future<List<Project>> _myProjectsFuture;
  final Map<int, Future<List<Proposal>>> _proposalsFutures = {};

  final AuthService _authService = AuthService();

  Future<UserProfile>? _profileFuture;
  UserProfile? _currentProfile;

  final _profileFormKey = GlobalKey<FormState>();

  final _firstNameController = TextEditingController();
  final _lastNameController = TextEditingController();
  final _emailController = TextEditingController();
  final _companyNameController = TextEditingController();
  final _companyDescriptionController = TextEditingController();
  final _usernameController = TextEditingController();

  bool _isEditingProfile = false;
  bool _isSavingProfile = false;

  void _fillProfileFields(UserProfile profile) {
    _firstNameController.text = profile.firstName;
    _lastNameController.text = profile.lastName;
    _emailController.text = profile.email;
    _companyNameController.text = profile.companyName ?? '';
    _companyDescriptionController.text = profile.companyDescription ?? '';
    _usernameController.text = profile.username;
  }

  @override
  void initState() {
    super.initState();
    _myProjectsFuture = _projectService.fetchMyProjects();
    if (widget.initialSection == 5) {
      _profileFuture = _authService.fetchProfile();
    }
  }

  void _reloadMyProjects() {
    setState(() {
      _myProjectsFuture = _projectService.fetchMyProjects();
    });
  }

  Future<void> _deleteProject(Project project) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('حذف پروژه'),
        content: Text(
          'آیا از حذف پروژه «${project.title}» مطمئن هستید؟ این عملیات قابل بازگشت نیست.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext, false),
            child: const Text('انصراف'),
          ),
          ElevatedButton(
            onPressed: () => Navigator.pop(dialogContext, true),
            style: ElevatedButton.styleFrom(
              backgroundColor: Colors.red,
              foregroundColor: Colors.white,
            ),
            child: const Text('حذف پروژه'),
          ),
        ],
      ),
    );

    if (confirmed != true || !mounted) return;

    try {
      await _projectService.deleteProject(project.projectId);
      if (!mounted) return;

      _reloadMyProjects();
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('پروژه با موفقیت حذف شد.')),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(e.toString())),
      );
    }
  }

  Future<List<Proposal>> _getProjectProposals(int projectId) {
    return _proposalsFutures.putIfAbsent(
      projectId,
          () => _projectService.fetchProjectProposals(projectId),
    );
  }

  Future<void> _openCreateProject() async {
    final result = await Navigator.push<bool>(
      context,
      MaterialPageRoute(builder: (context) => const CreateProjectScreen()),
    );

    if (result == true && mounted) {
      _reloadMyProjects();
      setState(() {
        selectedSection = 0;
      });
    }
  }

  Future<void> _openEditProject(Project project) async {
    final result = await Navigator.push<bool>(
      context,
      MaterialPageRoute(
        builder: (context) => CreateProjectScreen(project: project),
      ),
    );

    if (result == true && mounted) {
      _reloadMyProjects();

      setState(() {
        selectedSection = 0;
      });

      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('پروژه با موفقیت ویرایش شد.')),
      );
    }
  }

  final List<String> sections = [
    'پروژه‌های من',
    'پیشنهادهای دریافتی',
    'ثبت پروژه جدید',
  ];

  @override
  void dispose() {
    _usernameController.dispose();
    _firstNameController.dispose();
    _lastNameController.dispose();
    _emailController.dispose();
    _companyNameController.dispose();
    _companyDescriptionController.dispose();
    super.dispose();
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
              child: LayoutBuilder(
                builder: (context, constraints) {
                  final isWide = constraints.maxWidth >= 850;

                  return SingleChildScrollView(
                    padding: const EdgeInsets.all(24),
                    child: Center(
                      child: ConstrainedBox(
                        constraints: const BoxConstraints(maxWidth: 1450),
                        child: isWide
                            ? Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            SizedBox(width: 260, child: _buildSidebar()),
                            const SizedBox(width: 24),
                            Expanded(child: _buildMainContent()),
                          ],
                        )
                            : Column(
                          children: [
                            _buildSidebar(),
                            const SizedBox(height: 24),
                            _buildMainContent(),
                          ],
                        ),
                      ),
                    ),
                  );
                },
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildSidebar() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(20),
      decoration: _cardDecoration(),
      child: Column(
        children: [
          const CircleAvatar(
            radius: 43,
            backgroundColor: lightGreen,
            child: Icon(Icons.person, size: 55, color: green),
          ),
          const SizedBox(height: 12),
          Text(
            appState.currentUsername ?? 'نام کاربری',
            style: const TextStyle(
              fontSize: 19,
              fontWeight: FontWeight.bold,
              color: textColor,
            ),
          ),
          const SizedBox(height: 5),
          const Text('کارفرما', style: TextStyle(color: Colors.blueGrey)),
          const Divider(height: 30),
          _buildSidebarItem(Icons.folder_outlined, 'پروژه‌های من', 0),
          _buildSidebarItem(Icons.handshake_outlined, 'پیشنهادهای دریافتی', 1),
          _buildSidebarItem(Icons.add_circle_outline, 'ثبت پروژه جدید', 2),
          const Divider(height: 30),
          _buildSidebarItem(Icons.mail_outline, 'پیام‌ها', 3),
          _buildSidebarItem(Icons.notifications_none, 'اطلاعیه‌ها', 4),
          _buildSidebarItem(Icons.person_outline, 'پروفایل', 5),
          _buildSidebarItem(Icons.settings_outlined, 'تنظیمات', 6),
        ],
      ),
    );
  }

  Widget _buildSidebarItem(IconData icon, String title, int index) {
    final isSelected = selectedSection == index;
    return Padding(
      padding: const EdgeInsets.only(bottom: 5),
      child: ListTile(
        leading: Icon(
          icon,
          color: isSelected ? green : const Color(0xFF505A75),
        ),
        title: Text(
          title,
          style: TextStyle(
            fontSize: 14,
            color: isSelected ? green : textColor,
            fontWeight: isSelected ? FontWeight.bold : FontWeight.normal,
          ),
        ),
        selected: isSelected,
        selectedTileColor: lightGreen,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
        dense: true,
        onTap: () {
          if (index == 2) {
            _openCreateProject();
          } else if (index == 5) {
            setState(() {
              selectedSection = 5;
              _profileFuture ??= _authService.fetchProfile();
            });
          } else if (index == 3) {
            setState(() {
              selectedSection = 3;
            });
          } else if (index <= 1) {
            setState(() {
              selectedSection = index;
            });
          }
        },
      ),
    );
  }

  Widget _buildMainContent() {
    return Column(
      children: [
        if (selectedSection <= 2) ...[
          Row(
            children: List.generate(
              sections.length,
                  (index) => Expanded(
                child: Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 6),
                  child: _buildSectionCard(index),
                ),
              ),
            ),
          ),
          const SizedBox(height: 24),
        ],
        _buildSelectedContent(),
      ],
    );
  }

  Widget _buildSectionCard(int index) {
    final icons = [
      Icons.folder_outlined,
      Icons.handshake_outlined,
      Icons.add_circle_outline,
    ];

    final isSelected = selectedSection == index;

    return InkWell(
      onTap: () {
        if (index == 2) {
          _openCreateProject();
        } else {
          setState(() {
            selectedSection = index;
          });
        }
      },
      borderRadius: BorderRadius.circular(14),
      child: Container(
        height: 82,
        decoration: BoxDecoration(
          color: isSelected ? lightGreen : Colors.white,
          borderRadius: BorderRadius.circular(14),
          border: Border.all(
            color: isSelected ? const Color(0xFF9ADDB9) : borderColor,
          ),
        ),
        child: Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(
              icons[index],
              color: isSelected ? green : const Color(0xFF505A75),
              size: 27,
            ),
            const SizedBox(width: 12),
            Flexible(
              child: Text(
                sections[index],
                style: TextStyle(
                  fontSize: 15,
                  fontWeight: FontWeight.bold,
                  color: isSelected ? green : textColor,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildSelectedContent() {
    switch (selectedSection) {
      case 0:
        return _buildMyProjectsContent();
      case 1:
        return _buildReceivedProposalsContent();
      case 2:
        return _buildPlaceholder(
          Icons.add_circle_outline,
          'ثبت پروژه جدید',
          'از این قسمت می‌توانید پروژه جدیدی ثبت کنید.',
        );
      case 3:
        return _buildMessagesContent();
      case 5:
        return _buildProfileContent();
      default:
        return const SizedBox();
    }
  }

  Widget _buildMessagesContent() {
    return FutureBuilder<List<Project>>(
      future: _myProjectsFuture,
      builder: (context, snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return const Center(
            child: Padding(
              padding: EdgeInsets.all(40),
              child: CircularProgressIndicator(color: green),
            ),
          );
        }

        if (snapshot.hasError) {
          return _buildPlaceholder(
            Icons.error_outline,
            'دریافت پروژه‌ها ناموفق بود',
            snapshot.error.toString(),
          );
        }

        final projects = (snapshot.data ?? [])
            .where((project) => project.status.toLowerCase() == 'in progress')
            .toList();

        if (projects.isEmpty) {
          return _buildPlaceholder(
            Icons.mail_outline,
            'گفت‌وگویی ندارید',
            'پس از شروع همکاری در یک پروژه، گفت‌وگوی آن در این قسمت نمایش داده می‌شود.',
          );
        }

        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'پیام‌ها',
              style: TextStyle(
                fontSize: 20,
                fontWeight: FontWeight.bold,
                color: textColor,
              ),
            ),
            const SizedBox(height: 8),
            const Text(
              'برای ورود به گفت‌وگوی هر پروژه، آن را انتخاب کنید.',
              style: TextStyle(color: Colors.blueGrey),
            ),
            const SizedBox(height: 16),
            ...projects.map(
                  (project) => Container(
                width: double.infinity,
                margin: const EdgeInsets.only(bottom: 12),
                decoration: _cardDecoration(),
                child: ListTile(
                  contentPadding: const EdgeInsets.all(16),
                  leading: const CircleAvatar(
                    backgroundColor: lightGreen,
                    child: Icon(Icons.forum_outlined, color: green),
                  ),
                  title: Text(
                    project.title,
                    style: const TextStyle(
                      fontWeight: FontWeight.bold,
                      color: textColor,
                    ),
                  ),
                  subtitle: const Text('ورود به گفت‌وگوی پروژه'),
                  trailing: const Icon(
                    Icons.arrow_forward_ios,
                    size: 16,
                    color: green,
                  ),
                  onTap: () {
                    Navigator.push(
                      context,
                      MaterialPageRoute(
                        builder: (context) =>
                            ProjectWorkspaceScreen(project: project),
                      ),
                    );
                  },
                ),
              ),
            ),
          ],
        );
      },
    );
  }

  Widget _buildReceivedProposalsContent() {
    return FutureBuilder<List<Project>>(
      future: _myProjectsFuture,
      builder: (context, snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return const Center(
            child: Padding(
              padding: EdgeInsets.all(40),
              child: CircularProgressIndicator(color: green),
            ),
          );
        }

        if (snapshot.hasError) {
          return _buildPlaceholder(
            Icons.error_outline,
            'دریافت پروژه‌ها ناموفق بود',
            snapshot.error.toString(),
          );
        }

        final projects = snapshot.data ?? [];

        if (projects.isEmpty) {
          return _buildPlaceholder(
            Icons.folder_open,
            'پروژه‌ای ندارید',
            'ابتدا یک پروژه ثبت کنید تا پیشنهادهای دریافتی آن را ببینید.',
          );
        }

        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'پیشنهادهای دریافتی',
              style: TextStyle(
                fontSize: 20,
                fontWeight: FontWeight.bold,
                color: textColor,
              ),
            ),
            const SizedBox(height: 16),
            ...projects.map(
                  (project) => _buildProjectProposalsSection(project),
            ),
          ],
        );
      },
    );
  }

  Widget _buildProjectProposalsSection(Project project) {
    return FutureBuilder<List<Proposal>>(
      future: _getProjectProposals(project.projectId),
      builder: (context, snapshot) {
        return Container(
          width: double.infinity,
          margin: const EdgeInsets.only(bottom: 16),
          padding: const EdgeInsets.all(20),
          decoration: _cardDecoration(),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                project.title,
                style: const TextStyle(
                  fontSize: 17,
                  fontWeight: FontWeight.bold,
                  color: textColor,
                ),
              ),
              const SizedBox(height: 12),

              if (snapshot.connectionState == ConnectionState.waiting)
                const Center(child: CircularProgressIndicator(color: green))
              else if (snapshot.hasError)
                Text(
                  'دریافت پیشنهادها ناموفق بود: ${snapshot.error}',
                  style: const TextStyle(color: Colors.red),
                )
              else if ((snapshot.data ?? []).isEmpty)
                  const Text(
                    'هنوز پیشنهادی برای این پروژه ثبت نشده است.',
                    style: TextStyle(color: Colors.blueGrey),
                  )
                else ...[
                    Text(
                      '${snapshot.data!.length} پیشنهاد دریافت شده',
                      style: const TextStyle(
                        color: green,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                    const SizedBox(height: 8),
                    ...snapshot.data!.map(
                          (proposal) => ListTile(
                        contentPadding: EdgeInsets.zero,
                        leading: const CircleAvatar(
                          backgroundColor: lightGreen,
                          child: Icon(Icons.person, color: green),
                        ),
                        title: Text(
                          proposal.freelancerFullName.isNotEmpty
                              ? proposal.freelancerFullName
                              : proposal.username ?? 'فریلنسر',
                        ),
                        subtitle: Text('وضعیت: ${proposal.status}'),
                        trailing: const Icon(
                          Icons.arrow_forward_ios,
                          size: 16,
                          color: Colors.blueGrey,
                        ),
                        onTap: () async {
                          final result = await Navigator.push<bool>(
                            context,
                            MaterialPageRoute(
                              builder: (context) =>
                                  ProposalDetailsScreen(proposal: proposal),
                            ),
                          );

                          if (!mounted) return;

                          if (result == true) {
                            setState(() {
                              _proposalsFutures.remove(project.projectId);
                            });
                            _reloadMyProjects();
                            ScaffoldMessenger.of(this.context).showSnackBar(
                              const SnackBar(
                                content: Text('فهرست پیشنهادها به‌روزرسانی شد.'),
                              ),
                            );
                          }
                        },
                      ),
                    ),
                  ],
            ],
          ),
        );
      },
    );
  }

  Widget _buildMyProjectsContent() {
    return FutureBuilder<List<Project>>(
      future: _myProjectsFuture,
      builder: (context, snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return const Center(
            child: Padding(
              padding: EdgeInsets.all(40),
              child: CircularProgressIndicator(color: green),
            ),
          );
        }

        if (snapshot.hasError) {
          return _buildPlaceholder(
            Icons.error_outline,
            'دریافت پروژه‌ها ناموفق بود',
            snapshot.error.toString(),
          );
        }

        final projects = snapshot.data ?? [];

        if (projects.isEmpty) {
          return _buildPlaceholder(
            Icons.folder_open,
            'هنوز پروژه‌ای ثبت نکرده‌اید',
            'پس از ثبت پروژه، اطلاعات آن در این قسمت نمایش داده می‌شود.',
          );
        }

        return Column(
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                const Text(
                  'پروژه‌های من',
                  style: TextStyle(
                    fontSize: 20,
                    fontWeight: FontWeight.bold,
                    color: textColor,
                  ),
                ),
                IconButton(
                  onPressed: _reloadMyProjects,
                  icon: const Icon(Icons.refresh, color: green),
                  tooltip: 'بروزرسانی',
                ),
              ],
            ),
            const SizedBox(height: 12),
            ...projects.map(_buildProjectCard),
          ],
        );
      },
    );
  }

  Widget _buildProjectCard(Project project) {
    final isDraft = project.status.toLowerCase() == 'draft';
    final isInProgress = project.status.toLowerCase() == 'in progress';
    final canEdit = isDraft || project.status.toLowerCase() == 'open';

    return Container(
      width: double.infinity,
      margin: const EdgeInsets.only(bottom: 16),
      padding: const EdgeInsets.all(20),
      decoration: _cardDecoration(),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            project.title,
            style: const TextStyle(
              fontSize: 18,
              fontWeight: FontWeight.bold,
              color: textColor,
            ),
          ),
          const SizedBox(height: 12),
          Text(
            project.description,
            maxLines: 3,
            overflow: TextOverflow.ellipsis,
            style: const TextStyle(fontSize: 14, color: Colors.blueGrey),
          ),
          const SizedBox(height: 16),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              _buildProjectTag('وضعیت: ${project.status}'),
              _buildProjectTag('تعداد پیشنهادها: ${project.proposalCount}'),
              if (project.budgetMin != null || project.budgetMax != null)
                _buildProjectTag(
                  'بودجه: ${project.budgetMin ?? 0} - ${project.budgetMax ?? 0}',
                ),
            ],
          ),
          if (isInProgress)
            FutureBuilder<int>(
              future: _projectService.fetchUnreadMessageCount(
                project.projectId,
              ),
              builder: (context, snapshot) {
                final count = snapshot.data ?? 0;

                if (count <= 0) {
                  return const SizedBox.shrink();
                }

                return Padding(
                  padding: const EdgeInsets.only(top: 12),
                  child: Row(
                    children: [
                      const Icon(
                        Icons.mark_chat_unread_outlined,
                        color: green,
                        size: 20,
                      ),
                      const SizedBox(width: 8),
                      Text(
                        '$count پیام خوانده‌نشده',
                        style: const TextStyle(
                          color: green,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ],
                  ),
                );
              },
            ),
          const SizedBox(height: 16),
          if (isDraft)
            Wrap(
              spacing: 10,
              runSpacing: 10,
              children: [
                ElevatedButton.icon(
                  onPressed: () async {
                    try {
                      await _projectService.publishProject(project.projectId);

                      if (!mounted) return;

                      _reloadMyProjects();
                      ScaffoldMessenger.of(context).showSnackBar(
                        const SnackBar(
                          content: Text('پروژه با موفقیت منتشر شد.'),
                        ),
                      );
                    } catch (e) {
                      if (!mounted) return;

                      ScaffoldMessenger.of(
                        context,
                      ).showSnackBar(SnackBar(content: Text(e.toString())));
                    }
                  },
                  icon: const Icon(Icons.publish),
                  label: const Text('انتشار پروژه'),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: green,
                    foregroundColor: Colors.white,
                  ),
                ),
                OutlinedButton.icon(
                  onPressed: () => _openEditProject(project),
                  icon: const Icon(Icons.edit_outlined),
                  label: const Text('ویرایش پروژه'),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: green,
                    side: const BorderSide(color: green),
                  ),
                ),
                OutlinedButton.icon(
                  onPressed: () => _deleteProject(project),
                  icon: const Icon(Icons.delete_outline),
                  label: const Text('حذف پروژه'),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: Colors.red,
                    side: const BorderSide(color: Colors.red),
                  ),
                ),
              ],
            ),
          if (canEdit && !isDraft)
            Wrap(
              spacing: 10,
              runSpacing: 10,
              children: [
                OutlinedButton.icon(
                  onPressed: () => _openEditProject(project),
                  icon: const Icon(Icons.edit_outlined),
                  label: const Text('ویرایش پروژه'),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: green,
                    side: const BorderSide(color: green),
                  ),
                ),
                OutlinedButton.icon(
                  onPressed: () => _deleteProject(project),
                  icon: const Icon(Icons.delete_outline),
                  label: const Text('حذف پروژه'),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: Colors.red,
                    side: const BorderSide(color: Colors.red),
                  ),
                ),
              ],
            ),
          if (isInProgress)
            Align(
              alignment: Alignment.centerLeft,
              child: ElevatedButton.icon(
                onPressed: () {
                  Navigator.push(
                    context,
                    MaterialPageRoute(
                      builder: (context) =>
                          ProjectWorkspaceScreen(project: project),
                    ),
                  );
                },
                icon: const Icon(Icons.work_outline),
                label: const Text('ورود به فضای کاری'),
                style: ElevatedButton.styleFrom(
                  backgroundColor: green,
                  foregroundColor: Colors.white,
                ),
              ),
            ),
        ],
      ),
    );
  }

  Widget _buildProjectTag(String text) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
      decoration: BoxDecoration(
        color: lightGreen,
        borderRadius: BorderRadius.circular(20),
      ),
      child: Text(text, style: const TextStyle(fontSize: 12, color: green)),
    );
  }

  Widget _buildPlaceholder(IconData icon, String title, String description) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 55),
      decoration: _cardDecoration(),
      child: Column(
        children: [
          Icon(icon, size: 75, color: green),
          const SizedBox(height: 20),
          Text(
            title,
            style: const TextStyle(
              fontSize: 21,
              fontWeight: FontWeight.bold,
              color: textColor,
            ),
          ),
          const SizedBox(height: 12),
          Text(
            description,
            textAlign: TextAlign.center,
            style: const TextStyle(fontSize: 15, color: Colors.blueGrey),
          ),
        ],
      ),
    );
  }

  Widget _buildProfileContent() {
    return FutureBuilder<UserProfile>(
      future: _profileFuture,
      builder: (context, snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return const Center(
            child: Padding(
              padding: EdgeInsets.all(40),
              child: CircularProgressIndicator(color: green),
            ),
          );
        }

        if (snapshot.hasError) {
          return _buildPlaceholder(
            Icons.error_outline,
            'دریافت اطلاعات پروفایل ناموفق بود',
            snapshot.error.toString(),
          );
        }

        if (snapshot.hasData && _currentProfile == null) {
          _currentProfile = snapshot.data!;
          _fillProfileFields(snapshot.data!);
        }

        final profile = _currentProfile;

        if (profile == null) {
          return const SizedBox();
        }

        return Container(
          width: double.infinity,
          padding: const EdgeInsets.all(24),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(16),
            border: Border.all(color: borderColor),
          ),
          child: Form(
            key: _profileFormKey,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'پروفایل کارفرما',
                  style: TextStyle(
                    fontSize: 22,
                    fontWeight: FontWeight.bold,
                    color: textColor,
                  ),
                ),
                const SizedBox(height: 8),
                const Text(
                  'اطلاعات حساب کاربری و شرکت خود را مدیریت کنید.',
                  style: TextStyle(color: Colors.grey),
                ),
                const SizedBox(height: 28),

                _buildProfileField(
                  label: 'نام کاربری',
                  controller: _usernameController,
                  enabled: false,
                ),

                _buildProfileField(
                  label: 'نام',
                  controller: _firstNameController,
                  enabled: _isEditingProfile,
                  validator: (value) => value == null || value.trim().isEmpty
                      ? 'نام را وارد کنید.'
                      : null,
                ),

                _buildProfileField(
                  label: 'نام خانوادگی',
                  controller: _lastNameController,
                  enabled: _isEditingProfile,
                  validator: (value) => value == null || value.trim().isEmpty
                      ? 'نام خانوادگی را وارد کنید.'
                      : null,
                ),

                _buildProfileField(
                  label: 'ایمیل',
                  controller: _emailController,
                  enabled: _isEditingProfile,
                  keyboardType: TextInputType.emailAddress,
                  validator: (value) {
                    if (value == null || value.trim().isEmpty) {
                      return 'ایمیل را وارد کنید.';
                    }
                    if (!RegExp(
                      r'^[^@]+@[^@]+\.[^@]+$',
                    ).hasMatch(value.trim())) {
                      return 'ایمیل معتبر نیست.';
                    }
                    return null;
                  },
                ),

                _buildProfileField(
                  label: 'نام شرکت',
                  controller: _companyNameController,
                  enabled: _isEditingProfile,
                ),

                _buildProfileField(
                  label: 'توضیحات شرکت',
                  controller: _companyDescriptionController,
                  enabled: _isEditingProfile,
                  maxLines: 4,
                ),

                const SizedBox(height: 12),
                if (!_isEditingProfile)
                  ElevatedButton.icon(
                    onPressed: () {
                      setState(() {
                        _isEditingProfile = true;
                      });
                    },
                    icon: const Icon(Icons.edit),
                    label: const Text('ویرایش پروفایل'),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: green,
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(
                        horizontal: 24,
                        vertical: 14,
                      ),
                    ),
                  )
                else
                  Wrap(
                    spacing: 12,
                    runSpacing: 12,
                    children: [
                      ElevatedButton.icon(
                        onPressed: _isSavingProfile ? null : _saveProfile,
                        icon: _isSavingProfile
                            ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(
                            strokeWidth: 2,
                            color: Colors.white,
                          ),
                        )
                            : const Icon(Icons.save),
                        label: const Text('ذخیره تغییرات'),
                        style: ElevatedButton.styleFrom(
                          backgroundColor: green,
                          foregroundColor: Colors.white,
                          padding: const EdgeInsets.symmetric(
                            horizontal: 20,
                            vertical: 14,
                          ),
                        ),
                      ),
                      OutlinedButton(
                        onPressed: _isSavingProfile
                            ? null
                            : _cancelProfileEditing,
                        child: const Text('انصراف'),
                      ),
                    ],
                  ),
              ],
            ),
          ),
        );
      },
    );
  }

  Future<void> _saveProfile() async {
    if (!_profileFormKey.currentState!.validate()) return;

    setState(() => _isSavingProfile = true);

    try {
      final updated = await _authService.updateProfile(
        firstName: _firstNameController.text.trim(),
        lastName: _lastNameController.text.trim(),
        email: _emailController.text.trim(),
        companyName: _companyNameController.text.trim(),
        companyDescription: _companyDescriptionController.text.trim(),
      );

      if (!mounted) return;

      setState(() {
        _currentProfile = updated;
        _profileFuture = Future.value(updated);
        _isEditingProfile = false;
        _isSavingProfile = false;
      });

      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('پروفایل با موفقیت به‌روزرسانی شد.')),
      );
    } catch (e) {
      if (!mounted) return;

      setState(() => _isSavingProfile = false);

      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text(e.toString())));
    }
  }

  void _cancelProfileEditing() {
    if (_currentProfile != null) {
      _fillProfileFields(_currentProfile!);
    }

    setState(() => _isEditingProfile = false);
  }

  Widget _buildProfileField({
    required String label,
    required TextEditingController controller,
    bool enabled = true,
    int maxLines = 1,
    TextInputType? keyboardType,
    String? Function(String?)? validator,
  }) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 18),
      child: TextFormField(
        controller: controller,
        enabled: enabled,
        maxLines: maxLines,
        keyboardType: keyboardType,
        validator: validator,
        textDirection: TextDirection.rtl,
        decoration: InputDecoration(
          labelText: label,
          alignLabelWithHint: true,
          border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
          enabledBorder: OutlineInputBorder(
            borderRadius: BorderRadius.circular(10),
            borderSide: const BorderSide(color: Color(0xFFE2E6ED)),
          ),
        ),
      ),
    );
  }

  BoxDecoration _cardDecoration() {
    return BoxDecoration(
      color: Colors.white,
      borderRadius: BorderRadius.circular(15),
      border: Border.all(color: borderColor),
    );
  }
}
