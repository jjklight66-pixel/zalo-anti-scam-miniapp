import unittest
from fastapi.testclient import TestClient

from app.main import app


class ApiIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client_cm = TestClient(app)
        cls.client = cls.client_cm.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client_cm.__exit__(None, None, None)

    def test_health(self):
        res = self.client.get("/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "ok")

    def test_check_url_scam_and_safe(self):
        scam_res = self.client.post(
            "/api/check-url", json={"url": "http://vneid-capnhat-thongtin.xyz/login"}
        )
        self.assertEqual(scam_res.status_code, 200)
        self.assertEqual(scam_res.json()["risk_level"], "DANGEROUS")

        safe_res = self.client.post("/api/check-url", json={"url": "https://vietcombank.com.vn"})
        self.assertEqual(safe_res.status_code, 200)
        self.assertEqual(safe_res.json()["risk_level"], "SAFE")

    def test_analyze_text_scam_and_safe(self):
        scam_res = self.client.post(
            "/api/analyze-text",
            json={
                "text": "Cong an thong bao ban lien quan vu an rua tien, bam http://congan.icu va chuyen tien xac minh ngay!"
            },
        )
        self.assertEqual(scam_res.status_code, 200)
        self.assertEqual(scam_res.json()["risk_level"], "DANGEROUS")

        safe_res = self.client.post(
            "/api/analyze-text",
            json={"text": "Me oi con moi chuyen khoan tien an thang nay vao tai khoan me roi nhe."},
        )
        self.assertEqual(safe_res.status_code, 200)
        self.assertEqual(safe_res.json()["risk_level"], "SAFE")

        soft_res = self.client.post(
            "/api/analyze-text",
            json={
                "text": "Chao em, anh ten Long ban cua co Mai, co bao dua so em cho anh de tien lam quen."
            },
        )
        self.assertEqual(soft_res.status_code, 200)
        self.assertEqual(soft_res.json()["risk_level"], "WARNING")

    def test_lookup_and_report(self):
        lookup_res = self.client.get("/api/lookup", params={"q": "190399998888"})
        self.assertEqual(lookup_res.status_code, 200)
        self.assertEqual(lookup_res.json()["risk_level"], "DANGEROUS")

        report_res = self.client.post(
            "/api/report",
            json={
                "target_type": "phone",
                "target_value": "0912345678",
                "category": "Khác",
                "description": "Test bao cao so dien thoai nghi van lua dao.",
                "reporter_id": "test_user",
            },
        )
        self.assertEqual(report_res.status_code, 200)
        self.assertIn("report", report_res.json())


if __name__ == "__main__":
    unittest.main()
