import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:govsavi_mobile/features/accessibility/accessibility_settings.dart';
import 'package:govsavi_mobile/features/authentication/auth_state.dart';
import 'package:govsavi_mobile/features/authentication/firebase_auth_gateway.dart';
import 'package:govsavi_mobile/features/voice/voice_playback_service.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';
import 'package:govsavi_mobile/shared/providers/app_providers.dart';
import 'package:http/http.dart' as http;
import 'package:path_provider/path_provider.dart';
import 'package:record/record.dart';

/// Voice requires server-side authentication, consent, and deployment guards.
class VoiceAssistantScreen extends ConsumerStatefulWidget {
  const VoiceAssistantScreen({super.key});

  @override
  ConsumerState<VoiceAssistantScreen> createState() =>
      _VoiceAssistantScreenState();
}

class _VoiceAssistantScreenState extends ConsumerState<VoiceAssistantScreen> {
  final AudioRecorder _recorder = AudioRecorder();
  final http.Client _uploadClient = http.Client();
  final TextEditingController _transcript = TextEditingController();
  Timer? _timer;
  bool _consent = false;
  bool _recording = false;
  bool _busy = false;
  bool _speaking = false;
  String? _filePath;
  String? _error;
  String? _playbackError;
  String? _answer;
  List<String> _sources = const [];

  String _label(String en, String si, String ta) {
    return switch (ref.watch(accessibilitySettingsProvider).language.code) {
      'si' => si,
      'ta' => ta,
      _ => en,
    };
  }

  @override
  void dispose() {
    _timer?.cancel();
    _uploadClient.close();
    final path = _filePath;
    _filePath = null;
    unawaited(_finishRecorder(path));
    _transcript.dispose();
    super.dispose();
  }

  Future<void> _removeFile(String? path) async {
    if (path == null) return;
    try {
      await File(path).delete();
    } on FileSystemException {
      // The recorder or another cleanup may already have removed the file.
    }
  }

  Future<void> _finishRecorder(String? path) async {
    try {
      final stoppedPath = await _recorder.stop();
      await _removeFile(path);
      if (stoppedPath != path) await _removeFile(stoppedPath);
    } catch (_) {
      await _removeFile(path);
    } finally {
      try {
        await _recorder.dispose();
      } catch (_) {
        // Navigation should not surface a recorder disposal error.
      }
    }
  }

  Future<void> _deleteRecording() async {
    final path = _filePath;
    _filePath = null;
    await _removeFile(path);
  }

  Future<void> _start() async {
    if (!_consent || _busy || _recording) return;
    if (!ref.read(appConfigProvider).voiceInputEnabled) return;
    if (!ref.read(authSessionProvider).isAuthenticated) {
      setState(() => _error = 'Sign in before using voice assistance.');
      return;
    }
    if (!await _recorder.hasPermission()) {
      if (!mounted) return;
      setState(() => _error = 'Microphone permission is required.');
      return;
    }
    await _deleteRecording();
    _transcript.clear();
    final dir = await getTemporaryDirectory();
    final path =
        '${dir.path}/govsavi-voice-${DateTime.now().microsecondsSinceEpoch}.wav';
    try {
      await _recorder.start(
        const RecordConfig(
          encoder: AudioEncoder.wav,
          sampleRate: 16000,
          numChannels: 1,
        ),
        path: path,
      );
      if (!mounted) {
        await _recorder.stop();
        await _removeFile(path);
        return;
      }
      setState(() {
        _filePath = path;
        _recording = true;
        _error = null;
        _answer = null;
        _sources = const [];
      });
      _timer = Timer(const Duration(seconds: 30), _stopAndTranscribe);
    } catch (_) {
      await _removeFile(path);
      if (mounted) {
        setState(() => _error = 'Could not start recording. Please try again.');
      }
    }
  }

