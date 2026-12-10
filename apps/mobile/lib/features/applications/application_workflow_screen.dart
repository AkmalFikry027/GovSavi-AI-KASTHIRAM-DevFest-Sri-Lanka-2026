import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:govsavi_mobile/core/constants/app_constants.dart';
import 'package:govsavi_mobile/core/errors/app_exception.dart';
import 'package:govsavi_mobile/core/widgets/govsavi_widgets.dart';
import 'package:govsavi_mobile/features/applications/application_models.dart';
import 'package:govsavi_mobile/features/applications/application_repository.dart';
import 'package:govsavi_mobile/features/authentication/firebase_auth_gateway.dart';
import 'package:govsavi_mobile/shared/providers/app_providers.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';
import 'package:material_ui/material_ui.dart';

extension _FirstOrNull<T> on Iterable<T> {
  T? get firstOrNull {
    final iterator = this.iterator;
    return iterator.moveNext() ? iterator.current : null;
  }
}

class ApplicationWorkflowScreen extends ConsumerStatefulWidget {
  const ApplicationWorkflowScreen({
    super.key,
    required this.serviceId,
    this.draftId,
  });

  final String serviceId;
  final String? draftId;

  @override
  ConsumerState<ApplicationWorkflowScreen> createState() =>
      _ApplicationWorkflowScreenState();
}

