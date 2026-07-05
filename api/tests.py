from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase
from api.models import Headquarters, SubHeadquarters, User, Visit, DoctorProfile, DailyReport

class HospitalManagementAPITests(APITestCase):

    def setUp(self):
        # Create Headquarters
        self.hq1 = Headquarters.objects.create(name="HQ North", address="Delhi")
        self.hq2 = Headquarters.objects.create(name="HQ South", address="Bangalore")

        # Create Sub Headquarters
        self.sub_hq1 = SubHeadquarters.objects.create(name="SubHQ Delhi", headquarters=self.hq1, address="Noida")
        self.sub_hq2 = SubHeadquarters.objects.create(name="SubHQ Bangalore", headquarters=self.hq2, address="Mysore")

        # Create Users with unique emails and phone numbers
        # Super Admin
        self.super_admin = User.objects.create_user(
            username="superadmin", email="super@test.com", password="password123",
            user_type=User.UserType.SUPER_ADMIN, phone_number="111"
        )
        # HQ 1 Admin
        self.hq1_admin = User.objects.create_user(
            username="hq1admin", email="hq1admin@test.com", password="password123",
            user_type=User.UserType.HQ_ADMIN, headquarters=self.hq1, phone_number="222"
        )
        # HQ 1 Staff
        self.hq1_staff = User.objects.create_user(
            username="hq1staff", email="hq1staff@test.com", password="password123",
            user_type=User.UserType.HQ_STAFF, headquarters=self.hq1, phone_number="333"
        )
        # SubHQ 1 Staff
        self.sub_hq1_staff = User.objects.create_user(
            username="subhq1staff", email="subhq1staff@test.com", password="password123",
            user_type=User.UserType.SUB_HQ_STAFF, sub_headquarters=self.sub_hq1, phone_number="444"
        )
        # MR 1 (under HQ 1 / SubHQ 1)
        self.mr1 = User.objects.create_user(
            username="mr1", email="mr1@test.com", password="password123",
            user_type=User.UserType.MR, sub_headquarters=self.sub_hq1, phone_number="555"
        )
        # MR 2 (under HQ 2)
        self.mr2 = User.objects.create_user(
            username="mr2", email="mr2@test.com", password="password123",
            user_type=User.UserType.MR, headquarters=self.hq2, phone_number="666"
        )

        # Create Doctors (Users of role DOCTOR with a DoctorProfile)
        self.doctor_hq1_mr1 = User.objects.create_user(
            username="smith@test.com", email="smith@test.com", password="password123",
            user_type=User.UserType.DOCTOR, first_name="Smith", last_name="Johnson",
            headquarters=self.hq1, sub_headquarters=self.sub_hq1, phone_number="12345"
        )
        DoctorProfile.objects.create(
            user=self.doctor_hq1_mr1, specialization="Cardiology", 
            hospital_name="Apollo Hospital", address="Delhi Sector 12",
            assigned_mr=self.mr1
        )

        self.doctor_hq2_mr2 = User.objects.create_user(
            username="adams@test.com", email="adams@test.com", password="password123",
            user_type=User.UserType.DOCTOR, first_name="Adams", last_name="Smith",
            headquarters=self.hq2, phone_number="67890"
        )
        DoctorProfile.objects.create(
            user=self.doctor_hq2_mr2, specialization="Pediatrics", 
            hospital_name="Fortis Hospital", address="Bangalore Outer Ring",
            assigned_mr=self.mr2
        )

        # Create Visits
        self.visit1 = Visit.objects.create(
            doctor=self.doctor_hq1_mr1, mr=self.mr1, visit_date=timezone.now(),
            purpose="Routine Checkup", status=Visit.Status.PENDING
        )
        self.visit2 = Visit.objects.create(
            doctor=self.doctor_hq2_mr2, mr=self.mr2, visit_date=timezone.now(),
            purpose="Product Pitch", status=Visit.Status.COMPLETED
        )

        # Create Daily Report
        self.report1 = DailyReport.objects.create(
            mr=self.mr1, report_date=timezone.localdate(),
            summary="Visit Dr Smith. Gained interest."
        )

        # URL Names
        self.login_url = reverse('token_obtain_pair')
        self.dashboard_url = reverse('dashboard')
        self.reports_url = reverse('reports')

    def get_token(self, username, password="password123"):
        response = self.client.post(self.login_url, {"username": username, "password": password})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return response.data['access']

    def set_auth(self, username):
        token = self.get_token(username)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

    def test_login_success(self):
        response = self.client.post(self.login_url, {"username": "superadmin", "password": "password123"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

    def test_super_admin_dashboard(self):
        self.set_auth("superadmin")
        response = self.client.get(self.dashboard_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total_hqs'], 2)
        self.assertEqual(response.data['total_sub_hqs'], 2)
        self.assertEqual(response.data['total_doctors'], 2)
        self.assertEqual(response.data['total_mrs'], 2)
        self.assertEqual(response.data['completed_visits'], 1)
        self.assertEqual(response.data['pending_visits'], 1)

    def test_hq_admin_dashboard(self):
        self.set_auth("hq1admin")
        response = self.client.get(self.dashboard_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # HQ 1 Admin only sees data for HQ 1
        self.assertEqual(response.data['total_hqs'], 1)
        self.assertEqual(response.data['total_sub_hqs'], 1) 
        self.assertEqual(response.data['total_doctors'], 1) 
        self.assertEqual(response.data['total_mrs'], 1) 
        self.assertEqual(response.data['completed_visits'], 0) 
        self.assertEqual(response.data['pending_visits'], 1) 

    def test_mr_dashboard(self):
        self.set_auth("mr1")
        response = self.client.get(self.dashboard_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # MR 1 only sees their own assigned / visited items
        self.assertEqual(response.data['total_doctors'], 1)
        self.assertEqual(response.data['total_mrs'], 1)
        self.assertEqual(response.data['completed_visits'], 0)
        self.assertEqual(response.data['pending_visits'], 1)

    def test_hq_admin_create_sub_hq_allowed_for_own_hq(self):
        self.set_auth("hq1admin")
        url = reverse('sub-headquarters-list')
        data = {"name": "SubHQ Noida 2", "address": "Noida Sector 62"}
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        # Check that it automatically assigned headquarters to hq1
        sub_hq = SubHeadquarters.objects.get(name="SubHQ Noida 2")
        self.assertEqual(sub_hq.headquarters, self.hq1)

    def test_hq_admin_cannot_see_other_hq_users(self):
        self.set_auth("hq1admin")
        url = reverse('users-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        usernames = [user['username'] for user in response.data['results']]
        self.assertIn("hq1admin", usernames)
        self.assertIn("hq1staff", usernames)
        self.assertIn("mr1", usernames)
        self.assertNotIn("mr2", usernames) # MR 2 is in HQ 2

    def test_mr_cannot_create_doctor(self):
        self.set_auth("mr1")
        url = reverse('doctors-list')
        data = {
            "first_name": "Sarah", "last_name": "Connor", 
            "specialization": "Oncology", "hospital_name": "General Hospital",
            "address": "Delhi Road", "contact_number": "1111", "email": "black@test.com"
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_mr_can_mark_visit_completed(self):
        self.set_auth("mr1")
        url = reverse('visits-detail', args=[self.visit1.id])
        data = {"status": Visit.Status.COMPLETED, "notes": "Doctor requested follow-up next week"}
        response = self.client.patch(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.visit1.refresh_from_db()
        self.assertEqual(self.visit1.status, Visit.Status.COMPLETED)
        self.assertEqual(self.visit1.notes, "Doctor requested follow-up next week")

    def test_mr_cannot_alter_other_visit_fields(self):
        self.set_auth("mr1")
        url = reverse('visits-detail', args=[self.visit1.id])
        data = {"purpose": "Altered Purpose"}
        response = self.client.patch(url, data)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_reports_filtering(self):
        self.set_auth("superadmin")
        response = self.client.get(self.reports_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['summary']['total_visits'], 2)

        response = self.client.get(self.reports_url, {"status": "COMPLETED"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['summary']['total_visits'], 1)
        self.assertEqual(response.data['visits'][0]['id'], self.visit2.id)

    def test_mr_can_create_daily_report(self):
        self.set_auth("mr2")
        url = reverse('daily-reports-list')
        data = {
            "report_date": str(timezone.localdate()),
            "summary": "Completed visits to Dr. Adams. Handed samples.",
            "remarks": "Good day"
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        report = DailyReport.objects.get(mr=self.mr2, report_date=timezone.localdate())
        self.assertEqual(report.summary, "Completed visits to Dr. Adams. Handed samples.")

    def test_mr_cannot_duplicate_daily_report_on_same_date(self):
        self.set_auth("mr1")
        url = reverse('daily-reports-list')
        data = {
            "report_date": str(timezone.localdate()),
            "summary": "Duplicate summary description."
        }
        response = self.client.post(url, data)
        # report1 already exists for mr1 on today's date
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_hq_admin_can_view_assigned_mr_reports(self):
        self.set_auth("hq1admin")
        url = reverse('daily-reports-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        reports = [r['id'] for r in response.data['results']]
        self.assertIn(self.report1.id, reports)
