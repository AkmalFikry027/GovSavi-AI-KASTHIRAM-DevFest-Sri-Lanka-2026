import 'package:material_ui/material_ui.dart';
import 'package:govsavi_mobile/core/constants/app_constants.dart';
import 'package:govsavi_mobile/core/widgets/govsavi_widgets.dart';
import 'package:govsavi_mobile/l10n/app_localizations.dart';

/// Placeholder Activity screen (`F16`–`F22`) gated on application & submission APIs.
class ActivityPlaceholderScreen extends StatelessWidget {
  const ActivityPlaceholderScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final theme = Theme.of(context);

    return Scaffold(
      appBar: AppBar(title: Text(l10n.activityPlaceholderTitle)),
      body: Padding(
        padding: const EdgeInsets.all(AppConstants.pagePadding),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            GovSaviStatusBadge.warning(
              label: l10n.applicationBackendPending,
            ),
            const SizedBox(height: AppConstants.spaceMd),
            GovSaviCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    l10n.activityPlaceholderTitle,
                    style: theme.textTheme.titleLarge,
                  ),
                  const SizedBox(height: AppConstants.spaceSm),
                  Text(
                    l10n.activityPlaceholderBody,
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
