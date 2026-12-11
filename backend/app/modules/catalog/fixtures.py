"""Demonstration fixtures for the Government Service Catalogue.

Official verification is recorded per item. Records without an accessible,
authoritative procedure remain explicitly unverified.
"""

from app.modules.catalog.models import (
    ApplicationStep,
    Department,
    DocumentRequirement,
    EligibilityCriterion,
    FeeItem,
    FeeStructure,
    FeeVerificationStatus,
    GovernmentService,
    MultilingualText,
    ServiceCategory,
    SourceMetadata,
    SourceReference,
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
        Department(
            department_id="dept_registration_of_persons",
            code="DRP",
            name=MultilingualText(
                en="Department for Registration of Persons",
                si="පුද්ගලයන් ලියාපදිංචි කිරීමේ දෙපාර්තමේන්තුව",
                ta="ஆட்களைப் பதிவு செய்யும் திணைக்களம்",
            ),
            description=MultilingualText(
                en=(
                    "Department responsible for registration of persons and national identity "
                    "cards."
                ),
                si="පුද්ගලයන් ලියාපදිංචි කිරීම සහ ජාතික හැඳුනුම්පත් සම්බන්ධ දෙපාර්තමේන්තුව.",
                ta="ஆட்கள் பதிவு மற்றும் தேசிய அடையாள அட்டைகள் தொடர்பான திணைக்களம்.",
            ),
            official_website="https://drp.gov.lk/",
            is_active=True,
            record_version=1,
            record_updated_date="2026-12-08",
            source_metadata=SourceMetadata(
                source_name="Department for Registration of Persons official website",
                source_url="https://drp.gov.lk/",
                last_reviewed_date="2026-12-08",
                verification_status=VerificationStatus.VERIFIED_OFFICIAL,
                source_references=[
                    SourceReference(
                        title="Department for Registration of Persons",
                        url="https://drp.gov.lk/",
                        accessed_date="2026-12-08",
                    )
                ],
                disclaimer=(
                    "Prototype catalogue record. The department website is an official source; "
                    "this record is not an official government channel."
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
                        en="Original birth certificate and a photocopy.",
                        si="මුල් උප්පැන්න සහතිකය සහ එහි ඡායා පිටපතක්.",
                        ta="பிறப்புச் சான்றிதழின் மூலமும் ஒரு ஒளிநகலும்.",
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
            application_steps=[
                ApplicationStep(
                    step_number=1,
                    title=MultilingualText(en="Prepare the application"),
                    description=MultilingualText(
                        en=(
                            "Complete the current passport application form and obtain the photo "
                            "studio acknowledgement."
                        ),
                        si="වත්මන් විදේශ ගමන් බලපත්‍ර අයදුම්පත සම්පූර්ණ කර ඡායාරූප ශාලාවේ පිළිගැනීමේ පත්‍රය ලබාගන්න.",
                        ta=(
                            "தற்போதைய கடவுச்சீட்டு விண்ணப்பத்தைப் பூர்த்தி செய்து புகைப்பட நிலைய "
                            "ஒப்புதல் சீட்டைப் பெறவும்."
                        ),
                    ),
                ),
                ApplicationStep(
                    step_number=2,
                    title=MultilingualText(en="Gather supporting documents"),
                    description=MultilingualText(
                        en=(
                            "Bring the original birth certificate and NIC with photocopies, any "
                            "current passport with a biodata-page copy, and supporting documents "
                            "where applicable."
                        )
                    ),
                ),
                ApplicationStep(
                    step_number=3,
                    title=MultilingualText(en="Submit and pay"),
                    description=MultilingualText(
                        en=(
                            "Submit the completed application at the Department head office, a "
                            "listed regional office, or a Sri Lankan mission. Pay the applicable "
                            "normal or urgent fee. Online submission is available only to people "
                            "who have previously obtained a passport; check the Department site "
                            "for current eligibility and appointment instructions."
                        ),
                        si=(
                            "සම්පූර්ණ කළ අයදුම්පත දෙපාර්තමේන්තු ප්‍රධාන කාර්යාලයට, ලැයිස්තුගත "
                            "ප්‍රාදේශීය කාර්යාලයකට හෝ ශ්‍රී ලංකා දූත මණ්ඩලයකට භාර දෙන්න. පෙර "
                            "විදේශ ගමන් බලපත්‍රයක් ලබාගත් අයට පමණක් මාර්ගගත අයදුම් කිරීමේ "
                            "පහසුකම ඇත; නවතම සුදුසුකම් සහ හමුවීම් උපදෙස් දෙපාර්තමේන්තු වෙබ් "
                            "අඩවියෙන් බලන්න."
                        ),
                        ta=(
                            "பூர்த்தி செய்த விண்ணப்பத்தை திணைக்களத் தலைமை அலுவலகம், பட்டியலிடப்பட்ட "
                            "பிராந்திய அலுவலகம் அல்லது இலங்கைத் தூதரகத்தில் சமர்ப்பிக்கவும். முன்பு "
                            "கடவுச்சீட்டு பெற்றவர்களுக்கு மட்டுமே இணையவழி விண்ணப்பம் கிடைக்கும்; "
                            "தற்போதைய தகுதி மற்றும் சந்திப்பு வழிமுறைகளை திணைக்கள இணையதளத்தில் "
                            "சரிபார்க்கவும்."
                        ),
                    ),
                ),
                ApplicationStep(
                    step_number=4,
                    title=MultilingualText(en="Receive the passport"),
                    description=MultilingualText(
                        en=(
                            "The Department lists 30 working days for normal service and same-day "
                            "same-day service for urgent applications. Online applicants should "
                            "follow the current Department appointment and delivery instructions. "
                            "Confirm the current collection "
                            "instructions when applying."
                        ),
                        si=(
                            "දෙපාර්තමේන්තුව සාමාන්‍ය සේවාව සඳහා වැඩ කරන දින 30ක් සහ හදිසි සේවාව "
                            "සඳහා එදිනම සේවාවක් සඳහන් කරයි. මාර්ගගත අයදුම්කරුවන් වත්මන් "
                            "හමුවීම් සහ බෙදාහැරීමේ උපදෙස් අනුගමනය කළ යුතුය."
                        ),
                        ta=(
                            "திணைக்களம் வழமையான சேவைக்கு 30 வேலை நாட்களையும் அவசர சேவைக்கு அதே "
                            "நாளையும் குறிப்பிடுகிறது. இணையவழி விண்ணப்பதாரர்கள் தற்போதைய சந்திப்பு "
                            "மற்றும் விநியோக வழிமுறைகளைப் பின்பற்ற வேண்டும்."
                        ),
                    ),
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
                        notes=MultilingualText(
                            en=(
                                "The Issue of Passports page lists LKR 20,000 for urgent office "
                                "service; the online application guide lists a different urgent "
                                "fee. Confirm the current fee for the chosen route."
                            ),
                            si=(
                                "විදේශ ගමන් බලපත්‍ර නිකුත් කිරීමේ පිටුව කාර්යාල හදිසි සේවාවට "
                                "රු. 20,000ක් සඳහන් කරයි; මාර්ගගත මාර්ගෝපදේශයේ වෙනත් හදිසි "
                                "ගාස්තුවක් ඇත. තෝරාගත් ක්‍රමයට අදාළ වත්මන් ගාස්තුව තහවුරු කරන්න."
                            ),
                            ta=(
                                "கடவுச்சீட்டு வழங்கல் பக்கம் அலுவலக அவசர சேவைக்கு ரூ. 20,000 எனக் "
                                "குறிப்பிடுகிறது; இணையவழி வழிகாட்டியில் வேறு அவசரக் கட்டணம் உள்ளது. "
                                "தேர்ந்தெடுத்த முறைக்கான தற்போதைய கட்டணத்தை உறுதிப்படுத்தவும்."
                            ),
                        ),
                    ),
                ],
                verification_status=FeeVerificationStatus.UNVERIFIED,
                payment_methods=[],
            ),
            processing_time=MultilingualText(
                en=(
                    "For applications submitted at a Department office, the Department lists "
                    "30 working days for Normal Service and same-day service for Urgent Basis. "
                    "Online processing and delivery follow separate current instructions."
                ),
                si=(
                    "දෙපාර්තමේන්තු කාර්යාලයකට භාරදෙන අයදුම්පත් සඳහා සාමාන්‍ය සේවාවට වැඩ කරන "
                    "දින 30ක් සහ හදිසි සේවාවට එදිනම සේවාවක් දෙපාර්තමේන්තුව සඳහන් කරයි. "
                    "මාර්ගගත අයදුම්පත් සඳහා වෙනම වත්මන් උපදෙස් අදාළ වේ."
                ),
                ta=(
                    "திணைக்கள அலுவலகத்தில் சமர்ப்பிக்கும் விண்ணப்பங்களுக்கு வழமையான சேவைக்கு "
                    "30 வேலை நாட்களையும் அவசர சேவைக்கு அதே நாளையும் திணைக்களம் குறிப்பிடுகிறது. "
                    "இணையவழி விண்ணப்பங்களுக்கு தனியான தற்போதைய வழிமுறைகள் பொருந்தும்."
                ),
            ),
            application_methods=["online", "in_person"],
            official_url="https://www.immigration.gov.lk/pages_e.php?id=8",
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
                source_name="Department of Immigration and Emigration — Issue of Passports",
                source_url="https://www.immigration.gov.lk/pages_e.php?id=8",
                last_reviewed_date="2026-12-11",
                review_due_date="2027-03-11",
                verification_status=VerificationStatus.VERIFIED_OFFICIAL,
                source_references=[
                    SourceReference(
                        title="Issue of Passports",
                        url="https://www.immigration.gov.lk/pages_e.php?id=8",
                        accessed_date="2026-12-11",
                    ),
                    SourceReference(
                        title="Online passport submission eligibility and appointments",
                        url="https://www.immigration.gov.lk/pages_e.php?id=65",
                        accessed_date="2026-12-11",
                    ),
                ],
                disclaimer=(
                    "Prototype service guide based on the cited official source. GovSavi is not "
                    "a government service; confirm current requirements with the Department."
                ),
            ),
            record_version=3,
            record_updated_date="2026-12-11",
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
                    "The Inland Revenue Department's registration guidance describes applying for "
                    "a Taxpayer Identification Number in person, by post, or online. Check the "
                    "current official guide for eligibility, documents, fees, and processing time."
                ),
            ),
            eligibility=[],
            required_documents=[],
            application_steps=[
                ApplicationStep(
                    step_number=1,
                    title=MultilingualText(en="Review the IRD registration guide"),
                    description=MultilingualText(
                        en=(
                            "Open the Inland Revenue Department's current TIN registration process "
                            "overview and detailed guide."
                        )
                    ),
                ),
                ApplicationStep(
                    step_number=2,
                    title=MultilingualText(en="Choose how to apply"),
                    description=MultilingualText(
                        en=(
                            "The IRD guide lists in-person, postal, and online "
                            "registration routes. "
                            "Follow the route-specific current instructions."
                        )
                    ),
                ),
                ApplicationStep(
                    step_number=3,
                    title=MultilingualText(en="Submit the registration request"),
                    description=MultilingualText(
                        en=(
                            "Provide only the information and documents required by the current "
                            "official guide."
                        )
                    ),
                ),
                ApplicationStep(
                    step_number=4,
                    title=MultilingualText(en="Follow the IRD's response"),
                    description=MultilingualText(
                        en=(
                            "Use the contact or status instructions in the official IRD guide; "
                            "this catalogue does not guarantee processing times."
                        )
                    ),
                ),
            ],
            fee_structure=FeeStructure(
                is_free=False,
                fees=[],
                verification_status=FeeVerificationStatus.NOT_LISTED,
                payment_methods=[],
            ),
            processing_time=MultilingualText(
                en=(
                    "Not stated in the reviewed official registration overview; confirm with "
                    "the IRD."
                ),
            ),
            application_methods=["online", "in_person", "post"],
            official_url="https://www.ird.gov.lk/en/eServices/sitepages/Registration.aspx?menuid=180101",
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
                source_name="Inland Revenue Department — Registration overview",
                source_url="https://www.ird.gov.lk/en/eServices/sitepages/Registration.aspx?menuid=180101",
                last_reviewed_date="2026-12-11",
                review_due_date="2027-03-11",
                verification_status=VerificationStatus.UNVERIFIED,
                source_references=[
                    SourceReference(
                        title="Registration process overview and quick guides",
                        url="https://www.ird.gov.lk/en/eServices/sitepages/Registration.aspx?menuid=180101",
                        accessed_date="2026-12-08",
                    ),
                ],
                disclaimer=(
                    "Only application channels were confirmed from the cited official page. "
                    "Eligibility, document, fee, and processing details remain unverified."
                ),
            ),
            record_version=2,
            record_updated_date="2026-12-08",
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
                    "Request a certified copy of an already registered birth certificate. "
                    "Availability, application routes, fees, and delivery options depend on the "
                    "record being available in the e-BMD system."
                ),
            ),
            eligibility=[],
            required_documents=[],
            application_steps=[
                ApplicationStep(
                    step_number=1,
                    title=MultilingualText(en="Check record availability"),
                    description=MultilingualText(
                        en=(
                            "Check the e-BMD portal or the relevant Divisional Secretariat. If "
                            "the record is not in e-BMD, apply through the Divisional Secretariat "
                            "where it was originally registered."
                        )
                    ),
                ),
                ApplicationStep(
                    step_number=2,
                    title=MultilingualText(en="Complete the application"),
                    description=MultilingualText(
                        en=(
                            "Submit accurate details in the online e-BMD application, or obtain "
                            "and complete the current form from a Divisional Secretariat."
                        )
                    ),
                ),
                ApplicationStep(
                    step_number=3,
                    title=MultilingualText(en="Pay the applicable fee"),
                    description=MultilingualText(
                        en=(
                            "The RGD lists LKR 120 per copy when certificate details are known, "
                            "or LKR 250 when a record search of up to two years is required. "
                            "Online applicants receive a payment link."
                        )
                    ),
                ),
                ApplicationStep(
                    step_number=4,
                    title=MultilingualText(en="Choose delivery or collection"),
                    description=MultilingualText(
                        en=(
                            "For local online applications, request postal delivery or collection "
                            "at the relevant Divisional Secretariat. The RGD states this online "
                            "process takes five working days."
                        )
                    ),
                ),
            ],
            fee_structure=FeeStructure(
                is_free=False,
                fees=[
                    FeeItem(
                        fee_type=MultilingualText(
                            en="Copy when certificate number and registration date are known",
                            si="සහතික අංකය සහ ලියාපදිංචි දිනය දන්නා විට එක් පිටපතක් සඳහා",
                            ta="சான்றிதழ் எண் மற்றும் பதிவு தேதி தெரிந்தால் ஒரு பிரதிக்கு",
                        ),
                        amount_lkr=120.0,
                        notes=MultilingualText(
                            en="Per copy when certificate number and registration date are known."
                        ),
                    ),
                    FeeItem(
                        fee_type=MultilingualText(
                            en="Copy when a record search of up to two years is required",
                            si="වසර දෙකක් දක්වා වාර්තා සෙවීමක් අවශ්‍ය විට එක් පිටපතක් සඳහා",
                            ta="இரண்டு ஆண்டுகள் வரை பதிவுத் தேடல் தேவைப்பட்டால் ஒரு பிரதிக்கு",
                        ),
                        amount_lkr=250.0,
                        notes=MultilingualText(
                            en="Per copy when a record search of up to two years is required."
                        ),
                    ),
                ],
                verification_status=FeeVerificationStatus.VERIFIED,
                payment_methods=["cash", "bank_deposit", "online"],
            ),
            processing_time=MultilingualText(
                en=(
                    "The RGD states five working days for local online applications; one-day "
                    "service is available at Divisional Secretariats when the record is in e-BMD."
                ),
            ),
            application_methods=["in_person", "online", "post"],
            official_url="https://www.rgd.gov.lk/web/index.php/en/services/civil-registration/birth/obtain-certified-copies-translations",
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
                source_name="Registrar General's Department — Certified Copies",
                source_url="https://www.rgd.gov.lk/web/index.php/en/services/civil-registration/birth/obtain-certified-copies-translations",
                last_reviewed_date="2026-12-08",
                review_due_date="2027-03-08",
                verification_status=VerificationStatus.VERIFIED_OFFICIAL,
                source_references=[
                    SourceReference(
                        title="Obtaining Certified and Translated Copies of Certificates",
                        url="https://www.rgd.gov.lk/web/index.php/en/services/civil-registration/birth/obtain-certified-copies-translations",
                        accessed_date="2026-12-08",
                    ),
                    SourceReference(
                        title="Fees Under Births and Deaths Registration Act",
                        url="https://www.rgd.gov.lk/web/index.php/en/services/civil-registration/birth/charges",
                        accessed_date="2026-12-08",
                    ),
                    SourceReference(
                        title="Request Certified Copies Online",
                        url="https://www.rgd.gov.lk/web/index.php/en/e-services/e-bmd/request-certified-copies-of-birth-marriage-and-death-certificates-online",
                        accessed_date="2026-12-08",
                    ),
                ],
                disclaimer=(
                    "Prototype service guide based on the cited official sources. GovSavi is not "
                    "a government service; confirm current requirements with the RGD."
                ),
            ),
            record_version=2,
            record_updated_date="2026-12-08",
        ),
        GovernmentService(
            service_id="srv_nic_application",
            department_id="dept_registration_of_persons",
            category=ServiceCategory.IDENTITY_AND_TRAVEL,
            title=MultilingualText(
                en="National Identity Card (NIC) Application",
                si="ජාතික හැඳුනුම්පත් (NIC) අයදුම් කිරීම",
                ta="தேசிய அடையாள அட்டை (NIC) விண்ணப்பம்",
            ),
            description=MultilingualText(
                en=(
                    "A prototype guide for NIC applications. The currently applicable "
                    "eligibility, supporting documents, fees, submission channels, and processing "
                    "times must be confirmed with the Department for Registration of Persons."
                ),
            ),
            eligibility=[],
            required_documents=[],
            application_steps=[
                ApplicationStep(
                    step_number=1,
                    title=MultilingualText(en="Identify the application type"),
                    description=MultilingualText(
                        en=(
                            "Confirm with the Department whether the request is for a first NIC, "
                            "replacement, or another service."
                        )
                    ),
                ),
                ApplicationStep(
                    step_number=2,
                    title=MultilingualText(en="Check current official instructions"),
                    description=MultilingualText(
                        en=(
                            "Use the Department's current application form and checklist. This "
                            "prototype does not verify required documents or fees."
                        )
                    ),
                ),
                ApplicationStep(
                    step_number=3,
                    title=MultilingualText(en="Submit as instructed"),
                    description=MultilingualText(
                        en=(
                            "Submit the completed request using the channel specified by the "
                            "Department or its authorized officials."
                        )
                    ),
                ),
                ApplicationStep(
                    step_number=4,
                    title=MultilingualText(en="Confirm collection or follow-up"),
                    description=MultilingualText(
                        en=(
                            "Ask the Department or authorized official how to confirm status and "
                            "receive the card."
                        )
                    ),
                ),
            ],
            fee_structure=FeeStructure(is_free=False, fees=[]),
            processing_time=MultilingualText(
                en="Not verified; confirm the current processing timeline with the Department."
            ),
            application_methods=[],
            official_url="https://drp.gov.lk/",
            search_keywords=[
                "nic",
                "national identity card",
                "identity card",
                "department for registration of persons",
                "ජාතික හැඳුනුම්පත",
                "தேசிய அடையாள அட்டை",
            ],
            is_published=True,
            is_demo=True,
            source_metadata=SourceMetadata(
                source_name="Department for Registration of Persons official website",
                source_url="https://drp.gov.lk/",
                last_reviewed_date="2026-12-08",
                review_due_date="2027-03-08",
                verification_status=VerificationStatus.UNVERIFIED,
                source_references=[
                    SourceReference(
                        title="Department for Registration of Persons",
                        url="https://drp.gov.lk/",
                        accessed_date="2026-12-08",
                    ),
                ],
                disclaimer=(
                    "Official department identity was confirmed, but NIC-specific procedures "
                    "were not independently verified. Confirm all requirements with the "
                    "Department before applying."
                ),
            ),
            record_version=1,
            record_updated_date="2026-12-08",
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
                    "A prototype entry for public-sector retirement pension guidance. The current "
                    "eligibility rules, documents, steps, fees, and timelines must be confirmed "
                    "with the Department of Pensions and the applicant's employing authority."
                ),
                si=(
                    "රාජ්‍ය සේවා විශ්‍රාම වැටුප් පිළිබඳ මූලාකෘති තොරතුරු. "
                    "වත්මන් සුදුසුකම්, ලේඛන, පියවර, ගාස්තු සහ කාලසීමා "
                    "විශ්‍රාම වැටුප් දෙපාර්තමේන්තුවෙන් සහ අදාළ සේවායෝජක "
                    "ආයතනයෙන් තහවුරු කරන්න."
                ),
                ta=(
                    "அரச சேவை ஓய்வூதியம் குறித்த முன்மாதிரி தகவல். "
                    "தற்போதைய தகுதி, ஆவணங்கள், படிகள், கட்டணங்கள் மற்றும் "
                    "காலக்கெடுவை ஓய்வூதியத் திணைக்களத்திடமும் தொடர்புடைய "
                    "பணியமர்த்தும் அதிகாரியிடமும் உறுதிப்படுத்தவும்."
                ),
            ),
            eligibility=[],
            required_documents=[],
            application_steps=[
                ApplicationStep(
                    step_number=1,
                    title=MultilingualText(en="Confirm the pension scheme and eligibility"),
                    description=MultilingualText(
                        en=(
                            "Contact the Department of Pensions and the relevant employing "
                            "authority for current rules that apply to the person's service."
                        )
                    ),
                ),
                ApplicationStep(
                    step_number=2,
                    title=MultilingualText(en="Obtain the current official checklist"),
                    description=MultilingualText(
                        en=(
                            "Use the current forms and document list issued by the responsible "
                            "authority; the checklist previously shown in this prototype is "
                            "unverified."
                        )
                    ),
                ),
                ApplicationStep(
                    step_number=3,
                    title=MultilingualText(en="Submit through the instructed channel"),
                    description=MultilingualText(
                        en=(
                            "Follow the submission instructions provided by the Department or "
                            "employing authority."
                        )
                    ),
                ),
                ApplicationStep(
                    step_number=4,
                    title=MultilingualText(en="Confirm status and next actions"),
                    description=MultilingualText(
                        en=(
                            "Contact the responsible authority to confirm receipt, processing "
                            "status, and any further requirements."
                        )
                    ),
                ),
            ],
            fee_structure=FeeStructure(
                is_free=False,
                fees=[],
                verification_status=FeeVerificationStatus.UNVERIFIED,
                payment_methods=[],
            ),
            processing_time=MultilingualText(
                en=(
                    "Not verified; confirm the current processing timeline with the Department "
                    "of Pensions."
                ),
                si=("වත්මන් සැකසුම් කාලය තහවුරු කර නැත; විශ්‍රාම වැටුප් දෙපාර්තමේන්තුවෙන් විමසන්න."),
                ta=("தற்போதைய செயலாக்கக் காலம் சரிபார்க்கப்படவில்லை; ஓய்வூதியத் திணைக்களத்திடம் உறுதிப்படுத்தவும்."),
            ),
            application_methods=[],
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
                source_name="Department of Pensions official website",
                source_url="https://www.pensions.gov.lk",
                last_reviewed_date="2026-12-08",
                review_due_date="2027-03-08",
                verification_status=VerificationStatus.UNVERIFIED,
                source_references=[
                    SourceReference(
                        title="Department of Pensions",
                        url="https://pensions.gov.lk/index.php/en/",
                        accessed_date="2026-12-11",
                    ),
                    SourceReference(
                        title="Directing Applications for Pension (2015 circular)",
                        url="https://pensions.gov.lk/images/pdf/3-2015-en.pdf",
                        accessed_date="2026-12-11",
                    ),
                    SourceReference(
                        title="Pension Instructions, Letter No. 08/2022",
                        url="https://pensions.gov.lk/images/fupload/en_1714130871_Sp_08_2022_Eng.pdf",
                        accessed_date="2026-12-11",
                    ),
                ],
                disclaimer=(
                    "Official Department material reviewed includes a 2015 direction for "
                    "institutions to forward pension applications three months before retirement "
                    "and 2022 post-approval interview guidance. These documents do not establish "
                    "that every rule is current or applicable to every pension scheme. The "
                    "prototype does not claim a verified citizen document checklist, fee, "
                    "eligibility rule, or processing time; confirm requirements with the "
                    "employing authority and Department."
                ),
            ),
            record_version=3,
            record_updated_date="2026-12-11",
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
