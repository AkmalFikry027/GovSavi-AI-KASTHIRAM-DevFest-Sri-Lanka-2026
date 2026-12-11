import 'package:flutter_test/flutter_test.dart';
import 'package:govsavi_mobile/features/services/service_detail_screen.dart';

void main() {
  test('accepts HTTPS Sri Lankan government references only', () {
    expect(
      isOfficialGovernmentReferenceUrl('https://www.gov.lk/services'),
      isTrue,
    );
    expect(
      isOfficialGovernmentReferenceUrl('https://immigration.gov.lk/passports'),
      isTrue,
    );
    expect(isOfficialGovernmentReferenceUrl('http://gov.lk'), isFalse);
    expect(isOfficialGovernmentReferenceUrl('https://gov.lk.example.com'),
        isFalse);
    expect(
      isOfficialGovernmentReferenceUrl('https://user:pass@gov.lk'),
      isFalse,
    );
  });
}