  Future<void> _stopAndTranscribe() async {
    if (!_recording || _busy) return;
    _timer?.cancel();
    setState(() {
      _recording = false;
      _busy = true;
    });
    try {
      final path = await _recorder.stop();
      if (path == null) throw StateError('no recording');
      final file = File(path);
      if (await file.length() > 5 * 1024 * 1024) throw StateError('too large');
      final token = await ref.read(authRepositoryProvider).readIdToken();
      if (token == null || token.isEmpty) throw StateError('sign in');
      final config = ref.read(appConfigProvider);
      final language = ref.read(accessibilitySettingsProvider).language.code;
      final request = http.MultipartRequest(
        'POST',
        Uri.parse('${config.apiBaseUrl}/voice/transcriptions'),
      )
        ..headers['Authorization'] = 'Bearer $token'
        ..fields['consent_to_google_processing'] = 'true'
        ..fields['language'] = language
        ..files.add(
          await http.MultipartFile.fromPath(
            'file',
            path,
            filename: 'recording.wav',
          ),
        );
      final streamed = await _uploadClient
          .send(request)
          .timeout(const Duration(seconds: 60));
      final response = await http.Response.fromStream(streamed);
      if (response.statusCode != 200) throw StateError('transcription failed');
      final decoded = _decode(response.body);
      final text = decoded['transcript'];
      if (text is! String || text.trim().isEmpty) {
        throw StateError('empty transcript');
      }
      if (!mounted) return;
      setState(() {
        _transcript.text = text;
        _error = null;
      });
    } catch (_) {
      if (mounted) {
        setState(
          () =>
              _error = 'Transcription failed. Try again or type your question.',
        );
      }
    } finally {
      await _deleteRecording();
      if (mounted) {
        setState(() {
          _busy = false;
          _consent = false;
        });
      }
    }
  }

  Map<String, dynamic> _decode(String body) {
    return (jsonDecode(body) as Map<String, dynamic>);
  }

  Future<void> _playAnswer() async {
    final answer = _answer;
    if (answer == null || answer.trim().isEmpty || _speaking) return;
    setState(() {
      _speaking = true;
      _playbackError = null;
    });
    final l10n = AppLocalizations.of(context);
    try {
      await ref.read(voicePlaybackServiceProvider).speak(
            text: answer,
            language: ref.read(accessibilitySettingsProvider).language.code,
          );
    } on VoicePlaybackUnavailableException {
      if (mounted) {
        setState(() => _playbackError = l10n.voicePlaybackUnavailable);
      }
    } on Exception {
      if (mounted) setState(() => _playbackError = l10n.applicationError);
    } finally {
      if (mounted) setState(() => _speaking = false);
    }
  }

  Future<void> _stopAnswer() async {
    try {
      await ref.read(voicePlaybackServiceProvider).stop();
    } on Exception {
      if (mounted) {
        setState(() =>
            _playbackError = AppLocalizations.of(context).applicationError);
      }
    } finally {
      if (mounted) setState(() => _speaking = false);
    }
  }

