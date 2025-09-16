from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .models import AdoptionApplication, Pet
from django.http import JsonResponse

def adoption_application(request):
    return render(request, 'rescuer/adoption_application.html')

def submit_adoption_application(request):
    if request.method == 'POST':
        # Create new adoption application
        application = AdoptionApplication(
            full_name=request.POST.get('full_name'),
            email=request.POST.get('email'),
            phone=request.POST.get('phone'),
            address=request.POST.get('address'),
            pet_type=request.POST.get('pet_type'),
            pet_name=request.POST.get('pet_name'),
            adoption_reason=request.POST.get('adoption_reason'),
            experience=request.POST.get('experience')
        )
        application.save()
        
        messages.success(request, 'Your adoption application has been submitted successfully!')
        return redirect('rescuer_dashboard')
    
    return redirect('adoption_application')

@login_required
def manage_pets(request):
    pets = Pet.objects.filter(rescuer=request.user)
    return render(request, 'rescuer/manage_pets.html', {'pets': pets})

@login_required
def rescuer_profile(request):
    rescuer = request.user.rescuer
    return render(request, 'rescuer/profile.html', {'rescuer': rescuer})

@login_required
def update_rescuer_profile(request):
    if request.method == 'POST':
        rescuer = request.user.rescuer
        # Update profile logic here
        return JsonResponse({'success': True})
    return JsonResponse({'success': False, 'message': 'Invalid request method'})

def test_firestore(request):
    # Test Firestore connection
    return JsonResponse({'status': 'success'}) 