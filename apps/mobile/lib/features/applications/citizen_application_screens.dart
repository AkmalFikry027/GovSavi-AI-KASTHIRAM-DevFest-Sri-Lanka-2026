import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:govsavi_mobile/core/constants/app_constants.dart';
import 'package:govsavi_mobile/core/widgets/govsavi_widgets.dart';
import 'package:govsavi_mobile/features/accessibility/accessibility_settings.dart';
import 'package:govsavi_mobile/features/applications/application_models.dart';
import 'package:govsavi_mobile/features/applications/application_repository.dart';
import 'package:govsavi_mobile/features/journey_planner/journey_models.dart';
import 'package:govsavi_mobile/features/notifications/local_reminder_service.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';
import 'package:intl/intl.dart';
import 'package:material_ui/material_ui.dart';

extension _FirstOrNull<T> on Iterable<T> {
  T? get firstOrNull {
    final iterator = this.iterator;
    return iterator.moveNext() ? iterator.current : null;
  }
}

class ActivityScreen extends ConsumerWidget {
  const ActivityScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final drafts = ref.watch(applicationDraftsProvider);
    final tracking = ref.watch(trackingProvider);
    final journeys = ref.watch(savedJourneysProvider);
    return DefaultTabController(
      length: 3,
      child: Scaffold(
        appBar: AppBar(
          title: Text(l10n.activityPlaceholderTitle),
          actions: [
            IconButton(
              tooltip: l10n.applicationNotifications,
              onPressed: () => context.push('/notifications'),
              icon: const Icon(Icons.notifications_outlined),
            ),
            IconButton(
              tooltip: l10n.applicationWallet,
              onPressed: () => context.push('/wallet'),
              icon: const Icon(Icons.account_balance_wallet_outlined),
            ),
          ],
          bottom: TabBar(tabs: [
            Tab(text: l10n.applicationDrafts),
            Tab(text: l10n.applicationJourneys),
            Tab(text: l10n.applicationTracking),
          ]),
        ),
        body: TabBarView(children: [
          drafts.when(
            loading: () => Center(child: Text(l10n.loading)),
            error: (error, _) => _RetryPanel(
                onRetry: () => ref.invalidate(applicationDraftsProvider)),
            data: (items) => items.isEmpty
                ? _EmptyPanel(message: l10n.applicationNoDrafts)
                : RefreshIndicator(
                    onRefresh: () async =>
                        ref.invalidate(applicationDraftsProvider),
                    child: ListView.builder(
                      padding: const EdgeInsets.all(AppConstants.pagePadding),
                      itemCount: items.length,
                      itemBuilder: (context, index) {
                        final item = items[index];
                        return Padding(
                          padding: const EdgeInsets.only(
                              bottom: AppConstants.spaceSm),
                          child: Semantics(
                            button: true,
                            label:
                                '${l10n.applicationDrafts}: ${item.templateId}, ${l10n.applicationStatus}: ${item.status}',
                            child: InkWell(
                              borderRadius:
                                  BorderRadius.circular(AppConstants.radiusLg),
                              onTap: () => context
                                  .push('/applications/draft/${item.id}'),
                              child: GovSaviCard(
                                child: Row(children: [
                                  const Icon(Icons.description_outlined),
                                  const SizedBox(width: AppConstants.spaceMd),
                                  Expanded(
                                      child: Column(
                                          crossAxisAlignment:
                                              CrossAxisAlignment.start,
                                          children: [
                                        Text(item.templateId,
                                            style: Theme.of(context)
                                                .textTheme
                                                .titleMedium),
                                        Text(
                                            '${l10n.applicationStatus}: ${item.status} · v${item.version}'),
                                        if (item.pendingSync)
                                          Text(l10n.applicationPendingSync),
                                      ])),
                                  const Icon(Icons.chevron_right_rounded),
                                ]),
                              ),
                            ),
                          ),
                        );
                      },
                    ),
                  ),
          ),
          journeys.when(
            loading: () => Center(child: Text(l10n.loading)),
            error: (error, _) => _RetryPanel(
                onRetry: () => ref.invalidate(savedJourneysProvider)),
            data: (items) => items.isEmpty
                ? _EmptyPanel(message: l10n.applicationNoItems)
                : ListView.builder(
                    padding: const EdgeInsets.all(AppConstants.pagePadding),
                    itemCount: items.length,
                    itemBuilder: (context, index) {
                      final item = items[index];
                      final preview = JourneyPreview.fromJson(item.preview);
                      return Padding(
                        padding:
                            const EdgeInsets.only(bottom: AppConstants.spaceSm),
                        child: ListTile(
                          minVerticalPadding: AppConstants.spaceMd,
                          shape: RoundedRectangleBorder(
                              borderRadius:
                                  BorderRadius.circular(AppConstants.radiusLg),
                              side: BorderSide(
                                  color: Theme.of(context).dividerColor)),
                          title: Text(preview.service.title),
                          subtitle: Text(
                              '${preview.service.departmentName} · ${item.status} · v${item.version}'),
                          trailing: const Icon(Icons.chevron_right_rounded),
                          onTap: () =>
                              context.push('/journeys/saved/${item.id}'),
                        ),
                      );
                    },
                  ),
          ),
          tracking.when(
            loading: () => Center(child: Text(l10n.loading)),
            error: (error, _) =>
                _RetryPanel(onRetry: () => ref.invalidate(trackingProvider)),
            data: (items) => items.isEmpty
                ? _EmptyPanel(message: l10n.applicationNoItems)
                : ListView.builder(
                    padding: const EdgeInsets.all(AppConstants.pagePadding),
                    itemCount: items.length,
                    itemBuilder: (context, index) =>
                        _TrackingCard(item: items[index]),
                  ),
          ),
        ]),
      ),
    );
  }
}

