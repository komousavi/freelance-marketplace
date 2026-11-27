import 'package:flutter/material.dart';
import '../screens/login_screen.dart';
import '../screens/signup_screen.dart';

class AppHeader extends StatelessWidget {
  final bool isLoggedIn;

  const AppHeader({super.key, required this.isLoggedIn});

  static const Color primaryColor = Color(0xFF2E8B57);

  @override
  Widget build(BuildContext context) {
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

            // Navigation links
            _buildNavItem('کارفرما هستم', Icons.work_outline),
            _buildNavItem('فریلنسر هستم', Icons.desktop_windows_outlined),
            _buildNavItem('راهنما', Icons.help_outline),

            const Spacer(),

            // Search
            IconButton(onPressed: () {}, icon: const Icon(Icons.search)),

            const SizedBox(width: 20),

            // User section
            if (isLoggedIn) ...[
              const CircleAvatar(
                radius: 17,
                child: Icon(Icons.person, size: 20),
              ),
              const SizedBox(width: 16),
              IconButton(
                onPressed: () {},
                icon: const Icon(Icons.chat_bubble_outline),
              ),
              IconButton(
                onPressed: () {},
                icon: const Icon(Icons.notifications_none),
              ),
            ] else ...[
              TextButton(onPressed: () {}, child: const Text('درخواست مشاوره')),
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
              onPressed: () {},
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
  }

  Widget _buildNavItem(String title, IconData icon) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 10),
      child: TextButton.icon(
        onPressed: () {},
        icon: Icon(icon, size: 18, color: Colors.black54),
        label: Text(
          title,
          style: const TextStyle(color: Colors.black87, fontSize: 13),
        ),
      ),
    );
  }
}
