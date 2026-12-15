from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import AllocationForm, ComplaintForm, HostelForm, RoomBookingForm, RoomForm
from .models import Allocation, Complaint, Hostel, Room


def is_admin(user):
    return user.is_superuser or getattr(getattr(user, 'profile', None), 'role', None) == 'ADMIN'


def is_hostel_manager(user):
    return getattr(getattr(user, 'profile', None), 'role', None) == 'HOSTEL'


def can_manage_hostels(user):
    return is_admin(user) or is_hostel_manager(user)


def managed_hostels(user):
    hostels = Hostel.objects.all()
    return hostels if is_admin(user) else hostels.filter(manager=user)


def can_manage_hostel(user, hostel):
    return is_admin(user) or (is_hostel_manager(user) and hostel.manager_id == user.pk)


def is_student(user):
    return getattr(getattr(user, 'profile', None), 'role', None) in ('STUDENT', 'USER')


def home(request):
    context = {
        'hostel_count': Hostel.objects.count(),
        'room_count': Room.objects.filter(is_active=True).count(),
        'student_count': Allocation.objects.filter(status=Allocation.Status.ACTIVE).count(),
        'open_complaints': Complaint.objects.exclude(status=Complaint.Status.RESOLVED).count(),
    }
    return render(request, 'hostels/home.html', context)


@login_required
def dashboard(request):
    if is_admin(request.user):
        return render(request, 'hostels/admin_dashboard.html', {
            'registered_users': User.objects.count(),
            'hostels': Hostel.objects.count(),
            'rooms': Room.objects.count(),
            'pending_allocations': Allocation.objects.filter(
                status=Allocation.Status.PENDING,
            ).count(),
            'open_complaints': Complaint.objects.exclude(
                status=Complaint.Status.RESOLVED,
            ).count(),
        })

    if is_hostel_manager(request.user):
        hostels = managed_hostels(request.user)
        allocations = Allocation.objects.filter(room__hostel__in=hostels)
        complaints = Complaint.objects.filter(room__hostel__in=hostels)
    else:
        hostels = Hostel.objects.all()
        allocations = Allocation.objects.filter(student=request.user)
        complaints = Complaint.objects.filter(student=request.user)
    context = {
        'is_admin': is_admin(request.user),
        'is_hostel_manager': is_hostel_manager(request.user),
        'hostels': hostels.count(),
        'rooms': Room.objects.filter(hostel__in=hostels).count(),
        'active_allocations': allocations.filter(status=Allocation.Status.ACTIVE).count(),
        'pending_allocations': allocations.filter(status=Allocation.Status.PENDING).count(),
        'open_complaints': complaints.exclude(status=Complaint.Status.RESOLVED).count(),
    }
    return render(request, 'hostels/dashboard.html', context)


@login_required
def admin_user_list(request):
    if not is_admin(request.user):
        return render(request, '403.html', status=403)

    users = User.objects.select_related('profile').order_by('username')
    for user in users:
        profile = getattr(user, 'profile', None)
        user.role_label = (
            profile.get_role_display()
            if profile
            else ('Admin' if user.is_superuser else 'Unassigned')
        )

    return render(request, 'hostels/admin_user_list.html', {'users': users})


@login_required
def hostel_list(request):
    hostels = Hostel.objects.annotate(room_total=Count('rooms'))
    query = request.GET.get('q', '')
    if query:
        hostels = hostels.filter(Q(name__icontains=query) | Q(address__icontains=query))
    return render(request, 'hostels/hostel_list.html', {
        'hostels': hostels,
        'query': query,
        'is_admin': is_admin(request.user),
    })


@login_required
def hostel_add(request):
    if not is_admin(request.user):
        return render(request, '403.html', status=403)
    if request.method == 'POST':
        form = HostelForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Hostel added successfully.')
            return redirect('hostel_list')
    else:
        form = HostelForm()
    return render(request, 'hostels/form.html', {'form': form, 'title': 'Add Hostel'})


@login_required
def hostel_edit(request, pk):
    hostel = get_object_or_404(Hostel, pk=pk)
    if not can_manage_hostel(request.user, hostel):
        return render(request, '403.html', status=403)
    form = HostelForm(request.POST or None, instance=hostel)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Hostel updated successfully.')
        return redirect('hostel_list')
    return render(request, 'hostels/form.html', {'form': form, 'title': 'Edit Hostel'})


@login_required
def hostel_delete(request, pk):
    hostel = get_object_or_404(Hostel, pk=pk)
    if not can_manage_hostel(request.user, hostel):
        return render(request, '403.html', status=403)
    if request.method == 'POST':
        hostel.delete()
        messages.success(request, 'Hostel deleted successfully.')
        return redirect('hostel_list')
    return render(request, 'hostels/confirm_delete.html', {'object': hostel})


@login_required
def room_list(request):
    rooms = Room.objects.select_related('hostel')
    hostels = Hostel.objects.all()
    if is_hostel_manager(request.user) and not is_admin(request.user):
        hostels = managed_hostels(request.user)
        rooms = rooms.filter(hostel__in=hostels)
    hostel_id = request.GET.get('hostel')
    gender = request.GET.get('gender')
    query = request.GET.get('q', '')
    if hostel_id:
        rooms = rooms.filter(hostel_id=hostel_id)
    if gender:
        rooms = rooms.filter(gender=gender)
    if query:
        rooms = rooms.filter(Q(room_number__icontains=query) | Q(hostel__name__icontains=query))
    return render(request, 'hostels/room_list.html', {
        'rooms': rooms,
        'hostels': hostels,
        'query': query,
        'gender': gender,
        'is_admin': is_admin(request.user),
        'is_hostel_manager': is_hostel_manager(request.user),
        'is_student': is_student(request.user),
    })


