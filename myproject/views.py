from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import JsonResponse
from .models import Adopter, Rescuer, AdoptionApplication, Pet, Conversation, Message, RescuerRewards
from django.contrib.auth.hashers import check_password, make_password
from .firebase_config import auth as firebase_auth
from django.utils import timezone
from datetime import datetime
from django.core.files.storage import FileSystemStorage
import os
from django.contrib.auth import logout
from google.cloud.firestore import FieldFilter

def home(request):
    return render(request, 'index.html')

def choose_role(request):
    return render(request, 'choose_role.html')

def adopter_register(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        phone_number = request.POST.get('phone_number')
        address = request.POST.get('address')

        # Check if username or email already exists in adopter collection
        if Adopter.get_by_username(username):
            messages.error(request, 'Username already exists')
            return redirect('adopter_register')
        if Adopter.get_by_email(email):
            messages.error(request, 'Email already exists')
            return redirect('adopter_register')
            
        # Check if email exists in rescuer collection
        if Rescuer.get_by_email(email):
            messages.error(request, 'This email is already registered as a rescuer')
            return redirect('adopter_register')

        # Create Firebase user
        try:
            user = firebase_auth.create_user(
                email=email,
                password=password,
                display_name=f"{first_name} {last_name}"
            )
        except Exception as e:
            messages.error(request, f'Error creating user: {str(e)}')
            return redirect('adopter_register')

        # Create adopter in Firestore
        adopter_data = {
            'username': username,
            'email': email,
            'password': make_password(password),
            'first_name': first_name,
            'last_name': last_name,
            'phone_number': phone_number,
            'address': address
        }
        
        try:
            adopter_id = Adopter.create(adopter_data)
            request.session['user_id'] = adopter_id
            request.session['user_type'] = 'adopter'
            return redirect('adopter_dashboard')
        except Exception as e:
            # Clean up Firebase user if Firestore creation fails
            firebase_auth.delete_user(user.uid)
            messages.error(request, f'Error creating adopter: {str(e)}')
            return redirect('adopter_register')

    return render(request, 'adopter/register.html')

def adopter_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        adopter = Adopter.get_by_username(username)
        if adopter and check_password(password, adopter['password']):
            request.session['user_id'] = adopter['id']
            request.session['user_type'] = 'adopter'
            return redirect('adopter_dashboard')
        else:
            messages.error(request, 'Invalid username or password')
    
    return render(request, 'adopter/login.html')

def adopter_dashboard(request):
    if 'user_id' not in request.session or request.session['user_type'] != 'adopter':
        return redirect('adopter_login')
    
    adopter = Adopter.get_by_id(request.session['user_id'])
    if not adopter:
        return redirect('adopter_login')
    
    # Get counts for the dashboard stats
    context = {
        'adopter': adopter,
        'favorites_count': 0,  # You can implement these counts when you have the related models
        'applications_count': 0,
        'messages_count': 0,
        'viewed_pets_count': 0,
        'recent_activities': []  # Add recent activities when you implement that feature
    }
    return render(request, 'adopter/dashboard.html', context)

def pet_list(request):
    # We'll use a direct Firestore query to get all pets
    try:
        # Get all pets directly from the database
        from .models import db
        
        # Query the pets collection directly
        pet_ref = db.collection('pets')
        
        # Get ALL pets first
        all_docs = list(pet_ref.stream())
        
        # Debug information
        print(f"DEBUG: Total pets found in database: {len(all_docs)}")
        
        # Process the pets and manually filter out adopted ones
        all_pets = []
        for doc in all_docs:
            pet_data = doc.to_dict()
            pet_data['id'] = doc.id
            
            # Debug each pet
            print(f"DEBUG: Pet ID {doc.id}, Name: {pet_data.get('name', 'unknown')}, Status: {pet_data.get('status', 'unknown')}")
            
            # Skip this pet if it's marked as adopted in any way
            status = str(pet_data.get('status', '')).lower()
            is_adopted = pet_data.get('is_adopted', False)
            
            if 'adopted' in status or is_adopted:
                print(f"DEBUG: Skipping adopted pet {doc.id}")
                continue
                
            all_pets.append(pet_data)
        
        print(f"DEBUG: Pets after filtering: {len(all_pets)}")
        
        # Get user favorites if logged in
        user_favorites = []
        if 'user_id' in request.session and request.session['user_type'] == 'adopter':
            adopter_id = request.session['user_id']
            favorites_ref = db.collection('favorites').where('adopter_id', '==', adopter_id)
            favorites_docs = favorites_ref.stream()
            user_favorites = [doc.to_dict().get('pet_id') for doc in favorites_docs]
        
        # Mark favorites
        for pet in all_pets:
            pet['is_favorite'] = pet.get('id') in user_favorites
        
        # Get unique locations for filter dropdown
        locations = list(set(pet.get('location', '') for pet in all_pets if pet.get('location')))
        
        context = {
            'pets': all_pets,
            'user_favorites': user_favorites,
            'locations': locations
        }
        return render(request, 'adopter/pet_list.html', context)
    
    except Exception as e:
        # For debugging purposes, print the error
        print(f"Error in pet_list view: {str(e)}")
        
        # Return an empty list of pets for now
        return render(request, 'adopter/pet_list.html', {'pets': [], 'user_favorites': [], 'locations': []})

def favorite_pets(request):
    if 'user_id' not in request.session or request.session.get('user_type') != 'adopter':
        # Redirect to login if not logged in as an adopter
        messages.error(request, 'Please log in as an adopter to view favorites')
        return redirect('adopter_login')
        
    try:
        adopter_id = request.session['user_id']
        from .models import db
        
        # Get favorites for this adopter
        favorites_ref = db.collection('favorites').where('adopter_id', '==', adopter_id)
        favorites_docs = favorites_ref.stream()
        
        # Extract pet IDs from favorites
        favorite_pet_ids = [doc.to_dict().get('pet_id') for doc in favorites_docs]
        
        # Get pet details for each favorite
        favorites = []
        for pet_id in favorite_pet_ids:
            if pet_id:
                pet_doc = db.collection('pets').document(pet_id).get()
                if pet_doc.exists:
                    pet_data = pet_doc.to_dict()
                    pet_data['id'] = pet_doc.id
                    
                    # Get favorite ID for this pet
                    favorite_ref = db.collection('favorites').where('adopter_id', '==', adopter_id).where('pet_id', '==', pet_id)
                    favorite_docs = favorite_ref.stream()
                    for doc in favorite_docs:
                        pet_data['favorite_id'] = doc.id
                        break
                        
                    favorites.append(pet_data)
        
        context = {
            'favorites': favorites
        }
        return render(request, 'adopter/favorite_pets.html', context)
    except Exception as e:
        print(f"Error in favorite_pets view: {str(e)}")
        messages.error(request, 'An error occurred while retrieving your favorites')
        return render(request, 'adopter/favorite_pets.html', {'favorites': []})

def remove_favorite(request):
    if request.method == 'POST' and request.session.get('user_type') == 'adopter':
        try:
            from .models import db
            
            favorite_id = request.POST.get('favorite_id')
            adopter_id = request.session.get('user_id')
            
            if not favorite_id:
                return JsonResponse({'success': False, 'error': 'Favorite ID is required'}, status=400)
            
            # Two ways to delete a favorite:
            # 1. If it's a document ID, delete directly
            try:
                # Try to delete by document ID
                db.collection('favorites').document(favorite_id).delete()
                return JsonResponse({'success': True})
            except Exception as e:
                # If it fails, it might be a pet ID instead
                # Find the favorite document with this adopter_id and pet_id
                favorites_ref = db.collection('favorites').where('adopter_id', '==', adopter_id).where('pet_id', '==', favorite_id)
                favorites = favorites_ref.stream()
                
                deleted = False
                for favorite in favorites:
                    # Delete the favorite
                    favorite.reference.delete()
                    deleted = True
                    break
                    
                if not deleted:
                    return JsonResponse({'success': False, 'error': 'Favorite not found'}, status=404)
                    
                return JsonResponse({'success': True})
        except Exception as e:
            print(f"Error removing favorite: {str(e)}")
            return JsonResponse({'success': False, 'error': str(e)}, status=500)
    
    return JsonResponse({'success': False, 'error': 'Invalid request'}, status=400)

def add_to_favorites(request):
    if request.method == 'POST' and request.session.get('user_type') == 'adopter':
        try:
            from .models import db
            
            pet_id = request.POST.get('pet_id')
            adopter_id = request.session.get('user_id')
            
            if not pet_id:
                return JsonResponse({'success': False, 'error': 'Pet ID is required'}, status=400)
            
            # Check if pet exists
            pet_ref = db.collection('pets').document(pet_id)
            pet = pet_ref.get()
            
            if not pet.exists:
                return JsonResponse({'success': False, 'error': 'Pet not found'}, status=404)
                
            # Check if this pet is already in favorites
            favorites_ref = db.collection('favorites').where('adopter_id', '==', adopter_id).where('pet_id', '==', pet_id)
            existing_favorites = favorites_ref.stream()
            
            # Convert to list to check if any favorites exist
            existing_favorites_list = list(existing_favorites)
            if existing_favorites_list:
                # Already in favorites, return the existing favorite ID
                favorite_id = existing_favorites_list[0].id
                return JsonResponse({'success': True, 'favorite_id': favorite_id, 'message': 'Already in favorites'})
            
            # Add to favorites
            favorite_data = {
                'adopter_id': adopter_id,
                'pet_id': pet_id,
                'created_at': datetime.now().isoformat()
            }
            
            favorite_ref = db.collection('favorites').add(favorite_data)
            favorite_id = favorite_ref[1].id
            
            return JsonResponse({'success': True, 'favorite_id': favorite_id})
        except Exception as e:
            print(f"Error adding to favorites: {str(e)}")
            return JsonResponse({'success': False, 'error': str(e)}, status=500)
    
    return JsonResponse({'success': False, 'error': 'Invalid request'}, status=400)

def submit_adoption_application(request):
    if request.method == 'POST' and request.session.get('user_type') == 'adopter':
        try:
            from .models import db
            
            pet_id = request.POST.get('pet_id')
            adopter_id = request.session.get('user_id')
            
            if not pet_id:
                return JsonResponse({'success': False, 'error': 'Pet ID is required'}, status=400)
            
            # Get pet details to get the rescuer_id
            pet_doc = db.collection('pets').document(pet_id).get()
            if not pet_doc.exists:
                return JsonResponse({'success': False, 'error': 'Pet not found'}, status=404)
                
            pet_data = pet_doc.to_dict()
            rescuer_id = pet_data.get('rescuer_id')
            
            if not rescuer_id:
                return JsonResponse({'success': False, 'error': 'Rescuer information not found for this pet'}, status=404)
            
            # Get adopter details
            adopter = Adopter.get_by_id(adopter_id)
            if not adopter:
                return JsonResponse({'success': False, 'error': 'Adopter information not found'}, status=404)
            
            # Create application data
            application_data = {
                'pet_id': pet_id,
                'adopter_id': adopter_id,
                'rescuer_id': rescuer_id,
                'name': f"{adopter.get('first_name', '')} {adopter.get('last_name', '')}",
                'email': adopter.get('email', ''),
                'phone': adopter.get('phone_number', ''),
                'address': adopter.get('address', ''),
                'occupation': request.POST.get('occupation', 'Not specified'),
                'housing_type': request.POST.get('housing_type', 'Not specified'),
                'has_yard': request.POST.get('has_yard') == 'true',
                'has_other_pets': request.POST.get('has_other_pets') == 'true',
                'other_pets_details': request.POST.get('other_pets_details', ''),
                'previous_pet_experience': request.POST.get('previous_pet_experience', ''),
                'reason_for_adoption': request.POST.get('reason_for_adoption', 'Interested in adoption'),
                'additional_comments': request.POST.get('additional_comments', '')
            }
            
            # Create adoption application
            application_id = AdoptionApplication.create(application_data)
            
            return JsonResponse({
                'success': True, 
                'application_id': application_id,
                'message': 'Your adoption application has been submitted successfully!'
            })
            
        except Exception as e:
            print(f"Error submitting adoption application: {str(e)}")
            return JsonResponse({'success': False, 'error': str(e)}, status=500)
    
    return JsonResponse({'success': False, 'error': 'Invalid request'}, status=400)

def inbox(request):
    if 'user_id' not in request.session or request.session.get('user_type') != 'adopter':
        # Redirect to login if not logged in as an adopter
        return redirect('adopter_login')
        
    try:
        adopter_id = request.session['user_id']
        adopter = Adopter.get_by_id(adopter_id)
        
        # Get conversations for this adopter
        conversations = Conversation.get_by_adopter(adopter_id)
        
        # Get active conversation if specified in URL
        active_conversation_id = request.GET.get('conversation')
        active_conversation = None
        messages_list = []
        
        if active_conversation_id:
            for conv in conversations:
                if conv['id'] == active_conversation_id:
                    active_conversation = conv
                    # Get messages for this conversation
                    messages_list = Message.get_by_conversation(active_conversation_id)
                    break
        elif conversations:
            # Default to first conversation if none specified
            active_conversation = conversations[0]
            messages_list = Message.get_by_conversation(active_conversation['id'])
        
        context = {
            'adopter': adopter,
            'conversations': conversations,
            'active_conversation': active_conversation,
            'messages_list': messages_list
        }
        return render(request, 'adopter/inbox.html', context)
    except Exception as e:
        print(f"Error in inbox view: {str(e)}")
        return render(request, 'adopter/inbox.html', {
            'adopter': None,
            'conversations': [],
            'active_conversation': None,
            'messages_list': []
        })

def send_message(request):
    if request.method == 'POST' and request.session.get('user_type') == 'adopter':
        try:
            conversation_id = request.POST.get('conversation_id')
            message_content = request.POST.get('message')
            adopter_id = request.session.get('user_id')
            
            if not conversation_id or not message_content:
                return JsonResponse({'success': False, 'error': 'Missing required fields'}, status=400)
            
            # Send the message
            message_id = Message.create({
                'conversation_id': conversation_id,
                'content': message_content,
                'sender_id': adopter_id,
                'sender_type': 'adopter',
                'timestamp': datetime.now()
            })
            
            if message_id:
                # Redirect back to the conversation
                return redirect(f'/messages/?conversation={conversation_id}')
            else:
                return JsonResponse({'success': False, 'error': 'Error sending message'}, status=500)
                
        except Exception as e:
            print(f"Error sending message: {str(e)}")
            return JsonResponse({'success': False, 'error': str(e)}, status=500)
    
    return JsonResponse({'success': False, 'error': 'Invalid request'}, status=400)

def start_conversation(request):
    if request.method == 'POST' and request.session.get('user_type') == 'adopter':
        try:
            adopter_id = request.session.get('user_id')
            rescuer_id = request.POST.get('rescuer_id')
            pet_id = request.POST.get('pet_id')
            application_id = request.POST.get('application_id')
            
            print(f"Starting conversation - Adopter: {adopter_id}, Rescuer: {rescuer_id}, Pet: {pet_id}")
            
            if not rescuer_id:
                return JsonResponse({'success': False, 'error': 'Rescuer ID is required'}, status=400)
            
            # Check if conversation already exists
            existing_conversations = Conversation.get_by_adopter_and_rescuer(adopter_id, rescuer_id)
            
            conversation_id = None
            if existing_conversations:
                # Use the existing conversation
                print(f"Using existing conversation: {existing_conversations[0]['id']}")
                conversation_id = existing_conversations[0]['id']
            else:
                # Create a new conversation
                print("Creating new conversation")
                conversation_data = {
                    'adopter_id': adopter_id,
                    'rescuer_id': rescuer_id,
                    'created_at': datetime.now()
                }
                
                if pet_id:
                    conversation_data['pet_id'] = pet_id
                
                if application_id:
                    conversation_data['application_id'] = application_id
                
                conversation_id = Conversation.create(conversation_data)
                print(f"Created new conversation with ID: {conversation_id}")
            
            if not conversation_id:
                return JsonResponse({'success': False, 'error': 'Failed to create or find conversation'}, status=500)
                
            # Redirect to messages with the conversation parameter
            return redirect(f'/messages/?conversation={conversation_id}')
                
        except Exception as e:
            print(f"Error starting conversation: {str(e)}")
            return JsonResponse({'success': False, 'error': str(e)}, status=500)
    
    return JsonResponse({'success': False, 'error': 'Invalid request'}, status=400)

def profile(request):
    if 'user_id' not in request.session or request.session.get('user_type') != 'adopter':
        return redirect('adopter_login')
    
    adopter = Adopter.get_by_id(request.session['user_id'])
    if not adopter:
        return redirect('adopter_login')
        
    # Get stats for the profile page
    try:
        # Get favorite count
        favorite_count = 0
        if 'favorites' in adopter and adopter['favorites'] and isinstance(adopter['favorites'], list):
            favorite_count = len(adopter['favorites'])
            
        # Get application count
        application_count = AdoptionApplication.count_by_adopter(adopter['id'])
        
        # Get successful adoptions count
        adoptions_count = AdoptionApplication.count_by_adopter_and_status(adopter['id'], 'approved')
        
        # Check for URL parameters indicating success
        success = request.GET.get('success') == 'true'
        message = request.GET.get('message', '')
        
        context = {
            'adopter': adopter,
            'favorite_count': favorite_count,
            'application_count': application_count,
            'adoptions_count': adoptions_count,
            'success': success,
            'message': message
        }
    except Exception as e:
        print(f"Error getting stats for profile: {str(e)}")
        context = {'adopter': adopter}
    
    return render(request, 'adopter/profile.html', context)

def update_profile(request):
    if request.method == 'POST' and request.session.get('user_type') == 'adopter':
        try:
            adopter = Adopter.get_by_id(request.session['user_id'])
            if not adopter:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({'success': False, 'message': 'Adopter not found'}, status=404)
                messages.error(request, 'Adopter not found')
                return redirect('profile')
            
            # Update basic information
            update_data = {
                'first_name': request.POST.get('first_name'),
                'last_name': request.POST.get('last_name'),
                'email': request.POST.get('email'),
                'phone': request.POST.get('phone'),
                'location': request.POST.get('location'),
                'bio': request.POST.get('bio')
            }
            
            # Handle profile image upload
            if 'profile_image' in request.FILES:
                profile_img = request.FILES['profile_image']
                fs = FileSystemStorage(location='media/adopter_profiles')
                filename = fs.save(f'adopter_{adopter["id"]}_profile.jpg', profile_img)
                update_data['profile_image'] = f'adopter_profiles/{filename}'
            
            # Update social media links
            update_data['facebook'] = request.POST.get('facebook')
            update_data['twitter'] = request.POST.get('twitter')
            update_data['instagram'] = request.POST.get('instagram')
            update_data['linkedin'] = request.POST.get('linkedin')
            
            # Update the adopter in the database
            success = Adopter.update(adopter['id'], update_data)
            
            if success:
                # Check if this is an AJAX request
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': True,
                        'message': 'Profile updated successfully'
                    })
                
                # For regular form submissions
                messages.success(request, 'Profile updated successfully')
                return redirect('profile')
            else:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Failed to update profile'
                    }, status=500)
                
                messages.error(request, 'Failed to update profile')
                return redirect('profile')
            
        except Exception as e:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': str(e)
                }, status=500)
            
            messages.error(request, str(e))
            return redirect('profile')
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': False,
            'message': 'Invalid request'
        }, status=400)
    
    return redirect('profile')

