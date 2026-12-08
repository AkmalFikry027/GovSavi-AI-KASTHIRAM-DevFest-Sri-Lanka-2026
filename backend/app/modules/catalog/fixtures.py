"""Synthetic demonstration fixtures for the Government Service Catalogue.

These fixtures represent verified reference metadata for key Sri Lankan government
departments and services (Immigration, Inland Revenue, Registrar General, Pensions).
All records are explicitly labelled with DEMO ONLY notices.
"""

from app.modules.catalog.models import (
    Department,
    DocumentRequirement,
    EligibilityCriterion,
    FeeItem,
    FeeStructure,
    GovernmentService,
    MultilingualText,
    ServiceCategory,
    SourceMetadata,
    VerificationStatus,
)


def get_demo_departments() -> list[Department]:
    return [
        Department(
            department_id="dept_immigration",
            code="DIE",
            name=MultilingualText(
                en="Department of Immigration and Emigration",
                si="ආගමන හා විගමන දෙපාර්තමේන්තුව",
                ta="குடிவரவு மற்றும் குடியகல்வு திணைக்களம்",
            ),
            description=MultilingualText(
                en=(
                    "Responsible for issuing Sri Lankan passports, visas, citizenship "
                    "documentation, and border immigration control."
                ),
                si=(
                    "ශ්‍රී ලාංකික විදේශ ගමන් බලපත්‍ර, වීසා, පුරවැසි ලියකියවිලි නිකුත් කිරීම සහ "
                    "දේශසීමා ආගමන පාලනය සඳහා වගකිව යුතුය."
                ),
                ta=(
                    "இலங்கை கடவுச்சீட்டுகள், விசாக்கள், பிரஜாவுரிமை ஆவணங்கள் வழங்குதல் மற்றும் "
                    "எல்லை குடிவரவு கட்டுப்பாட்டுக்கு பொறுப்பானது."
                ),
            ),
            contact_email="controller@immigration.gov.lk",
            contact_phone="+94-11-5329000",
            official_website="https://www.immigration.gov.lk",
            office_address=MultilingualText(
                en="'Suhurupaya', Subhuthipura Road, Battaramulla, Sri Lanka",
                si="'සුහුරුපාය', සුභූතිපුර පාර, බත්තරමුල්ල, ශ්‍රී ලංකාව",
                ta="'சுஹுருபாய', சுபூதிபுர வீதி, பத்தரமுல்ல, இலங்கை",
            ),
            is_active=True,
            source_metadata=SourceMetadata(
                source_name="Department of Immigration and Emigration Official Portal",
                source_url="https://www.immigration.gov.lk",
                last_reviewed_date="2026-01-15",
                verification_status=VerificationStatus.SYNTHETIC_DEMO,
                effective_date="2024-01-01",
                disclaimer=(
                    "DEMO ONLY — NOT AN OFFICIAL GOVERNMENT SERVICE. For demonstration and "
                    "prototyping purposes only."
                ),
            ),
        ),
        Department(
            department_id="dept_inland_revenue",
            code="IRD",
            name=MultilingualText(
                en="Inland Revenue Department",
                si="දේශීය ආදායම් දෙපාර්තමේන්තුව",
                ta="உள்நாட்டு இறைவரித் திணைக்களம்",
            ),
            description=MultilingualText(
                en=(
                    "Administers taxation policies, Taxpayer Identification Numbers (TIN), Income "
                    "Tax, and Value Added Tax in Sri Lanka."
                ),
                si=(
                    "ශ්‍රී ලංකාවේ බදු ප්‍රතිපත්ති, බදු ගෙවන්නා හඳුනාගැනීමේ අංක (TIN), ආදායම් බදු සහ "
                    "එකතු කළ අගය මත බදු පාලනය කරයි."
                ),
                ta=(
                    "இலங்கையில் வரிவிதிப்புக் கொள்கைகள், வரி செலுத்துவோர் அடையாள இலக்கங்கள் (TIN), "
                    "வருமான வரி மற்றும் பெறுமதி சேர்க்கப்பட்ட வரிகளை நிர்வகிக்கிறது."
                ),
            ),
            contact_email="info@ird.gov.lk",
            contact_phone="+94-11-2135135",
            official_website="https://www.ird.gov.lk",
            office_address=MultilingualText(
                en=(
                    "Inland Revenue Building, Sir Chittampalam A. Gardiner Mawatha, "
                    "Colombo 02, Sri Lanka"
                ),
                si="දේශීය ආදායම් ගොඩනැගිල්ල, ශ්‍රීමත් චිත්තම්පලම් ඒ. ගාඩිනර් මාවත, කොළඹ 02, ශ්‍රී ලංකාව",
                ta="உள்நாட்டு இறைவரிக் கட்டடம், சேர் சிற்றம்பலம் ஏ. கார்டினர் மாவத்தை, கொழும்பு 02, இலங்கை",
            ),
            is_active=True,
            source_metadata=SourceMetadata(
                source_name="Inland Revenue Department Sri Lanka Official Gazette & Portal",
                source_url="https://www.ird.gov.lk",
                last_reviewed_date="2026-01-15",
                verification_status=VerificationStatus.SYNTHETIC_DEMO,
                effective_date="2024-01-01",
                disclaimer=(
                    "DEMO ONLY — NOT AN OFFICIAL GOVERNMENT SERVICE. For demonstration and "
                    "prototyping purposes only."
                ),
            ),
        ),
        Department(
            department_id="dept_registrar_general",
            code="RGD",
            name=MultilingualText(
                en="Registrar General's Department",
                si="රෙජිස්ට්‍රාර් ජනරාල් දෙපාර්තමේන්තුව",
                ta="பதிவாளர் நாயகம் திணைக்களம்",
            ),
            description=MultilingualText(
                en=(
                    "Custodians of civil registration records including births, marriages, deaths, "
                    "and land registrations across Sri Lanka."
                ),
                si="ශ්‍රී ලංකාව පුරා උපත්, විවාහ, මරණ සහ ඉඩම් ලියාපදිංචි කිරීම් ඇතුළු සිවිල් ලියාපදිංචි වාර්තාවල භාරකරුවන් වේ.",
                ta=(
                    "இலங்கை முழுவதும் பிறப்புக்கள், திருமணங்கள், இறப்புக்கள் மற்றும் காணிப் "
                    "பதிவுகள் உட்பட சிவில் பதிவு ஆவணங்களின் பாதுகாவலர்கள்."
                ),
            ),
            contact_email="info@rgd.gov.lk",
            contact_phone="+94-11-2889511",
            official_website="https://www.rgd.gov.lk",
            office_address=MultilingualText(
                en="No. 234/A3, Denzil Kobbekaduwa Mawatha, Battaramulla, Sri Lanka",
                si="නො. 234/ඒ3, ඩෙන්සිල් කොබ්බෑකඩුව මාවත, බත්තරමුල්ල, ශ්‍රී ලංකාව",
                ta="இல. 234/ஏ3, டென்சில் கொப்பேகடுவ மாவத்தை, பத்தரமுல்ல, இலங்கை",
            ),
            is_active=True,
            source_metadata=SourceMetadata(
                source_name="Registrar General's Department Sri Lanka Official Documentation",
                source_url="https://www.rgd.gov.lk",
                last_reviewed_date="2026-01-15",
                verification_status=VerificationStatus.SYNTHETIC_DEMO,
                effective_date="2023-01-01",
                disclaimer=(
                    "DEMO ONLY — NOT AN OFFICIAL GOVERNMENT SERVICE. For demonstration and "
                    "prototyping purposes only."
                ),
            ),
        ),
        Department(
            department_id="dept_pensions",
            code="DOP",
            name=MultilingualText(
                en="Department of Pensions",
                si="විශ්‍රාම වැටුප් දෙපාර්තමේන්තුව",
                ta="ஓய்வூதியத் திணைக்களம்",
            ),
            description=MultilingualText(
                en=(
                    "Administers pension schemes, gratuity disbursements, and welfare services for "
                    "retired Sri Lankan public sector officers."
                ),
                si=(
                    "විශ්‍රාමික ශ්‍රී ලාංකික රාජ්‍ය අංශයේ නිලධාරීන් සඳහා විශ්‍රාම වැටුප් ක්‍රම, "
                    "පාරිතෝෂික ගෙවීම් සහ සුබසාධන සේවා පරිපාලනය කරයි."
                ),
                ta=(
                    "ஓய்வுபெற்ற இலங்கை அரச துறை அதிகாரிகளுக்கான ஓய்வூதியத் திட்டங்கள், பணிக்கொடை "
                    "கொடுப்பனவுகள் மற்றும் நலன்புரி சேவைகளை நிர்வகிக்கிறது."
                ),
            ),
            contact_email="pensions@sltnet.lk",
            contact_phone="+94-11-2324911",
            official_website="https://www.pensions.gov.lk",
            office_address=MultilingualText(
                en="Maligawatta, Colombo 10, Sri Lanka",
                si="මාලිගාවත්ත, කොළඹ 10, ශ්‍රී ලංකාව",
                ta="மாளிகாவத்தை, கொழும்பு 10, இலங்கை",
            ),
            is_active=True,
            source_metadata=SourceMetadata(
                source_name="Department of Pensions Sri Lanka Official Guidelines",
                source_url="https://www.pensions.gov.lk",
                last_reviewed_date="2026-01-15",
                verification_status=VerificationStatus.SYNTHETIC_DEMO,
                effective_date="2023-01-01",
                disclaimer=(
                    "DEMO ONLY — NOT AN OFFICIAL GOVERNMENT SERVICE. For demonstration and "
                    "prototyping purposes only."
                ),
            ),
        ),
    ]


