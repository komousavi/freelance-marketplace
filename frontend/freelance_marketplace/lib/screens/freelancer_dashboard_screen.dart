import 'package:flutter/material.dart';
import '../widgets/app_header.dart';
import '../models/proposal.dart';
import '../models/profile.dart';
import '../models/skill.dart';
import '../services/project_service.dart';
import '../services/auth_service.dart';
import 'project_workspace_screen.dart';
import '../models/project.dart';

class FreelancerDashboardScreen extends StatefulWidget {
  final int initialSection;

  const FreelancerDashboardScreen({super.key, this.initialSection = 0});

  @override
  State<FreelancerDashboardScreen> createState() =>
      _FreelancerDashboardScreenState();
}

class _FreelancerDashboardScreenState extends State<FreelancerDashboardScreen> {
  static const Color green = Color(0xFF00834B);
  static const Color lightGreen = Color(0xFFEAF7F0);
  static const Color borderColor = Color(0xFFE2E6ED);
  static const Color textColor = Color(0xFF17213D);

  late int selectedSection = widget.initialSection;
  int selectedProposalFilter = 0;

  final ProjectService _projectService = ProjectService();

  final AuthService _authService = AuthService();

  Future<UserProfile>? _profileFuture;
  Future<List<Skill>>? _skillsFuture;

  UserProfile? _currentProfile;
  bool _profileFieldsInitialized = false;
  bool _isEditingProfile = false;
  bool _isSavingProfile = false;

  final _profileFormKey = GlobalKey<FormState>();

  final _firstNameController = TextEditingController();
  final _lastNameController = TextEditingController();
  final _emailController = TextEditingController();
  final _headlineController = TextEditingController();
  final _bioController = TextEditingController();
  final _usernameController = TextEditingController();

  List<int> _selectedSkills = [];

  late Future<List<Proposal>> _proposalsFuture;
  Future<List<Project>>? _acceptedProjectsFuture;

  @override
  void initState() {
    super.initState();
    _loadMyProposals();
    _profileFuture = _authService.fetchProfile();
  }

  void _loadMyProposals() {
    _proposalsFuture = _projectService.fetchMyProposals();
  }

  void _openProfile() {
    setState(() {
      selectedSection = 3;
      _profileFuture ??= _authService.fetchProfile();
      _skillsFuture ??= _authService.fetchSkills();
    });
  }

  void _fillProfileFields(UserProfile profile) {
    if (_profileFieldsInitialized) return;

    _currentProfile = profile;

    _usernameController.text = profile.username;
    _firstNameController.text = profile.firstName;
    _lastNameController.text = profile.lastName;
    _emailController.text = profile.email;
    _headlineController.text = profile.headline ?? '';
    _bioController.text = profile.bio ?? '';

    _selectedSkills = List<int>.from(profile.skills);

    _profileFieldsInitialized = true;
  }

  @override
  void dispose() {
    _firstNameController.dispose();
    _lastNameController.dispose();
    _emailController.dispose();
    _headlineController.dispose();
    _bioController.dispose();
    _usernameController.dispose();
    super.dispose();
  }

  final List<String> sections = ['پروژه‌های من', 'پیشنهادات', 'محصولات'];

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

  // Main content

  Widget _buildMainContent() {
    return Column(
      children: [
        Row(
          children: List.generate(
            sections.length,
                (index) => Expanded(
              child: Padding(
                padding: EdgeInsets.symmetric(horizontal: 6),
                child: _buildSectionCard(index),
              ),
            ),
          ),
        ),
        const SizedBox(height: 24),
        _buildSelectedContent(),
      ],
    );
  }

