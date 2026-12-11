import 'package:flutter_test/flutter_test.dart';
import 'package:govsavi_mobile/app/config/app_config.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';
import 'package:govsavi_mobile/core/network/api_client.dart';
import 'package:govsavi_mobile/features/assistant/assistant_models.dart';
import 'package:govsavi_mobile/features/assistant/assistant_repository.dart';
import 'package:govsavi_mobile/features/life_navigator/life_navigator_repository.dart';
import 'package:govsavi_mobile/features/services/catalog_repository.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  SharedPreferences.setMockInitialValues({});

  const config = AppConfig(
    apiBaseUrl: 'http://127.0.0.1:8000/api/v1',
    isDemoMode: true,
  );

  test('assistant cannot present an uncited grounded answer', () {
    expect(
      () => AssistantAnswer.fromJson({
        'answer': 'Unsubstantiated guidance',
        'language': 'en',
        'status': 'grounded_answer',
        'citations': <Object?>[],
        'limitations': <String>[],
        'is_demonstration': false,
      }),
      throwsA(isA<AppException>()),
    );
  });

  test('catalogue detail must belong to the requested service', () async {
    final repository = CatalogRepository(
      GovSaviApiClient(
        config: config,
        httpClient: MockClient((_) async => http.Response(
              '{"service_id":"srv_passport_ordinary"}',
              200,
            )),
      ),
    );
    await expectLater(
      repository.getServiceDetail(serviceId: 'srv_birth_certificate_copy'),
      throwsA(isA<AppException>()),
    );
  });

  for (final body in ['{}', '[]', 'not-json']) {
    test('live repositories reject malformed success body $body', () async {
      final client = GovSaviApiClient(
        config: config,
        httpClient: MockClient((_) async => http.Response(body, 200)),
      );
      final assistant = ApiAssistantRepository(client, isAuthenticated: false);
      final navigator = ApiLifeNavigatorRepository(client);
      await expectLater(
        assistant.askQuestion(
            question: 'passport guidance', preferredLanguage: 'en'),
        throwsA(isA<AppException>()),
      );
      await expectLater(
        navigator.listEvents(lang: 'en'),
        throwsA(isA<AppException>()),
      );
      await expectLater(
        navigator.detectLifeEvents(query: 'birth certificate', lang: 'en'),
        throwsA(isA<AppException>()),
      );
    });
  }
}
