"""Test runner for catalog tests using standard library and asyncio."""

import sys
import unittest
from unittest.mock import MagicMock

# Mock firebase_admin and google.cloud.firestore_v1 if not installed in local environment
if "firebase_admin" not in sys.modules:
    firebase_mock = MagicMock()
    sys.modules["firebase_admin"] = firebase_mock
    sys.modules["firebase_admin.auth"] = MagicMock()
    sys.modules["firebase_admin.exceptions"] = MagicMock()
    sys.modules["firebase_admin.firestore"] = MagicMock()

if "google.cloud.firestore_v1" not in sys.modules:
    firestore_v1_mock = MagicMock()
    sys.modules["google.cloud.firestore_v1"] = firestore_v1_mock
    sys.modules["google.cloud.firestore_v1.transaction"] = MagicMock()
    sys.modules["google.cloud.firestore_v1.transaction"].transactional = lambda fn: fn
    sys.modules["google.cloud.firestore"] = MagicMock()

from httpx import ASGITransport, AsyncClient

from app.main import app
from app.modules.catalog.fixtures import get_demo_departments, get_demo_services
from app.modules.catalog.models import (
    MultilingualText,
    ServiceCategory,
    VerificationStatus,
)
from app.modules.catalog.repository import InMemoryCatalogRepository
from app.modules.catalog.service import CatalogService
from app.shared.schemas.domain import SupportedLanguage


class TestCatalogModels(unittest.TestCase):
    def test_multilingual_text_localization(self):
        text = MultilingualText(
            en="Passport Service", si="විදේශ ගමන් බලපත්‍ර සේවාව", ta="கடவுச்சීட்டு சேவை"
        )
        val_en, fb_en = text.localize(SupportedLanguage.ENGLISH)
        self.assertEqual(val_en, "Passport Service")
        self.assertFalse(fb_en)

        val_si, fb_si = text.localize(SupportedLanguage.SINHALA)
        self.assertEqual(val_si, "විදේශ ගමන් බලපත්‍ර සේවාව")
        self.assertFalse(fb_si)

        val_ta, fb_ta = text.localize(SupportedLanguage.TAMIL)
        self.assertEqual(val_ta, "கடவுச்சීட்டு சேவை")
        self.assertFalse(fb_ta)

    def test_multilingual_text_fallback(self):
        text = MultilingualText(en="English Only Title")
        val_si, fb_si = text.localize(SupportedLanguage.SINHALA)
        self.assertEqual(val_si, "English Only Title")
        self.assertTrue(fb_si)

        val_ta, fb_ta = text.localize(SupportedLanguage.TAMIL)
        self.assertEqual(val_ta, "English Only Title")
        self.assertTrue(fb_ta)

    def test_demo_fixtures_structure(self):
        departments = get_demo_departments()
        services = get_demo_services()

        self.assertEqual(len(departments), 5)
        self.assertEqual(len(services), 6)

        dept_ids = {d.department_id for d in departments}
        for srv in services:
            self.assertIn(srv.department_id, dept_ids)
            self.assertTrue(srv.is_demo)
            self.assertIn(
                srv.source_metadata.verification_status,
                [
                    VerificationStatus.VERIFIED_OFFICIAL,
                    VerificationStatus.SYNTHETIC_DEMO,
                    VerificationStatus.UNVERIFIED,
                ],
            )


