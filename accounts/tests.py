from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from hospitals.models import Facility, ProviderStaff

User = get_user_model()


class UserModelTests(TestCase):
    def test_project_uses_the_custom_user_model(self):
        self.assertEqual(User._meta.label, "accounts.User")

    def test_only_staff_and_admin_roles_exist(self):
        # people asking for help have NO accounts, so there is no consumer role
        self.assertEqual({r for r, _ in User.Role.choices}, {"provider_staff", "admin"})

    def test_new_user_is_provider_staff_by_default(self):
        self.assertEqual(User.objects.create_user("nurse", password="x-Pass-12345").role, "provider_staff")

    def test_superuser_is_always_admin(self):
        self.assertEqual(User.objects.create_superuser("boss", password="x-Pass-12345").role, "admin")

    def test_many_users_may_have_no_phone_but_a_phone_is_unique(self):
        User.objects.create_user("a", password="x", phone="")
        User.objects.create_user("b", password="x", phone="")          # '' is stored as NULL, so no clash
        User.objects.create_user("c", password="x", phone="+201001112222")
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create_user("d", password="x", phone="+201001112222")

    def test_phone_format_is_validated(self):
        with self.assertRaises(ValidationError):
            User(username="e", phone="not-a-phone").full_clean(exclude=["password"])


class ProviderStaffTests(TestCase):
    def setUp(self):
        self.facility = Facility.objects.create(name="H", facility_type="hospital", latitude=30, longitude=31)

    def test_only_provider_staff_can_be_linked_to_a_facility(self):
        admin = User.objects.create_superuser("boss", password="x-Pass-12345")
        with self.assertRaises(ValidationError):
            ProviderStaff(user=admin, facility=self.facility).full_clean()

    def test_membership_starts_unapproved_and_is_unique(self):
        staff = User.objects.create_user("staff", password="x")
        m = ProviderStaff.objects.create(user=staff, facility=self.facility)
        self.assertFalse(m.is_approved)
        with self.assertRaises(IntegrityError), transaction.atomic():
            ProviderStaff.objects.create(user=staff, facility=self.facility)
