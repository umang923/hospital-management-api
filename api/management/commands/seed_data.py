from django.core.management.base import BaseCommand
from django.utils import timezone
from api.models import Headquarters, SubHeadquarters, User, Visit, DoctorProfile, DailyReport

class Command(BaseCommand):
    help = "Seed the database with sample headquarters, sub-headquarters, users (all roles), doctors, visits, and reports."

    def handle(self, *args, **options):
        self.stdout.write("Cleaning up existing data...")
        DailyReport.objects.all().delete()
        Visit.objects.all().delete()
        DoctorProfile.objects.all().delete()
        User.objects.all().delete()
        SubHeadquarters.objects.all().delete()
        Headquarters.objects.all().delete()

        self.stdout.write("Creating Headquarters...")
        hq_north = Headquarters.objects.create(name="HQ North (Delhi)", address="Connaught Place, New Delhi")
        hq_south = Headquarters.objects.create(name="HQ South (Bangalore)", address="Koramangala, Bangalore")

        self.stdout.write("Creating Sub Headquarters...")
        sub_hq_noida = SubHeadquarters.objects.create(name="SubHQ Noida", headquarters=hq_north, address="Sector 62, Noida")
        sub_hq_gurgaon = SubHeadquarters.objects.create(name="SubHQ Gurgaon", headquarters=hq_north, address="DLF Phase 3, Gurgaon")
        sub_hq_mysore = SubHeadquarters.objects.create(name="SubHQ Mysore", headquarters=hq_south, address="Gokulam, Mysore")

        self.stdout.write("Creating Users...")
        # 1. Super Admin
        super_admin = User.objects.create_superuser(
            username="superadmin", email="superadmin@hospital.com", password="password123",
            user_type=User.UserType.SUPER_ADMIN, phone_number="+91-1111111111"
        )
        # 2. HQ Admins
        hq_admin_north = User.objects.create_user(
            username="hq_admin_north", email="admin.north@hospital.com", password="password123",
            user_type=User.UserType.HQ_ADMIN, headquarters=hq_north, phone_number="+91-2222222222"
        )
        hq_admin_south = User.objects.create_user(
            username="hq_admin_south", email="admin.south@hospital.com", password="password123",
            user_type=User.UserType.HQ_ADMIN, headquarters=hq_south, phone_number="+91-3333333333"
        )
        # 3. HQ Staff
        hq_staff_north = User.objects.create_user(
            username="hq_staff_north", email="staff.north@hospital.com", password="password123",
            user_type=User.UserType.HQ_STAFF, headquarters=hq_north, phone_number="+91-4444444444"
        )
        # 4. Sub HQ Staff
        subhq_staff_noida = User.objects.create_user(
            username="subhq_staff_noida", email="staff.noida@hospital.com", password="password123",
            user_type=User.UserType.SUB_HQ_STAFF, sub_headquarters=sub_hq_noida, phone_number="+91-5555555555"
        )
        # 5. Medical Representatives (MRs)
        mr_noida = User.objects.create_user(
            username="mr_noida", email="mr.noida@hospital.com", password="password123",
            user_type=User.UserType.MR, sub_headquarters=sub_hq_noida, phone_number="+91-6666666666"
        )
        mr_gurgaon = User.objects.create_user(
            username="mr_gurgaon", email="mr.gurgaon@hospital.com", password="password123",
            user_type=User.UserType.MR, sub_headquarters=sub_hq_gurgaon, phone_number="+91-7777777777"
        )
        mr_mysore = User.objects.create_user(
            username="mr_mysore", email="mr.mysore@hospital.com", password="password123",
            user_type=User.UserType.MR, sub_headquarters=sub_hq_mysore, phone_number="+91-8888888888"
        )

        self.stdout.write("Creating Doctors (Users with role DOCTOR and DoctorProfile)...")
        doc1_user = User.objects.create_user(
            username="alok.sen@hospital.com", email="alok.sen@hospital.com", password="password123",
            user_type=User.UserType.DOCTOR, first_name="Alok", last_name="Sen",
            headquarters=hq_north, sub_headquarters=sub_hq_noida, phone_number="+91-9988776655"
        )
        DoctorProfile.objects.create(
            user=doc1_user, specialization="Cardiology", 
            hospital_name="Apollo Hospital", address="Noida Sector 50",
            assigned_mr=mr_noida
        )

        doc2_user = User.objects.create_user(
            username="ritu.sharma@hospital.com", email="ritu.sharma@hospital.com", password="password123",
            user_type=User.UserType.DOCTOR, first_name="Ritu", last_name="Sharma",
            headquarters=hq_north, sub_headquarters=sub_hq_gurgaon, phone_number="+91-8877665544"
        )
        DoctorProfile.objects.create(
            user=doc2_user, specialization="Pediatrics", 
            hospital_name="Fortis Hospital", address="Gurgaon Phase 1",
            assigned_mr=mr_gurgaon
        )

        doc3_user = User.objects.create_user(
            username="sandeep.rao@hospital.com", email="sandeep.rao@hospital.com", password="password123",
            user_type=User.UserType.DOCTOR, first_name="Sandeep", last_name="Rao",
            headquarters=hq_south, sub_headquarters=sub_hq_mysore, phone_number="+91-7766554433"
        )
        DoctorProfile.objects.create(
            user=doc3_user, specialization="Orthopedics", 
            hospital_name="Columbia Asia", address="Mysore Outer Ring Road",
            assigned_mr=mr_mysore
        )

        self.stdout.write("Creating Visits...")
        # Noida MR visits
        now = timezone.now()
        Visit.objects.create(
            doctor=doc1_user, mr=mr_noida, visit_date=now - timezone.timedelta(days=1),
            purpose="Introduce new cholesterol pill.", status=Visit.Status.COMPLETED,
            notes="Doctor was receptive, asked for clinical trial results next week."
        )
        Visit.objects.create(
            doctor=doc1_user, mr=mr_noida, visit_date=now,
            purpose="Deliver trial documentation.", status=Visit.Status.PENDING
        )
        # Gurgaon MR visit
        Visit.objects.create(
            doctor=doc2_user, mr=mr_gurgaon, visit_date=now,
            purpose="Routine presentation of baby supplements.", status=Visit.Status.PENDING
        )
        # Mysore MR visit
        Visit.objects.create(
            doctor=doc3_user, mr=mr_mysore, visit_date=now,
            purpose="Present orthopedic joint support gel.", status=Visit.Status.COMPLETED,
            notes="Delivered sample kits."
        )

        self.stdout.write("Creating Daily Reports...")
        DailyReport.objects.create(
            mr=mr_noida,
            report_date=timezone.localdate() - timezone.timedelta(days=1),
            summary="Visits completed to Dr. Alok Sen. Handed over initial docs.",
            remarks="Completed successfully."
        )
        DailyReport.objects.create(
            mr=mr_mysore,
            report_date=timezone.localdate(),
            summary="Routine visit. Met Dr. Sandeep Rao. He was happy with orthopedics gel presentation.",
        )

        self.stdout.write(self.style.SUCCESS("Successfully seeded the database!"))
