/// Shared preflight for obvious private values. This is not complete PII
/// detection; each backend must enforce its own privacy boundary.
abstract final class SensitiveInputGuard {
  static final RegExp _contact = RegExp(
    r'\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b|(?<!\d)(?:\+94|0094|0)?\s*7\d(?:[\s().-]*\d){7}(?!\d)|(?<!\d)(?:(?:\+94|0094)\s*|0)[1-9](?:[\s().-]*\d){8}(?!\d)',
    caseSensitive: false,
  );
  static final RegExp _identifier = RegExp(
    r'(?<!\d)(?:\d[\s-]?){12}(?!\d)|\b\d{9}\s*[vVxX]\b|\b[A-Z]\d{7}\b',
    caseSensitive: false,
  );
  static final RegExp _privateValue = RegExp(
    r'\b(?:password|passwd|passcode|pin|otp|cvv|secret|bearer|api[_ -]?key|access[_ -]?token|refresh[_ -]?token)\b|\b(?:bank\s+account|account\s+number|identity\s+document|medical\s+record)\b.{0,40}(?:[:=]|\b(?:is|number|says|shows|contains|reads)\b)|(?:මුරපදය|රහස්\s*අංකය|ගිණුම්\s*අංකය|கடவுச்சொல்|கணக்கு\s*எண்)\s*[:=]?\s*\S+',
    caseSensitive: false,
  );

  static bool containsSensitiveInput(String value) =>
      _contact.hasMatch(value) ||
      _identifier.hasMatch(value) ||
      _privateValue.hasMatch(value);
}
