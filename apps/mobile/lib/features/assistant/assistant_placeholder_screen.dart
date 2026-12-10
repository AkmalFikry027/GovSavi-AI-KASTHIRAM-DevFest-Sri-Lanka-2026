import 'package:material_ui/material_ui.dart';
import 'package:govsavi_mobile/core/constants/app_constants.dart';
import 'package:govsavi_mobile/core/widgets/govsavi_widgets.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';

/// Placeholder GovAI screen (`F14`) gated on backend `POST /api/v1/assistant/answers`.
class AssistantPlaceholderScreen extends StatelessWidget {
  const AssistantPlaceholderScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final theme = Theme.of(context);

    return Scaffold(
      appBar: AppBar(title: Text(l10n.govAiPlaceholderTitle)),
      body: Padding(
        padding: const EdgeInsets.all(AppConstants.pagePadding),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            GovSaviStatusBadge.warning(
              label: l10n.serverHealthOffline,
            ),
            const SizedBox(height: AppConstants.spaceMd),
            GovSaviCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    l10n.govAiPlaceholderTitle,
                    style: theme.textTheme.titleLarge,
                  ),
                  const SizedBox(height: AppConstants.spaceSm),
                  Text(
                    l10n.govAiPlaceholderBody,
                    style: theme.textTheme.bodyMedium,
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