class _TrackingCard extends ConsumerWidget {
  const _TrackingCard({required this.item});
  final TrackingItemModel item;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final receipt = item.receipt;
    final canCancel = receipt.status == 'demo_received';
    return Padding(
      padding: const EdgeInsets.only(bottom: AppConstants.spaceSm),
      child: GovSaviCard(
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(receipt.label, style: Theme.of(context).textTheme.titleMedium),
          Text('${l10n.applicationStatus}: ${receipt.status}'),
          Text('${l10n.applicationReceipt}: ${receipt.receiptId}'),
          const SizedBox(height: AppConstants.spaceSm),
          Wrap(spacing: AppConstants.spaceSm, children: [
            OutlinedButton.icon(
              onPressed: () =>
                  context.push('/applications/receipt/${receipt.draftId}'),
              icon: const Icon(Icons.receipt_long_outlined),
              label: Text(l10n.applicationReceipt),
            ),
            if (canCancel)
              TextButton.icon(
                onPressed: () => _cancel(context, ref),
                icon: const Icon(Icons.cancel_outlined),
                label: Text(l10n.applicationCancel),
              ),
          ]),
        ]),
      ),
    );
  }

  Future<void> _cancel(BuildContext context, WidgetRef ref) async {
    final l10n = AppLocalizations.of(context);
    final confirm = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(l10n.applicationCancel),
        content: Text(l10n.applicationCancelConfirm),
        actions: [
          TextButton(
              onPressed: () => Navigator.pop(context, false),
              child: Text(l10n.cancel)),
          FilledButton(
              onPressed: () => Navigator.pop(context, true),
              child: Text(l10n.applicationCancel)),
        ],
      ),
    );
    if (confirm != true) return;
    try {
      await ref.read(applicationRepositoryProvider).cancelSubmission(
            draftId: item.receipt.draftId,
            expectedVersion: item.receipt.submittedDraftVersion,
          );
      ref.invalidate(trackingProvider);
    } catch (_) {
      if (context.mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(l10n.applicationError)));
      }
    }
  }
}