class TestCatalogServiceAsync(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.repo = InMemoryCatalogRepository()
        self.service = CatalogService(repository=self.repo)

    async def test_list_services_default(self):
        response = await self.service.list_services()
        self.assertEqual(response.total, 5)
        self.assertEqual(len(response.items), 5)
        self.assertEqual(response.selected_language, SupportedLanguage.ENGLISH)
        self.assertTrue(any("Passport" in item.title for item in response.items))

    async def test_list_services_pagination(self):
        p1 = await self.service.list_services(limit=2, offset=0)
        self.assertEqual(p1.total, 5)
        self.assertEqual(len(p1.items), 2)

        p2 = await self.service.list_services(limit=2, offset=2)
        self.assertEqual(len(p2.items), 2)
        self.assertNotEqual(p1.items[0].service_id, p2.items[0].service_id)

    async def test_filter_by_department(self):
        res = await self.service.list_services(department_id="dept_immigration")
        self.assertEqual(res.total, 1)
        self.assertEqual(res.items[0].service_id, "srv_passport_ordinary")

    async def test_filter_by_category(self):
        res = await self.service.list_services(category=ServiceCategory.IDENTITY_AND_TRAVEL)
        self.assertEqual(res.total, 2)
        self.assertEqual(
            {item.service_id for item in res.items},
            {"srv_passport_ordinary", "srv_nic_application"},
        )

    async def test_get_service_detail(self):
        detail = await self.service.get_service("srv_passport_ordinary")
        self.assertIsNotNone(detail)
        self.assertEqual(detail.service_id, "srv_passport_ordinary")
        self.assertIsNotNone(detail.department)
        self.assertEqual(detail.department.department_id, "dept_immigration")
        self.assertTrue(len(detail.required_documents) > 0)
        self.assertTrue(len(detail.eligibility) > 0)
        self.assertIsNotNone(detail.fee_structure)
        self.assertFalse(detail.fee_structure.is_free)

    async def test_get_nonexistent_service(self):
        detail = await self.service.get_service("srv_nonexistent")
        self.assertIsNone(detail)

    async def test_get_unpublished_service_excluded(self):
        detail = await self.service.get_service("srv_draft_unreleased_scheme")
        self.assertIsNone(detail)

    async def test_search_services_english(self):
        res = await self.service.search_services(query="passport")
        self.assertGreaterEqual(res.total, 1)
        self.assertTrue(any(item.service_id == "srv_passport_ordinary" for item in res.items))

    async def test_search_services_sinhala(self):
        res = await self.service.search_services(query="ගමන් බලපත්‍ර", lang="si")
        self.assertGreaterEqual(res.total, 1)
        self.assertEqual(res.selected_language, SupportedLanguage.SINHALA)
        self.assertTrue(any("ගමන් බලපත්‍ර" in item.title for item in res.items))

    async def test_search_services_tamil(self):
        res = await self.service.search_services(query="கடவுச்சீட்டு", lang="ta")
        self.assertGreaterEqual(res.total, 1)
        self.assertEqual(res.selected_language, SupportedLanguage.TAMIL)
        self.assertTrue(any("கடவுச்சீட்டு" in item.title for item in res.items))

    async def test_search_services_by_keyword(self):
        res = await self.service.search_services(query="RAMIS")
        self.assertEqual(res.total, 1)
        self.assertEqual(res.items[0].service_id, "srv_tin_registration")

    async def test_list_departments(self):
        res = await self.service.list_departments()
        self.assertEqual(res.total, 5)
        self.assertEqual(len(res.items), 5)

    async def test_language_fallback_handling(self):
        res = await self.service.list_services(lang="fr")
        self.assertEqual(res.selected_language, SupportedLanguage.ENGLISH)
        self.assertTrue(res.fallback_applied)


class TestCatalogAPIAsync(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()

    async def test_api_list_services(self):
        res = await self.client.get("/api/v1/services")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["total"], 5)
        self.assertEqual(len(data["items"]), 5)
        self.assertEqual(data["selected_language"], "en")

    async def test_api_list_services_with_pagination(self):
        res = await self.client.get("/api/v1/services?limit=2&offset=0")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["total"], 5)
        self.assertEqual(len(data["items"]), 2)
        self.assertEqual(data["limit"], 2)
        self.assertEqual(data["offset"], 0)

    async def test_api_list_services_filter_department(self):
        res = await self.client.get("/api/v1/services?department_id=dept_immigration")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["items"][0]["service_id"], "srv_passport_ordinary")

    async def test_api_list_services_filter_category(self):
        res = await self.client.get("/api/v1/services?category=identity_and_travel")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["total"], 2)
        self.assertEqual(
            {item["service_id"] for item in data["items"]},
            {"srv_passport_ordinary", "srv_nic_application"},
        )

    async def test_api_list_services_language_sinhala(self):
        res = await self.client.get("/api/v1/services?lang=si")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["selected_language"], "si")
        self.assertTrue(any("විදේශ ගමන් බලපත්‍ර" in item["title"] for item in data["items"]))

    async def test_api_list_services_language_tamil(self):
        res = await self.client.get("/api/v1/services?lang=ta")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["selected_language"], "ta")
        self.assertTrue(any("கடவுச்சீட்டு" in item["title"] for item in data["items"]))

    async def test_api_search_services_english(self):
        res = await self.client.get("/api/v1/services/search?q=passport")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["query"], "passport")
        self.assertGreaterEqual(data["total"], 1)
        self.assertTrue(
            any(item["service_id"] == "srv_passport_ordinary" for item in data["items"])
        )

    async def test_api_search_services_sinhala(self):
        res = await self.client.get("/api/v1/services/search?q=උප්පැන්න&lang=si")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["selected_language"], "si")
        self.assertGreaterEqual(data["total"], 1)
        self.assertTrue(
            any(item["service_id"] == "srv_birth_certificate_copy" for item in data["items"])
        )

    async def test_api_get_service_detail_success(self):
        res = await self.client.get("/api/v1/services/srv_passport_ordinary")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["service_id"], "srv_passport_ordinary")
        self.assertTrue(data["is_demo"])
        self.assertIsNotNone(data["department"])
        self.assertEqual(data["department"]["department_id"], "dept_immigration")
        self.assertIn("source_metadata", data)
        self.assertEqual(data["source_metadata"]["verification_status"], "verified_official")
        self.assertEqual([step["step_number"] for step in data["application_steps"]], [1, 2, 3, 4])
        self.assertEqual(data["record_version"], 2)
        self.assertGreater(len(data["required_documents"]), 0)
        self.assertGreater(len(data["eligibility"]), 0)
        self.assertFalse(data["fee_structure"]["is_free"])

    async def test_api_get_service_detail_not_found(self):
        res = await self.client.get("/api/v1/services/nonexistent_service_123")
        self.assertEqual(res.status_code, 404)
        data = res.json()
        self.assertEqual(data["error"]["code"], "RESOURCE_NOT_FOUND")

    async def test_api_get_unpublished_service_not_found(self):
        res = await self.client.get("/api/v1/services/srv_draft_unreleased_scheme")
        self.assertEqual(res.status_code, 404)

    async def test_api_list_departments(self):
        res = await self.client.get("/api/v1/departments")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["total"], 5)
        self.assertEqual(len(data["items"]), 5)
        self.assertTrue(any(item["department_id"] == "dept_immigration" for item in data["items"]))

    async def test_api_get_department_detail(self):
        res = await self.client.get("/api/v1/departments/dept_immigration?lang=si")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["department_id"], "dept_immigration")
        self.assertEqual(data["selected_language"], "si")
        self.assertIn("ආගමන හා විගමන", data["name"])

    async def test_api_get_department_not_found(self):
        res = await self.client.get("/api/v1/departments/dept_unknown_xyz")
        self.assertEqual(res.status_code, 404)


if __name__ == "__main__":
    unittest.main()