def my_applications(request):
    if 'user_id' not in request.session or request.session.get('user_type') != 'adopter':
        # Redirect to login if not logged in as an adopter
        messages.error(request, 'Please log in as an adopter to view your applications')
        return redirect('adopter_login')
        
    try:
        adopter_id = request.session['user_id']
        adopter = Adopter.get_by_id(adopter_id)
        
        # Get applications for this adopter
        applications = AdoptionApplication.get_by_adopter(adopter_id)
        
        # Get pet details for each application
        for app in applications:
            app['pet'] = Pet.get_by_id(app['pet_id'])
            app['rescuer'] = Rescuer.get_by_id(app['rescuer_id'])
        
        context = {
            'applications': applications,
            'adopter': adopter
        }
        return render(request, 'adopter/my_applications.html', context)
    except Exception as e:
        print(f"Error in my_applications view: {str(e)}")
        messages.error(request, 'An error occurred while retrieving your applications')
        return render(request, 'adopter/my_applications.html', {'applications': [], 'adopter': None})

def cancel_application(request):
    if request.method == 'POST' and request.session.get('user_type') == 'adopter':
        try:
            from .models import db
            
            application_id = request.POST.get('application_id')
            adopter_id = request.session.get('user_id')
            
            if not application_id:
                return JsonResponse({'success': False, 'error': 'Application ID is required'}, status=400)
            
            # Get the application
            application = AdoptionApplication.get_by_id(application_id)
            
            # Check if the application exists and belongs to this adopter
            if not application or application['adopter_id'] != adopter_id:
                return JsonResponse({'success': False, 'error': 'Application not found or unauthorized'}, status=404)
            
            # Only pending applications can be canceled
            if application['status'] != 'pending':
                return JsonResponse({
                    'success': False, 
                    'error': f'Cannot cancel an application with status: {application["status"]}'
                }, status=400)
                
            # Update status to 'canceled'
            success = AdoptionApplication.update_status(
                application_id, 
                'canceled', 
                'Canceled by adopter'
            )
            
            if success:
                return JsonResponse({
                    'success': True, 
                    'message': 'Application canceled successfully'
                })
            else:
                return JsonResponse({
                    'success': False, 
                    'error': 'Error canceling application'
                }, status=500)
                
        except Exception as e:
            print(f"Error canceling application: {str(e)}")
            return JsonResponse({'success': False, 'error': str(e)}, status=500)
    
    return JsonResponse({'success': False, 'error': 'Invalid request'}, status=400)