class ReceiptScreen extends ConsumerWidget {
  const ReceiptScreen({super.key, required this.draftId});
  final String draftId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final receipt = ref.watch(receiptProvider(draftId));
    return Scaffold(
      appBar: AppBar(title: Text(l10n.applicationReceipt)),
      body: receipt.when(
        loading: () => Center(child: Text(l10n.loading)),
        error: (error, _) => _RetryPanel(
            onRetry: () => ref.invalidate(receiptProvider(draftId))),
        data: (item) {
          final value = item.receipt;
          return ListView(
            padding: const EdgeInsets.all(AppConstants.pagePadding),
            children: [
              Semantics(
                  header: true,
                  child: Text(l10n.applicationSubmitted,
                      style: Theme.of(context).textTheme.headlineMedium)),
              const SizedBox(height: AppConstants.spaceMd),
              GovSaviStatusBadge.warning(label: value.label),
              const SizedBox(height: AppConstants.spaceMd),
              GovSaviCard(
                  child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                    SelectableText(
                        '${l10n.applicationReceipt}: ${value.receiptId}',
                        style: Theme.of(context).textTheme.titleLarge),
                    const SizedBox(height: AppConstants.spaceSm),
                    Text('${l10n.applicationStatus}: ${value.status}'),
                    Text('Service: ${value.serviceId}'),
                    Text('Draft version: ${value.submittedDraftVersion}'),
                    if (value.createdAt != null)
                      Text(DateFormat.yMMMd(value.language)
                          .add_jm()
                          .format(value.createdAt!)),
                  ])),
              const SizedBox(height: AppConstants.spaceMd),
              Text(l10n.applicationReceiptDisclaimer),
              const SizedBox(height: AppConstants.spaceLg),
              Text(l10n.applicationTracking,
                  style: Theme.of(context).textTheme.titleLarge),
              const SizedBox(height: AppConstants.spaceSm),
              for (final event in value.activity)
                ListTile(
                  leading: const Icon(Icons.timeline_rounded),
                  title: Text(
                      _statusLabel(event['event_type'] as String? ?? '', l10n)),
                  subtitle:
                      Text(_formatDate(event['occurred_at'], value.language)),
                ),
              FilledButton.tonalIcon(
                  onPressed: () => context.go('/activity'),
                  icon: const Icon(Icons.list_alt),
                  label: Text(l10n.activityPlaceholderTitle)),
            ],
          );
        },
      ),
    );
  }
}

String _statusLabel(String status, AppLocalizations l10n) => switch (status) {
      'demo_received' => l10n.applicationSubmitted,
      'demo_cancelled' => l10n.applicationCancel,
      'demo_status_updated' => l10n.applicationStatus,
      _ => l10n.applicationTracking,
    };

String _formatDate(Object? value, String locale) {
  final date = value is String ? DateTime.tryParse(value)?.toLocal() : null;
  return date == null ? '' : DateFormat.yMMMd(locale).add_jm().format(date);
}

