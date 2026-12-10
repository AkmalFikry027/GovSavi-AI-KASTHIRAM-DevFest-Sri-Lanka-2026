# GovSavi

<div align="center">

**An Inclusive AI Government Service Companion**

_Helping every citizen identify, understand, prepare for, and access government services._

</div>

## About the Project

GovSavi is a voice-first, citizen-friendly government service assistant. Governments around the world are becoming increasingly digital, but many citizens still struggle to navigate unfamiliar websites, official terminology, document requirements, forms, and eligibility rules.

GovSavi reverses this responsibility: instead of asking citizens to adapt to complex technology, the application adapts to their needs. It supports the complete citizen journey—from identifying a need to successfully accessing a government service.

This project retains a voice-first application assistant, reusable form engine, and practical government service modules, while expanding the product vision around accessibility, inclusion, and real-world service completion.

> **Implementation status:** The current backend provides a minimal FastAPI application and health endpoint, with locally verified container targets. Flutter initialization, Firebase/Firestore integration, authentication, Gemini integration, and citizen service workflows are not implemented. Feature and architecture descriptions below express product direction, not shipped capabilities.

## The Problem

Digital government platforms commonly expect citizens to:

- Know which service they need
- Navigate complex government websites
- Understand official terminology
- Determine eligibility requirements
- Prepare the correct documents
- Complete and submit forms independently

These barriers disproportionately affect people with limited digital literacy, disabilities, language differences, unreliable internet access, or limited technical confidence.

## Our Vision

GovSavi acts as a supportive guide throughout the citizen journey:

1. **Understand the need** through natural voice or text conversation.
2. **Identify likely services** using Gemini AI and function calling.
3. **Explain eligibility and requirements** in clear, accessible language.
4. **Help collect and verify information** with a reusable form engine.
5. **Identify missing or unreadable documents** using multimodal AI.
6. **Guide document preparation** step by step.
7. **Provide offline access** to reviewed public information.
8. **Help users continue their application** when they are ready.

## Key Features

- **Voice-first assistance** for hands-free and accessible interaction
- **Natural language service discovery** for citizens who do not know official service names
- **Gemini-powered reasoning** using structured function calling
- **Document understanding** for IDs, forms, certificates, and supporting documents
- **Reusable government form engine** for consistent application experiences
- **Step-by-step guidance** for eligibility, document preparation, and submission
- **Clear, jargon-free explanations** localized for citizens
- **Multiple government service modules** for common citizen needs
- **Offline public content** for low-connectivity environments
- **Localized interface** using Flutter localization and ARB resources
- **Accessibility-oriented design** using Material 3 and inclusive interaction patterns
- **Secure authentication** through Firebase Authentication
- **Cloud data storage** through Cloud Firestore
- **Local notifications** for application reminders and follow-up guidance

## Core Modules

The exact service catalog can be expanded by the project team, but the recommended module areas include:

- Citizen identity and registration services
- Social welfare and benefits services
- Healthcare and medical support services
- Education and student services
- Employment and livelihood services
- Documents, certificates, permits, and local government services

## Technology Stack

| Layer | Technology |
|---|---|
| Coding agent | Google Antigravity |
| Version control | Git and GitHub |
| Mobile application | Flutter |
| Frontend language | Dart |
| Backend | Python 3.12 and FastAPI |
| API communication | REST API |
| AI reasoning | Google Gemini API |
| AI orchestration | Gemini function calling |
| Document understanding | Gemini multimodal API |
| Speech-to-text | Google-compatible speech service |
| Text-to-speech | Google-compatible TTS service |
| Authentication | Firebase Authentication |
| Database | Cloud Firestore |
| State management | Riverpod |
| Navigation | GoRouter |
| Localization | Flutter localization and ARB |
| Offline public content | Local JSON and local storage |
| Notifications | Flutter local notifications |
| RAG | Reviewed knowledge and metadata retrieval |
| Backend deployment | Google Cloud Run |
| CI/CD | GitHub Actions |
| UI design | Material 3 and a custom design system |
| API testing | Postman and Swagger UI |
| Backend testing | Pytest |
| Frontend testing | Flutter Test |

## System Architecture

```text
Citizen
  |
  | Voice or Text
  v
Flutter Mobile Application
  |-- Riverpod state management
  |-- GoRouter navigation
  |-- ARB localization
  |-- Local JSON and offline storage
  |-- Firebase Authentication
  |
  | REST API
  v
FastAPI Backend
  |-- Gemini function calling
  |-- Gemini multimodal document understanding
  |-- Reviewed knowledge retrieval
  |-- Form and eligibility logic
  |-- Service metadata
  |
  +--> Cloud Firestore
  +--> Google Cloud services
```

