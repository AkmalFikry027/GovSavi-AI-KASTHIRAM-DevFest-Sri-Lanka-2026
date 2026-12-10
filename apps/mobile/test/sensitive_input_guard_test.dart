import 'package:flutter_test/flutter_test.dart';
import 'package:govsavi_mobile/core/privacy/sensitive_input_guard.dart';
import 'package:govsavi_mobile/features/assistant/assistant_repository.dart';
import 'package:govsavi_mobile/features/life_navigator/life_navigator_repository.dart';

void main() {
  test('both feature preflights block obvious synthetic private values', () {
    for (final value in const [
      'birth citizen@example.invalid',
      'birth +94 77 123 4567',
      'birth phone 011 234 5678',
      'NIC 1990 1234 5678',
      'passport N1234567',
      'bank account number 123456',
      'identity document says synthetic-private-value',
      'OTP 123456',
      'password synthetic-private-value',
      'මුරපදය: synthetic-private-value',
      'கடவுச்சொல்: synthetic-private-value',
    ]) {
      expect(SensitiveInputGuard.containsSensitiveInput(value), isTrue);
      expect(AssistantInputPrivacyGuard.containsSensitiveInput(value), isTrue);
      expect(LifeNavigatorPrivacyGuard.containsSensitiveInput(value), isTrue);
    }
  });

  test('general government-service questions remain usable', () {
    for (final value in const [
      'birth certificate copy',
      'passport renewal',
      'civil service retirement pension',
      'උප්පැන්න',
      'கடவுச்சீட்டு',
    ]) {
      expect(SensitiveInputGuard.containsSensitiveInput(value), isFalse);
    }
  });
}