def settings(request):
    """
    View for user settings
    """
    # Check if user is logged in
    if 'user_id' not in request.session:
        return redirect('home')
    
    user_type = request.session.get('user_type')
    
    # Check if we have a theme preference in the URL
    theme = request.GET.get('theme')
    if theme in ['light', 'dark']:
        request.session['theme'] = theme
    
    # Render settings page based on user type
    if user_type == 'adopter':
        adopter = Adopter.get_by_id(request.session['user_id'])
        return render(request, 'adopter/settings.html', {'adopter': adopter})
    elif user_type == 'rescuer':
        rescuer = Rescuer.get_by_id(request.session['user_id'])
        return render(request, 'rescuer/settings.html', {'rescuer': rescuer})
    else:
        return redirect('home')

def grooming(request):
    """
    View for pet grooming services and information
    """
    # Check if user is logged in
    if 'user_id' not in request.session:
        return redirect('home')
    
    user_type = request.session.get('user_type')
    
    # Only show grooming for adopters
    if user_type == 'adopter':
        adopter = Adopter.get_by_id(request.session['user_id'])
        return render(request, 'adopter/grooming.html', {'adopter': adopter})
    else:
        return redirect('home')

def adopter_logout(request):
    # Clear all session data
    logout(request)
    request.session.flush()
    return redirect('home')

