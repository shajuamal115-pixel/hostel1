from datetime import date

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import UserProfile
from .models import Allocation, Hostel, Room


@override_settings(ALLOWED_HOSTS=['testserver'])
class HostelRoleAccessTests(TestCase):
    def setUp(self):
        self.student = User.objects.create_user('student', password='StrongPass!8941')
        UserProfile.objects.create(user=self.student, role=UserProfile.Role.STUDENT)
        self.manager = User.objects.create_user('manager', password='StrongPass!8941')
        UserProfile.objects.create(user=self.manager, role=UserProfile.Role.HOSTEL)
        self.other_manager = User.objects.create_user('othermanager', password='StrongPass!8941')
        UserProfile.objects.create(user=self.other_manager, role=UserProfile.Role.HOSTEL)
        self.hostel = Hostel.objects.create(
            manager=self.manager,
            name='North Hall',
            address='12 Campus Road',
            warden_name='A. Warden',
            phone='9876543210',
        )
        self.room = Room.objects.create(
            hostel=self.hostel,
            room_number='101',
            gender=Room.Gender.MIXED,
            capacity=2,
            monthly_rent='100.00',
        )
        self.other_hostel = Hostel.objects.create(
            manager=self.other_manager,
            name='South Hall',
            address='18 Campus Road',
            warden_name='B. Warden',
            phone='9876543211',
        )

    def test_student_can_book_but_hostel_manager_cannot(self):
        self.client.force_login(self.student)
        response = self.client.post(
            reverse('room_book', args=(self.room.pk,)),
            {'start_date': date.today().isoformat()},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Allocation.objects.filter(student=self.student).count(), 1)
        self.assertEqual(Allocation.objects.get(student=self.student).status, Allocation.Status.PENDING)

        self.client.force_login(self.manager)
        self.client.post(reverse('room_book', args=(self.room.pk,)))
        self.assertEqual(Allocation.objects.count(), 1)

    def test_room_booking_requires_a_valid_move_in_date(self):
        self.client.force_login(self.student)

        response = self.client.post(reverse('room_book', args=(self.room.pk,)), {})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'This field is required.')
        self.assertFalse(Allocation.objects.exists())

    def test_hostel_manager_can_allocate_only_for_managed_hostel(self):
        self.client.force_login(self.manager)
        response = self.client.post(reverse('allocation_add'), {
            'student': self.student.pk,
            'room': self.room.pk,
            'start_date': date.today().isoformat(),
            'status': Allocation.Status.ACTIVE,
        })
        self.assertEqual(response.status_code, 302)
        allocation = Allocation.objects.get()
        self.assertEqual(allocation.student, self.student)
        self.assertEqual(allocation.room, self.room)

        response = self.client.get(reverse('hostel_edit', args=(self.other_hostel.pk,)))
        self.assertEqual(response.status_code, 403)

    def test_manager_can_review_student_request_and_student_sees_allocated_status(self):
        allocation = Allocation.objects.create(
            student=self.student,
            room=self.room,
            start_date=date.today(),
            status=Allocation.Status.PENDING,
        )

        self.client.force_login(self.manager)
        dashboard = self.client.get(reverse('dashboard'))
        self.assertContains(dashboard, 'Pending Requests')
        self.assertContains(dashboard, 'status=PENDING')
        requests = self.client.get(reverse('allocation_list'), {'status': 'PENDING'})
        self.assertContains(requests, 'Review request')
        response = self.client.post(reverse('allocation_edit', args=(allocation.pk,)), {
            'student': self.student.pk,
            'room': self.room.pk,
            'start_date': date.today().isoformat(),
            'status': Allocation.Status.ACTIVE,
        })
        self.assertEqual(response.status_code, 302)
        allocation.refresh_from_db()
        self.assertEqual(allocation.status, Allocation.Status.ACTIVE)

        self.client.force_login(self.student)
        self.assertContains(self.client.get(reverse('allocation_list')), 'Allocated')

    def test_hostel_manager_room_form_cannot_assign_other_hostels(self):
        self.client.force_login(self.manager)
        response = self.client.post(reverse('room_add'), {
            'hostel': self.other_hostel.pk,
            'room_number': '202',
            'gender': Room.Gender.MIXED,
            'capacity': 2,
            'monthly_rent': '100.00',
            'is_active': 'on',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Room.objects.filter(room_number='202').exists())

    def test_role_specific_listing_pages_render(self):
        self.client.force_login(self.manager)
        self.assertEqual(self.client.get(reverse('hostel_list')).status_code, 200)
        manager_rooms = self.client.get(reverse('room_list'))
        self.assertEqual(manager_rooms.status_code, 200)
        self.assertContains(manager_rooms, '/static/images/room-1.jpg')

        self.client.force_login(self.student)
        student_rooms = self.client.get(reverse('room_list'))
        self.assertEqual(student_rooms.status_code, 200)
        self.assertContains(student_rooms, 'Book Room')

    def test_admin_dashboard_links_to_all_users_and_complaints(self):
        admin = User.objects.create_user('admin', password='StrongPass!8941')
        UserProfile.objects.create(user=admin, role=UserProfile.Role.ADMIN)
        self.client.force_login(admin)

        response = self.client.get(reverse('dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'hostels/admin_dashboard.html')
        self.assertContains(response, 'Registered Users')
        self.assertContains(response, reverse('admin_user_list'))
        self.assertContains(response, reverse('complaint_list'))

    def test_admin_user_list_shows_all_users_and_is_admin_only(self):
        admin = User.objects.create_user('admin', password='StrongPass!8941')
        UserProfile.objects.create(user=admin, role=UserProfile.Role.ADMIN)
        self.client.force_login(admin)

        response = self.client.get(reverse('admin_user_list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'student')
        self.assertContains(response, 'manager')
        self.assertContains(response, 'othermanager')
        self.assertContains(response, 'admin')

        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse('admin_user_list')).status_code, 403)
