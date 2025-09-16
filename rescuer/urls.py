from django.urls import path
from . import views

urlpatterns = [
    # ... existing urls ...
    path('adoption-application/', views.adoption_application, name='adoption_application'),
    path('submit-adoption-application/', views.submit_adoption_application, name='submit_adoption_application'),
] 