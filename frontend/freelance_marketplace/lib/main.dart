import 'package:flutter/material.dart';
import 'package:app_links/app_links.dart';
import 'package:freelance_marketplace/screens/project_details_screen.dart';
import 'package:freelance_marketplace/screens/review_project_screen.dart';
import 'screens/login_screen.dart';
import 'screens/projects_screen.dart';
import 'screens/create_project_screen.dart';
import 'screens/freelancer_dashboard_screen.dart';
import 'screens/reset_password_screen.dart';
import 'dart:async';

void main() {
  runApp(const MyApp());
}

class MyApp extends StatefulWidget {
  const MyApp({super.key});

  @override
  State<MyApp> createState() => _MyAppState();
}

class _MyAppState extends State<MyApp> {
  final AppLinks _appLinks = AppLinks();

  final GlobalKey<NavigatorState> _navigatorKey = GlobalKey<NavigatorState>();
  StreamSubscription<Uri>? _linkSubscription;

  @override
  void initState() {
    super.initState();
    _initDeepLinks();
  }

  Future<void> _initDeepLinks() async {
    _linkSubscription = _appLinks.uriLinkStream.listen(_handleDeepLink);

    final initialUri = await _appLinks.getInitialLink();

    if (initialUri != null) {
      _handleDeepLink(initialUri);
    }
  }

  void _handleDeepLink(Uri uri) {
    final isWebResetLink =
        uri.path == '/reset-password';

    final isMobileResetLink =
        uri.scheme == 'freelancemarketplace' &&
            uri.host == 'reset-password';

    if (isWebResetLink || isMobileResetLink) {
      final token = uri.queryParameters['token'];

      if (token == null || token.isEmpty) return;

      _navigatorKey.currentState?.push(
        MaterialPageRoute(
          builder: (context) => ResetPasswordScreen(
            token: token,
          ),
        ),
      );
    }
  }

  @override
  void dispose() {
    _linkSubscription?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      navigatorKey: _navigatorKey,
      title: 'Freelance Marketplace',
      theme: ThemeData(fontFamily: 'DigiHamishe'),
      home: const ProjectsScreen(),
      //home: const FreelancerDashboardScreen(),
     // home: const CreateProjectScreen(),
    );
  }
}
