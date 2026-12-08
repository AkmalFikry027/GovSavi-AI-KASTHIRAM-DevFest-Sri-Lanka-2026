/// Runtime environment configuration for the GovSavi mobile client.
class AppConfig {
  const AppConfig({
    required this.apiBaseUrl,
    required this.isDemoMode,
  });

  /// Defaults to the Android emulator host loopback for local FastAPI testing.
  /// Override with `--dart-define=API_BASE_URL=http://127.0.0.1:8000/api/v1`
  /// when running on desktop/web or a physical device with `adb reverse`.
  factory AppConfig.fromEnvironment() {
    const rawBaseUrl = String.fromEnvironment(
      'API_BASE_URL',
      defaultValue: 'http://10.0.2.2:8000/api/v1',
    );
    const demoMode = bool.fromEnvironment(
      'DEMO_MODE',
      defaultValue: true,
    );
    return AppConfig(
      apiBaseUrl: rawBaseUrl.endsWith('/')
          ? rawBaseUrl.substring(0, rawBaseUrl.length - 1)
          : rawBaseUrl,
      isDemoMode: demoMode,
    );
  }

  final String apiBaseUrl;
  final bool isDemoMode;
}
