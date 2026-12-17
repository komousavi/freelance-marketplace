import 'package:flutter/foundation.dart';

class AppState extends ChangeNotifier {
  bool _isLoggedIn = false;
  bool _isLoading = true;

  int? _currentUserId;
  String? _currentUsername;
  String? _currentEmail;
  String? _currentRole;

  bool get isLoggedIn => _isLoggedIn;
  bool get isLoading => _isLoading;

  int? get currentUserId => _currentUserId;
  String? get currentUsername => _currentUsername;
  String? get currentEmail => _currentEmail;
  String? get currentRole => _currentRole;

  // ثبت اطلاعات کاربر پس از ورود موفق
  void setUser({
    required int userId,
    required String username,
    required String email,
    required String role,
  }) {
    _isLoggedIn = true;
    _isLoading = false;

    _currentUserId = userId;
    _currentUsername = username;
    _currentEmail = email;
    _currentRole = role;

    notifyListeners();
  }

  // پایان بررسی وضعیت نشست
  void finishLoading() {
    _isLoading = false;
    notifyListeners();
  }

  // پاک کردن اطلاعات کاربر
  void clearUser() {
    _isLoggedIn = false;
    _isLoading = false;

    _currentUserId = null;
    _currentUsername = null;
    _currentEmail = null;
    _currentRole = null;

    notifyListeners();
  }
}

final AppState appState = AppState();