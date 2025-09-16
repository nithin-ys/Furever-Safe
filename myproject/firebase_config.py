import os
import firebase_admin
from firebase_admin import credentials, firestore, auth
from dotenv import load_dotenv
from django.core.exceptions import ImproperlyConfigured

# Load environment variables
load_dotenv()

def get_env_variable(var_name):
    """Get the environment variable or return exception."""
    value = os.getenv(var_name)
    if value is None:
        error_msg = f'Set the {var_name} environment variable'
        raise ImproperlyConfigured(error_msg)
    return value

required_env_vars = [
    'FIREBASE_PROJECT_ID',
    'FIREBASE_PRIVATE_KEY_ID',
    'FIREBASE_PRIVATE_KEY',
    'FIREBASE_CLIENT_EMAIL',
    'FIREBASE_CLIENT_ID',
    'FIREBASE_CLIENT_CERT_URL'
]

# Check all required environment variables
for var in required_env_vars:
    get_env_variable(var)

# Check if Firebase is already initialized
if not firebase_admin._apps:
    try:
        print("Initializing Firebase...")
        # Initialize Firebase Admin SDK
        cred = credentials.Certificate({
            "type": "service_account",
            "project_id": get_env_variable('FIREBASE_PROJECT_ID'),
            "private_key_id": get_env_variable('FIREBASE_PRIVATE_KEY_ID'),
            "private_key": get_env_variable('FIREBASE_PRIVATE_KEY').replace('\\n', '\n'),
            "client_email": get_env_variable('FIREBASE_CLIENT_EMAIL'),
            "client_id": get_env_variable('FIREBASE_CLIENT_ID'),
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
            "client_x509_cert_url": get_env_variable('FIREBASE_CLIENT_CERT_URL')
        })

        # Initialize the app
        firebase_app = firebase_admin.initialize_app(cred)
        print("Firebase initialized successfully")
    except ValueError as e:
        print(f"Firebase initialization error - Invalid credentials: {str(e)}")
        raise
    except Exception as e:
        print(f"Firebase initialization error: {str(e)}")
        raise
else:
    print("Firebase already initialized")
    firebase_app = firebase_admin.get_app()

try:
    print("Getting Firestore client...")
    # Get Firestore database
    db = firestore.client()
    
    # Test Firestore connection by performing a simple operation
    test_ref = db.collection('_test_collection').document('_test_document')
    test_ref.set({'test': 'data'})
    test_ref.delete()
    print("Firestore connection test successful")
except Exception as e:
    print(f"Error connecting to Firestore: {str(e)}")
    print("Please make sure you have:")
    print("1. Enabled Cloud Firestore API in Google Cloud Console")
    print("2. Created a Firestore database in Firebase Console")
    print("3. Properly configured your service account with necessary permissions")
    raise 