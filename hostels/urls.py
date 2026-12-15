from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('manage/users/', views.admin_user_list, name='admin_user_list'),
    path('hostels/', views.hostel_list, name='hostel_list'),
    path('hostels/add/', views.hostel_add, name='hostel_add'),
    path('hostels/<int:pk>/edit/', views.hostel_edit, name='hostel_edit'),
    path('hostels/<int:pk>/delete/', views.hostel_delete, name='hostel_delete'),
    path('rooms/', views.room_list, name='room_list'),
    path('rooms/add/', views.room_add, name='room_add'),
    path('rooms/<int:pk>/edit/', views.room_edit, name='room_edit'),
    path('rooms/<int:pk>/delete/', views.room_delete, name='room_delete'),
    path('rooms/<int:pk>/book/', views.room_book, name='room_book'),
    path('allocations/', views.allocation_list, name='allocation_list'),
    path('allocations/add/', views.allocation_add, name='allocation_add'),
    path('allocations/<int:pk>/edit/', views.allocation_edit, name='allocation_edit'),
    path('complaints/', views.complaint_list, name='complaint_list'),
    path('complaints/add/', views.complaint_add, name='complaint_add'),
    path('complaints/<int:pk>/edit/', views.complaint_edit, name='complaint_edit'),
]