def rescuer_register(request):
    if request.method == 'POST':
        try:
            print("Processing rescuer registration...")
            username = request.POST.get('username')
            email = request.POST.get('email')
            password = request.POST.get('password')
            organization_name = request.POST.get('organization_name')
            contact_person = request.POST.get('contact_person')
            phone_number = request.POST.get('phone_number')
            address = request.POST.get('address')

            print(f"Received data - Username: {username}, Email: {email}, Org: {organization_name}")

            # Check if username or email already exists in rescuer collection
            if Rescuer.get_by_username(username):
                messages.error(request, 'Username already exists')
                return redirect('rescuer_register')
            if Rescuer.get_by_email(email):
                messages.error(request, 'Email already exists')
                return redirect('rescuer_register')
                
            # Check if email exists in adopter collection
            if Adopter.get_by_email(email):
                messages.error(request, 'This email is already registered as an adopter')
                return redirect('rescuer_register')

            # Create Firebase user
            try:
                print("Creating Firebase user...")
                user = firebase_auth.create_user(
                    email=email,
                    password=password,
                    display_name=organization_name
                )
                print(f"Firebase user created successfully with UID: {user.uid}")
            except Exception as e:
                print(f"Error creating Firebase user: {str(e)}")
                messages.error(request, f'Error creating user: {str(e)}')
                return redirect('rescuer_register')

            # Create rescuer in Firestore
            try:
                print("Creating rescuer in Firestore...")
                rescuer_data = {
                    'username': username,
                    'email': email,
                    'password': make_password(password),
                    'organization_name': organization_name,
                    'contact_person': contact_person,
                    'phone_number': phone_number,
                    'address': address
                }
                
                rescuer_id = Rescuer.create(rescuer_data)
                print(f"Rescuer created successfully with ID: {rescuer_id}")
                
                request.session['user_id'] = rescuer_id
                request.session['user_type'] = 'rescuer'
                messages.success(request, 'Registration successful! Welcome to FUREVER SAFE.')
                return redirect('rescuer_dashboard')
            except Exception as e:
                print(f"Error creating rescuer in Firestore: {str(e)}")
                # Clean up Firebase user if Firestore creation fails
                try:
                    firebase_auth.delete_user(user.uid)
                    print(f"Cleaned up Firebase user {user.uid} after Firestore error")
                except Exception as cleanup_error:
                    print(f"Error cleaning up Firebase user: {str(cleanup_error)}")
                messages.error(request, f'Error creating rescuer: {str(e)}')
                return redirect('rescuer_register')
        except Exception as e:
            print(f"Unexpected error during registration: {str(e)}")
            messages.error(request, f'An unexpected error occurred: {str(e)}')
            return redirect('rescuer_register')

    return render(request, 'rescuer/register.html')

