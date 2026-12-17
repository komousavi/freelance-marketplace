class Category {
  final int categoryId;
  final String categoryName;

  const Category({
    required this.categoryId,
    required this.categoryName,
  });

  factory Category.fromJson(Map<String, dynamic> json) {
    return Category(
      categoryId: int.tryParse(
        json['category_id']?.toString() ?? '',
      ) ??
          0,
      categoryName: json['category_name']?.toString() ?? '',
    );
  }
}