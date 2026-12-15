from django.contrib.auth.models import User
from django.db import models


class Hostel(models.Model):
    manager = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='managed_hostels',
    )
    name = models.CharField(max_length=100)
    address = models.TextField()
    warden_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15)
    image_url = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return self.name


class Room(models.Model):
    class Gender(models.TextChoices):
        MALE = 'MALE', 'Male'
        FEMALE = 'FEMALE', 'Female'
        MIXED = 'MIXED', 'Mixed'

    hostel = models.ForeignKey(Hostel, on_delete=models.CASCADE, related_name='rooms')
    room_number = models.CharField(max_length=20)
    gender = models.CharField(max_length=10, choices=Gender.choices)
    capacity = models.PositiveIntegerField()
    monthly_rent = models.DecimalField(max_digits=8, decimal_places=2)
    is_active = models.BooleanField(default=True)
    image_url = models.CharField(max_length=255, blank=True)

    class Meta:
        unique_together = ('hostel', 'room_number')
        ordering = ('hostel', 'room_number')

    def __str__(self):
        return f"{self.hostel.name} - Room {self.room_number}"

    def occupied_count(self):
        return self.allocations.filter(status__in=('ACTIVE', 'PENDING')).count()

    def available_slots(self):
        return max(0, self.capacity - self.occupied_count())


class Allocation(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        ACTIVE = 'ACTIVE', 'Allocated'
        ENDED = 'ENDED', 'Ended'

    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='allocations')
    room = models.ForeignKey(Room, on_delete=models.PROTECT, related_name='allocations')
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)

    class Meta:
        ordering = ('-start_date',)

    def __str__(self):
        return f"{self.student.username} -> {self.room}"


class Complaint(models.Model):
    class Category(models.TextChoices):
        ELECTRICAL = 'ELECTRICAL', 'Electrical'
        PLUMBING = 'PLUMBING', 'Plumbing'
        CLEANING = 'CLEANING', 'Cleaning'
        SECURITY = 'SECURITY', 'Security'
        OTHER = 'OTHER', 'Other'

    class Status(models.TextChoices):
        OPEN = 'OPEN', 'Open'
        IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
        RESOLVED = 'RESOLVED', 'Resolved'

    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='complaints')
    room = models.ForeignKey(Room, on_delete=models.PROTECT, related_name='complaints')
    category = models.CharField(max_length=20, choices=Category.choices)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-created_at',)

    def __str__(self):
        return f"{self.category}: {self.description[:40]}"

# Create your models here.
