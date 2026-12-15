from django import forms
from django.contrib.auth.models import User

from accounts.models import UserProfile
from .models import Allocation, Complaint, Hostel, Room


class HostelForm(forms.ModelForm):
    required_css_class = 'required'

    class Meta:
        model = Hostel
        exclude = ('manager',)


class RoomForm(forms.ModelForm):
    required_css_class = 'required'

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None and not is_admin_user(user):
            self.fields['hostel'].queryset = Hostel.objects.filter(manager=user)

    class Meta:
        model = Room
        fields = '__all__'


class AllocationForm(forms.ModelForm):
    required_css_class = 'required'

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            if not is_admin_user(user):
                managed_hostels = Hostel.objects.filter(manager=user)
                self.fields['room'].queryset = Room.objects.filter(hostel__in=managed_hostels)
            self.fields['student'].queryset = User.objects.filter(
                profile__role__in=(UserProfile.Role.STUDENT, UserProfile.Role.USER)
            )

    class Meta:
        model = Allocation
        fields = '__all__'
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        student = cleaned_data.get('student')
        room = cleaned_data.get('room')
        if not student or not room:
            return cleaned_data

        duplicate = Allocation.objects.filter(
            student=student,
            status__in=(Allocation.Status.PENDING, Allocation.Status.ACTIVE),
        )
        if self.instance.pk:
            duplicate = duplicate.exclude(pk=self.instance.pk)
        if duplicate.exists():
            self.add_error('student', 'This student already has a pending or active allocation.')

        occupied = room.occupied_count()
        if self.instance.pk and self.instance.room_id == room.pk and self.instance.status in (
            Allocation.Status.PENDING,
            Allocation.Status.ACTIVE,
        ):
            occupied -= 1
        if cleaned_data.get('status') in (Allocation.Status.PENDING, Allocation.Status.ACTIVE):
            if occupied >= room.capacity:
                self.add_error('room', 'This room is already at capacity.')
        return cleaned_data


class ComplaintForm(forms.ModelForm):
    required_css_class = 'required'

    class Meta:
        model = Complaint
        fields = ('room', 'category', 'description')
        widgets = {'description': forms.Textarea(attrs={'rows': 4})}


class RoomBookingForm(forms.Form):
    required_css_class = 'required'
    start_date = forms.DateField(
        label='Preferred move-in date',
        widget=forms.DateInput(attrs={'type': 'date'}),
    )


def is_admin_user(user):
    return user.is_superuser or getattr(getattr(user, 'profile', None), 'role', None) == UserProfile.Role.ADMIN
