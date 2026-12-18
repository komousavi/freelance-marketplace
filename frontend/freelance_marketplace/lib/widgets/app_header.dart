import 'package:flutter/material.dart';
import '../screens/login_screen.dart';
import '../screens/signup_screen.dart';
import '../app_state.dart';
import '../services/auth_service.dart';
import '../screens/projects_screen.dart';
import '../screens/employer_dashboard_screen.dart';
import '../screens/freelancer_dashboard_screen.dart';
import '../screens/create_project_screen.dart';
import 'notifications_button.dart';

class AppHeader extends StatelessWidget {
  const AppHeader({super.key});

  static const Color primaryColor = Color(0xFF2E8B57);

  Future<void> _logout(BuildContext context) async {
    try {
      final result = await AuthService().logout();

      if (result['statusCode'] == 200) {
        appState.clearUser();

        if (!context.mounted) return;

        Navigator.pushAndRemoveUntil(
          context,
          MaterialPageRoute(builder: (context) => const ProjectsScreen()),
              (route) => false,
        );
      } else {
        throw Exception('خروج از حساب ناموفق بود.');
      }
    } catch (e) {
      if (!context.mounted) return;

      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('خطا در خروج از حساب: $e')));
    }
  }

  Future<void> _openRoleSection(
      BuildContext context, {
        required String role,
        required String roleTitle,
      }) async {
    if (appState.isLoggedIn && appState.currentRole == role) {
      if (role == 'client') {
        Navigator.push(
          context,
          MaterialPageRoute(builder: (_) => const EmployerDashboardScreen()),
        );
      } else {
        Navigator.push(
          context,
          MaterialPageRoute(builder: (_) => const FreelancerDashboardScreen()),
        );
      }
      return;
    }

    final shouldLogin = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: Text('ورود به حساب $roleTitle'),
        content: Text(
          'برای ورود به بخش $roleTitle باید با حساب $roleTitle وارد شوید. '
              'آیا می‌خواهید از حساب فعلی خارج شوید و به صفحه ورود بروید؟',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext, false),
            child: const Text('انصراف'),
          ),
          ElevatedButton(
            onPressed: () => Navigator.pop(dialogContext, true),
            child: const Text('ورود به حساب'),
          ),
        ],
      ),
    );

    if (shouldLogin != true || !context.mounted) return;

    if (appState.isLoggedIn) {
      try {
        final result = await AuthService().logout();

        if (result['statusCode'] != 200) {
          throw Exception('خروج از حساب ناموفق بود.');
        }

        appState.clearUser();
      } catch (e) {
        if (context.mounted) {
          ScaffoldMessenger.of(
            context,
          ).showSnackBar(SnackBar(content: Text('خطا در خروج از حساب: $e')));
        }
        return;
      }
    }

    if (!context.mounted) return;

    Navigator.push(
      context,
      MaterialPageRoute(builder: (_) => const LoginScreen()),
    );
  }

  void _openConversations(BuildContext context) {
    if (!appState.isLoggedIn) return;

    if (appState.currentRole == 'client') {
      Navigator.push(
        context,
        MaterialPageRoute(
          builder: (_) => const EmployerDashboardScreen(initialSection: 3),
        ),
      );
    } else if (appState.currentRole == 'freelancer') {
      Navigator.push(
        context,
        MaterialPageRoute(
          builder: (_) => const FreelancerDashboardScreen(initialSection: 4),
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: appState,
      builder: (context, _) {
        final isLoggedIn = appState.isLoggedIn;
        return Directionality(
          textDirection: TextDirection.rtl,
          child: Container(
            height: 72,
            padding: const EdgeInsets.symmetric(horizontal: 40),
            decoration: BoxDecoration(
              color: Colors.white,
              border: Border(bottom: BorderSide(color: Colors.grey.shade200)),
            ),
            child: Row(
              children: [
                // Logo
                const Text(
                  'فریلنس مارکت',
                  style: TextStyle(
                    fontSize: 22,
                    fontWeight: FontWeight.bold,
                    color: primaryColor,
                  ),
                ),

                const SizedBox(width: 40),

                // Home
                TextButton.icon(
                  onPressed: () {
                    Navigator.pushAndRemoveUntil(
                      context,
                      MaterialPageRoute(
                        builder: (_) => const ProjectsScreen(),
                      ),
                          (route) => false,
                    );
                  },
                  icon: const Icon(
                    Icons.home_outlined,
                    size: 18,
                    color: Colors.black54,
                  ),
                  label: const Text(
                    'خانه',
                    style: TextStyle(color: Colors.black87, fontSize: 13),
                  ),
                ),

                // Navigation links
                _buildNavItem(
                  context,
                  'کارفرما هستم',
                  Icons.work_outline,
                  role: 'client',
                  roleTitle: 'کارفرما',
                ),
                _buildNavItem(
                  context,
                  'فریلنسر هستم',
                  Icons.desktop_windows_outlined,
                  role: 'freelancer',
                  roleTitle: 'فریلنسر',
                ),

                const Spacer(),

                // Search
                IconButton(
                  onPressed: () {
                    Navigator.push(
                      context,
                      MaterialPageRoute(builder: (_) => const ProjectsScreen()),
                    );
                  },
                  icon: const Icon(Icons.search),
                ),

                const SizedBox(width: 20),

                // User section
                if (isLoggedIn) ...[
                  PopupMenuButton<String>(
                    tooltip: 'حساب کاربری',
                    onSelected: (value) {
                      if (value == 'logout') {
                        _logout(context);
                      } else if (value == 'profile') {
                        if (appState.currentRole == 'client') {
                          Navigator.push(
                            context,
                            MaterialPageRoute(
                              builder: (_) => const EmployerDashboardScreen(
                                initialSection: 5,
                              ),
                            ),
                          );
                        } else if (appState.currentRole == 'freelancer') {
                          Navigator.push(
                            context,
                            MaterialPageRoute(
                              builder: (_) => const FreelancerDashboardScreen(
                                initialSection: 3,
                              ),
                            ),
                          );
                        }
                      }
                    },
                    itemBuilder: (context) => [
                      const PopupMenuItem<String>(
                        value: 'profile',
                        child: Row(
                          children: [
                            Icon(Icons.person_outline, size: 18),
                            SizedBox(width: 8),
                            Text('پروفایل'),
                          ],
                        ),
                      ),
                      const PopupMenuItem<String>(
                        value: 'logout',
                        child: Row(
                          children: [
                            Icon(Icons.logout, size: 18),
                            SizedBox(width: 8),
                            Text('خروج از حساب'),
                          ],
                        ),
                      ),
                    ],
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const CircleAvatar(
                          radius: 17,
                          child: Icon(Icons.person, size: 20),
                        ),
                        const SizedBox(width: 8),
                        Column(
                          mainAxisAlignment: MainAxisAlignment.center,
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              appState.currentUsername ?? 'کاربر',
                              style: const TextStyle(
                                fontSize: 13,
                                fontWeight: FontWeight.bold,
                              ),
                            ),
                            Text(
                              appState.currentRole == 'client'
                                  ? 'کارفرما'
                                  : appState.currentRole == 'freelancer'
                                  ? 'فریلنسر'
                                  : '',
                              style: const TextStyle(
                                fontSize: 11,
                                color: Colors.grey,
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(width: 4),
                        const Icon(Icons.keyboard_arrow_down),
                      ],
                    ),
                  ),
                  const SizedBox(width: 16),
                  IconButton(
                    onPressed: () => _openConversations(context),
                    icon: const Icon(Icons.chat_bubble_outline),
                  ),
                  const NotificationsButton(),
                ] else ...[
                  TextButton(
                    onPressed: () {
                      Navigator.push(
                        context,
                        MaterialPageRoute(
                          builder: (context) => const SignupScreen(),
                        ),
                      );
                    },
                    child: const Text('ثبت‌نام'),
                  ),
                  TextButton(
                    onPressed: () {
                      Navigator.push(
                        context,
                        MaterialPageRoute(
                          builder: (context) => const LoginScreen(),
                        ),
                      );
                    },
                    child: const Text('ورود'),
                  ),
                ],

                const SizedBox(width: 16),

                // Create project button
                ElevatedButton(
                  onPressed: () {
                    if (appState.isLoggedIn &&
                        appState.currentRole == 'client') {
                      Navigator.push(
                        context,
                        MaterialPageRoute(
                          builder: (_) => const CreateProjectScreen(),
                        ),
                      );
                    } else {
                      _openRoleSection(
                        context,
                        role: 'client',
                        roleTitle: 'کارفرما',
                      );
                    }
                  },
                  style: ElevatedButton.styleFrom(
                    backgroundColor: primaryColor,
                    foregroundColor: Colors.white,
                    elevation: 0,
                    padding: const EdgeInsets.symmetric(
                      horizontal: 18,
                      vertical: 14,
                    ),
                  ),
                  child: const Text('ثبت سریع پروژه'),
                ),
              ],
            ),
          ),
        );
      },
    );
  }

  Widget _buildNavItem(
      BuildContext context,
      String title,
      IconData icon, {
        String? role,
        String? roleTitle,
      }) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 10),
      child: TextButton.icon(
        onPressed: () {
          if (role != null && roleTitle != null) {
            _openRoleSection(context, role: role, roleTitle: roleTitle);
          }
        },
        icon: Icon(icon, size: 18, color: Colors.black54),
        label: Text(
          title,
          style: const TextStyle(color: Colors.black87, fontSize: 13),
        ),
      ),
    );
  }
}
