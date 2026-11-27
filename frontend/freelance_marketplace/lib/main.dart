import 'package:flutter/material.dart';
import 'screens/login_screen.dart';
import 'screens/projects_screen.dart';
import 'screens/create_project_screen.dart';
import 'screens/freelancer_dashboard_screen.dart';

void main() {
  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  // This widget is the root of your application.
  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Freelance Marketplace',
      theme: ThemeData(fontFamily: 'DigiHamishe'),
      home:  const LoginScreen(),
      //home:  const ProjectsScreen(),
      //home:  const CreateProjectScreen(),
      //home: const FreelancerDashboardScreen(),
    );
  }
}
