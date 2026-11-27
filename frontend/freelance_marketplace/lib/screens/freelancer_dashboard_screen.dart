import 'package:flutter/material.dart';
import '../widgets/app_header.dart';

class FreelancerDashboardScreen extends StatefulWidget {
  const FreelancerDashboardScreen({super.key});

  @override
  State<FreelancerDashboardScreen> createState() =>
      _FreelancerDashboardScreenState();
}

class _FreelancerDashboardScreenState extends State<FreelancerDashboardScreen> {
  static const Color green = Color(0xFF00834B);
  static const Color lightGreen = Color(0xFFEAF7F0);
  static const Color borderColor = Color(0xFFE2E6ED);
  static const Color textColor = Color(0xFF17213D);

  int selectedSection = 0;
  int selectedProposalFilter = 0;

  final List<String> sections = ['پروژه‌های من', 'پیشنهادات', 'محصولات'];

  final List<Map<String, dynamic>> proposals = [
    {
      'title': 'توسعه وبسایت شرکتی',
      'amount': '۵,۰۰۰,۰۰۰',
      'days': '۵ روز',
      'status': 'در انتظار بررسی',
      'active': true,
    },
    {
      'title': 'طراحی رابط کاربری اپلیکیشن موبایل',
      'amount': '۸,۰۰۰,۰۰۰',
      'days': '۱۲ روز',
      'status': 'پذیرفته‌شده',
      'active': true,
    },
    {
      'title': 'طراحی لوگوی برند',
      'amount': '۳,۰۰۰,۰۰۰',
      'days': '۷ روز',
      'status': 'ردشده',
      'active': false,
    },
  ];

  @override
  Widget build(BuildContext context) {
    return Directionality(
      textDirection: TextDirection.rtl,
      child: Scaffold(
        backgroundColor: const Color(0xFFF8F9FC),
        body: Column(
          children: [
            const AppHeader(isLoggedIn: true),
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
                                  Expanded(child: _buildMainContent()),
                                  const SizedBox(width: 24),
                                  SizedBox(width: 260, child: _buildSidebar()),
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

    final filteredProposals = proposals.where((proposal) {
      if (selectedProposalFilter == 1) {
        return proposal['active'] == true;
      }
      if (selectedProposalFilter == 2) {
        return proposal['active'] == false;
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
          if (filteredProposals.isEmpty)
            const Padding(
              padding: EdgeInsets.all(30),
              child: Center(child: Text('پیشنهادی در این بخش وجود ندارد.')),
            )
          else
            ...filteredProposals.map(_buildProposalItem),
        ],
      ),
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

  Widget _buildProposalItem(Map<String, dynamic> proposal) {
    Color statusColor;

    switch (proposal['status']) {
      case 'پذیرفته‌شده':
        statusColor = green;
        break;
      case 'ردشده':
        statusColor = Colors.red;
        break;
      default:
        statusColor = Colors.orange;
    }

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
              proposal['title'],
              style: const TextStyle(
                fontWeight: FontWeight.bold,
                color: textColor,
              ),
            ),
          ),
          Text('${proposal['amount']} تومان'),
          Text(proposal['days']),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 13, vertical: 8),
            decoration: BoxDecoration(
              color: statusColor.withValues(alpha: 0.1),
              borderRadius: BorderRadius.circular(20),
            ),
            child: Text(
              proposal['status'],
              style: TextStyle(
                color: statusColor,
                fontSize: 12,
                fontWeight: FontWeight.bold,
              ),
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
          const Text(
            'نام کاربری',
            style: TextStyle(
              fontSize: 19,
              fontWeight: FontWeight.bold,
              color: textColor,
            ),
          ),
          const Divider(height: 30),

          // Profile completion
          Container(
            padding: const EdgeInsets.all(13),
            decoration: BoxDecoration(
              border: Border.all(color: borderColor),
              borderRadius: BorderRadius.circular(10),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      'تکمیل پروفایل',
                      style: TextStyle(fontWeight: FontWeight.w600),
                    ),
                    Text(
                      '۷۵٪',
                      style: TextStyle(
                        color: green,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 10),
                ClipRRect(
                  borderRadius: BorderRadius.circular(10),
                  child: const LinearProgressIndicator(
                    value: 0.75,
                    minHeight: 9,
                    backgroundColor: Color(0xFFE9EDF2),
                    valueColor: AlwaysStoppedAnimation(green),
                  ),
                ),
              ],
            ),
          ),

          const SizedBox(height: 14),

          OutlinedButton.icon(
            onPressed: () {},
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
          _buildSidebarItem(Icons.mail_outline, 'پیام‌ها', 2),
          _buildSidebarItem(Icons.person_outline, 'حساب', 3),
          _buildSidebarItem(Icons.settings_outlined, 'تنظیمات', 4),

          const Divider(height: 30),

          OutlinedButton.icon(
            onPressed: () {},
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
        onTap: () {},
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
