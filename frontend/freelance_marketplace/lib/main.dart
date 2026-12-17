import 'package:flutter/material.dart';
import 'package:app_links/app_links.dart';
import 'screens/projects_screen.dart';
import 'screens/reset_password_screen.dart';
import 'dart:async';
import 'app_state.dart';
import 'services/auth_service.dart';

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

  Future<void> _restoreSession() async {
    try {
      final profile = await AuthService().fetchProfile();

      appState.setUser(
        userId: profile.userId,
        username: profile.username,
        email: profile.email,
        role: profile.role,
      );
    } catch (_) {
      appState.clearUser();
    }
  }

  @override
  void initState() {
    super.initState();
    _restoreSession();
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
    final isWebResetLink = uri.path == '/reset-password';

    final isMobileResetLink =
        uri.scheme == 'freelancemarketplace' && uri.host == 'reset-password';

    if (isWebResetLink || isMobileResetLink) {
      final token = uri.queryParameters['token'];

      if (token == null || token.isEmpty) return;

      _navigatorKey.currentState?.push(
        MaterialPageRoute(
          builder: (context) => ResetPasswordScreen(token: token),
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
      home: AnimatedBuilder(
        animation: appState,
        builder: (context, child) {
          if (appState.isLoading) {
            return const Scaffold(
              body: Center(child: CircularProgressIndicator()),
            );
          }

          return const ProjectsScreen();
        },
      ),
    );
  }
}