def rescuer_login(request):
    if request.method == 'POST':
        try:
            print("Processing rescuer login...")
            username = request.POST.get('username')
            password = request.POST.get('password')
            
            print(f"Attempting login for username: {username}")
            
            try:
                rescuer = Rescuer.get_by_username(username)
                print(f"Rescuer lookup result: {'Found' if rescuer else 'Not found'}")
                if rescuer:
                    print(f"Rescuer data: {rescuer}")
                    print(f"Stored password hash: {rescuer.get('password', 'No password found')}")
                    
                    # Try to verify password
                    try:
                        password_valid = check_password(password, rescuer['password'])
                        print(f"Password verification result: {password_valid}")
                        
                        if password_valid:
                            print("Login successful - setting session")
                            request.session['user_id'] = rescuer['id']
                            request.session['user_type'] = 'rescuer'
                            messages.success(request, f"Welcome back, {rescuer.get('organization_name', '')}!")
                            return redirect('rescuer_dashboard')
                        else:
                            print("Password verification failed")
                            messages.error(request, 'Invalid username or password')
                    except Exception as e:
                        print(f"Error during password verification: {str(e)}")
                        messages.error(request, 'Error verifying password')
                else:
                    print("No rescuer found with this username")
                    messages.error(request, 'Invalid username or password')
            except Exception as e:
                print(f"Error during login process: {str(e)}")
                messages.error(request, 'An error occurred during login')
        except Exception as e:
            print(f"Unexpected error during login: {str(e)}")
            messages.error(request, 'An unexpected error occurred')
    
    return render(request, 'rescuer/login.html')

