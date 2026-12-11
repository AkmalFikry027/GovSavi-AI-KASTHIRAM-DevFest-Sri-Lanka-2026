import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:govsavi_mobile/app/config/app_config.dart';
import 'package:govsavi_mobile/core/network/api_client.dart';
import 'package:govsavi_mobile/features/authentication/auth_state.dart';
import 'package:govsavi_mobile/features/authentication/firebase_auth_gateway.dart';
import 'package:govsavi_mobile/features/profile/account_models.dart';
import 'package:govsavi_mobile/features/profile/account_repository.dart';

final appConfigProvider = Provider<AppConfig>((ref) {
  return AppConfig.fromEnvironment();
});

final apiClientProvider = Provider<GovSaviApiClient>((ref) {
  final config = ref.watch(appConfigProvider);
  final client = GovSaviApiClient(
    config: config,
    readToken: () => ref.read(authRepositoryProvider).readIdToken(),
    onUnauthorized: () =>
        ref.read(authSessionProvider.notifier).expireSession(),
  );
  ref.onDispose(client.close);
  return client;
});

final backendHealthProvider = FutureProvider<HealthStatus>((ref) async {
  final client = ref.watch(apiClientProvider);
  return client.getHealth();
});

final connectivityStatusProvider = StreamProvider<bool>((ref) async* {
  final connectivity = Connectivity();
  bool isConnected(List<ConnectivityResult> results) =>
      results.any((result) => result != ConnectivityResult.none);

  yield isConnected(await connectivity.checkConnectivity());
  await for (final results in connectivity.onConnectivityChanged) {
    yield isConnected(results);
  }
});

final citizenAccountProvider = FutureProvider<CitizenAccountModel>((ref) {
  return ref.watch(accountRepositoryProvider).getOwnAccount();
});