@login_required
def room_add(request):
    if not can_manage_hostels(request.user):
        return render(request, '403.html', status=403)
    form = RoomForm(request.POST or None, user=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Room added successfully.')
        return redirect('room_list')
    return render(request, 'hostels/form.html', {'form': form, 'title': 'Add Room'})


@login_required
def room_edit(request, pk):
    room = get_object_or_404(Room, pk=pk)
    if not can_manage_hostel(request.user, room.hostel):
        return render(request, '403.html', status=403)
    form = RoomForm(request.POST or None, instance=room, user=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Room updated successfully.')
        return redirect('room_list')
    return render(request, 'hostels/form.html', {'form': form, 'title': 'Edit Room'})


@login_required
def room_delete(request, pk):
    room = get_object_or_404(Room, pk=pk)
    if not can_manage_hostel(request.user, room.hostel):
        return render(request, '403.html', status=403)
    if request.method == 'POST':
        room.delete()
        messages.success(request, 'Room deleted successfully.')
        return redirect('room_list')
    return render(request, 'hostels/confirm_delete.html', {'object': room})


@login_required
def room_book(request, pk):
    if not is_student(request.user):
        messages.error(request, 'Only student accounts can book a room.')
        return redirect('room_list')

    room = get_object_or_404(Room, pk=pk, is_active=True)
    existing = Allocation.objects.filter(
        student=request.user,
        status__in=('PENDING', 'ACTIVE'),
    ).exists()
    if existing:
        messages.warning(request, 'You already have a pending or active room allocation.')
        return redirect('allocation_list')

    if room.available_slots() < 1:
        messages.error(request, 'This room is full. Please choose another room.')
        return redirect('room_list')

    if request.method == 'POST':
        form = RoomBookingForm(request.POST)
        if form.is_valid():
            Allocation.objects.create(
                student=request.user,
                room=room,
                start_date=form.cleaned_data['start_date'],
                status=Allocation.Status.PENDING,
            )
            messages.success(request, 'Room booking submitted and awaiting hostel approval.')
            return redirect('allocation_list')
    else:
        form = RoomBookingForm()

    return render(request, 'hostels/room_book.html', {'room': room, 'form': form})


@login_required
def allocation_list(request):
    allocations = Allocation.objects.select_related('student', 'room', 'room__hostel')
    if is_hostel_manager(request.user) and not is_admin(request.user):
        allocations = allocations.filter(room__hostel__in=managed_hostels(request.user))
    elif not is_admin(request.user):
        allocations = allocations.filter(student=request.user)
    query = request.GET.get('q', '')
    if query:
        allocations = allocations.filter(
            Q(student__username__icontains=query) |
            Q(student__first_name__icontains=query) |
            Q(room__room_number__icontains=query)
        )
    status = request.GET.get('status', '')
    if status:
        allocations = allocations.filter(status=status)
    return render(request, 'hostels/allocation_list.html', {
        'allocations': allocations,
        'query': query,
        'status': status,
        'statuses': Allocation.Status.choices,
        'can_manage_allocations': can_manage_hostels(request.user),
    })


@login_required
def allocation_add(request):
    if not can_manage_hostels(request.user):
        return render(request, '403.html', status=403)
    form = AllocationForm(request.POST or None, user=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Room allocation saved.')
        return redirect('allocation_list')
    return render(request, 'hostels/form.html', {'form': form, 'title': 'Allocate Room'})


@login_required
def allocation_edit(request, pk):
    if not can_manage_hostels(request.user):
        return render(request, '403.html', status=403)
    allocations = Allocation.objects.select_related('room__hostel')
    if not is_admin(request.user):
        allocations = allocations.filter(room__hostel__in=managed_hostels(request.user))
    allocation = get_object_or_404(allocations, pk=pk)
    form = AllocationForm(request.POST or None, instance=allocation, user=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Allocation updated.')
        return redirect('allocation_list')
    return render(request, 'hostels/form.html', {'form': form, 'title': 'Edit Allocation'})


@login_required
def complaint_list(request):
    complaints = Complaint.objects.select_related('student', 'room', 'room__hostel')
    if not is_admin(request.user):
        complaints = complaints.filter(student=request.user)
    status = request.GET.get('status')
    if status:
        complaints = complaints.filter(status=status)
    return render(request, 'hostels/complaint_list.html', {
        'complaints': complaints,
        'status': status,
    })


@login_required
def complaint_add(request):
    form = ComplaintForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        complaint = form.save(commit=False)
        complaint.student = request.user
        complaint.save()
        messages.success(request, 'Complaint submitted.')
        return redirect('complaint_list')
    return render(request, 'hostels/form.html', {'form': form, 'title': 'Submit Complaint'})


@login_required
def complaint_edit(request, pk):
    complaint = get_object_or_404(Complaint, pk=pk)
    if not is_admin(request.user) and complaint.student != request.user:
        return render(request, '403.html', status=403)
    if is_admin(request.user):
        fields = ('status',)
    else:
        fields = ('room', 'category', 'description')
    form = ComplaintForm(request.POST or None, instance=complaint)
    if is_admin(request.user):
        from django import forms
        class StatusForm(forms.ModelForm):
            class Meta:
                model = Complaint
                fields = ('status',)
        form = StatusForm(request.POST or None, instance=complaint)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Complaint updated.')
        return redirect('complaint_list')
    return render(request, 'hostels/form.html', {'form': form, 'title': 'Update Complaint'})

# Create your views here.
