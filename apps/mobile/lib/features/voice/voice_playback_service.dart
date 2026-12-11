import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_tts/flutter_tts.dart';

@immutable
class DeviceSpeechVoice {
  const DeviceSpeechVoice({
    required this.name,
    required this.locale,
    required this.networkRequired,
  });

  final String name;
  final String locale;
  final bool networkRequired;

  String get languageCode =>
      locale.replaceAll('_', '-').split('-').first.toLowerCase();
}

abstract interface class SpeechEngine {
  Future<List<DeviceSpeechVoice>> availableVoices();
  Future<void> setVoice(DeviceSpeechVoice voice);
  Future<void> setSpeechRate(double rate);
  Future<void> awaitSpeakCompletion();
  Future<void> speak(String text);
  Future<void> stop();
}

class FlutterTtsSpeechEngine implements SpeechEngine {
  FlutterTtsSpeechEngine([FlutterTts? tts]) : _tts = tts ?? FlutterTts();

  final FlutterTts _tts;

  @override
  Future<List<DeviceSpeechVoice>> availableVoices() async {
    final rawVoices = await _tts.getVoices;
    if (rawVoices is! List) return const [];

    final voices = <DeviceSpeechVoice>[];
    for (final rawVoice in rawVoices) {
      if (rawVoice is! Map<Object?, Object?>) continue;
      final name = rawVoice['name'];
      final locale = rawVoice['locale'];
      if (name is! String || locale is! String) continue;
      voices.add(DeviceSpeechVoice(
        name: name,
        locale: locale,
        networkRequired: rawVoice['network_required'] == true,
      ));
    }
    return voices;
  }

  @override
  Future<void> setVoice(DeviceSpeechVoice voice) async {
    await _tts.setVoice({'name': voice.name, 'locale': voice.locale});
  }

  @override
  Future<void> setSpeechRate(double rate) async {
    await _tts.setSpeechRate(rate);
  }

  @override
  Future<void> awaitSpeakCompletion() async {
    await _tts.awaitSpeakCompletion(true);
  }

  @override
  Future<void> speak(String text) async {
    final result = await _tts.speak(text);
    if (result != 1) {
      throw StateError('The device speech engine could not start playback.');
    }
  }

  @override
  Future<void> stop() async {
    await _tts.stop();
  }
}

class LocalVoicePlaybackService {
  const LocalVoicePlaybackService(this._engine);

  final SpeechEngine _engine;

  Future<void> speak({
    required String text,
    required String language,
  }) async {
    final normalizedLanguage = language.toLowerCase().split('-').first;
    if (!const {'en', 'si', 'ta'}.contains(normalizedLanguage)) {
      throw const VoicePlaybackUnavailableException();
    }
    final voices = await _engine.availableVoices();
    DeviceSpeechVoice? selectedVoice;
    for (final voice in voices) {
      if (!voice.networkRequired && voice.languageCode == normalizedLanguage) {
        selectedVoice = voice;
        break;
      }
    }
    if (selectedVoice == null) {
      throw const VoicePlaybackUnavailableException();
    }

    await _engine.setVoice(selectedVoice);
    await _engine.setSpeechRate(0.45);
    await _engine.awaitSpeakCompletion();
    await _engine.speak(text);
  }

  Future<void> stop() => _engine.stop();
}

class VoicePlaybackUnavailableException implements Exception {
  const VoicePlaybackUnavailableException();
}

final voicePlaybackServiceProvider = Provider<LocalVoicePlaybackService>(
  (ref) => LocalVoicePlaybackService(FlutterTtsSpeechEngine()),
);
