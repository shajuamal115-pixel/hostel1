from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from hostels.models import Hostel
from .models import UserProfile


class RegistrationForm(UserCreationForm):
    required_css_class = 'required'

    account_type = forms.ChoiceField(
        choices=(('STUDENT', 'Student'), ('HOSTEL', 'Hostel / Hostel Manager')),
        initial='STUDENT',
        label='I am registering as',
    )
    first_name = forms.CharField(max_length=50)
    last_name = forms.CharField(max_length=50)
    email = forms.EmailField()
    phone = forms.CharField(max_length=15, required=False)
    hostel_name = forms.CharField(max_length=100, required=False, label='Hostel name')
    hostel_address = forms.CharField(
        required=False,
        label='Hostel address',
        widget=forms.Textarea(attrs={'rows': 3}),
    )
    warden_name = forms.CharField(max_length=100, required=False, label='Warden / contact person')
    hostel_phone = forms.CharField(max_length=15, required=False, label='Hostel contact number')

    class Meta:
        model = User
        fields = (
            'account_type', 'username', 'first_name', 'last_name', 'email', 'phone',
            'hostel_name', 'hostel_address', 'warden_name', 'hostel_phone',
            'password1', 'password2',
        )

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get('account_type') == 'HOSTEL':
            for field in ('hostel_name', 'hostel_address', 'warden_name', 'hostel_phone'):
                if not cleaned_data.get(field):
                    self.add_error(field, 'This field is required for hostel registration.')
        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            role = (
                UserProfile.Role.HOSTEL
                if self.cleaned_data['account_type'] == 'HOSTEL'
                else UserProfile.Role.STUDENT
            )
            UserProfile.objects.create(
                user=user,
                role=role,
                phone=self.cleaned_data.get('phone', ''),
            )
            if role == UserProfile.Role.HOSTEL:
                Hostel.objects.create(
                    manager=user,
                    name=self.cleaned_data['hostel_name'],
                    address=self.cleaned_data['hostel_address'],
                    warden_name=self.cleaned_data['warden_name'],
                    phone=self.cleaned_data['hostel_phone'],
                )
        return user


class LoginForm(AuthenticationForm):
    required_css_class = 'required'
    username = forms.CharField(widget=forms.TextInput(attrs={'autofocus': True}))