  Future<void> _confirm() async {
    final question = _transcript.text.trim();
    if (question.isEmpty || _busy) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final language = ref.read(accessibilitySettingsProvider).language.code;
      final result = await ref.read(apiClientProvider).postJson(
            '/assistant/answers',
            body: {'question': question, 'preferred_language': language},
            authenticated: true,
          );
      if (!mounted) return;
      final citations = result['citations'];
      setState(() {
        _answer = result['answer'] as String? ?? '';
        _playbackError = null;
        _sources = citations is List
            ? citations
                .whereType<Map<String, dynamic>>()
                .map(
                  (c) => '${c['source_title'] ?? ''}: ${c['source_url'] ?? ''}',
                )
                .where((s) => s != ': ')
                .toList()
            : const [];
      });
    } catch (_) {
      if (mounted) {
        setState(
          () => _error =
              'GovAI could not answer. Your transcript remains editable.',
        );
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final authenticated = ref.watch(authSessionProvider).isAuthenticated;
    final enabled = ref.watch(appConfigProvider).voiceInputEnabled;
    return Scaffold(
      appBar: AppBar(
        title: Text(_label('GovAI voice', 'GovAI හඬ', 'GovAI குரல்')),
      ),
      body: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          Text(
            _label(
              'Audio is sent to Google for transcription after you consent. Do not record identity numbers or secrets.',
              'ඔබ එකඟ වූ පසු හඬ පටිගත කිරීම Google වෙත පිටපත් කිරීම සඳහා යවනු ලැබේ. හැඳුනුම් අංක හෝ රහස් පටිගත නොකරන්න.',
              'நீங்கள் ஒப்புக்கொண்ட பிறகு ஒலி எழுத்தாக்கத்திற்காக Google-க்கு அனுப்பப்படும். அடையாள எண்கள் அல்லது ரகசியங்களைப் பதிவு செய்ய வேண்டாம்.',
            ),
          ),
          if (!enabled)
            Text(
              _label(
                'Voice recording is disabled in this build.',
                'මෙම අනුවාදයේ හඬ පටිගත කිරීම අක්‍රියයි.',
                'இந்தப் பதிப்பில் குரல் பதிவு முடக்கப்பட்டுள்ளது.',
              ),
            ),
          CheckboxListTile(
            value: _consent,
            title: Text(
              _label(
                'I agree to send this recording to Google for transcription.',
                'මෙම පටිගත කිරීම පිටපත් කිරීම සඳහා Google වෙත යැවීමට මම එකඟ වෙමි.',
                'இந்தப் பதிவை எழுத்தாக்கத்திற்காக Google-க்கு அனுப்ப ஒப்புக்கொள்கிறேன்.',
              ),
            ),
            onChanged: _recording || _busy
                ? null
                : (value) => setState(() => _consent = value ?? false),
          ),
          if (!authenticated)
            Text(
              _label(
                'Sign in to use the microphone.',
                'මයික්‍රෆෝනය භාවිත කිරීමට පිවිසෙන්න.',
                'ஒலிவாங்கியைப் பயன்படுத்த உள்நுழையவும்.',
              ),
            ),
          FilledButton.icon(
            onPressed: !enabled || !authenticated || !_consent || _busy
                ? null
                : (_recording ? _stopAndTranscribe : _start),
            icon: Icon(_recording ? Icons.stop : Icons.mic),
            label: Text(
              _recording
                  ? _label(
                      'Stop recording',
                      'පටිගත කිරීම නවත්වන්න',
                      'பதிவை நிறுத்து',
                    )
                  : _label(
                      'Record up to 30 seconds',
                      'තත්පර 30ක් දක්වා පටිගත කරන්න',
                      '30 வினாடிகள் வரை பதிவு செய்',
                    ),
            ),
          ),
          const SizedBox(height: 20),
          TextField(
            controller: _transcript,
            maxLines: 4,
            maxLength: 2000,
            decoration: InputDecoration(
              labelText: _label(
                'Review or edit your transcript',
                'පිටපත පරීක්ෂා කර සංස්කරණය කරන්න',
                'எழுத்தாக்கத்தைச் சரிபார்க்கவும் அல்லது திருத்தவும்',
              ),
              border: const OutlineInputBorder(),
            ),
          ),
          Text(
            _label(
              'Your question is sent to GovAI only when you press Confirm and ask.',
              'ඔබ තහවුරු කර අසන්න ඔබන විට පමණක් ප්‍රශ්නය GovAI වෙත යැවේ.',
              'உறுதிசெய்து கேள் என்பதை அழுத்தினால் மட்டுமே உங்கள் கேள்வி GovAI-க்கு அனுப்பப்படும்.',
            ),
          ),
          FilledButton(
            onPressed: _busy ? null : _confirm,
            child: Text(
              _label(
                'Confirm and ask GovAI',
                'තහවුරු කර GovAI වෙතින් අසන්න',
                'உறுதிசெய்து GovAI-யிடம் கேள்',
              ),
            ),
          ),
          if (_busy) const Center(child: CircularProgressIndicator()),
          if (_error != null)
            Text(
              _error!,
              style: TextStyle(color: Theme.of(context).colorScheme.error),
            ),
          if (_answer != null) ...[
            Semantics(label: 'GovAI answer', child: Text(_answer!)),
            FilledButton.tonalIcon(
              onPressed: _speaking ? _stopAnswer : _playAnswer,
              icon: Icon(
                _speaking ? Icons.stop_rounded : Icons.volume_up_rounded,
              ),
              label: Text(
                _speaking ? l10n.voiceStopPlayback : l10n.voiceReadAnswer,
              ),
            ),
            if (_playbackError != null)
              Text(
                _playbackError!,
                style: TextStyle(color: Theme.of(context).colorScheme.error),
              ),
          ],
          for (final source in _sources) SelectableText('Source: $source'),
        ],
      ),
    );
  }
}