class _ApplicationWorkflowScreenState
    extends ConsumerState<ApplicationWorkflowScreen> {
  final Map<String, TextEditingController> _controllers = {};
  FormTemplateModel? _template;
  ApplicationDraftModel? _draft;
  DocumentChecklistModel? _checklist;
  ApplicationReviewModel? _review;
  Map<String, String> _fieldErrors = {};
  int _step = 0;
  bool _loading = true;
  bool _working = false;
  bool _citizenConfirmed = false;
  String? _error;
  String? _submissionKey;

  @override
  void initState() {
    super.initState();
    unawaited(_initialize());
  }

  @override
  void dispose() {
    for (final controller in _controllers.values) {
      controller.dispose();
    }
    super.dispose();
  }

  ApplicationRepository get _repo => ref.read(applicationRepositoryProvider);

  Future<void> _initialize() async {
    final language = AppLocalizations.of(context).locale.languageCode;
    final genericError = AppLocalizations.of(context).applicationError;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      if (widget.draftId != null) {
        _draft = await _repo.getDraft(widget.draftId!);
        _template = await _repo.getTemplate(
          _draft!.templateId,
          _draft!.templateVersion,
        );
        if (_draft!.status == 'submitted_simulated') {
          if (mounted) context.go('/applications/receipt/${_draft!.id}');
          return;
        }
      } else {
        final templates = await _repo.listTemplates(widget.serviceId);
        if (templates.isEmpty) {
          throw const AppException(
            code: ApiErrorCode.resourceNotFound,
            message: 'No synthetic form is available for this service.',
            statusCode: 404,
          );
        }
        _template = templates.first;
        _draft = await _repo.createDraft(
          templateId: _template!.templateId,
          templateVersion: _template!.version,
          language: language,
        );
      }
      _syncControllers(_draft!.answers);
      await _loadChecklist();
    } catch (_) {
      if (!mounted) return;
      _error = genericError;
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  void _syncControllers(Map<String, dynamic> values) {
    for (final field in _template?.fields ?? const <FormFieldModel>[]) {
      if (!{'text', 'textarea', 'integer', 'decimal', 'date'}
          .contains(field.fieldType)) {
        continue;
      }
      final text = values[field.fieldId]?.toString() ?? '';
      final controller = _controllers.putIfAbsent(
        field.fieldId,
        () => TextEditingController(),
      );
      if (controller.text != text) controller.text = text;
    }
  }

  Map<String, dynamic> _answers() {
    final result = <String, dynamic>{};
    final template = _template!;
    final values = _draft?.answers ?? const <String, dynamic>{};
    for (final field in template.fields) {
      if (!_isVisible(field, values)) continue;
      final controller = _controllers[field.fieldId];
      if (controller != null) {
        final raw = controller.text.trim();
        if (raw.isEmpty) continue;
        switch (field.fieldType) {
          case 'integer':
            result[field.fieldId] = int.tryParse(raw) ?? raw;
            break;
          case 'decimal':
            result[field.fieldId] = num.tryParse(raw) ?? raw;
            break;
          default:
            result[field.fieldId] = raw;
            break;
        }
      } else if (values.containsKey(field.fieldId)) {
        result[field.fieldId] = values[field.fieldId];
      }
    }
    return result;
  }

  bool _isVisible(FormFieldModel field, Map<String, dynamic> values) {
    final condition = field.visibleWhen;
    if (condition == null) return true;
    final matches = values[condition.fieldId] == condition.value;
    return condition.operator == 'equals' ? matches : !matches;
  }

  Future<void> _loadChecklist() async {
    final id = _draft?.id;
    if (id == null) return;
    _checklist = await _repo.getChecklist(id);
    if (mounted) setState(() {});
  }

  Future<void> _saveDraft({String status = 'in_progress'}) async {
    final draft = _draft;
    if (draft == null || _working) return;
    setState(() {
      _working = true;
      _error = null;
    });
    try {
      final answers = _answers();
      final uid = ref.read(authRepositoryProvider).currentUser?.uid;
      final connected = ref.read(connectivityStatusProvider).asData?.value;
      if (connected == false && uid != null) {
        await _queueOfflineSave(uid, draft, answers, status);
      } else {
        try {
          _draft = await _repo.updateDraft(
            draftId: draft.id,
            expectedVersion: draft.version,
            answers: answers,
            status: status,
          );
        } on AppException catch (error) {
          if (uid == null || !error.isOfflineOrUnavailable) rethrow;
          await _queueOfflineSave(uid, draft, answers, status);
        }
      }
      ref.invalidate(applicationDraftsProvider);
      _submissionKey = null;
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
              content: Text(AppLocalizations.of(context).applicationSaved)),
        );
        setState(() {});
      }
    } catch (_) {
      if (mounted) {
        setState(() => _error = AppLocalizations.of(context).applicationError);
      }
    } finally {
      if (mounted) setState(() => _working = false);
    }
  }

  Future<void> _queueOfflineSave(
    String uid,
    ApplicationDraftModel draft,
    Map<String, dynamic> answers,
    String status,
  ) async {
    final coordinator = ref.read(draftSyncCoordinatorProvider);
    final prior = await coordinator.pending(uid);
    final existing =
        prior.where((item) => item.draftId == draft.id).firstOrNull;
    await coordinator.enqueue(
      uid,
      PendingDraftSync(
        draftId: draft.id,
        expectedVersion: existing?.expectedVersion ?? draft.version,
        answers: answers,
        status: status,
        attempts: 0,
        nextAttemptAt: null,
        conflicted: existing?.conflicted ?? false,
      ),
    );
    _draft = draft.copyWith(
      answers: answers,
      status: status,
      pendingSync: true,
      updatedAt: DateTime.now(),
    );
  }

  Future<void> _validateAndReview() async {
    final draft = _draft!;
    final template = _template!;
    setState(() {
      _working = true;
      _error = null;
    });
    try {
      final answers = _answers();
      final validation = await _repo.validateForm(
        template.templateId,
        template.version,
        draft.language,
        answers,
      );
      _fieldErrors = {
        for (final item in validation.errors) item.fieldId: item.code,
      };
      if (answers.toString() != draft.answers.toString()) {
        _draft = await _repo.updateDraft(
          draftId: draft.id,
          expectedVersion: draft.version,
          answers: answers,
          status: 'in_progress',
        );
      }
      _review = await _repo.getReview(draft.id);
      await _loadChecklist();
      if (mounted) setState(() => _step = 2);
    } catch (_) {
      if (mounted) {
        setState(() => _error = AppLocalizations.of(context).applicationError);
      }
    } finally {
      if (mounted) setState(() => _working = false);
    }
  }

  Future<bool> _reauthenticate() async {
    final auth = ref.read(authRepositoryProvider);
    final email = auth.currentUser?.email;
    if (email == null || email.isEmpty) return false;
    final passwordController = TextEditingController();
    final password = await showDialog<String>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(AppLocalizations.of(context).applicationReauthenticate),
        content: TextField(
          controller: passwordController,
          obscureText: true,
          autofocus: true,
          textInputAction: TextInputAction.done,
          decoration: InputDecoration(
              labelText: AppLocalizations.of(context).passwordLabel),
          onSubmitted: (value) => Navigator.of(context).pop(value),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: Text(AppLocalizations.of(context).cancel),
          ),
          FilledButton(
            onPressed: () => Navigator.of(context).pop(passwordController.text),
            child: Text(AppLocalizations.of(context).continueAction),
          ),
        ],
      ),
    );
    passwordController.dispose();
    if (password == null || password.isEmpty) return false;
    try {
      await auth.reauthenticateWithPassword(password);
      return true;
    } catch (_) {
      return false;
    }
  }

  Future<void> _confirmReview() async {
    if (!_citizenConfirmed || _working || _draft == null) return;
    if (!await _reauthenticate()) {
      if (mounted) {
        setState(() => _error = AppLocalizations.of(context).applicationError);
      }
      return;
    }
    setState(() => _working = true);
    try {
      await _repo.confirmReview(
        draftId: _draft!.id,
        expectedVersion: _draft!.version,
      );
      _draft = await _repo.getDraft(_draft!.id);
      _review = await _repo.getReview(_draft!.id);
      if (mounted) setState(() {});
    } catch (_) {
      if (mounted) {
        setState(() => _error = AppLocalizations.of(context).applicationError);
      }
    } finally {
      if (mounted) setState(() => _working = false);
    }
  }

  Future<void> _submit() async {
    if (_working || _draft == null || _review?.confirmationValid != true) {
      return;
    }
    if (!await _reauthenticate()) {
      if (mounted) {
        setState(() => _error = AppLocalizations.of(context).applicationError);
      }
      return;
    }
    setState(() {
      _working = true;
      _error = null;
    });
    try {
      _submissionKey ??= createSubmissionIdempotencyKey();
      await _repo.submit(
        draftId: _draft!.id,
        expectedVersion: _draft!.version,
        idempotencyKey: _submissionKey!,
      );
      ref.invalidate(trackingProvider);
      if (mounted) context.go('/applications/receipt/${_draft!.id}');
    } on AppException catch (error) {
      if (mounted && error.statusCode == 401) {
        setState(() =>
            _error = AppLocalizations.of(context).applicationSignInRequired);
      } else if (mounted) {
        setState(() => _error = AppLocalizations.of(context).applicationError);
      }
    } catch (_) {
      if (mounted) {
        setState(() => _error = AppLocalizations.of(context).applicationError);
      }
    } finally {
      if (mounted) setState(() => _working = false);
    }
  }

  Future<void> _updateDocument(
      ApplicationDocumentModel item, String status) async {
    if (_working || _draft == null) return;
    setState(() => _working = true);
    try {
      _draft = await _repo.markDocument(
        draftId: _draft!.id,
        documentId: item.documentId,
        expectedVersion: _draft!.version,
        status: status,
      );
      await _loadChecklist();
      _review = null;
    } catch (_) {
      if (mounted) {
        setState(() => _error = AppLocalizations.of(context).applicationError);
      }
    } finally {
      if (mounted) setState(() => _working = false);
    }
  }

  Future<void> _useSyntheticSample(ApplicationDocumentModel item) async {
    if (_working || _draft == null) return;
    setState(() => _working = true);
    try {
      _draft = await _repo.addSyntheticSample(
        draftId: _draft!.id,
        documentId: item.documentId,
        expectedVersion: _draft!.version,
      );
      await _loadChecklist();
      _review = null;
    } catch (_) {
      if (mounted) {
        setState(() => _error = AppLocalizations.of(context).applicationError);
      }
    } finally {
      if (mounted) setState(() => _working = false);
    }
  }

  Future<void> _correctSyntheticSample(ApplicationDocumentModel item) async {
    final draft = _draft;
    final reference = item.reference;
    if (_working || draft == null || reference == null) return;
    final extracted = item.sampleExtraction?['fields'];
    final fields = extracted is Map<Object?, Object?>
        ? Map<String, dynamic>.from(extracted)
        : const <String, dynamic>{};
    final controllers = <String, TextEditingController>{
      for (final key in const ['sample_code', 'sample_date'])
        if (fields[key] is String)
          key: TextEditingController(text: fields[key] as String),
    };
    if (controllers.isEmpty) return;
    final corrections = await showDialog<Map<String, String>>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title:
            Text(AppLocalizations.of(dialogContext).applicationCorrectSample),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            for (final entry in controllers.entries)
              TextField(
                controller: entry.value,
                maxLength: 32,
                decoration: InputDecoration(
                  labelText: entry.key == 'sample_code'
                      ? AppLocalizations.of(dialogContext).applicationSampleCode
                      : AppLocalizations.of(dialogContext)
                          .applicationSampleDate,
                ),
              ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext),
            child: Text(AppLocalizations.of(dialogContext).cancel),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(
              dialogContext,
              {
                for (final entry in controllers.entries)
                  if (entry.value.text.trim().isNotEmpty)
                    entry.key: entry.value.text.trim(),
              },
            ),
            child: Text(AppLocalizations.of(dialogContext).continueAction),
          ),
        ],
      ),
    );
    for (final controller in controllers.values) {
      controller.dispose();
    }
    if (corrections == null || corrections.isEmpty || !mounted) return;
    setState(() => _working = true);
    try {
      _draft = await _repo.correctSyntheticSample(
        draftId: draft.id,
        documentId: item.documentId,
        expectedVersion: draft.version,
        referenceId: reference.referenceId,
        corrections: corrections,
      );
      await _loadChecklist();
      _review = null;
    } catch (_) {
      if (mounted) {
        setState(() => _error = AppLocalizations.of(context).applicationError);
      }
    } finally {
      if (mounted) setState(() => _working = false);
    }
  }

  Future<void> _deleteDraft() async {
    final draft = _draft;
    if (draft == null || draft.status != 'draft' || _working) return;
    final accepted = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(AppLocalizations.of(context).applicationDeleteDraft),
        content: Text(AppLocalizations.of(context).applicationDeleteConfirm),
        actions: [
          TextButton(
              onPressed: () => Navigator.pop(context, false),
              child: Text(AppLocalizations.of(context).cancel)),
          FilledButton(
              onPressed: () => Navigator.pop(context, true),
              child: Text(AppLocalizations.of(context).applicationDeleteDraft)),
        ],
      ),
    );
    if (accepted != true) return;
    setState(() => _working = true);
    try {
      await _repo.deleteDraft(draft.id, draft.version);
      ref.invalidate(applicationDraftsProvider);
      if (mounted) context.go('/activity');
    } catch (_) {
      if (mounted) {
        setState(() => _error = AppLocalizations.of(context).applicationError);
      }
    } finally {
      if (mounted) setState(() => _working = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final draft = _draft;
    final uid = ref.watch(authRepositoryProvider).currentUser?.uid;
    final pendingState =
        uid == null ? null : ref.watch(pendingDraftSyncProvider(uid));
    final pendingItems = ref.read(draftSyncCoordinatorProvider);

    if (_loading) {
      return Scaffold(
        appBar: AppBar(title: Text(l10n.applicationsTitle)),
        body: Center(
            child: Semantics(
                label: l10n.loading, child: const CircularProgressIndicator())),
      );
    }
    if (_error != null && (_template == null || draft == null)) {
      return Scaffold(
        appBar: AppBar(title: Text(l10n.applicationsTitle)),
        body: _ErrorPanel(message: _error!, onRetry: _initialize),
      );
    }
    if (_template == null || draft == null) {
      return Scaffold(
          appBar: AppBar(),
          body: _ErrorPanel(
              message: l10n.applicationError, onRetry: _initialize));
    }

    final pending = pendingState?.asData?.value
        .where((item) => item.draftId == draft.id)
        .firstOrNull;
    return Scaffold(
      appBar: AppBar(
        title: Text(_template!.title(draft.language)),
        actions: [
          if (draft.status == 'draft')
            IconButton(
              tooltip: l10n.applicationDeleteDraft,
              onPressed: _working ? null : _deleteDraft,
              icon: const Icon(Icons.delete_outline_rounded),
            ),
        ],
      ),
      body: Column(
        children: [
          if (pending?.conflicted == true)
            _NoticePanel(
              icon: Icons.sync_problem_rounded,
              message: l10n.applicationConflict,
              actionLabel: l10n.applicationUseLatest,
              onAction: () async {
                final discardLocal = await showDialog<bool>(
                  context: context,
                  builder: (dialogContext) => AlertDialog(
                    title: Text(l10n.applicationConflict),
                    content: Text(l10n.applicationConflictConfirm),
                    actions: [
                      TextButton(
                        onPressed: () => Navigator.pop(dialogContext, false),
                        child: Text(l10n.cancel),
                      ),
                      FilledButton(
                        onPressed: () => Navigator.pop(dialogContext, true),
                        child: Text(l10n.applicationUseLatest),
                      ),
                    ],
                  ),
                );
                if (discardLocal != true) return;
                if (uid != null) {
                  await pendingItems.discardConflict(uid, draft.id);
                  ref.invalidate(pendingDraftSyncProvider(uid));
                }
                final updated = await _repo.getDraft(draft.id);
                if (mounted) setState(() => _draft = updated);
              },
            )
          else if (pending != null)
            _NoticePanel(
              icon: Icons.cloud_upload_outlined,
              message: l10n.applicationPendingSync,
              actionLabel: l10n.applicationSyncNow,
              onAction: () async {
                if (uid != null) await pendingItems.syncPending(uid);
                if (mounted) {
                  _draft = await _repo.getDraft(draft.id);
                  setState(() {});
                }
              },
            ),
          _WorkflowSteps(
              step: _step,
              labels: [
                l10n.applicationForm,
                l10n.applicationDocuments,
                l10n.applicationReview
              ],
              onSelect: (next) {
                if (next == 0) setState(() => _step = 0);
                if (next == 1) setState(() => _step = 1);
                if (next == 2) unawaited(_validateAndReview());
              }),
          if (_error != null)
            _ErrorPanel(message: _error!, onRetry: _initialize, compact: true),
          Expanded(
            child: IndexedStack(
              index: _step,
              children: [
                _buildForm(l10n),
                _buildDocuments(l10n),
                _buildReview(l10n),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildForm(AppLocalizations l10n) {
    final template = _template!;
    final draft = _draft!;
    final values = _draft!.answers;
    final language = draft.language;
    return ListView(
      padding: const EdgeInsets.all(AppConstants.pagePadding),
      children: [
        GovSaviStatusBadge.warning(label: template.disclaimer(language)),
        const SizedBox(height: AppConstants.spaceMd),
        for (final section in template.sections) ...[
          Text(section.title(language),
              style: Theme.of(context).textTheme.titleLarge),
          const SizedBox(height: AppConstants.spaceSm),
          for (final fieldId in section.fieldIds)
            if (template.field(fieldId) case final field?
                when _isVisible(field, values))
              Padding(
                padding: const EdgeInsets.only(bottom: AppConstants.spaceMd),
                child: _buildField(field, language, values, l10n),
              ),
        ],
        const SizedBox(height: AppConstants.spaceMd),
        Row(
          children: [
            Expanded(
              child: OutlinedButton.icon(
                onPressed: _working ? null : _saveDraft,
                icon: const Icon(Icons.save_outlined),
                label: Text(l10n.applicationSave),
              ),
            ),
            const SizedBox(width: AppConstants.spaceSm),
            Expanded(
              child: FilledButton(
                onPressed: _working
                    ? null
                    : () async {
                        await _saveDraft();
                        if (_error == null && mounted) {
                          setState(() => _step = 1);
                        }
                      },
                child: Text(l10n.applicationContinue),
              ),
            ),
          ],
        ),
      ],
    );
  }

  Widget _buildField(FormFieldModel field, String language,
      Map<String, dynamic> values, AppLocalizations l10n) {
    final label = field.label(language);
    final errorCode = _fieldErrors[field.fieldId];
    final errorText =
        errorCode == null ? null : '${l10n.applicationRequired} · $errorCode';
    final control = switch (field.fieldType) {
      'boolean' => SwitchListTile(
          contentPadding: EdgeInsets.zero,
          title: Text(label),
          subtitle:
              field.help(language).isEmpty ? null : Text(field.help(language)),
          value: values[field.fieldId] == true,
          onChanged: _working
              ? null
              : (value) => setState(() {
                    _draft = _draft!.copyWith(
                        answers: {..._draft!.answers, field.fieldId: value});
                    _review = null;
                  }),
        ),
      'select' => DropdownButtonFormField<String>(
          initialValue: values[field.fieldId] is String
              ? values[field.fieldId] as String
              : null,
          decoration: InputDecoration(
              labelText: label,
              helperText: field.help(language),
              errorText: errorText),
          items: field.options
              .map((option) => DropdownMenuItem(
                  value: option.value, child: Text(option.label(language))))
              .toList(),
          onChanged: _working
              ? null
              : (value) {
                  if (value != null) {
                    setState(() {
                      _draft = _draft!.copyWith(
                          answers: {..._draft!.answers, field.fieldId: value});
                      _review = null;
                    });
                  }
                },
        ),
      'date' => TextFormField(
          controller: _controller(field.fieldId),
          readOnly: true,
          onTap: _working
              ? null
              : () async {
                  final selected = await showDatePicker(
                      context: context,
                      initialDate: DateTime.now(),
                      firstDate: DateTime(1900),
                      lastDate: DateTime(2100));
                  if (selected != null) {
                    setState(() {
                      _controller(field.fieldId).text =
                          '${selected.year.toString().padLeft(4, '0')}-${selected.month.toString().padLeft(2, '0')}-${selected.day.toString().padLeft(2, '0')}';
                      _review = null;
                    });
                  }
                },
          decoration: InputDecoration(
              labelText: label,
              helperText: field.help(language),
              errorText: errorText,
              suffixIcon: const Icon(Icons.calendar_today_outlined)),
        ),
      _ => TextFormField(
          controller: _controller(field.fieldId),
          enabled: !_working,
          keyboardType:
              field.fieldType == 'integer' || field.fieldType == 'decimal'
                  ? const TextInputType.numberWithOptions(decimal: true)
                  : TextInputType.text,
          maxLines: field.fieldType == 'textarea' ? 4 : 1,
          maxLength: field.maxLength,
          decoration: InputDecoration(
              labelText: label,
              helperText: field.help(language),
              errorText: errorText),
          onChanged: (_) => setState(() => _review = null),
        ),
    };
    return Semantics(container: true, label: label, child: control);
  }

  TextEditingController _controller(String id) =>
      _controllers.putIfAbsent(id, () => TextEditingController());

  Widget _buildDocuments(AppLocalizations l10n) {
    final checklist = _checklist;
    if (checklist == null) return Center(child: Text(l10n.loading));
    final quality = checklist.qualityGuidance['items'] as List? ?? const [];
    return ListView(
      padding: const EdgeInsets.all(AppConstants.pagePadding),
      children: [
        GovSaviStatusBadge.warning(label: checklist.disclaimer),
        const SizedBox(height: AppConstants.spaceMd),
        for (final item in checklist.items) ...[
          GovSaviCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Icon(item.status == 'checked'
                      ? Icons.check_circle
                      : Icons.description_outlined),
                  const SizedBox(width: AppConstants.spaceSm),
                  Expanded(
                      child: Text(item.name,
                          style: Theme.of(context).textTheme.titleMedium)),
                  if (item.isMandatory) Text(l10n.applicationRequired),
                ]),
                if (item.description?.isNotEmpty == true) ...[
                  const SizedBox(height: AppConstants.spaceSm),
                  Text(item.description!),
                ],
                if (item.reference != null) ...[
                  const SizedBox(height: AppConstants.spaceSm),
                  Text(
                      '${l10n.applicationSaved}: ${item.reference!.kind} · ${item.reference!.referenceId}'),
                ],
                if (item.sampleExtraction != null) ...[
                  const SizedBox(height: AppConstants.spaceSm),
                  Text(
                      'Synthetic sample fields: ${item.sampleExtraction!['fields']}'),
                ],
                const SizedBox(height: AppConstants.spaceSm),
                Wrap(
                    spacing: AppConstants.spaceSm,
                    runSpacing: AppConstants.spaceSm,
                    children: [
                      if (item.sampleAvailable && item.status == 'missing')
                        OutlinedButton.icon(
                            onPressed: _working
                                ? null
                                : () => _useSyntheticSample(item),
                            icon: const Icon(Icons.science_outlined),
                            label: Text(l10n.applicationUseSample)),
                      if (item.status != 'checked')
                        FilledButton.tonalIcon(
                            onPressed: _working
                                ? null
                                : () => _updateDocument(item, 'checked'),
                            icon: const Icon(Icons.check_rounded),
                            label: Text(l10n.applicationMarkReady)),
                      if (item.status == 'checked')
                        OutlinedButton.icon(
                            onPressed: _working
                                ? null
                                : () => _updateDocument(item, 'missing'),
                            icon: const Icon(Icons.undo_rounded),
                            label: Text(l10n.applicationMissing)),
                      if (item.reference != null &&
                          item.sampleExtraction != null)
                        OutlinedButton.icon(
                          onPressed: _working
                              ? null
                              : () => _correctSyntheticSample(item),
                          icon: const Icon(Icons.edit_outlined),
                          label: Text(l10n.applicationCorrectSample),
                        ),
                    ]),
              ],
            ),
          ),
          const SizedBox(height: AppConstants.spaceSm),
        ],
        if (checklist.items.isEmpty)
          GovSaviCard(child: Text(l10n.applicationNoItems)),
        Text(checklist.sourceName,
            style: Theme.of(context).textTheme.titleMedium),
        Text('${checklist.verificationStatus} · ${checklist.lastReviewedDate}'),
        if (checklist.sourceUrl != null) SelectableText(checklist.sourceUrl!),
        const SizedBox(height: AppConstants.spaceSm),
        for (final item in quality.whereType<String>()) Text('• $item'),
        const SizedBox(height: AppConstants.spaceLg),
        FilledButton(
            onPressed: _working ? null : () => _validateAndReview(),
            child: Text(l10n.applicationContinue)),
      ],
    );
  }

  Widget _buildReview(AppLocalizations l10n) {
    final review = _review;
    if (review == null) {
      return Center(
          child: OutlinedButton.icon(
              onPressed: _working ? null : _validateAndReview,
              icon: const Icon(Icons.fact_check_outlined),
              label: Text(l10n.applicationReview)));
    }
    final template = _template!;
    final allMissing = [
      ...review.missingFieldIds,
      ...review.missingDocumentIds
    ];
    final confirmed = review.confirmationValid;
    return ListView(
      padding: const EdgeInsets.all(AppConstants.pagePadding),
      children: [
        GovSaviStatusBadge.warning(label: review.disclaimer),
        const SizedBox(height: AppConstants.spaceMd),
        Text(
            review.isComplete
                ? l10n.applicationMarkReady
                : l10n.applicationMissing,
            style: Theme.of(context).textTheme.headlineSmall),
        Text('Version ${review.draftVersion}'),
        const SizedBox(height: AppConstants.spaceMd),
        Text(l10n.applicationReviewAnswers,
            style: Theme.of(context).textTheme.titleMedium),
        for (final field in template.fields)
          if (_draft!.answers[field.fieldId] != null)
            _ReviewLine(
              label:
                  '${field.label(_draft!.language)}: ${_draft!.answers[field.fieldId]}',
              icon: Icons.check_circle_outline,
              ok: true,
            ),
        const SizedBox(height: AppConstants.spaceMd),
        for (final fieldId in review.missingFieldIds)
          _ReviewLine(
              label:
                  template.field(fieldId)?.label(_draft!.language) ?? fieldId,
              icon: Icons.error_outline,
              ok: false),
        for (final invalid in review.invalidFields)
          _ReviewLine(
            label:
                '${template.field(invalid['field_id'] as String? ?? '')?.label(_draft!.language) ?? invalid['field_id']} · ${invalid['code']}',
            icon: Icons.error_outline,
            ok: false,
          ),
        for (final documentId in review.missingDocumentIds)
          _ReviewLine(
              label: _checklist?.items
                      .where((item) => item.documentId == documentId)
                      .firstOrNull
                      ?.name ??
                  documentId,
              icon: Icons.description_outlined,
              ok: false),
        if (allMissing.isEmpty)
          _ReviewLine(
              label: l10n.applicationMarkReady,
              icon: Icons.check_circle_outline,
              ok: true),
        if (!confirmed && review.isComplete) ...[
          const SizedBox(height: AppConstants.spaceMd),
          CheckboxListTile(
            value: _citizenConfirmed,
            onChanged: _working
                ? null
                : (value) => setState(() => _citizenConfirmed = value ?? false),
            title: Text(l10n.applicationConfirmationText),
            controlAffinity: ListTileControlAffinity.leading,
            contentPadding: EdgeInsets.zero,
          ),
          FilledButton(
              onPressed: _working || !_citizenConfirmed ? null : _confirmReview,
              child: Text(l10n.applicationReviewConfirm)),
        ],
        if (confirmed) ...[
          const SizedBox(height: AppConstants.spaceMd),
          GovSaviStatusBadge.verified(label: l10n.applicationReviewConfirm),
          const SizedBox(height: AppConstants.spaceMd),
          FilledButton.icon(
            onPressed: _working ? null : _submit,
            icon: _working
                ? const SizedBox.square(
                    dimension: 20,
                    child: CircularProgressIndicator(strokeWidth: 2))
                : const Icon(Icons.send_outlined),
            label: Text(l10n.applicationSubmit),
          ),
        ],
      ],
    );
  }
}

class _WorkflowSteps extends StatelessWidget {
  const _WorkflowSteps(
      {required this.step, required this.labels, required this.onSelect});
  final int step;
  final List<String> labels;
  final ValueChanged<int> onSelect;
  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.symmetric(
            horizontal: AppConstants.pagePadding,
            vertical: AppConstants.spaceSm),
        child: SegmentedButton<int>(
          segments: [
            for (var i = 0; i < labels.length; i++)
              ButtonSegment(
                  value: i,
                  label: Text(labels[i],
                      maxLines: 1, overflow: TextOverflow.ellipsis))
          ],
          selected: {step},
          onSelectionChanged: (value) => onSelect(value.first),
          showSelectedIcon: false,
        ),
      );
}

class _ReviewLine extends StatelessWidget {
  const _ReviewLine(
      {required this.label, required this.icon, required this.ok});
  final String label;
  final IconData icon;
  final bool ok;
  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.symmetric(vertical: AppConstants.spaceXs),
        child: Semantics(
            label: label,
            child: GovSaviCard(
                child: Row(children: [
              Icon(icon,
                  color: ok
                      ? Theme.of(context).colorScheme.primary
                      : Theme.of(context).colorScheme.error),
              const SizedBox(width: AppConstants.spaceSm),
              Expanded(child: Text(label))
            ]))),
      );
}