def rescuer_dashboard(request):
    if 'user_id' not in request.session or request.session['user_type'] != 'rescuer':
        return redirect('rescuer_login')
    
    rescuer = Rescuer.get_by_id(request.session['user_id'])
    return render(request, 'rescuer/dashboard.html', {'rescuer': rescuer})

def rescuer_profile(request):
    if 'user_id' not in request.session or request.session['user_type'] != 'rescuer':
        return redirect('rescuer_login')
    
    rescuer = Rescuer.get_by_id(request.session['user_id'])
    return render(request, 'rescuer/profile.html', {'rescuer': rescuer})

def manage_pets(request):
    if 'user_id' not in request.session or request.session.get('user_type') != 'rescuer':
        return redirect('rescuer_login')
    
    rescuer = Rescuer.get_by_id(request.session['user_id'])
    if not rescuer:
        return redirect('rescuer_login')
    
    # Get saved pets from database
    pets = Rescuer.get_pets(rescuer['id'])
    
    if request.method == 'POST':
        try:
            # Get form data
            pet_data = {
                'name': request.POST.get('name'),
                'type': request.POST.get('pet_type'),
                'breed': request.POST.get('breed'),
                'age': request.POST.get('age'),
                'gender': request.POST.get('gender'),
                'status': request.POST.get('status'),
                'description': request.POST.get('description'),
                'rescuer_id': rescuer['id'],
                'created_at': datetime.now().isoformat()
            }
            
            # Explicitly set is_adopted flag based on status
            status = request.POST.get('status', '').lower()
            pet_data['is_adopted'] = status == 'adopted'
            
            # Add adoption_date if the pet is already adopted
            if pet_data['is_adopted']:
                pet_data['adoption_date'] = datetime.now().isoformat()

            # Handle image upload
            if 'image' in request.FILES:
                image = request.FILES['image']
                fs = FileSystemStorage(location='media/pet_images')
                filename = fs.save(f'pet_{datetime.now().timestamp()}.jpg', image)
                pet_data['image_url'] = f'/media/pet_images/{filename}'

            # Add new pet
            pet_id = Rescuer.add_pet(rescuer['id'], pet_data)
            messages.success(request, 'Pet added successfully!')
            
            # Refresh pets list
            pets = Rescuer.get_pets(rescuer['id'])
            
        except Exception as e:
            messages.error(request, f'Error saving pet: {str(e)}')
    
    return render(request, 'rescuer/manage_pets.html', {
        'rescuer': rescuer,
        'pets': pets
    })

def test_firestore(request):
    try:
        # Test rescuer collection
        rescuer_exists = Rescuer.verify_collection()
        if rescuer_exists:
            messages.success(request, 'Rescuer collection is accessible')
        else:
            messages.error(request, 'Rescuer collection is not accessible')
            
        # Test adopter collection
        adopter_exists = Adopter.verify_collection()
        if adopter_exists:
            messages.success(request, 'Adopter collection is accessible')
        else:
            messages.error(request, 'Adopter collection is not accessible')
            
        return render(request, 'test_firestore.html')
    except Exception as e:
        messages.error(request, f'Error testing Firestore: {str(e)}')
        return render(request, 'test_firestore.html')

def update_rescuer_profile(request):
    if request.method == 'POST' and request.session.get('user_type') == 'rescuer':
        try:
            rescuer = Rescuer.get_by_id(request.session['user_id'])
            if not rescuer:
                return JsonResponse({'success': False, 'message': 'Rescuer not found'}, status=404)
            
            # Update basic information
            update_data = {
                'organization_name': request.POST.get('organization_name'),
                'contact_person': request.POST.get('contact_person'),
                'email': request.POST.get('email'),
                'phone_number': request.POST.get('phone_number'),
                'address': request.POST.get('address'),
                'description': request.POST.get('description')
            }
            
            # Handle banner image upload
            if 'banner_image' in request.FILES:
                banner = request.FILES['banner_image']
                fs = FileSystemStorage(location='media/rescuer_banners')
                filename = fs.save(f'rescuer_{rescuer["id"]}_banner.jpg', banner)
                update_data['banner_image'] = f'rescuer_banners/{filename}'
            
            # Update social media links
            update_data['youtube_url'] = request.POST.get('youtube_url')
            update_data['google_url'] = request.POST.get('google_url')
            
            # Update the rescuer in the database
            success = Rescuer.update(rescuer['id'], update_data)
            
            if success:
                return JsonResponse({
                    'success': True,
                    'message': 'Profile updated successfully',
                    'banner_url': update_data.get('banner_image'),
                    'youtube_url': update_data.get('youtube_url'),
                    'google_url': update_data.get('google_url')
                })
            else:
                return JsonResponse({
                    'success': False,
                    'message': 'Failed to update profile'
                }, status=500)
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': str(e)
            }, status=500)
    
    return JsonResponse({
        'success': False,
        'message': 'Invalid request'
    }, status=400)

