class Message {
  final int messageId;
  final int projectId;
  final int senderUserId;
  final String senderUsername;
  final String messageText;
  final String sentAt;
  final String? readAt;

  const Message({
    required this.messageId,
    required this.projectId,
    required this.senderUserId,
    required this.senderUsername,
    required this.messageText,
    required this.sentAt,
    this.readAt,
  });

  factory Message.fromJson(Map<String, dynamic> json) {
    return Message(
      messageId: int.tryParse(
        json['message_id']?.toString() ?? '',
      ) ??
          0,
      projectId: int.tryParse(
        json['project_id']?.toString() ?? '',
      ) ??
          0,
      senderUserId: int.tryParse(
        json['sender_user_id']?.toString() ?? '',
      ) ??
          0,
      senderUsername:
      json['sender_username']?.toString() ?? '',
      messageText: json['message_text']?.toString() ?? '',
      sentAt: json['sent_at']?.toString() ?? '',
      readAt: json['read_at']?.toString(),
    );
  }
}