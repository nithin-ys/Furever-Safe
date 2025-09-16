"""
URL configuration for myproject project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from . import views
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.staticfiles.urls import staticfiles_urlpatterns

urlpatterns = [
    path('', views.home, name='home'),
    path('choose-role/', views.choose_role, name='choose_role'),
    path('admin/', admin.site.urls),
    path('adopter/login/', views.adopter_login, name='adopter_login'),
    path('adopter/register/', views.adopter_register, name='adopter_register'),
    path('adopter/dashboard/', views.adopter_dashboard, name='adopter_dashboard'),
    path('adopter/logout/', views.adopter_logout, name='adopter_logout'),
    path('rescuer/login/', views.rescuer_login, name='rescuer_login'),
    path('rescuer/dashboard/', views.rescuer_dashboard, name='rescuer_dashboard'),
    path('rescuer/register/', views.rescuer_register, name='rescuer_register'),
    path('rescuer/profile/', views.rescuer_profile, name='rescuer_profile'),
    path('rescuer/update-profile/', views.update_rescuer_profile, name='update_rescuer_profile'),
    path('rescuer/manage-pets/', views.manage_pets, name='manage_pets'),
    path('rescuer/delete-pet/<str:pet_id>/', views.delete_pet, name='delete_pet'),
    path('rescuer/mark-pet-adopted/<str:pet_id>/', views.mark_pet_adopted, name='mark_pet_adopted'),
    path('rescuer/fix-adopted-pets/', views.fix_adopted_pets, name='fix_adopted_pets'),
    path('rescuer/applications/', views.adoption_applications, name='adoption_applications'),
    path('rescuer/application/<str:application_id>/update-status/', views.update_application_status, name='update_application_status'),
    path('rescuer/messages/', views.rescuer_inbox, name='rescuer_inbox'),
    path('rescuer/messages/send/', views.rescuer_send_message, name='rescuer_send_message'),
    path('test-firestore/', views.test_firestore, name='test_firestore'),
    path('pets/', views.pet_list, name='pet_list'),
    path('pets/favorites/', views.favorite_pets, name='favorite_pets'),
    path('pets/favorites/remove/', views.remove_favorite, name='remove_favorite'),
    path('pets/favorites/add/', views.add_to_favorites, name='add_to_favorites'),
    path('pets/adopt/', views.submit_adoption_application, name='submit_adoption_application'),
    path('messages/', views.inbox, name='inbox'),
    path('messages/send/', views.send_message, name='send_message'),
    path('messages/start/', views.start_conversation, name='start_conversation'),
    path('profile/', views.profile, name='profile'),
    path('profile/update/', views.update_profile, name='update_profile'),
    path('applications/', views.my_applications, name='my_applications'),
    path('applications/cancel/', views.cancel_application, name='cancel_application'),
    path('settings/', views.settings, name='settings'),
    path('grooming/', views.grooming, name='grooming'),
    path('save-theme/', views.save_theme_preference, name='save_theme_preference'),
    path('test-static/', views.test_static, name='test_static'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += staticfiles_urlpatterns()