class WalletScreen extends ConsumerWidget {
  const WalletScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final language = ref.watch(accessibilitySettingsProvider).language.code;
    final wallet = ref.watch(walletProvider(language));
    return Scaffold(
      appBar: AppBar(title: Text(l10n.applicationWallet)),
      body: wallet.when(
        loading: () => Center(child: Text(l10n.loading)),
        error: (error, _) => _RetryPanel(
            onRetry: () => ref.invalidate(walletProvider(language))),
        data: (value) => RefreshIndicator(
          onRefresh: () async => ref.invalidate(walletProvider(language)),
          child: ListView(
            padding: const EdgeInsets.all(AppConstants.pagePadding),
            children: [
              GovSaviStatusBadge.warning(label: value.label),
              const SizedBox(height: AppConstants.spaceSm),
              GovSaviCard(
                  child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                    Text(l10n.applicationWalletDisclaimer),
                    const SizedBox(height: AppConstants.spaceSm),
                    Text(value.disclaimer),
                    Text(
                        '${value.assurance['state'] ?? ''} · ${value.assurance['disclaimer'] ?? ''}'),
                    if (value.assurance['expires_at'] is String)
                      Text(
                          'Expires: ${_formatDate(value.assurance['expires_at'], language)}'),
                  ])),
              const SizedBox(height: AppConstants.spaceLg),
              Text(l10n.applicationReceipt,
                  style: Theme.of(context).textTheme.titleLarge),
              for (final receipt in value.receipts)
                ListTile(
                  leading: const Icon(Icons.receipt_long_outlined),
                  title: Text(receipt.label),
                  subtitle: Text('${receipt.receiptId} · ${receipt.status}'),
                  onTap: () =>
                      context.push('/applications/receipt/${receipt.draftId}'),
                ),
              const SizedBox(height: AppConstants.spaceMd),
              Text(l10n.applicationDocuments,
                  style: Theme.of(context).textTheme.titleLarge),
              if (value.documents.isEmpty) Text(l10n.applicationNoItems),
              for (final document in value.documents)
                ListTile(
                  leading: Icon(document.isExpired
                      ? Icons.timer_off_outlined
                      : Icons.description_outlined),
                  title: Text(document.documentId),
                  subtitle: Text(
                      '${document.serviceId} · ${document.isExpired ? l10n.applicationExpired : 'Synthetic reference'}'),
                  trailing: IconButton(
                    tooltip: l10n.applicationDeleteDraft,
                    icon: const Icon(Icons.delete_outline),
                    onPressed: () =>
                        _removeWalletDocument(context, ref, document, language),
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }

  Future<void> _removeWalletDocument(BuildContext context, WidgetRef ref,
      WalletDocumentModel item, String language) async {
    final l10n = AppLocalizations.of(context);
    try {
      final draft =
          await ref.read(applicationRepositoryProvider).getDraft(item.draftId);
      await ref
          .read(applicationRepositoryProvider)
          .removeWalletDocument(item, draft.version);
      ref.invalidate(walletProvider(language));
    } catch (_) {
      if (context.mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(l10n.applicationError)));
      }
    }
  }
}

class NotificationsScreen extends ConsumerWidget {
  const NotificationsScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final language = ref.watch(accessibilitySettingsProvider).language.code;
    final notifications = ref.watch(notificationsProvider(language));
    final localReminders = ref.watch(localRemindersProvider);
    return Scaffold(
      appBar: AppBar(
        title: Text(l10n.applicationNotifications),
        actions: [
          IconButton(
              tooltip: l10n.applicationPreferences,
              onPressed: () => _showPreferences(context, ref),
              icon: const Icon(Icons.settings_outlined)),
        ],
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(
              AppConstants.pagePadding,
              AppConstants.spaceSm,
              AppConstants.pagePadding,
              0,
            ),
            child: GovSaviCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(l10n.remindersTitle,
                      style: Theme.of(context).textTheme.titleMedium),
                  const SizedBox(height: AppConstants.spaceXs),
                  Text(
                    l10n.remindersDeviceOnly,
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                  const SizedBox(height: AppConstants.spaceSm),
                  Text(l10n.remindersScheduleDescription),
                  const SizedBox(height: AppConstants.spaceSm),
                  Row(
                    children: [
                      Expanded(
                        child: FilledButton.icon(
                          onPressed: () => _scheduleDeviceReminder(
                            context,
                            ref,
                          ),
                          icon: const Icon(Icons.alarm_add_rounded),
                          label: Text(l10n.remindersSchedule),
                        ),
                      ),
                      const SizedBox(width: AppConstants.spaceSm),
                      IconButton(
                        tooltip: l10n.remindersTitle,
                        onPressed: () => _showDeviceReminders(
                          context,
                          ref,
                          language,
                        ),
                        icon: Badge(
                          label: Text(
                            '${localReminders.asData?.value.length ?? 0}',
                          ),
                          child: const Icon(Icons.notifications_outlined),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
          Expanded(
            child: notifications.when(
              loading: () => Center(child: Text(l10n.loading)),
              error: (error, _) => _RetryPanel(
                onRetry: () => ref.invalidate(notificationsProvider(language)),
              ),
              data: (value) => RefreshIndicator(
                onRefresh: () async =>
                    ref.invalidate(notificationsProvider(language)),
                child: value.items.isEmpty
                    ? ListView(children: [
                        SizedBox(
                          height: 240,
                          child: Center(child: Text(l10n.applicationNoItems)),
                        )
                      ])
                    : ListView.builder(
                        padding: const EdgeInsets.all(AppConstants.pagePadding),
                        itemCount: value.items.length + 1,
                        itemBuilder: (context, index) {
                          if (index == 0) {
                            return Padding(
                              padding: const EdgeInsets.only(
                                bottom: AppConstants.spaceMd,
                              ),
                              child: Text(
                                '${l10n.applicationNotifications} · ${value.unreadCount}',
                              ),
                            );
                          }
                          final item = value.items[index - 1];
                          return Card(
                            child: ListTile(
                              leading: Icon(item.isRead
                                  ? Icons.notifications_none
                                  : Icons.notifications_active_outlined),
                              title: Text(item.title),
                              subtitle: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(item.message),
                                  Text(_formatDate(
                                    item.createdAt?.toIso8601String(),
                                    language,
                                  )),
                                ],
                              ),
                              isThreeLine: true,
                              onTap: item.isRead
                                  ? null
                                  : () async {
                                      await ref
                                          .read(applicationRepositoryProvider)
                                          .markNotificationRead(item.id);
                                      ref.invalidate(
                                        notificationsProvider(language),
                                      );
                                    },
                            ),
                          );
                        },
                      ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Future<void> _scheduleDeviceReminder(
    BuildContext context,
    WidgetRef ref,
  ) async {
    final l10n = AppLocalizations.of(context);
    final now = DateTime.now();
    final selectedDate = await showDatePicker(
      context: context,
      initialDate: now.add(const Duration(days: 1)),
      firstDate: DateTime(now.year, now.month, now.day),
      lastDate: DateTime(now.year + 5, now.month, now.day),
      helpText: l10n.remindersDate,
    );
    if (selectedDate == null || !context.mounted) return;
    final selectedTime = await showTimePicker(
      context: context,
      initialTime: TimeOfDay.fromDateTime(now.add(const Duration(hours: 1))),
      helpText: l10n.remindersTime,
    );
    if (selectedTime == null || !context.mounted) return;
    final scheduledAt = DateTime(
      selectedDate.year,
      selectedDate.month,
      selectedDate.day,
      selectedTime.hour,
      selectedTime.minute,
    );
    if (!scheduledAt.isAfter(DateTime.now())) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(l10n.remindersPastDate)),
      );
      return;
    }
    try {
      await ref.read(localReminderServiceProvider).schedule(
            scheduledAt: scheduledAt,
            title: l10n.remindersTitle,
            body: l10n.remindersScheduleDescription,
          );
      ref.invalidate(localRemindersProvider);
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(l10n.remindersScheduled)),
        );
      }
    } on LocalReminderPermissionDenied {
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(l10n.remindersPermissionDenied)),
        );
      }
    } on Exception {
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(l10n.applicationError)),
        );
      }
    }
  }

  Future<void> _showDeviceReminders(
    BuildContext context,
    WidgetRef ref,
    String language,
  ) async {
    final l10n = AppLocalizations.of(context);
    late final List<DeviceReminder> reminders;
    try {
      reminders = await ref.read(localRemindersProvider.future);
    } on Exception {
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(l10n.applicationError)),
        );
      }
      return;
    }
    if (!context.mounted) return;
    await showDialog<void>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        scrollable: true,
        title: Text(l10n.remindersTitle),
        content: reminders.isEmpty
            ? Text(l10n.remindersNoItems)
            : Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  for (final reminder in reminders)
                    ListTile(
                      contentPadding: EdgeInsets.zero,
                      title: Text(reminder.title),
                      subtitle: Text(
                        DateFormat.yMMMd(language)
                            .add_jm()
                            .format(reminder.scheduledAt.toLocal()),
                      ),
                      trailing: IconButton(
                        tooltip: l10n.cancel,
                        icon: const Icon(Icons.delete_outline_rounded),
                        onPressed: () async {
                          try {
                            await ref
                                .read(localReminderServiceProvider)
                                .cancel(reminder.id);
                            ref.invalidate(localRemindersProvider);
                            if (dialogContext.mounted) {
                              Navigator.pop(dialogContext);
                            }
                          } on Exception {
                            if (dialogContext.mounted) {
                              ScaffoldMessenger.of(dialogContext).showSnackBar(
                                SnackBar(
                                  content: Text(l10n.applicationError),
                                ),
                              );
                            }
                          }
                        },
                      ),
                    ),
                ],
              ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext),
            child: Text(l10n.cancel),
          ),
        ],
      ),
    );
  }

  Future<void> _showPreferences(BuildContext context, WidgetRef ref) async {
    final l10n = AppLocalizations.of(context);
    final preferences = await ref.read(notificationPreferencesProvider.future);
    if (!context.mounted) return;
    var inAppEnabled = preferences.inAppEnabled;
    var applicationUpdates = preferences.applicationUpdates;
    final result = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
          builder: (context, setState) => AlertDialog(
                title: Text(l10n.applicationPreferences),
                content: Column(mainAxisSize: MainAxisSize.min, children: [
                  SwitchListTile(
                      title: Text(l10n.applicationInAppNotifications),
                      value: inAppEnabled,
                      onChanged: (value) =>
                          setState(() => inAppEnabled = value)),
                  SwitchListTile(
                      title: Text(l10n.applicationUpdates),
                      value: applicationUpdates,
                      onChanged: (value) =>
                          setState(() => applicationUpdates = value)),
                ]),
                actions: [
                  TextButton(
                      onPressed: () => Navigator.pop(dialogContext, false),
                      child: Text(l10n.cancel)),
                  FilledButton(
                      onPressed: () => Navigator.pop(dialogContext, true),
                      child: Text(l10n.applicationSave)),
                ],
              )),
    );
    if (result != true) return;
    try {
      await ref
          .read(applicationRepositoryProvider)
          .updateNotificationPreferences(
            expectedVersion: preferences.version,
            inAppEnabled: inAppEnabled,
            applicationUpdates: applicationUpdates,
          );
      ref.invalidate(notificationPreferencesProvider);
    } catch (_) {
      if (context.mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(l10n.applicationError)));
      }
    }
  }
}

