import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:timezone/data/latest.dart' as tz_data;
import 'package:timezone/timezone.dart' as tz;

@immutable
class DeviceReminder {
  const DeviceReminder({
    required this.id,
    required this.title,
    required this.body,
    required this.scheduledAt,
  });

  factory DeviceReminder.fromJson(Map<String, dynamic> json) {
    final id = json['id'];
    final title = json['title'];
    final body = json['body'];
    final scheduledAt = json['scheduled_at'];
    if (id is! int ||
        title is! String ||
        body is! String ||
        scheduledAt is! String) {
      throw const FormatException('Stored reminder data is invalid.');
    }
    final parsedAt = DateTime.tryParse(scheduledAt);
    if (parsedAt == null) {
      throw const FormatException('Stored reminder date is invalid.');
    }
    return DeviceReminder(
      id: id,
      title: title,
      body: body,
      scheduledAt: parsedAt.toUtc(),
    );
  }

  final int id;
  final String title;
  final String body;
  final DateTime scheduledAt;

  Map<String, Object> toJson() => {
        'id': id,
        'title': title,
        'body': body,
        'scheduled_at': scheduledAt.toUtc().toIso8601String(),
      };
}

abstract interface class LocalReminderDriver {
  Future<bool> requestPermission();
  Future<void> schedule(DeviceReminder reminder);
  Future<void> cancel(int id);
}

class FlutterLocalReminderDriver implements LocalReminderDriver {
  FlutterLocalReminderDriver([FlutterLocalNotificationsPlugin? plugin])
      : _plugin = plugin ?? FlutterLocalNotificationsPlugin();

  final FlutterLocalNotificationsPlugin _plugin;
  Future<void>? _initialization;

  Future<void> _ensureInitialized() async {
    _initialization ??= _initialize();
    await _initialization;
  }

  Future<void> _initialize() async {
    await _plugin.initialize(
      settings: const InitializationSettings(
        android: AndroidInitializationSettings('ic_launcher'),
      ),
    );
  }

  @override
  Future<bool> requestPermission() async {
    await _ensureInitialized();
    final android = _plugin.resolvePlatformSpecificImplementation<
        AndroidFlutterLocalNotificationsPlugin>();
    if (android == null) return false;
    return await android.requestNotificationsPermission() ?? true;
  }

  @override
  Future<void> schedule(DeviceReminder reminder) async {
    await _ensureInitialized();
    tz_data.initializeTimeZones();
    await _plugin.zonedSchedule(
      id: reminder.id,
      title: reminder.title,
      body: reminder.body,
      scheduledDate: tz.TZDateTime.from(reminder.scheduledAt, tz.UTC),
      notificationDetails: const NotificationDetails(
        android: AndroidNotificationDetails(
          'govsavi_reminders',
          'GovSavi reminders',
          channelDescription: 'Reminders you schedule on this device.',
          importance: Importance.defaultImportance,
          priority: Priority.defaultPriority,
        ),
      ),
      androidScheduleMode: AndroidScheduleMode.inexactAllowWhileIdle,
      payload: '/notifications',
    );
  }

  @override
  Future<void> cancel(int id) async {
    await _ensureInitialized();
    await _plugin.cancel(id: id);
  }
}

class LocalReminderPermissionDenied implements Exception {
  const LocalReminderPermissionDenied();
}

class DeviceLocalReminderService {
  DeviceLocalReminderService(
    this._driver, {
    Future<SharedPreferences> Function()? loadPreferences,
    DateTime Function()? clock,
  })  : _loadPreferences = loadPreferences ?? SharedPreferences.getInstance,
        _clock = clock ?? DateTime.now;

  static const _remindersKey = 'govsavi.local_reminders.v1';
  static const _nextIdKey = 'govsavi.local_reminders.next_id.v1';

  final LocalReminderDriver _driver;
  final Future<SharedPreferences> Function() _loadPreferences;
  final DateTime Function() _clock;

  Future<List<DeviceReminder>> list() async {
    final preferences = await _loadPreferences();
    return _read(preferences);
  }

  Future<DeviceReminder> schedule({
    required DateTime scheduledAt,
    required String title,
    required String body,
  }) async {
    if (!scheduledAt.isAfter(_clock())) {
      throw ArgumentError.value(
          scheduledAt, 'scheduledAt', 'Must be in future');
    }
    if (title.trim().isEmpty || body.trim().isEmpty) {
      throw ArgumentError('Reminder title and message are required.');
    }
    if (!await _driver.requestPermission()) {
      throw const LocalReminderPermissionDenied();
    }

    final preferences = await _loadPreferences();
    final reminders = _read(preferences);
    final id = _nextId(preferences, reminders);
    final reminder = DeviceReminder(
      id: id,
      title: title,
      body: body,
      scheduledAt: scheduledAt.toUtc(),
    );
    await _driver.schedule(reminder);
    try {
      final saved = [...reminders, reminder]
        ..sort((left, right) => left.scheduledAt.compareTo(right.scheduledAt));
      await _write(preferences, saved, id + 1);
    } catch (error, stackTrace) {
      await _driver.cancel(id);
      Error.throwWithStackTrace(error, stackTrace);
    }
    return reminder;
  }

  Future<void> cancel(int id) async {
    final preferences = await _loadPreferences();
    final reminders = _read(preferences);
    if (!reminders.any((reminder) => reminder.id == id)) return;
    await _driver.cancel(id);
    await _write(
      preferences,
      reminders.where((reminder) => reminder.id != id).toList(),
      preferences.getInt(_nextIdKey) ?? 1,
    );
  }

  List<DeviceReminder> _read(SharedPreferences preferences) {
    final raw = preferences.getString(_remindersKey);
    if (raw == null) return const [];
    final decoded = jsonDecode(raw);
    if (decoded is! List) {
      throw const FormatException('Stored reminder list is invalid.');
    }
    return decoded.map((item) {
      if (item is! Map<Object?, Object?>) {
        throw const FormatException('Stored reminder item is invalid.');
      }
      final map = Map<String, dynamic>.fromEntries(
        item.entries
            .where((entry) => entry.key is String)
            .map((entry) => MapEntry(entry.key as String, entry.value)),
      );
      return DeviceReminder.fromJson(map);
    }).toList(growable: false);
  }

  int _nextId(SharedPreferences preferences, List<DeviceReminder> reminders) {
    var candidate = preferences.getInt(_nextIdKey) ?? 1;
    while (reminders.any((reminder) => reminder.id == candidate)) {
      candidate = candidate == 0x7fffffff ? 1 : candidate + 1;
    }
    return candidate;
  }

  Future<void> _write(
    SharedPreferences preferences,
    List<DeviceReminder> reminders,
    int nextId,
  ) async {
    final saved = await preferences.setString(
      _remindersKey,
      jsonEncode(reminders.map((reminder) => reminder.toJson()).toList()),
    );
    if (!saved) throw StateError('Could not save local reminder metadata.');
    await preferences.setInt(
      _nextIdKey,
      nextId > 0x7fffffff ? 1 : nextId,
    );
  }
}

final localReminderServiceProvider = Provider<DeviceLocalReminderService>(
  (ref) => DeviceLocalReminderService(FlutterLocalReminderDriver()),
);

final localRemindersProvider = FutureProvider<List<DeviceReminder>>(
  (ref) => ref.watch(localReminderServiceProvider).list(),
);