def delete_pet(request, pet_id):
    if request.method == 'POST' and request.session.get('user_type') == 'rescuer':
        try:
            rescuer = Rescuer.get_by_id(request.session['user_id'])
            if not rescuer:
                return JsonResponse({'success': False, 'error': 'Unauthorized'}, status=401)
            
            # Delete the pet
            success = Rescuer.delete_pet(rescuer['id'], pet_id)
            if success:
                return JsonResponse({'success': True})
            else:
                return JsonResponse({'success': False, 'error': 'Pet not found'}, status=404)
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=500)
    return JsonResponse({'success': False, 'error': 'Invalid request'}, status=400)

def adoption_applications(request):
    if 'user_id' not in request.session or request.session.get('user_type') != 'rescuer':
        return redirect('rescuer_login')
    
    rescuer = Rescuer.get_by_id(request.session['user_id'])
    if not rescuer:
        return redirect('rescuer_login')
    
    # Get all applications for this rescuer
    applications = AdoptionApplication.get_by_rescuer(rescuer['id'])
    
    # Get pet details for each application
    unique_pet_names = []
    for app in applications:
        app['pet'] = Pet.get_by_id(app['pet_id'])
        app['adopter'] = Adopter.get_by_id(app['adopter_id'])
        
        # Add pet name to unique list if it exists
        if app['pet'] and app['pet'].get('name') and app['pet'].get('name') not in unique_pet_names:
            unique_pet_names.append(app['pet'].get('name'))
    
    # Get reward data
    rewards = RescuerRewards.get_by_rescuer(rescuer['id'])
    approved_count = rewards.get('approved_applications_count', 0)
    
    # Pre-calculate values for the progress bar
    current_milestone_progress = approved_count % 5
    if current_milestone_progress == 0 and approved_count > 0:
        # If we're exactly at a milestone (5, 10, 15, etc.), 
        # show the progress bar as complete
        current_milestone_progress = 5
        progress_percent = 100
    else:
        # Normal case: show partial progress
        progress_percent = (current_milestone_progress * 20)  # Each approval is 20% progress
    
    # Calculate the next milestone
    next_milestone = ((approved_count // 5) + 1) * 5
    
    return render(request, 'rescuer/adoption_applications.html', {
        'rescuer': rescuer,
        'applications': applications,
        'unique_pet_names': unique_pet_names,
        'rewards': rewards,
        'next_milestone': next_milestone,
        'progress_percent': progress_percent,
        'current_milestone_progress': current_milestone_progress
    })

def update_application_status(request, application_id):
    if request.method != 'POST' or request.session.get('user_type') != 'rescuer':
        return JsonResponse({'success': False, 'error': 'Invalid request'}, status=400)
    
    try:
        rescuer = Rescuer.get_by_id(request.session['user_id'])
        if not rescuer:
            return JsonResponse({'success': False, 'error': 'Unauthorized'}, status=401)
        
        # Get the application
        application = AdoptionApplication.get_by_id(application_id)
        if not application or application['rescuer_id'] != rescuer['id']:
            return JsonResponse({'success': False, 'error': 'Application not found'}, status=404)
        
        # Update status
        new_status = request.POST.get('status')
        notes = request.POST.get('notes', '')
        
        print(f"DEBUG: Updating application {application_id} status to {new_status}")
        
        if new_status not in ['approved', 'rejected', 'pending']:
            return JsonResponse({'success': False, 'error': 'Invalid status'}, status=400)
        
        success = AdoptionApplication.update_status(application_id, new_status, notes)
        
        if success:
            # If approved, update pet status to adopted
            if new_status == 'approved':
                pet_id = application['pet_id']
                print(f"DEBUG: Application approved, updating pet {pet_id} status to 'adopted'")
                
                # Check current pet status first
                pet = Pet.get_by_id(pet_id)
                print(f"DEBUG: Before update - Pet status: {pet.get('status', 'unknown')}")
                
                # Update pet status with both status field and is_adopted field
                update_success = Pet.update(pet_id, {
                    'status': 'adopted',
                    'is_adopted': True,
                    'adoption_date': datetime.now().isoformat()
                })
                
                # Verify the update
                updated_pet = Pet.get_by_id(pet_id)
                print(f"DEBUG: After update - Pet status: {updated_pet.get('status', 'unknown')}, is_adopted: {updated_pet.get('is_adopted', False)}, Update success: {update_success}")
                
                if not update_success:
                    print(f"DEBUG: Failed to update pet status to 'adopted'")
                
                # Track approved applications and check for reward
                reward_result = RescuerRewards.increment_approved_count(rescuer['id'])
                
                # Return reward info along with success response
                return JsonResponse({
                    'success': True,
                    'reward_earned': reward_result.get('new_reward_earned', False),
                    'approved_count': reward_result.get('approved_applications_count', 0),
                    'milestone': reward_result.get('milestone', 0)
                })
            
            return JsonResponse({'success': True})
        else:
            return JsonResponse({'success': False, 'error': 'Error updating status'}, status=500)
            
    except Exception as e:
        print(f"DEBUG: Error in update_application_status: {str(e)}")
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

def rescuer_inbox(request):
    if 'user_id' not in request.session or request.session.get('user_type') != 'rescuer':
        # Redirect to login if not logged in as a rescuer
        return redirect('rescuer_login')
        
    try:
        rescuer_id = request.session['user_id']
        rescuer = Rescuer.get_by_id(rescuer_id)
        
        # Get conversations for this rescuer
        conversations = Conversation.get_by_rescuer(rescuer_id)
        
        # Get active conversation if specified in URL
        active_conversation_id = request.GET.get('conversation')
        active_conversation = None
        messages_list = []
        
        if active_conversation_id:
            for conv in conversations:
                if conv['id'] == active_conversation_id:
                    active_conversation = conv
                    # Get messages for this conversation
                    messages_list = Message.get_by_conversation(active_conversation_id)
                    break
        elif conversations:
            # Default to first conversation if none specified
            active_conversation = conversations[0]
            messages_list = Message.get_by_conversation(active_conversation['id'])
        
        context = {
            'rescuer': rescuer,
            'conversations': conversations,
            'active_conversation': active_conversation,
            'messages_list': messages_list
        }
        return render(request, 'rescuer/inbox.html', context)
    except Exception as e:
        print(f"Error in rescuer_inbox view: {str(e)}")
        return render(request, 'rescuer/inbox.html', {
            'rescuer': None,
            'conversations': [],
            'active_conversation': None,
            'messages_list': []
        })

def rescuer_send_message(request):
    if request.method == 'POST' and request.session.get('user_type') == 'rescuer':
        try:
            conversation_id = request.POST.get('conversation_id')
            message_content = request.POST.get('message')
            rescuer_id = request.session.get('user_id')
            
            if not conversation_id or not message_content:
                return JsonResponse({'success': False, 'error': 'Missing required fields'}, status=400)
            
            # Send the message
            message_id = Message.create({
                'conversation_id': conversation_id,
                'content': message_content,
                'sender_id': rescuer_id,
                'sender_type': 'rescuer',
                'timestamp': datetime.now()
            })
            
            if message_id:
                # Redirect back to the conversation
                return redirect(f'/rescuer/messages/?conversation={conversation_id}')
            else:
                return JsonResponse({'success': False, 'error': 'Error sending message'}, status=500)
                
        except Exception as e:
            print(f"Error sending message: {str(e)}")
            return JsonResponse({'success': False, 'error': str(e)}, status=500)
    
    return JsonResponse({'success': False, 'error': 'Invalid request'}, status=400)

def mark_pet_adopted(request, pet_id):
    if request.method != 'POST' or request.session.get('user_type') != 'rescuer':
        return JsonResponse({'success': False, 'error': 'Invalid request'}, status=400)
    
    try:
        rescuer = Rescuer.get_by_id(request.session['user_id'])
        if not rescuer:
            return JsonResponse({'success': False, 'error': 'Unauthorized'}, status=401)
        
        # Get the pet
        pet = Pet.get_by_id(pet_id)
        if not pet or pet['rescuer_id'] != rescuer['id']:
            return JsonResponse({'success': False, 'error': 'Pet not found or not owned by you'}, status=404)
        
        # Update pet status
        update_success = Pet.update(pet_id, {
            'status': 'adopted',
            'is_adopted': True,
            'adoption_date': datetime.now().isoformat(),
            'manual_adoption': True  # Flag to indicate this was a manual update
        })
        
        if update_success:
            return JsonResponse({
                'success': True, 
                'message': 'Pet marked as adopted successfully'
            })
        else:
            return JsonResponse({
                'success': False, 
                'error': 'Failed to update pet status'
            }, status=500)
            
    except Exception as e:
        print(f"Error marking pet as adopted: {str(e)}")
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

def fix_adopted_pets(request):
    """Admin utility to ensure all pets marked as adopted have the proper flags"""
    if not request.user.is_superuser and not request.session.get('user_type') == 'rescuer':
        return JsonResponse({'success': False, 'error': 'Unauthorized'}, status=401)
    
    try:
        from .models import db
        
        # Get all pets
        pet_ref = db.collection('pets')
        all_docs = list(pet_ref.stream())
        
        fixed_count = 0
        for doc in all_docs:
            pet_data = doc.to_dict()
            pet_id = doc.id
            
            # Check if pet has 'adopted' in status but is missing is_adopted flag
            status = str(pet_data.get('status', '')).lower()
            if 'adopted' in status and not pet_data.get('is_adopted', False):
                # Update the pet with the proper flags
                Pet.update(pet_id, {
                    'status': 'adopted',  # Normalize the status value
                    'is_adopted': True,
                    'adoption_date': pet_data.get('adoption_date', datetime.now().isoformat()),
                    'fixed_by_utility': True
                })
                fixed_count += 1
                print(f"Fixed pet {pet_id}: {pet_data.get('name', 'unknown')}")
        
        # Return result
        return JsonResponse({'success': True, 'fixed_count': fixed_count})
    
    except Exception as e:
        print(f"Error in fix_adopted_pets: {str(e)}")
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

def save_theme_preference(request):
    """
    Save the user's theme preference in session
    """
    if request.method == 'POST':
        theme = request.POST.get('theme')
        if theme in ['light', 'dark']:
            request.session['theme'] = theme
            return JsonResponse({'success': True})
    
    return JsonResponse({'success': False}, status=400)

def test_static(request):
    """
    A view to test static file serving
    """
    return render(request, 'test_static.html') 