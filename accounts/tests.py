from django.test import TestCase

from hostels.models import Hostel
from .forms import RegistrationForm
from .models import UserProfile


class RegistrationFormTests(TestCase):
    def registration_data(self, **overrides):
        data = {
            'account_type': 'STUDENT',
            'username': 'newstudent',
            'first_name': 'New',
            'last_name': 'Student',
            'email': 'newstudent@example.com',
            'phone': '1234567890',
            'password1': 'StrongPass!8941',
            'password2': 'StrongPass!8941',
        }
        data.update(overrides)
        return data

    def test_student_registration_creates_student_profile(self):
        form = RegistrationForm(data=self.registration_data())
        self.assertTrue(form.is_valid(), form.errors)

        user = form.save()

        self.assertEqual(user.profile.role, UserProfile.Role.STUDENT)
        self.assertFalse(Hostel.objects.exists())

    def test_hostel_registration_creates_managed_hostel(self):
        form = RegistrationForm(data=self.registration_data(
            account_type='HOSTEL',
            username='hostelowner',
            email='owner@example.com',
            hostel_name='North Hall',
            hostel_address='12 Campus Road',
            warden_name='A. Warden',
            hostel_phone='9876543210',
        ))
        self.assertTrue(form.is_valid(), form.errors)

        user = form.save()

        self.assertEqual(user.profile.role, UserProfile.Role.HOSTEL)
        self.assertEqual(Hostel.objects.get().manager, user)

    def test_hostel_registration_requires_hostel_details(self):
        form = RegistrationForm(data=self.registration_data(account_type='HOSTEL'))

        self.assertFalse(form.is_valid())
        self.assertIn('hostel_name', form.errors)

    def test_registration_required_fields_are_marked_and_optional_phone_stays_optional(self):
        form = RegistrationForm()

        self.assertEqual(form.required_css_class, 'required')
        self.assertTrue(form.fields['username'].required)
        self.assertTrue(form.fields['email'].required)
        self.assertFalse(form.fields['phone'].required)
        self.assertFalse(form.fields['hostel_name'].required)
        self.assertIn('class="required"', form.as_p())
        self.assertIn('required', form['username'].as_widget())
        self.assertNotIn('required', form['phone'].as_widget())