def get_demo_services() -> list[GovernmentService]:
    return [
        GovernmentService(
            service_id="srv_passport_ordinary",
            department_id="dept_immigration",
            category=ServiceCategory.IDENTITY_AND_TRAVEL,
            title=MultilingualText(
                en="Application for an All-Countries Sri Lankan Passport",
                si="සියලු රටවල් සඳහා වලංගු ශ්‍රී ලාංකික විදේශ ගමන් බලපත්‍රය අයදුම් කිරීම",
                ta="அனைத்து நாடுகளுக்குமான இலங்கை கடவுச்சீட்டு விண்ணப்பம்",
            ),
            description=MultilingualText(
                en=(
                    "Issuance of a standard machine-readable/e-passport for Sri Lankan citizens "
                    "travelling overseas for employment, study, or tourism."
                ),
                si=(
                    "රැකියා, අධ්‍යාපනය හෝ සංචාරක කටයුතු සඳහා විදේශගත වන ශ්‍රී ලාංකික පුරවැසියන් "
                    "සඳහා සම්මත විදේශ ගමන් බලපත්‍රයක් නිකුත් කිරීම."
                ),
                ta=(
                    "தொழில், கல்வி அல்லது சுற்றுலாவுக்காக வெளிநாடு செல்லும் இலங்கை பிரஜைகளுக்கான "
                    "நிலையான கடவுச்சீட்டு வழங்கல்."
                ),
            ),
            eligibility=[
                EligibilityCriterion(
                    criterion_id="crit_sl_citizen",
                    description=MultilingualText(
                        en=(
                            "Applicant must be a recognized citizen of Sri Lanka by birth or "
                            "registration."
                        ),
                        si="අයදුම්කරු උපතින් හෝ ලියාපදිංචියෙන් ශ්‍රී ලංකාවේ පිළිගත් පුරවැසියෙකු විය යුතුය.",
                        ta="விண்ணப்பதாரர் பிறப்பால் அல்லது பதிவினால் இலங்கைப் பிரஜையாக இருத்தல் வேண்டும்.",
                    ),
                ),
                EligibilityCriterion(
                    criterion_id="crit_age",
                    description=MultilingualText(
                        en="Applicants under 16 years must apply as minors with parental consent.",
                        si=(
                            "වයස අවුරුදු 16ට අඩු අයදුම්කරුවන් දෙමාපියන්ගේ කැමැත්ත ඇතිව "
                            "බාලවයස්කරුවන් ලෙස අයදුම් කළ යුතුය."
                        ),
                        ta=(
                            "16 வயதுக்குட்பட்ட விண்ணப்பதாரர்கள் பெற்றோரின் சம்மதத்துடன் இளையோராக "
                            "விண்ணப்பிக்க வேண்டும்."
                        ),
                    ),
                ),
            ],
            required_documents=[
                DocumentRequirement(
                    document_id="doc_nic",
                    name=MultilingualText(
                        en="National Identity Card (Original and clear copy)",
                        si="ජාතික හැඳුනුම්පත (මුල් පිටපත සහ පැහැදිලි පිටපත)",
                        ta="தேசிய அடையாள அட்டை (மூலமும் தெளிவான பிரதியும்)",
                    ),
                    description=MultilingualText(
                        en="Department for Registration of Persons issued National Identity Card.",
                        si="පුද්ගලයින් ලියාපදිංචි කිරීමේ දෙපාර්තමේන්තුව විසින් නිකුත් කරන ලද ජාතික හැඳුනුම්පත.",
                        ta="ஆட்பதிவுத் திணைக்களத்தால் வழங்கப்பட்ட தேசிய அடையாள அட்டை.",
                    ),
                    is_mandatory=True,
                    sample_available=True,
                ),
                DocumentRequirement(
                    document_id="doc_birth_cert",
                    name=MultilingualText(
                        en="Original Birth Certificate",
                        si="මුල් උප්පැන්න සහතිකය",
                        ta="மூல பிறப்புச் சான்றிதழ்",
                    ),
                    description=MultilingualText(
                        en=(
                            "Certified copy issued within 3 months by the relevant Divisional "
                            "Secretariat."
                        ),
                        si="අදාළ ප්‍රාදේශීය ලේකම් කාර්යාලය විසින් මාස 3ක් ඇතුළත නිකුත් කරන ලද සහතික කළ පිටපත.",
                        ta="சம்பந்தப்பட்ட பிரதேச செயலகத்தினால் 3 மாதங்களுக்குள் வழங்கப்பட்ட சான்றளிக்கப்பட்ட பிரதி.",
                    ),
                    is_mandatory=True,
                    sample_available=True,
                ),
                DocumentRequirement(
                    document_id="doc_photo_receipt",
                    name=MultilingualText(
                        en="Digital Studio Photograph Acknowledgement Receipt",
                        si="ඩිජිටල් ඡායාරූප ලැබීම් පිළිගැනීමේ රිසිට්පත",
                        ta="டிஜிட்டல் புகைப்பட ஒப்புதல் ரசீது",
                    ),
                    description=MultilingualText(
                        en=(
                            "Acquired from an authorized photo studio meeting ICAO biometric "
                            "standards."
                        ),
                        si="ICAO ජෛවමිතික ප්‍රමිතීන්ට අනුකූල බලයලත් ඡායාරූප ශාලාවකින් ලබාගත් ලියවිල්ල.",
                        ta=(
                            "ICAO உயிரியல் அளவீட்டுத் தரங்களை பூர்த்தி செய்யும் அங்கீகரிக்கப்பட்ட "
                            "புகைப்பட நிலையத்திலிருந்து பெறப்பட்டது."
                        ),
                    ),
                    is_mandatory=True,
                ),
            ],
            fee_structure=FeeStructure(
                is_free=False,
                fees=[
                    FeeItem(
                        fee_type=MultilingualText(
                            en="Normal Service Processing Fee",
                            si="සාමාන්‍ය සේවා සැකසුම් ගාස්තුව",
                            ta="வழமையான சேவை செயலாக்கக் கட்டணம்",
                        ),
                        amount_lkr=10000.0,
                    ),
                    FeeItem(
                        fee_type=MultilingualText(
                            en="Urgent One-Day Service Fee",
                            si="එක්දින හදිසි සේවා ගාස්තුව",
                            ta="ஒரு நாள் அவசர சேவைக் கட்டணம்",
                        ),
                        amount_lkr=20000.0,
                    ),
                ],
                payment_methods=["cash", "bank_deposit", "online"],
            ),
            processing_time=MultilingualText(
                en="30 working days for Normal Service; 1 working day for Urgent One-Day Service.",
                si="සාමාන්‍ය සේවාව සඳහා වැඩ කරන දින 30ක්; හදිසි එක්දින සේවාව සඳහා වැඩ කරන දින 1ක්.",
                ta="வழமையான சேவைக்கு 30 வேலை நாட்கள்; ஒரு நாள் அவசர சேவைக்கு 1 வேலை நாள்.",
            ),
            application_methods=["in_person", "online"],
            official_url="https://www.immigration.gov.lk/pages_e.php?id=14",
            search_keywords=[
                "passport",
                "travel",
                "visa",
                "immigration",
                "foreign",
                "all countries",
                "විදේශ ගමන් බලපත්‍රය",
                "පාස්පෝට්",
                "ආගමන",
                "විගමන",
                "கடவுச்சீட்டு",
                "பயண ஆவணம்",
                "குடிவரவு",
            ],
            is_published=True,
            is_demo=True,
            source_metadata=SourceMetadata(
                source_name="Department of Immigration & Emigration Official Procedure",
                source_url="https://www.immigration.gov.lk",
                last_reviewed_date="2026-01-15",
                verification_status=VerificationStatus.SYNTHETIC_DEMO,
                effective_date="2024-01-01",
                disclaimer=(
                    "DEMO ONLY — NOT AN OFFICIAL GOVERNMENT SERVICE. For demonstration and "
                    "prototyping purposes only."
                ),
            ),
        ),
        GovernmentService(
            service_id="srv_tin_registration",
            department_id="dept_inland_revenue",
            category=ServiceCategory.TAX_AND_REVENUE,
            title=MultilingualText(
                en="Registration for Taxpayer Identification Number (TIN)",
                si="බදු ගෙවන්නා හඳුනාගැනීමේ අංකය (TIN) ලියාපදිංචි කිරීම",
                ta="வரி செலுத்துவோர் அடையாள இலக்க (TIN) பதிவு",
            ),
            description=MultilingualText(
                en=(
                    "Mandatory registration for all Sri Lankan citizens aged 18 and over to obtain "
                    "a 9-digit unique Taxpayer Identification Number."
                ),
                si=(
                    "අවුරුදු 18 හෝ ඊට වැඩි සියලුම ශ්‍රී ලාංකික පුරවැසියන් සඳහා ඉලක්කම් 9ක අනන්‍ය "
                    "බදු ගෙවන්නා හඳුනාගැනීමේ අංකයක් ලබා ගැනීමේ අනිවාර්ය ලියාපදිංචිය."
                ),
                ta=(
                    "18 வயதும் அதற்கு மேற்பட்ட அனைத்து இலங்கை பிரஜைகளுக்கும் 9 இலக்க தனித்துவமான "
                    "வரி செலுத்துவோர் அடையாள இலக்கத்தைப் பெறுவதற்கான கட்டாயப் பதிவு."
                ),
            ),
            eligibility=[
                EligibilityCriterion(
                    criterion_id="crit_age_18",
                    description=MultilingualText(
                        en=(
                            "Any individual who has attained 18 years of age or earns taxable "
                            "income in Sri Lanka."
                        ),
                        si="වයස අවුරුදු 18 සම්පූර්ණ කළ හෝ ශ්‍රී ලංකාව තුළ බද්දට යටත් ආදායමක් ලබන ඕනෑම පුද්ගලයෙක්.",
                        ta=(
                            "18 வயதை அடைந்த அல்லது இலங்கையில் வரிக்கு உட்பட்ட வருமானம் ஈட்டும் "
                            "எந்தவொரு தனிநபரும்."
                        ),
                    ),
                )
            ],
            required_documents=[
                DocumentRequirement(
                    document_id="doc_nic_or_passport",
                    name=MultilingualText(
                        en="National Identity Card (NIC) or Valid Passport",
                        si="ජාතික හැඳුනුම්පත (NIC) හෝ වලංගු විදේශ ගමන් බලපත්‍රය",
                        ta="தேசிய அடையாள அட்டை (NIC) அல்லது செல்லுபடியாகும் கடவுச்சீட்டு",
                    ),
                    is_mandatory=True,
                ),
                DocumentRequirement(
                    document_id="doc_billing_proof",
                    name=MultilingualText(
                        en="Proof of Residential Address (Utility Bill or Bank Statement)",
                        si="පදිංචි ලිපිනය සනාථ කිරීමේ ලියවිල්ල (ජල/විදුලි බිල්පත හෝ බැංකු ප්‍රකාශය)",
                        ta="வதிவிட முகவரிச் சான்று (பயன்பாட்டு கட்டணப் பட்டியல் அல்லது வங்கி அறிக்கை)",
                    ),
                    is_mandatory=False,
                ),
            ],
            fee_structure=FeeStructure(
                is_free=True,
                fees=[],
                payment_methods=[],
            ),
            processing_time=MultilingualText(
                en=(
                    "Immediate for online portal registration; 2-3 working days if submitted "
                    "manually."
                ),
                si="මාර්ගගත පද්ධතිය ඔස්සේ ක්ෂණිකව; අතින් භාර දෙන්නේ නම් වැඩ කරන දින 2-3ක්.",
                ta="இணையத்தளப் பதிவுக்கு உடனடியாக; நேரடியாக சமர்ப்பித்தால் 2-3 வேலை நாட்கள்.",
            ),
            application_methods=["online", "in_person"],
            official_url="https://www.ird.gov.lk/en/eservices/sitepages/tin_registration.aspx",
            search_keywords=[
                "tin",
                "tax",
                "ramis",
                "inland revenue",
                "income tax",
                "taxpayer",
                "ird",
                "බදු",
                "ටින්",
                "දේශීය ආදායම්",
                "ආදායම් බදු",
                "வரி",
                "வருமான வரி",
                "உள்நாட்டு இறைவரி",
            ],
            is_published=True,
            is_demo=True,
            source_metadata=SourceMetadata(
                source_name="Inland Revenue Act No. 24 of 2017 & Gazette Notifications",
                source_url="https://www.ird.gov.lk",
                last_reviewed_date="2026-01-15",
                verification_status=VerificationStatus.SYNTHETIC_DEMO,
                effective_date="2024-01-01",
                disclaimer=(
                    "DEMO ONLY — NOT AN OFFICIAL GOVERNMENT SERVICE. For demonstration and "
                    "prototyping purposes only."
                ),
            ),
        ),
        GovernmentService(
            service_id="srv_birth_certificate_copy",
            department_id="dept_registrar_general",
            category=ServiceCategory.CIVIL_REGISTRATION,
            title=MultilingualText(
                en="Issuance of Certified Copy of Birth Certificate",
                si="උප්පැන්න සහතිකයේ සහතික කළ පිටපතක් ලබා ගැනීම",
                ta="பிறப்புச் சான்றிதழின் சான்றளிக்கப்பட்ட பிரதியைப் பெறுதல்",
            ),
            description=MultilingualText(
                en=(
                    "Requesting an official certified extract or true copy of an existing "
                    "registered Sri Lankan birth record."
                ),
                si="දැනට ලියාපදිංචි කර ඇති ශ්‍රී ලාංකික උප්පැන්න වාර්තාවක නිල සහතික කළ පිටපතක් ලබා ගැනීම.",
                ta=(
                    "ஏற்கனவே பதிவுசெய்யப்பட்ட இலங்கை பிறப்புப் பதிவின் உத்தியோகபூர்வ "
                    "சான்றளிக்கப்பட்ட பிரதியைப் பெறுதல்."
                ),
            ),
            eligibility=[
                EligibilityCriterion(
                    criterion_id="crit_legitimate_interest",
                    description=MultilingualText(
                        en=(
                            "Applicant must be the certificate owner, parent, guardian, or an "
                            "authorized attorney-at-law/representative."
                        ),
                        si="අයදුම්කරු සහතිකයේ හිමිකරු, දෙමාපියන්, භාරකරු හෝ බලයලත් නීතිඥවරයෙකු/නියෝජිතයෙකු විය යුතුය.",
                        ta=(
                            "விண்ணப்பதாரர் சான்றிதழின் உரிமையாளர், பெற்றோர், பாதுகாவலர் அல்லது "
                            "அங்கீகரிக்கப்பட்ட பிரதிநிதியாக இருக்க வேண்டும்."
                        ),
                    ),
                )
            ],
            required_documents=[
                DocumentRequirement(
                    document_id="doc_app_form_b63",
                    name=MultilingualText(
                        en="Completed Application Form B 63",
                        si="සම්පූර්ණ කරන ලද බී 63 අයදුම්පත",
                        ta="பூர்த்தி செய்யப்பட்ட பி 63 விண்ணப்பப் படிவம்",
                    ),
                    is_mandatory=True,
                    sample_available=True,
                ),
                DocumentRequirement(
                    document_id="doc_applicant_nic",
                    name=MultilingualText(
                        en="Applicant's National Identity Card",
                        si="අයදුම්කරුගේ ජාතික හැඳුනුම්පත",
                        ta="விண்ணப்பதாரரின் தேசிய அடையாள அட்டை",
                    ),
                    is_mandatory=True,
                ),
            ],
            fee_structure=FeeStructure(
                is_free=False,
                fees=[
                    FeeItem(
                        fee_type=MultilingualText(
                            en="Standard Search & Copy Fee",
                            si="සම්මත සෙවුම් සහ පිටපත් ගාස්තුව",
                            ta="வழமையான தேடல் மற்றும் பிரதிக் கட்டணம்",
                        ),
                        amount_lkr=100.0,
                    ),
                    FeeItem(
                        fee_type=MultilingualText(
                            en="Expedited Divisional Secretariat Delivery",
                            si="ප්‍රාදේශීය ලේකම් කාර්යාල කඩිනම් සේවා ගාස්තුව",
                            ta="பிரதேச செயலக அவசர விநியோகக் கட்டணம்",
                        ),
                        amount_lkr=200.0,
                    ),
                ],
                payment_methods=["cash", "online"],
            ),
            processing_time=MultilingualText(
                en=(
                    "Same-day at Divisional Secretariat; 3 to 7 working days via registered "
                    "post or online application."
                ),
                si="ප්‍රාදේශීය ලේකම් කාර්යාලයේදී එදිනම; ලියාපදිංචි තැපෑල හෝ මාර්ගගත ක්‍රමය ඔස්සේ වැඩ කරන දින 3-7ක්.",
                ta="பிரதேச செயலகத்தில் அன்றைய தினமே; பதிவுத் தபால் அல்லது இணையவழி ஊடாக 3 முதல் 7 வேலை நாட்கள்.",
            ),
            application_methods=["in_person", "online", "post"],
            official_url="https://www.rgd.gov.lk",
            search_keywords=[
                "birth certificate",
                "birth",
                "certificate",
                "registrar general",
                "civil status",
                "උප්පැන්න සහතිකය",
                "උපත",
                "සහතික",
                "රෙජිස්ට්‍රාර්",
                "பிறப்புச் சான்றிதழ்",
                "பிறப்பு",
                "பதிவாளர்",
            ],
            is_published=True,
            is_demo=True,
            source_metadata=SourceMetadata(
                source_name="Registrar General's Department Official Guidelines",
                source_url="https://www.rgd.gov.lk",
                last_reviewed_date="2026-01-15",
                verification_status=VerificationStatus.SYNTHETIC_DEMO,
                effective_date="2023-01-01",
                disclaimer=(
                    "DEMO ONLY — NOT AN OFFICIAL GOVERNMENT SERVICE. For demonstration and "
                    "prototyping purposes only."
                ),
            ),
        ),
        GovernmentService(
            service_id="srv_senior_pension",
            department_id="dept_pensions",
            category=ServiceCategory.SOCIAL_WELFARE_AND_PENSIONS,
            title=MultilingualText(
                en="Civil Service Retirement Pension Application",
                si="රාජ්‍ය සේවා විශ්‍රාම වැටුප් අයදුම්පත",
                ta="அரச சேவை ஓய்வூதிய விண்ணப்பம்",
            ),
            description=MultilingualText(
                en=(
                    "Processing retirement pension monthly allowance for permanent public sector "
                    "employees completing mandatory service duration."
                ),
                si="අනිවාර්ය සේවා කාලය සම්පූර්ණ කරන ස්ථිර රාජ්‍ය අංශයේ සේවකයින් සඳහා මාසික විශ්‍රාම වැටුප් දීමනාව සැකසීම.",
                ta=(
                    "கட்டாய சேவை காலத்தை நிறைவு செய்யும் நிரந்தர அரச துறை ஊழியர்களுக்கான மாதாந்த "
                    "ஓய்வூதிய கொடுப்பனவை செயலாக்குதல்."
                ),
            ),
            eligibility=[
                EligibilityCriterion(
                    criterion_id="crit_tenure",
                    description=MultilingualText(
                        en=(
                            "Must be a confirmed, pensionable Sri Lankan government employee with "
                            "minimum statutory active service years."
                        ),
                        si=(
                            "අවම ව්‍යවස්ථාපිත සේවා කාලයක් සහිත ස්ථිර, විශ්‍රාම වැටුප් හිමි ශ්‍රී "
                            "ලාංකික රජයේ සේවකයෙකු විය යුතුය."
                        ),
                        ta=(
                            "குறைந்தபட்ச சட்டபூர்வ சேவைக் காலத்தைக் கொண்ட நிரந்தர, ஓய்வூதியத்திற்கு "
                            "தகுதியுடைய இலங்கை அரசாங்க ஊழியராக இருத்தல் வேண்டும்."
                        ),
                    ),
                )
            ],
            required_documents=[
                DocumentRequirement(
                    document_id="doc_pension_form_258",
                    name=MultilingualText(
                        en="Completed Pension Application Form General 258",
                        si="සම්පූර්ණ කරන ලද පොදු 258 විශ්‍රාම වැටුප් අයදුම්පත",
                        ta="பூர்த்தி செய்யப்பட்ட பொது 258 ஓய்வூதிய விண்ணப்பப் படிவம்",
                    ),
                    is_mandatory=True,
                ),
                DocumentRequirement(
                    document_id="doc_service_sheet",
                    name=MultilingualText(
                        en="Certified Service Record Book or Summary Sheet",
                        si="සහතික කළ සේවා සටහන් පොත හෝ සාරාංශ පත්‍රිකාව",
                        ta="சான்றளிக்கப்பட்ட சேவைப் பதிவு புத்தகம் அல்லது சுருக்கத் தாள்",
                    ),
                    is_mandatory=True,
                ),
                DocumentRequirement(
                    document_id="doc_bank_passbook",
                    name=MultilingualText(
                        en="Bank Passbook Copy (showing pensioner's account name and number)",
                        si="බැංකු පොතේ පිටපත (විශ්‍රාමිකයාගේ ගිණුම් නම සහ අංකය සහිත)",
                        ta=(
                            "வங்கி கணக்குப் புத்தகப் பிரதி (ஓய்வூதியதாரரின் கணக்கு பெயர் மற்றும் "
                            "இலக்கத்தைக் காட்டும்)"
                        ),
                    ),
                    is_mandatory=True,
                ),
            ],
            fee_structure=FeeStructure(
                is_free=True,
                fees=[],
                payment_methods=[],
            ),
            processing_time=MultilingualText(
                en=(
                    "Submitted 3 months prior to retirement; processing finalized within 30 "
                    "days of retirement date."
                ),
                si="විශ්‍රාම යාමට මාස 3කට පෙර ඉදිරිපත් කළ යුතුය; විශ්‍රාම ගිය දින සිට දින 30ක් ඇතුළත අවසන් කරනු ලැබේ.",
                ta=(
                    "ஓய்வு பெறுவதற்கு 3 மாதங்களுக்கு முன்னர் சமர்ப்பிக்கப்பட வேண்டும்; ஓய்வு பெற்ற "
                    "திகதியிலிருந்து 30 நாட்களுக்குள் இறுதி செய்யப்படும்."
                ),
            ),
            application_methods=["in_person"],
            official_url="https://www.pensions.gov.lk",
            search_keywords=[
                "pension",
                "retirement",
                "civil service",
                "gratuity",
                "dop",
                "senior",
                "විශ්‍රාම වැටුප්",
                "විශ්‍රාම",
                "රාජ්‍ය සේවා",
                "පාරිතෝෂික",
                "ஓய்வூதியம்",
                "ஓய்வு",
                "அரச சேவை",
            ],
            is_published=True,
            is_demo=True,
            source_metadata=SourceMetadata(
                source_name="Minutes on Pensions & Circulars of Department of Pensions",
                source_url="https://www.pensions.gov.lk",
                last_reviewed_date="2026-01-15",
                verification_status=VerificationStatus.SYNTHETIC_DEMO,
                effective_date="2023-01-01",
                disclaimer=(
                    "DEMO ONLY — NOT AN OFFICIAL GOVERNMENT SERVICE. For demonstration and "
                    "prototyping purposes only."
                ),
            ),
        ),
        # An unpublished service fixture for testing publication filter
        GovernmentService(
            service_id="srv_draft_unreleased_scheme",
            department_id="dept_immigration",
            category=ServiceCategory.IDENTITY_AND_TRAVEL,
            title=MultilingualText(
                en="Draft Unreleased Digital Nomad Visa Scheme",
                si="කෙටුම්පත් ඩිජිටල් නෝමැඩ් වීසා ක්‍රමය",
                ta="வரைவு டிஜிட்டல் நாடோடி விசா திட்டம்",
            ),
            description=MultilingualText(
                en="Internal draft scheme undergoing policy review.",
                si="ප්‍රතිපත්ති සමාලෝචනය වෙමින් පවතින අභ්‍යන්තර කෙටුම්පතකි.",
                ta="கொள்கை மதிப்பாய்வில் உள்ள உள் வரைவுத் திட்டம்.",
            ),
            eligibility=[],
            required_documents=[],
            fee_structure=FeeStructure(is_free=True, fees=[]),
            processing_time=MultilingualText(en="Under review"),
            application_methods=[],
            official_url=None,
            search_keywords=["nomad", "visa", "draft"],
            is_published=False,  # UNPUBLISHED
            is_demo=True,
            source_metadata=SourceMetadata(
                source_name="Internal Policy Draft",
                source_url=None,
                last_reviewed_date="2026-01-15",
                verification_status=VerificationStatus.UNVERIFIED,
                disclaimer="DEMO ONLY — NOT AN OFFICIAL GOVERNMENT SERVICE.",
            ),
        ),
    ]