  Widget _buildSectionCard(int index) {
    final icons = [
      Icons.folder_outlined,
      Icons.handshake_outlined,
      Icons.inventory_2_outlined,
    ];

    final isSelected = selectedSection == index;

    return InkWell(
      onTap: () {
        setState(() {
          selectedSection = index;
          selectedProposalFilter = 0;
        });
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
                  fontSize: 17,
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
        return _buildEmptyProjects();
      case 1:
        return _buildProposals();
      case 2:
        return _buildEmptyProducts();
      case 3:
        return _buildProfileContent();
      case 4:
        return _buildMessagesContent();
      default:
        return const SizedBox();
    }
  }

  // My projects

  Widget _buildEmptyProjects() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 55),
      decoration: BoxDecoration(
        color: lightGreen,
        borderRadius: BorderRadius.circular(15),
        border: Border.all(color: const Color(0xFF9ADDB9)),
      ),
      child: Column(
        children: [
          const Icon(Icons.folder_open_rounded, size: 85, color: green),
          const SizedBox(height: 20),
          const Text(
            'تا به حال پروژه‌ای انجام نداده‌اید!',
            style: TextStyle(
              fontSize: 21,
              fontWeight: FontWeight.bold,
              color: textColor,
            ),
          ),
          const SizedBox(height: 12),
          const Text(
            'برای شروع کار، پروژه‌های مناسب را از بخش‌های مختلف مرور کنید.',
            textAlign: TextAlign.center,
            style: TextStyle(fontSize: 15, color: Colors.blueGrey),
          ),
          const SizedBox(height: 24),
          ElevatedButton.icon(
            onPressed: () {},
            icon: const Icon(Icons.arrow_forward),
            label: const Text('مشاهده پروژه‌ها'),
            style: _greenButtonStyle(),
          ),
        ],
      ),
    );
  }

  // My proposals

  Widget _buildProposals() {
    final filters = ['همه پیشنهادها', 'پیشنهادهای فعال', 'پیشنهادهای غیرفعال'];

    return FutureBuilder<List<Proposal>>(
      future: _proposalsFuture,
      builder: (context, snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return Container(
            width: double.infinity,
            padding: const EdgeInsets.all(40),
            decoration: _cardDecoration(),
            child: const Center(child: CircularProgressIndicator(color: green)),
          );
        }

        if (snapshot.hasError) {
          return Container(
            width: double.infinity,
            padding: const EdgeInsets.all(30),
            decoration: _cardDecoration(),
            child: Column(
              children: [
                const Text('دریافت پیشنهادها ناموفق بود.'),
                const SizedBox(height: 12),
                ElevatedButton(
                  onPressed: () {
                    setState(_loadMyProposals);
                  },
                  child: const Text('تلاش مجدد'),
                ),
              ],
            ),
          );
        }

        final proposals = snapshot.data ?? [];

        final filteredProposals = proposals.where((proposal) {
          final isActive =
              proposal.status == 'Pending' || proposal.status == 'Accepted';

          if (selectedProposalFilter == 1) {
            return isActive;
          }

          if (selectedProposalFilter == 2) {
            return !isActive;
          }

          return true;
        }).toList();

        return Container(
          width: double.infinity,
          padding: const EdgeInsets.all(20),
          decoration: _cardDecoration(),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Wrap(
                alignment: WrapAlignment.spaceBetween,
                crossAxisAlignment: WrapCrossAlignment.center,
                spacing: 12,
                runSpacing: 12,
                children: [
                  const Text(
                    'پیشنهادهای من',
                    style: TextStyle(
                      fontSize: 19,
                      fontWeight: FontWeight.bold,
                      color: textColor,
                    ),
                  ),
                  Wrap(
                    spacing: 8,
                    children: List.generate(
                      filters.length,
                          (index) => _buildFilterButton(filters[index], index),
                    ),
                  ),
                ],
              ),
              const Divider(height: 30),
              if (proposals.isEmpty)
                const Padding(
                  padding: EdgeInsets.all(30),
                  child: Center(child: Text('هنوز پیشنهادی ثبت نکرده‌اید.')),
                )
              else if (filteredProposals.isEmpty)
                const Padding(
                  padding: EdgeInsets.all(30),
                  child: Center(child: Text('پیشنهادی در این بخش وجود ندارد.')),
                )
              else
                ...filteredProposals.map(_buildProposalItem),
            ],
          ),
        );
      },
    );
  }

  Widget _buildFilterButton(String title, int index) {
    final isSelected = selectedProposalFilter == index;

    return InkWell(
      onTap: () {
        setState(() {
          selectedProposalFilter = index;
        });
      },
      borderRadius: BorderRadius.circular(25),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 17, vertical: 11),
        decoration: BoxDecoration(
          color: isSelected ? green : const Color(0xFFF0F2F6),
          borderRadius: BorderRadius.circular(25),
        ),
        child: Text(
          title,
          style: TextStyle(
            color: isSelected ? Colors.white : textColor,
            fontWeight: FontWeight.w600,
            fontSize: 13,
          ),
        ),
      ),
    );
  }

  Future<void> _openWorkspaceForProposal(Proposal proposal) async {
    final projectId = proposal.projectId;
    if (projectId == null) return;

    try {
      final project = await _projectService.fetchProjectById(projectId);
      if (!mounted) return;

      await Navigator.push(
        context,
        MaterialPageRoute(
          builder: (_) => ProjectWorkspaceScreen(
            project: project,
            isFreelancer: true,
          ),
        ),
      );

      if (mounted) {
        _refreshAcceptedProjects();
        setState(_loadMyProposals);
      }
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            'ورود به فضای کاری ناموفق بود: $e',
          ),
        ),
      );
    }
  }

  Widget _buildProposalItem(Proposal proposal) {
    late Color statusColor;
    late String statusTitle;

    switch (proposal.status) {
      case 'Accepted':
        statusColor = green;
        statusTitle = 'پذیرفته‌شده';
        break;

      case 'Rejected':
        statusColor = Colors.red;
        statusTitle = 'ردشده';
        break;

      case 'Withdrawn':
        statusColor = Colors.grey;
        statusTitle = 'پس‌گرفته‌شده';
        break;

      default:
        statusColor = Colors.orange;
        statusTitle = 'در انتظار بررسی';
    }

    final amount = proposal.proposedPrice ?? proposal.proposedHourlyPrice;

    final amountText = amount == null
        ? 'قیمت ثبت نشده'
        : '${amount.toStringAsFixed(0)} تومان'
        '${proposal.proposedHourlyPrice != null ? ' در ساعت' : ''}';

    final days = proposal.estimatedDays == null
        ? 'مدت نامشخص'
        : '${proposal.estimatedDays} روز';

    return Container(
      padding: const EdgeInsets.symmetric(vertical: 18),
      decoration: const BoxDecoration(
        border: Border(bottom: BorderSide(color: borderColor)),
      ),
      child: Wrap(
        alignment: WrapAlignment.spaceBetween,
        crossAxisAlignment: WrapCrossAlignment.center,
        spacing: 15,
        runSpacing: 12,
        children: [
          SizedBox(
            width: 210,
            child: Text(
              proposal.projectTitle ?? 'پروژه بدون عنوان',
              style: const TextStyle(
                fontWeight: FontWeight.bold,
                color: textColor,
              ),
            ),
          ),
          Text(amountText),
          Text(days),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 13, vertical: 8),
            decoration: BoxDecoration(
              color: statusColor.withValues(alpha: 0.1),
              borderRadius: BorderRadius.circular(20),
            ),
            child: Text(
              statusTitle,
              style: TextStyle(
                color: statusColor,
                fontSize: 12,
                fontWeight: FontWeight.bold,
              ),
            ),
          ),
          if (proposal.status == 'Accepted' && proposal.projectId != null)
            OutlinedButton.icon(
              onPressed: () => _openWorkspaceForProposal(proposal),
              icon: const Icon(Icons.work_outline, size: 18),
              label: const Text('ورود به فضای کاری'),
              style: OutlinedButton.styleFrom(
                foregroundColor: green,
                side: const BorderSide(color: green),
              ),
            ),
        ],
      ),
    );
  }

  // Products

  Widget _buildEmptyProducts() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(50),
      decoration: _cardDecoration(),
      child: const Column(
        children: [
          Icon(Icons.inventory_2_outlined, size: 70, color: Colors.blueGrey),
          SizedBox(height: 18),
          Text(
            'هنوز محصولی ثبت نکرده‌اید.',
            style: TextStyle(
              fontSize: 18,
              fontWeight: FontWeight.bold,
              color: textColor,
            ),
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
          return Container(
            padding: const EdgeInsets.all(40),
            decoration: _cardDecoration(),
            child: const Center(child: CircularProgressIndicator(color: green)),
          );
        }

        if (snapshot.hasError || !snapshot.hasData) {
          return Container(
            padding: const EdgeInsets.all(30),
            decoration: _cardDecoration(),
            child: Column(
              children: [
                const Text('دریافت اطلاعات پروفایل ناموفق بود.'),
                const SizedBox(height: 12),
                ElevatedButton(
                  onPressed: () {
                    setState(() {
                      _profileFuture = _authService.fetchProfile();
                      _profileFieldsInitialized = false;
                    });
                  },
                  child: const Text('تلاش مجدد'),
                ),
              ],
            ),
          );
        }

        final profile = snapshot.data!;
        _fillProfileFields(profile);

        return Container(
          width: double.infinity,
          padding: const EdgeInsets.all(24),
          decoration: _cardDecoration(),
          child: Form(
            key: _profileFormKey,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    const Text(
                      'پروفایل فریلنسر',
                      style: TextStyle(
                        fontSize: 20,
                        fontWeight: FontWeight.bold,
                        color: textColor,
                      ),
                    ),
                    if (!_isEditingProfile)
                      OutlinedButton.icon(
                        onPressed: () {
                          setState(() {
                            _isEditingProfile = true;
                          });
                        },
                        icon: const Icon(Icons.edit_outlined),
                        label: const Text('ویرایش پروفایل'),
                      ),
                  ],
                ),
                const Divider(height: 30),

                _buildProfileField(
                  'نام کاربری',
                  _usernameController,
                  enabled: false,
                ),
                _buildProfileField(
                  'نام',
                  _firstNameController,
                  enabled: _isEditingProfile,
                  validator: (value) => value == null || value.trim().isEmpty
                      ? 'نام را وارد کنید.'
                      : null,
                ),
                _buildProfileField(
                  'نام خانوادگی',
                  _lastNameController,
                  enabled: _isEditingProfile,
                  validator: (value) => value == null || value.trim().isEmpty
                      ? 'نام خانوادگی را وارد کنید.'
                      : null,
                ),
                _buildProfileField(
                  'ایمیل',
                  _emailController,
                  enabled: _isEditingProfile,
                  validator: (value) {
                    if (value == null || value.trim().isEmpty) {
                      return 'ایمیل را وارد کنید.';
                    }
                    if (!RegExp(
                      r'^[^@\s]+@[^@\s]+\.[^@\s]+$',
                    ).hasMatch(value.trim())) {
                      return 'ایمیل معتبر نیست.';
                    }
                    return null;
                  },
                ),
                _buildProfileField(
                  'عنوان حرفه‌ای',
                  _headlineController,
                  enabled: _isEditingProfile,
                ),
                _buildProfileField(
                  'درباره من',
                  _bioController,
                  enabled: _isEditingProfile,
                  maxLines: 4,
                ),
                const SizedBox(height: 18),
                const Text(
                  'مهارت‌ها',
                  style: TextStyle(
                    fontSize: 15,
                    fontWeight: FontWeight.bold,
                    color: textColor,
                  ),
                ),
                const SizedBox(height: 10),

                _buildProfileSkills(),

                if (_isEditingProfile) ...[
                  const SizedBox(height: 24),
                  Row(
                    children: [
                      ElevatedButton(
                        onPressed: _isSavingProfile
                            ? null
                            : _saveFreelancerProfile,
                        style: _greenButtonStyle(),
                        child: _isSavingProfile
                            ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(
                            strokeWidth: 2,
                            color: Colors.white,
                          ),
                        )
                            : const Text('ذخیره تغییرات'),
                      ),
                      const SizedBox(width: 12),
                      OutlinedButton(
                        onPressed: _isSavingProfile
                            ? null
                            : _cancelProfileEditing,
                        child: const Text('لغو'),
                      ),
                    ],
                  ),
                ],
              ],
            ),
          ),
        );
      },
    );
  }

  Widget _buildProfileField(
      String label,
      TextEditingController controller, {
        bool enabled = true,
        int maxLines = 1,
        String? Function(String?)? validator,
      }) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: TextFormField(
        controller: controller,
        enabled: enabled,
        maxLines: maxLines,
        validator: validator,
        decoration: InputDecoration(
          labelText: label,
          border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
          filled: !enabled,
          fillColor: enabled ? Colors.white : const Color(0xFFF5F6F8),
        ),
      ),
    );
  }

  Widget _buildProfileSkills() {
    return FutureBuilder<List<Skill>>(
      future: _skillsFuture,
      builder: (context, snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return const Center(child: CircularProgressIndicator(color: green));
        }

        if (snapshot.hasError || !snapshot.hasData) {
          return Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('دریافت فهرست مهارت‌ها ناموفق بود.'),
              const SizedBox(height: 8),
              TextButton.icon(
                onPressed: () {
                  setState(() {
                    _skillsFuture = _authService.fetchSkills();
                  });
                },
                icon: const Icon(Icons.refresh),
                label: const Text('تلاش مجدد'),
              ),
            ],
          );
        }

        final skills = snapshot.data!;

        if (skills.isEmpty) {
          return const Text('مهارتی برای انتخاب وجود ندارد.');
        }

        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (_isEditingProfile)
              const Text(
                'حداکثر ۱۵ مهارت می‌توانید انتخاب کنید.',
                style: TextStyle(color: Colors.blueGrey, fontSize: 12),
              ),
            const SizedBox(height: 8),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: skills.map((skill) {
                final isSelected = _selectedSkills.contains(skill.skillId);

                return FilterChip(
                  label: Text(skill.skillName),
                  selected: isSelected,
                  onSelected: !_isEditingProfile
                      ? null
                      : (selected) {
                    setState(() {
                      if (selected) {
                        if (_selectedSkills.length < 15) {
                          _selectedSkills.add(skill.skillId);
                        } else {
                          ScaffoldMessenger.of(context).showSnackBar(
                            const SnackBar(
                              content: Text(
                                'حداکثر می‌توانید ۱۵ مهارت انتخاب کنید.',
                              ),
                            ),
                          );
                        }
                      } else {
                        _selectedSkills.remove(skill.skillId);
                      }
                    });
                  },
                  selectedColor: lightGreen,
                  checkmarkColor: green,
                );
              }).toList(),
            ),
          ],
        );
      },
    );
  }

  Future<void> _saveFreelancerProfile() async {
    if (!_profileFormKey.currentState!.validate()) return;

    setState(() {
      _isSavingProfile = true;
    });

    try {
      final updatedProfile = await _authService.updateProfile(
        firstName: _firstNameController.text.trim(),
        lastName: _lastNameController.text.trim(),
        email: _emailController.text.trim(),
        headline: _headlineController.text.trim(),
        bio: _bioController.text.trim(),
        skills: _selectedSkills,
      );

      if (!mounted) return;

      setState(() {
        _currentProfile = updatedProfile;
        _profileFuture = Future.value(updatedProfile);
        _profileFieldsInitialized = false;
        _isEditingProfile = false;
        _isSavingProfile = false;
      });

      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('پروفایل با موفقیت به‌روزرسانی شد.')),
      );
    } catch (e) {
      if (!mounted) return;

      setState(() {
        _isSavingProfile = false;
      });

      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('ذخیره پروفایل ناموفق بود: $e')));
    }
  }

  void _cancelProfileEditing() {
    if (_currentProfile == null) return;

    setState(() {
      _profileFieldsInitialized = false;
      _isEditingProfile = false;
      _fillProfileFields(_currentProfile!);
    });
  }

  double _calculateProfileCompletion(UserProfile profile) {
    int completed = 0;

    if (profile.firstName.trim().isNotEmpty) completed++;
    if (profile.lastName.trim().isNotEmpty) completed++;
    if (profile.email.trim().isNotEmpty) completed++;
    if (profile.headline?.trim().isNotEmpty ?? false) completed++;
    if (profile.bio?.trim().isNotEmpty ?? false) completed++;
    if (profile.skills.isNotEmpty) completed++;

    return completed / 6;
  }

  Widget _buildProfileCompletion() {
    return FutureBuilder<UserProfile>(
      future: _profileFuture,
      builder: (context, snapshot) {
        final progress = snapshot.hasData
            ? _calculateProfileCompletion(snapshot.data!)
            : 0.0;

        final percentage = (progress * 100).round();

        return Container(
          padding: const EdgeInsets.all(13),
          decoration: BoxDecoration(
            border: Border.all(color: borderColor),
            borderRadius: BorderRadius.circular(10),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  const Text(
                    'تکمیل پروفایل',
                    style: TextStyle(fontWeight: FontWeight.w600),
                  ),
                  Text(
                    snapshot.hasData ? '$percentage٪' : '...',
                    style: const TextStyle(
                      color: green,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              ClipRRect(
                borderRadius: BorderRadius.circular(10),
                child: LinearProgressIndicator(
                  value: snapshot.hasData ? progress : null,
                  minHeight: 9,
                  backgroundColor: const Color(0xFFE9EDF2),
                  valueColor: const AlwaysStoppedAnimation(green),
                ),
              ),
            ],
          ),
        );
      },
    );
  }

  Future<List<Project>> _loadAcceptedProjects() async {
    final proposals = await _projectService.fetchMyProposals();

    final acceptedProposals = proposals.where(
          (proposal) => proposal.status == 'Accepted',
    );

    final projectIds = acceptedProposals
        .map((proposal) => proposal.projectId)
        .whereType<int>()
        .toSet();

    return Future.wait(
      projectIds.map(
            (projectId) => _projectService.fetchProjectById(projectId),
      ),
    );
  }

  void _openMessages() {
    setState(() {
      selectedSection = 4;
      _acceptedProjectsFuture ??= _loadAcceptedProjects();
    });
  }

  void _refreshAcceptedProjects() {
    setState(() {
      _acceptedProjectsFuture = _loadAcceptedProjects();
    });
  }

  Widget _buildMessagesContent() {
    return FutureBuilder<List<Project>>(
      future: _acceptedProjectsFuture,
      builder: (context, snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return Container(
            padding: const EdgeInsets.all(40),
            decoration: _cardDecoration(),
            child: const Center(child: CircularProgressIndicator(color: green)),
          );
        }

        if (snapshot.hasError) {
          return Container(
            padding: const EdgeInsets.all(30),
            decoration: _cardDecoration(),
            child: Column(
              children: [
                const Text('دریافت پروژه‌ها ناموفق بود.'),
                const SizedBox(height: 12),
                ElevatedButton(
                  onPressed: _refreshAcceptedProjects,
                  child: const Text('تلاش مجدد'),
                ),
              ],
            ),
          );
        }

        final projects = snapshot.data ?? [];

        if (projects.isEmpty) {
          return Container(
            width: double.infinity,
            padding: const EdgeInsets.all(40),
            decoration: _cardDecoration(),
            child: const Column(
              children: [
                Icon(
                  Icons.chat_bubble_outline,
                  size: 65,
                  color: Colors.blueGrey,
                ),
                SizedBox(height: 16),
                Text(
                  'هنوز گفت‌وگویی ندارید.',
                  style: TextStyle(
                    fontSize: 18,
                    fontWeight: FontWeight.bold,
                    color: textColor,
                  ),
                ),
                SizedBox(height: 8),
                Text(
                  'پس از پذیرفته‌شدن پیشنهاد شما، گفت‌وگوی پروژه در این قسمت نمایش داده می‌شود.',
                  textAlign: TextAlign.center,
                  style: TextStyle(color: Colors.blueGrey),
                ),
              ],
            ),
          );
        }

        return Container(
          width: double.infinity,
          padding: const EdgeInsets.all(20),
          decoration: _cardDecoration(),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'گفت‌وگوهای من',
                style: TextStyle(
                  fontSize: 19,
                  fontWeight: FontWeight.bold,
                  color: textColor,
                ),
              ),
              const SizedBox(height: 16),
              ...projects.map(
                    (project) => Container(
                  margin: const EdgeInsets.only(bottom: 12),
                  decoration: BoxDecoration(
                    color: Colors.white,
                    border: Border.all(color: borderColor),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: ListTile(
                    contentPadding: const EdgeInsets.symmetric(
                      horizontal: 16,
                      vertical: 8,
                    ),
                    leading: const CircleAvatar(
                      backgroundColor: lightGreen,
                      child: Icon(Icons.chat_outlined, color: green),
                    ),
                    title: Text(
                      project.title,
                      style: const TextStyle(
                        fontWeight: FontWeight.bold,
                        color: textColor,
                      ),
                    ),
                    subtitle: FutureBuilder<int>(
                      future: _projectService.fetchUnreadMessageCount(
                        project.projectId,
                      ),
                      builder: (context, snapshot) {
                        final count = snapshot.data ?? 0;

                        return Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            const Flexible(
                              child: Text('گفت‌وگو و تحویل‌های پروژه'),
                            ),
                            if (count > 0) ...[
                              const SizedBox(width: 8),
                              Text(
                                '$count پیام خوانده‌نشده',
                                style: const TextStyle(
                                  color: green,
                                  fontWeight: FontWeight.bold,
                                  fontSize: 12,
                                ),
                              ),
                            ],
                          ],
                        );
                      },
                    ),
                    trailing: const Icon(
                      Icons.arrow_back_ios_new,
                      size: 17,
                      color: green,
                    ),
                    onTap: () async {
                      await Navigator.push(
                        context,
                        MaterialPageRoute(
                          builder: (_) => ProjectWorkspaceScreen(
                            project: project,
                            isFreelancer: true,
                          ),
                        ),
                      );
                      if (mounted) {
                        _refreshAcceptedProjects();
                      }
                    },
                  ),
                ),
              ),
            ],
          ),
        );
      },
    );
  }

  // Sidebar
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
          FutureBuilder<UserProfile>(
            future: _profileFuture,
            builder: (context, snapshot) {
              final name = snapshot.hasData
                  ? '${snapshot.data!.firstName} ${snapshot.data!.lastName}'
                  .trim()
                  : 'فریلنسر';

              return Text(
                name.isEmpty ? 'فریلنسر' : name,
                style: const TextStyle(
                  fontSize: 19,
                  fontWeight: FontWeight.bold,
                  color: textColor,
                ),
              );
            },
          ),
          const Divider(height: 30),

          // Profile completion
          _buildProfileCompletion(),

          const SizedBox(height: 14),

          OutlinedButton.icon(
            onPressed: _openProfile,
            icon: const Icon(Icons.edit_outlined),
            label: const Text('تکمیل پروفایل'),
            style: OutlinedButton.styleFrom(
              foregroundColor: green,
              minimumSize: const Size(double.infinity, 48),
              side: const BorderSide(color: Color(0xFFB9E5CC)),
              backgroundColor: lightGreen,
            ),
          ),

          const SizedBox(height: 22),

          _buildSidebarItem(Icons.folder_outlined, 'پروژه‌های من', 0),
          _buildSidebarItem(Icons.notifications_none, 'اطلاعیه‌ها', 1),
          _buildSidebarItem(Icons.workspaces_outline, 'پیام‌ها و فضای کاری', 2),
          _buildSidebarItem(Icons.person_outline, 'حساب', 3),
          _buildSidebarItem(Icons.settings_outlined, 'تنظیمات', 4),

          const Divider(height: 30),

          OutlinedButton.icon(
            onPressed: _openProfile,
            icon: const Icon(Icons.person_outline),
            label: const Text('پروفایل'),
            style: OutlinedButton.styleFrom(
              foregroundColor: green,
              minimumSize: const Size(double.infinity, 48),
              backgroundColor: lightGreen,
              side: BorderSide.none,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildSidebarItem(IconData icon, String title, int index) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 5),
      child: ListTile(
        leading: Icon(icon, color: const Color(0xFF505A75)),
        title: Text(
          title,
          style: const TextStyle(fontSize: 14, color: textColor),
        ),
        selected: selectedSection == (index == 2 ? 4 : index),
        selectedTileColor: lightGreen,
        onTap: () {
          if (index == 2) {
            _openMessages();
          } else if (index == 3) {
            _openProfile();
          }
        },
        dense: true,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
      ),
    );
  }

  // Shared styles
  BoxDecoration _cardDecoration() {
    return BoxDecoration(
      color: Colors.white,
      borderRadius: BorderRadius.circular(15),
      border: Border.all(color: borderColor),
    );
  }

  ButtonStyle _greenButtonStyle() {
    return ElevatedButton.styleFrom(
      backgroundColor: green,
      foregroundColor: Colors.white,
      padding: const EdgeInsets.symmetric(horizontal: 25, vertical: 15),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
    );
  }
}
