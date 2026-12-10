import 'package:flutter/foundation.dart';

/// Runtime environment configuration for the GovSavi mobile client.
class AppConfig {
  const AppConfig({
    required this.apiBaseUrl,
    required this.isDemoMode,
    this.useLiveAssistantApi = false,
    this.useLiveLifeNavigatorApi = false,
    this.useLiveJourneyPlannerApi = false,
    this.voiceInputEnabled = false,
  });

  /// Defaults to the Android emulator host loopback on Android and localhost
  /// elsewhere. Override with `--dart-define=API_BASE_URL=...` when needed.
  factory AppConfig.fromEnvironment() {
    const configuredBaseUrl = String.fromEnvironment('API_BASE_URL');
    final defaultBaseUrl =
        !kIsWeb && defaultTargetPlatform == TargetPlatform.android
            ? 'http://10.0.2.2:8000/api/v1'
            : 'http://127.0.0.1:8000/api/v1';
    final rawBaseUrl =
        configuredBaseUrl.isEmpty ? defaultBaseUrl : configuredBaseUrl;
    const demoMode = bool.fromEnvironment(
      'DEMO_MODE',
      defaultValue: true,
    );
    const liveAssistant = bool.fromEnvironment(
      'USE_LIVE_ASSISTANT_API',
      defaultValue: false,
    );
    const liveLifeNavigator = bool.fromEnvironment(
      'USE_LIVE_LIFE_NAVIGATOR_API',
      defaultValue: false,
    );
    const liveJourneyPlanner = bool.fromEnvironment(
      'USE_LIVE_JOURNEY_PLANNER_API',
      defaultValue: false,
    );
    const voiceInputEnabled = bool.fromEnvironment(
      'VOICE_INPUT_ENABLED',
      defaultValue: false,
    );
    return AppConfig(
      apiBaseUrl: rawBaseUrl.endsWith('/')
          ? rawBaseUrl.substring(0, rawBaseUrl.length - 1)
          : rawBaseUrl,
      isDemoMode: demoMode,
      useLiveAssistantApi: liveAssistant,
      useLiveLifeNavigatorApi: liveLifeNavigator,
      useLiveJourneyPlannerApi: liveJourneyPlanner,
      voiceInputEnabled: voiceInputEnabled,
    );
  }

  final String apiBaseUrl;
  final bool isDemoMode;
  final bool useLiveAssistantApi;
  final bool useLiveLifeNavigatorApi;
  final bool useLiveJourneyPlannerApi;
  final bool voiceInputEnabled;
}