class _NoticePanel extends StatelessWidget {
  const _NoticePanel(
      {required this.icon,
      required this.message,
      required this.actionLabel,
      required this.onAction});
  final IconData icon;
  final String message;
  final String actionLabel;
  final VoidCallback onAction;
  @override
  Widget build(BuildContext context) => Material(
        color: Theme.of(context).colorScheme.tertiaryContainer,
        child: Padding(
            padding: const EdgeInsets.all(AppConstants.spaceSm),
            child: Row(children: [
              Icon(icon),
              const SizedBox(width: AppConstants.spaceSm),
              Expanded(child: Text(message)),
              TextButton(onPressed: onAction, child: Text(actionLabel))
            ])),
      );
}

class _ErrorPanel extends StatelessWidget {
  const _ErrorPanel(
      {required this.message, required this.onRetry, this.compact = false});
  final String message;
  final Future<void> Function() onRetry;
  final bool compact;
  @override
  Widget build(BuildContext context) => Padding(
        padding: EdgeInsets.all(
            compact ? AppConstants.spaceSm : AppConstants.pagePadding),
        child: Row(mainAxisAlignment: MainAxisAlignment.center, children: [
          Expanded(child: Text(message, textAlign: TextAlign.center)),
          IconButton(
              tooltip: AppLocalizations.of(context).retry,
              onPressed: onRetry,
              icon: const Icon(Icons.refresh_rounded))
        ]),
      );
}