class SavedJourneyScreen extends ConsumerStatefulWidget {
  const SavedJourneyScreen({super.key, required this.journeyId});
  final String journeyId;
  @override
  ConsumerState<SavedJourneyScreen> createState() => _SavedJourneyScreenState();
}

class _SavedJourneyScreenState extends ConsumerState<SavedJourneyScreen> {
  bool _saving = false;
  Set<int> _steps = {};
  Set<String> _documents = {};
  int? _loadedVersion;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final journeys = ref.watch(savedJourneysProvider);
    return Scaffold(
      appBar: AppBar(title: Text(l10n.applicationJourneys)),
      body: journeys.when(
        loading: () => Center(child: Text(l10n.loading)),
        error: (error, _) =>
            _RetryPanel(onRetry: () => ref.invalidate(savedJourneysProvider)),
        data: (items) {
          final journey =
              items.where((item) => item.id == widget.journeyId).firstOrNull;
          if (journey == null) {
            return _EmptyPanel(message: l10n.applicationNoItems);
          }
          if (_loadedVersion != journey.version) {
            _loadedVersion = journey.version;
            _steps = {...journey.completedSteps};
            _documents = {...journey.checkedDocumentIds};
          }
          final preview = JourneyPreview.fromJson(journey.preview);
          return ListView(
            padding: const EdgeInsets.all(AppConstants.pagePadding),
            children: [
              GovSaviStatusBadge.warning(label: preview.disclaimer),
              const SizedBox(height: AppConstants.spaceMd),
              Text(preview.service.title,
                  style: Theme.of(context).textTheme.headlineSmall),
              for (final step in preview.steps)
                CheckboxListTile(
                  value: _steps.contains(step.order),
                  title: Text(step.title),
                  subtitle: Text(step.description),
                  onChanged: (value) => setState(() => value == true
                      ? _steps.add(step.order)
                      : _steps.remove(step.order)),
                ),
              for (final document in preview.requiredDocuments)
                CheckboxListTile(
                  value: _documents.contains(document.documentId),
                  title: Text(document.name),
                  subtitle: Text(document.isMandatory
                      ? l10n.applicationRequired
                      : l10n.serviceDetailOptional),
                  onChanged: (value) => setState(() => value == true
                      ? _documents.add(document.documentId)
                      : _documents.remove(document.documentId)),
                ),
              FilledButton(
                onPressed: _saving
                    ? null
                    : () async {
                        setState(() => _saving = true);
                        try {
                          await ref
                              .read(applicationRepositoryProvider)
                              .updateJourneyProgress(
                                journeyId: journey.id,
                                expectedVersion: journey.version,
                                completedStepNumbers: _steps,
                                checkedDocumentIds: _documents,
                              );
                          ref.invalidate(savedJourneysProvider);
                        } catch (_) {
                          if (context.mounted) {
                            ScaffoldMessenger.of(context).showSnackBar(
                                SnackBar(content: Text(l10n.applicationError)));
                          }
                        } finally {
                          if (mounted) setState(() => _saving = false);
                        }
                      },
                child: Text(l10n.applicationSave),
              ),
              const SizedBox(height: AppConstants.spaceSm),
              FilledButton.tonal(
                onPressed: () => context
                    .push('/applications/new/${preview.service.serviceId}'),
                child: Text(l10n.applicationStart),
              ),
            ],
          );
        },
      ),
    );
  }
}

class _RetryPanel extends StatelessWidget {
  const _RetryPanel({required this.onRetry});
  final VoidCallback onRetry;
  @override
  Widget build(BuildContext context) => Center(
      child: Padding(
          padding: const EdgeInsets.all(AppConstants.pagePadding),
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            Text(AppLocalizations.of(context).applicationError,
                textAlign: TextAlign.center),
            const SizedBox(height: AppConstants.spaceMd),
            OutlinedButton.icon(
                onPressed: onRetry,
                icon: const Icon(Icons.refresh),
                label: Text(AppLocalizations.of(context).retry))
          ])));
}

class _EmptyPanel extends StatelessWidget {
  const _EmptyPanel({required this.message});
  final String message;
  @override
  Widget build(BuildContext context) => Center(
      child: Padding(
          padding: const EdgeInsets.all(AppConstants.pagePadding),
          child: Text(message, textAlign: TextAlign.center)));
}
