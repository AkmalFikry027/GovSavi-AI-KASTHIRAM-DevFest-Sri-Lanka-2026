import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:govsavi_mobile/app/config/app_config.dart';
import 'package:govsavi_mobile/core/network/api_client.dart';
import 'package:govsavi_mobile/features/authentication/auth_state.dart';

final appConfigProvider = Provider<AppConfig>((ref) {
  return AppConfig.fromEnvironment();
});

final apiClientProvider = Provider<GovSaviApiClient>((ref) {
  final config = ref.watch(appConfigProvider);
  return GovSaviApiClient(
    config: config,
    readToken: () async => ref.read(authSessionProvider).idToken,
  );
});

final backendHealthProvider = FutureProvider<HealthStatus>((ref) async {
  final client = ref.watch(apiClientProvider);
  return client.getHealth();
});
