import 'package:flutter_test/flutter_test.dart';
import 'package:govsavi_mobile/features/notifications/local_reminder_service.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  setUp(() => SharedPreferences.setMockInitialValues({}));

  test('schedules and cancels a device-only reminder', () async {
    final now = DateTime(2026, 12, 8, 10);
    final driver = _FakeReminderDriver();
    final service = DeviceLocalReminderService(
      driver,
      loadPreferences: SharedPreferences.getInstance,
      clock: () => now,
    );

    final reminder = await service.schedule(
      scheduledAt: now.add(const Duration(days: 1)),
      title: 'Device reminder',
      body: 'Review progress',
    );

    expect(driver.scheduled, [reminder]);
    expect((await service.list()).single.id, reminder.id);

    await service.cancel(reminder.id);

    expect(driver.cancelled, [reminder.id]);
    expect(await service.list(), isEmpty);
  });

  test('does not persist reminders when permission is denied', () async {
    final driver = _FakeReminderDriver()..permissionGranted = false;
    final service = DeviceLocalReminderService(
      driver,
      loadPreferences: SharedPreferences.getInstance,
      clock: () => DateTime(2026, 12, 8),
    );

    await expectLater(
      service.schedule(
        scheduledAt: DateTime(2026, 12, 9),
        title: 'Reminder',
        body: 'Review progress',
      ),
      throwsA(isA<LocalReminderPermissionDenied>()),
    );
    expect(driver.scheduled, isEmpty);
    expect(await service.list(), isEmpty);
  });

  test('rejects a reminder date that is not in the future', () async {
    final now = DateTime(2026, 12, 8);
    final driver = _FakeReminderDriver();
    final service = DeviceLocalReminderService(
      driver,
      loadPreferences: SharedPreferences.getInstance,
      clock: () => now,
    );

    await expectLater(
      service.schedule(
        scheduledAt: now,
        title: 'Reminder',
        body: 'Review progress',
      ),
      throwsArgumentError,
    );
    expect(driver.scheduled, isEmpty);
  });
}

class _FakeReminderDriver implements LocalReminderDriver {
  bool permissionGranted = true;
  final List<DeviceReminder> scheduled = [];
  final List<int> cancelled = [];

  @override
  Future<void> cancel(int id) async {
    cancelled.add(id);
  }

  @override
  Future<bool> requestPermission() async => permissionGranted;

  @override
  Future<void> schedule(DeviceReminder reminder) async {
    scheduled.add(reminder);
  }
}
