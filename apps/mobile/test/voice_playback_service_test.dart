import 'package:flutter_test/flutter_test.dart';
import 'package:govsavi_mobile/features/voice/voice_playback_service.dart';

void main() {
  test('selects a matching offline voice for speech playback', () async {
    final engine = _FakeSpeechEngine([
      const DeviceSpeechVoice(
        name: 'English network voice',
        locale: 'en-US',
        networkRequired: true,
      ),
      const DeviceSpeechVoice(
        name: 'Tamil offline voice',
        locale: 'ta-IN',
        networkRequired: false,
      ),
    ]);
    final service = LocalVoicePlaybackService(engine);

    await service.speak(text: 'வணக்கம்', language: 'ta');

    expect(engine.selectedVoice?.name, 'Tamil offline voice');
    expect(engine.spokenText, 'வணக்கம்');
    expect(engine.speechRate, 0.45);
  });

  test('does not fall back to another language or network voice', () async {
    final engine = _FakeSpeechEngine([
      const DeviceSpeechVoice(
        name: 'English network voice',
        locale: 'en-US',
        networkRequired: true,
      ),
    ]);
    final service = LocalVoicePlaybackService(engine);

    await expectLater(
      service.speak(text: 'வணக்கம்', language: 'ta'),
      throwsA(isA<VoicePlaybackUnavailableException>()),
    );
    expect(engine.spokenText, isNull);
  });
}

class _FakeSpeechEngine implements SpeechEngine {
  _FakeSpeechEngine(this.voices);

  final List<DeviceSpeechVoice> voices;
  DeviceSpeechVoice? selectedVoice;
  double? speechRate;
  String? spokenText;

  @override
  Future<void> awaitSpeakCompletion() async {}

  @override
  Future<List<DeviceSpeechVoice>> availableVoices() async => voices;

  @override
  Future<void> setSpeechRate(double rate) async {
    speechRate = rate;
  }

  @override
  Future<void> setVoice(DeviceSpeechVoice voice) async {
    selectedVoice = voice;
  }

  @override
  Future<void> speak(String text) async {
    spokenText = text;
  }

  @override
  Future<void> stop() async {}
}