## AI and RAG Approach

GovSavi should use a controlled retrieval approach rather than relying on general model knowledge alone.

- Public service information is reviewed and curated before use.
- Knowledge content is stored with service, region, eligibility, and version metadata.
- Gemini retrieves or evaluates relevant approved content.
- Function calling maps citizen intents to structured service workflows.
- Multimodal APIs analyze document images and extracted text.
- AI responses identify uncertainty and direct users to official sources when required.
- The system avoids presenting unverified information as an official decision.

## Accessibility Principles

- Support voice, text, and touch interaction
- Use plain and culturally appropriate language
- Provide text-to-speech for guidance
- Use speech-to-text for low-literacy and hands-free use
- Maintain readable text sizes and strong visual contrast
- Support keyboard and assistive technology navigation
- Reduce form complexity through step-based workflows
- Offer localization and regional language support
- Keep essential public content available offline

## Repository Structure

The repository is organized by application and supporting services:

```text
.
├── apps/mobile/              # Flutter mobile application
├── backend/                  # FastAPI services
├── docs/                     # Architecture and product documentation
├── .github/workflows/        # CI/CD automation
└── README.md
```

## Getting Started

The backend's Docker Compose workflow is documented below. Flutter development remains a separate native workflow. The general prerequisites are:

- Docker Desktop with Linux containers (recommended for backend work)
- Flutter SDK
- Dart SDK
- Python 3.12 for the optional native backend workflow
- A Firebase project
- Google Cloud credentials
- A Gemini API key
- Git and GitHub

Firebase, Google Cloud, and Gemini credentials are needed only for workflows that integrate those services, not for the local backend health and test checks. Keep secrets such as API keys and service-account credentials outside source control.

### Backend

The backend is a Python 3.12 FastAPI service. Docker Compose is the recommended local workflow; from the repository root:

```bash
docker compose config --quiet
docker compose up --build
```

In another terminal, run the checks in the development container:

```bash
docker compose run --rm backend python -m pip check
docker compose run --rm backend python -m pytest -q
docker compose run --rm backend python -m ruff check .
docker compose run --rm backend python -m ruff format --check .
docker compose run --rm backend python -m mypy app
docker compose run --rm backend python -m pip_audit --strict --desc on
```

The Compose service publishes only to localhost. See [Docker setup](docs/development/docker-setup.md) and [container security status](docs/security/container-security.md) for the pinned Linux base image, architecture notes, and verification limits. Local health and test checks do not require Firebase, Firestore, Gemini, or credentials.

### Mobile application

A conventional Flutter setup will follow this pattern:

```bash
cd apps/mobile
flutter pub get
flutter run
```

## Environment Variables

Example backend variables:

```env
GEMINI_API_KEY=your_gemini_api_key
FIREBASE_PROJECT_ID=your_firebase_project_id
GOOGLE_APPLICATION_CREDENTIALS=path_to_service_account.json
```

Example frontend configuration should be stored using the platform's secure and standard Firebase/Flutter configuration workflow.

## Testing

### Backend

```bash
docker compose run --rm backend python -m pytest -q
```

### Mobile application

```bash
cd apps/mobile
flutter test
```

API behavior can also be explored through Swagger UI or tested with Postman.

## Deployment

- Deploy the FastAPI backend as a containerized service on Google Cloud Run.
- Build and distribute the Flutter application through appropriate mobile release channels.
- Configure Firebase Authentication and Cloud Firestore for the target environment.
- Use GitHub Actions for automated testing and deployments.
- Use environment-specific secrets for API keys and cloud credentials.

## Security and Privacy

Government service applications handle sensitive citizen information. GovSavi should:

- Minimize collected personal data
- Use authenticated access for protected operations
- Protect credentials and API keys
- Apply least-privilege cloud permissions
- Validate and sanitize API input
- Avoid logging sensitive document content
- Use secure data retention and deletion policies
- Clearly distinguish guidance from an official government decision

## Contributing

Contributions are welcome. Please follow these basic guidelines:

1. Fork the repository.
2. Create a focused feature branch.
3. Follow existing Dart and Python conventions.
4. Add or update tests for behavioral changes.
5. Open a pull request with a clear description and screenshots when relevant.

## License

Add the project's chosen license information here before public distribution.

## Acknowledgements

Built for improving citizen access to government services through inclusive, accessible, and AI-assisted experiences.
