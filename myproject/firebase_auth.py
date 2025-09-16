from django.contrib.auth.backends import BaseBackend
from django.contrib.auth import get_user_model
from .firebase_config import auth
from .models import Rescuer, Adopter

class FirebaseAuthBackend(BaseBackend):
    def authenticate(self, request, username=None, password=None):
        try:
            # First try to find a rescuer
            rescuer = Rescuer.get_by_username(username)
            if rescuer:
                # Verify password (you should implement proper password verification)
                if password == rescuer['password']:  # This is just for testing, implement proper password verification
                    return rescuer
            
            # Then try to find an adopter
            adopter = Adopter.get_by_username(username)
            if adopter:
                # Verify password (you should implement proper password verification)
                if password == adopter['password']:  # This is just for testing, implement proper password verification
                    return adopter
            
            return None
        except Exception as e:
            print(f"Authentication error: {str(e)}")
            return None

    def get_user(self, user_id):
        try:
            # Try to get rescuer
            rescuer = Rescuer.get_by_id(user_id)
            if rescuer:
                return rescuer
            
            # Try to get adopter
            adopter = Adopter.get_by_id(user_id)
            if adopter:
                return adopter
            
            return None
        except Exception as e:
            print(f"Error getting user: {str(e)}")
            return None 