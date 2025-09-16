from datetime import datetime
from .firebase_config import db
from google.cloud.firestore import Query, FieldFilter
from django.db import models

class Adopter:
    def __init__(self, username, email, password, first_name, last_name, phone_number, address):
        self.username = username
        self.email = email
        self.password = password  # Will be hashed
        self.first_name = first_name
        self.last_name = last_name
        self.phone_number = phone_number
        self.address = address
        self.created_at = datetime.now()

    @staticmethod
    def create(adopter_data):
        try:
            # Add to Firestore
            doc_ref = db.collection('adopters').document()
            doc_ref.set({
                'username': adopter_data['username'],
                'email': adopter_data['email'],
                'password': adopter_data['password'],
                'first_name': adopter_data['first_name'],
                'last_name': adopter_data['last_name'],
                'phone_number': adopter_data['phone_number'],
                'address': adopter_data['address'],
                'created_at': datetime.now()
            })
            return doc_ref.id
        except Exception as e:
            print(f"Error creating adopter: {str(e)}")
            raise

    @staticmethod
    def get_by_username(username):
        try:
            # Query Firestore
            query = db.collection('adopters').where('username', '==', username).limit(1)
            docs = query.get()
            for doc in docs:
                data = doc.to_dict()
                data['id'] = doc.id
                return data
            return None
        except Exception as e:
            print(f"Error getting adopter by username: {str(e)}")
            return None

    @staticmethod
    def get_by_email(email):
        try:
            # Query Firestore
            query = db.collection('adopters').where('email', '==', email).limit(1)
            docs = query.get()
            for doc in docs:
                data = doc.to_dict()
                data['id'] = doc.id
                return data
            return None
        except Exception as e:
            print(f"Error getting adopter by email: {str(e)}")
            return None

    @staticmethod
    def get_by_id(id):
        try:
            # Get document by ID
            doc_ref = db.collection('adopters').document(id)
            doc = doc_ref.get()
            if doc.exists:
                data = doc.to_dict()
                data['id'] = doc.id
                return data
            return None
        except Exception as e:
            print(f"Error getting adopter by ID: {str(e)}")
            return None

    @classmethod
    def update(cls, adopter_id, update_data):
        try:
            doc_ref = db.collection('adopters').document(adopter_id)
            doc_ref.update(update_data)
            return True
        except Exception as e:
            print(f"Error updating adopter: {str(e)}")
            return False

class Pet:
    collection = db.collection('pets')

    @classmethod
    def create(cls, pet_data):
        try:
            # Add to Firestore
            doc_ref = cls.collection.document()
            doc_ref.set({
                'name': pet_data['name'],
                'type': pet_data['type'],
                'breed': pet_data['breed'],
                'age': pet_data['age'],
                'gender': pet_data['gender'],
                'status': pet_data['status'],
                'description': pet_data['description'],
                'image_url': pet_data.get('image_url', ''),
                'rescuer_id': pet_data['rescuer_id'],
                'created_at': datetime.now()
            })
            return doc_ref.id
        except Exception as e:
            print(f"Error creating pet: {str(e)}")
            raise

    @classmethod
    def get_by_id(cls, pet_id):
        try:
            doc_ref = cls.collection.document(pet_id)
            doc = doc_ref.get()
            if doc.exists:
                data = doc.to_dict()
                data['id'] = doc.id
                return data
            return None
        except Exception as e:
            print(f"Error getting pet by ID: {str(e)}")
            return None

    @classmethod
    def get_by_rescuer(cls, rescuer_id):
        try:
            query = cls.collection.where(filter=FieldFilter('rescuer_id', '==', rescuer_id))
            pets = []
            for doc in query.get():
                pet_data = doc.to_dict()
                pet_data['id'] = doc.id
                pets.append(pet_data)
            return pets
        except Exception as e:
            print(f"Error getting pets by rescuer: {str(e)}")
            return []

    @classmethod
    def update(cls, pet_id, pet_data):
        try:
            doc_ref = cls.collection.document(pet_id)
            doc_ref.update(pet_data)
            return True
        except Exception as e:
            print(f"Error updating pet: {str(e)}")
            return False

    @classmethod
    def delete(cls, pet_id):
        try:
            doc_ref = cls.collection.document(pet_id)
            doc_ref.delete()
            return True
        except Exception as e:
            print(f"Error deleting pet: {str(e)}")
            return False

class Rescuer:
    collection = db.collection('rescuers')

    def __init__(self, username, email, password, organization_name, contact_person, phone_number, address, banner_image=None, logo=None):
        self.username = username
        self.email = email
        self.password = password  # Will be hashed
        self.organization_name = organization_name
        self.contact_person = contact_person
        self.phone_number = phone_number
        self.address = address
        self.banner_image = banner_image
        self.logo = logo
        self.created_at = datetime.now()

    @classmethod
    def verify_collection(cls):
        try:
            # Try to get a document from the collection
            docs = cls.collection.limit(1).get()
            print(f"Rescuer collection exists and is accessible")
            return True
        except Exception as e:
            print(f"Error accessing rescuer collection: {str(e)}")
            return False

    @staticmethod
    def create(rescuer_data):
        try:
            # Add to Firestore
            doc_ref = db.collection('rescuers').document()
            doc_ref.set({
                'username': rescuer_data['username'],
                'email': rescuer_data['email'],
                'password': rescuer_data['password'],
                'organization_name': rescuer_data['organization_name'],
                'contact_person': rescuer_data['contact_person'],
                'phone_number': rescuer_data['phone_number'],
                'address': rescuer_data['address'],
                'created_at': datetime.now()
            })
            return doc_ref.id
        except Exception as e:
            print(f"Error creating rescuer: {str(e)}")
            raise

    @classmethod
    def get_by_username(cls, username):
        try:
            # Use the recommended filter syntax
            query = cls.collection.where(filter=FieldFilter('username', '==', username))
            docs = query.get()
            if docs:
                return {**docs[0].to_dict(), 'id': docs[0].id}
            return None
        except Exception as e:
            print(f"Error getting rescuer by username: {str(e)}")
            return None

    @classmethod
    def get_by_email(cls, email):
        try:
            # Use the recommended filter syntax
            query = cls.collection.where(filter=FieldFilter('email', '==', email))
            docs = query.get()
            if docs:
                return {**docs[0].to_dict(), 'id': docs[0].id}
            return None
        except Exception as e:
            print(f"Error getting rescuer by email: {str(e)}")
            return None

    @staticmethod
    def get_by_id(id):
        try:
            # Get document by ID
            doc_ref = db.collection('rescuers').document(id)
            doc = doc_ref.get()
            if doc.exists:
                data = doc.to_dict()
                data['id'] = doc.id
                return data
            return None
        except Exception as e:
            print(f"Error getting rescuer by ID: {str(e)}")
            return None

    @classmethod
    def update(cls, rescuer_id, update_data):
        try:
            # Get document reference
            doc_ref = cls.collection.document(rescuer_id)
            
            # Remove any None values from update_data
            filtered_data = {k: v for k, v in update_data.items() if v is not None}
            
            # Update the document
            doc_ref.update(filtered_data)
            return True
        except Exception as e:
            print(f"Error updating rescuer: {str(e)}")
            return False

    @staticmethod
    def add_pet(rescuer_id, pet_data):
        try:
            # Add rescuer_id to pet data
            pet_data['rescuer_id'] = rescuer_id
            
            # Create new pet using Pet class
            return Pet.create(pet_data)
            
        except Exception as e:
            print(f"Error adding pet: {str(e)}")
            raise

    @staticmethod
    def get_pets(rescuer_id):
        try:
            # Get pets using Pet class
            return Pet.get_by_rescuer(rescuer_id)
        except Exception as e:
            print(f"Error getting pets: {str(e)}")
            return []

    @staticmethod
    def update_pet(rescuer_id, pet_id, pet_data):
        try:
            # Verify the pet belongs to the rescuer
            pet = Pet.get_by_id(pet_id)
            if not pet or pet['rescuer_id'] != rescuer_id:
                return False
            
            # Update the pet using Pet class
            return Pet.update(pet_id, pet_data)
        except Exception as e:
            print(f"Error updating pet: {str(e)}")
            return False

    @staticmethod
    def delete_pet(rescuer_id, pet_id):
        try:
            # Verify the pet belongs to the rescuer
            pet = Pet.get_by_id(pet_id)
            if not pet or pet['rescuer_id'] != rescuer_id:
                return False
            
            # Delete the pet using Pet class
            return Pet.delete(pet_id)
        except Exception as e:
            print(f"Error deleting pet: {str(e)}")
            return False

class AdoptionApplication:
    collection = db.collection('adoption_applications')

    @classmethod
    def create(cls, application_data):
        try:
            # Add to Firestore
            doc_ref = cls.collection.document()
            doc_ref.set({
                'pet_id': application_data['pet_id'],
                'adopter_id': application_data['adopter_id'],
                'rescuer_id': application_data['rescuer_id'],
                'status': 'pending',  # pending, approved, rejected
                'application_date': datetime.now(),
                'name': application_data['name'],
                'email': application_data['email'],
                'phone': application_data['phone'],
                'address': application_data['address'],
                'occupation': application_data['occupation'],
                'housing_type': application_data['housing_type'],
                'has_yard': application_data.get('has_yard', False),
                'has_other_pets': application_data.get('has_other_pets', False),
                'other_pets_details': application_data.get('other_pets_details', ''),
                'previous_pet_experience': application_data.get('previous_pet_experience', ''),
                'reason_for_adoption': application_data['reason_for_adoption'],
                'additional_comments': application_data.get('additional_comments', '')
            })
            return doc_ref.id
        except Exception as e:
            print(f"Error creating adoption application: {str(e)}")
            raise

    @classmethod
    def get_by_id(cls, application_id):
        try:
            doc_ref = cls.collection.document(application_id)
            doc = doc_ref.get()
            if doc.exists:
                data = doc.to_dict()
                data['id'] = doc.id
                return data
            return None
        except Exception as e:
            print(f"Error getting adoption application by ID: {str(e)}")
            return None

    @classmethod
    def get_by_rescuer(cls, rescuer_id):
        try:
            applications = []
            query = cls.collection.where('rescuer_id', '==', rescuer_id)
            docs = query.stream()
            
            for doc in docs:
                app_data = doc.to_dict()
                app_data['id'] = doc.id
                applications.append(app_data)
                
            return applications
        except Exception as e:
            print(f"Error getting applications by rescuer: {str(e)}")
            return []

    @classmethod
    def get_by_adopter(cls, adopter_id):
        try:
            query = cls.collection.where(filter=FieldFilter('adopter_id', '==', adopter_id))
            applications = []
            for doc in query.get():
                app_data = doc.to_dict()
                app_data['id'] = doc.id
                applications.append(app_data)
            return applications
        except Exception as e:
            print(f"Error getting applications by adopter: {str(e)}")
            return []

    @classmethod
    def update_status(cls, application_id, new_status, notes=''):
        try:
            doc_ref = cls.collection.document(application_id)
            doc_ref.update({
                'status': new_status,
                'status_notes': notes,
                'status_updated_at': datetime.now()
            })
            return True
        except Exception as e:
            print(f"Error updating application status: {str(e)}")
            return False

    @classmethod
    def count_by_adopter(cls, adopter_id):
        try:
            query = cls.collection.where(filter=FieldFilter('adopter_id', '==', adopter_id))
            docs = query.get()
            return len(list(docs))
        except Exception as e:
            print(f"Error counting applications by adopter: {str(e)}")
            return 0
            
    @classmethod
    def count_by_adopter_and_status(cls, adopter_id, status):
        try:
            query = cls.collection.where(filter=FieldFilter('adopter_id', '==', adopter_id)).where(filter=FieldFilter('status', '==', status))
            docs = query.get()
            return len(list(docs))
        except Exception as e:
            print(f"Error counting applications by adopter and status: {str(e)}")
            return 0

class Conversation:
    @staticmethod
    def get_by_id(conversation_id):
        doc_ref = db.collection('conversations').document(conversation_id)
        doc = doc_ref.get()
        if doc.exists:
            conversation_data = doc.to_dict()
            conversation_data['id'] = doc.id
            
            # Get related data
            try:
                rescuer_id = conversation_data.get('rescuer_id')
                if rescuer_id:
                    conversation_data['rescuer'] = Rescuer.get_by_id(rescuer_id)
                
                adopter_id = conversation_data.get('adopter_id')
                if adopter_id:
                    conversation_data['adopter'] = Adopter.get_by_id(adopter_id)
                
                pet_id = conversation_data.get('pet_id')
                if pet_id:
                    conversation_data['pet'] = Pet.get_by_id(pet_id)
                
                # Get last message
                messages = Message.get_by_conversation(conversation_id, limit=1)
                if messages:
                    conversation_data['last_message'] = messages[0]
            except Exception as e:
                print(f"Error fetching related data for conversation: {str(e)}")
            
            return conversation_data
        return None
    
    @staticmethod
    def create(conversation_data):
        # Create new conversation document
        new_conversation_ref = db.collection('conversations').document()
        new_conversation_ref.set(conversation_data)
        return new_conversation_ref.id
    
    @staticmethod
    def get_by_adopter(adopter_id):
        # Get all conversations for this adopter
        conversations = []
        query = db.collection('conversations').where('adopter_id', '==', adopter_id).order_by('created_at', direction='DESCENDING')
        
        for doc in query.stream():
            conversation_data = doc.to_dict()
            conversation_data['id'] = doc.id
            
            # Get rescuer data
            try:
                rescuer_id = conversation_data.get('rescuer_id')
                if rescuer_id:
                    conversation_data['rescuer'] = Rescuer.get_by_id(rescuer_id)
                
                pet_id = conversation_data.get('pet_id')
                if pet_id:
                    conversation_data['pet'] = Pet.get_by_id(pet_id)
                
                # Get last message
                messages = Message.get_by_conversation(doc.id, limit=1)
                if messages:
                    conversation_data['last_message'] = messages[0]
            except Exception as e:
                print(f"Error fetching related data for conversation: {str(e)}")
            
            conversations.append(conversation_data)
        
        return conversations
    
    @staticmethod
    def get_by_rescuer(rescuer_id):
        # Get all conversations for this rescuer
        conversations = []
        query = db.collection('conversations').where('rescuer_id', '==', rescuer_id).order_by('created_at', direction='DESCENDING')
        
        for doc in query.stream():
            conversation_data = doc.to_dict()
            conversation_data['id'] = doc.id
            
            # Get adopter data
            try:
                adopter_id = conversation_data.get('adopter_id')
                if adopter_id:
                    conversation_data['adopter'] = Adopter.get_by_id(adopter_id)
                
                pet_id = conversation_data.get('pet_id')
                if pet_id:
                    conversation_data['pet'] = Pet.get_by_id(pet_id)
                
                # Get last message
                messages = Message.get_by_conversation(doc.id, limit=1)
                if messages:
                    conversation_data['last_message'] = messages[0]
            except Exception as e:
                print(f"Error fetching related data for conversation: {str(e)}")
            
            conversations.append(conversation_data)
        
        return conversations
    
    @staticmethod
    def get_by_adopter_and_rescuer(adopter_id, rescuer_id):
        # Get conversation between specific adopter and rescuer
        conversations = []
        query = db.collection('conversations').where('adopter_id', '==', adopter_id).where('rescuer_id', '==', rescuer_id)
        
        for doc in query.stream():
            conversation_data = doc.to_dict()
            conversation_data['id'] = doc.id
            
            # Get related data
            try:
                conversation_data['rescuer'] = Rescuer.get_by_id(rescuer_id)
                conversation_data['adopter'] = Adopter.get_by_id(adopter_id)
                
                pet_id = conversation_data.get('pet_id')
                if pet_id:
                    conversation_data['pet'] = Pet.get_by_id(pet_id)
                
                # Get last message
                messages = Message.get_by_conversation(doc.id, limit=1)
                if messages:
                    conversation_data['last_message'] = messages[0]
            except Exception as e:
                print(f"Error fetching related data for conversation: {str(e)}")
            
            conversations.append(conversation_data)
        
        return conversations

class Message:
    @staticmethod
    def get_by_id(message_id):
        doc_ref = db.collection('messages').document(message_id)
        doc = doc_ref.get()
        if doc.exists:
            message_data = doc.to_dict()
            message_data['id'] = doc.id
            return message_data
        return None
    
    @staticmethod
    def create(message_data):
        # Create new message document
        new_message_ref = db.collection('messages').document()
        new_message_ref.set(message_data)
        
        # Update conversation with last activity timestamp
        try:
            conversation_id = message_data.get('conversation_id')
            if conversation_id:
                db.collection('conversations').document(conversation_id).update({
                    'last_activity': message_data.get('timestamp')
                })
        except Exception as e:
            print(f"Error updating conversation last activity: {str(e)}")
        
        return new_message_ref.id
    
    @staticmethod
    def get_by_conversation(conversation_id, limit=50):
        # Get messages for a conversation, ordered by timestamp
        messages = []
        query = db.collection('messages').where('conversation_id', '==', conversation_id).order_by('timestamp', direction='ASCENDING')
        
        if limit:
            query = query.limit(limit)
        
        for doc in query.stream():
            message_data = doc.to_dict()
            message_data['id'] = doc.id
            messages.append(message_data)
        
        return messages

class RescuerRewards:
    collection = db.collection('rescuer_rewards')
    
    @classmethod
    def get_by_rescuer(cls, rescuer_id):
        try:
            doc_ref = cls.collection.document(rescuer_id)
            doc = doc_ref.get()
            if doc.exists:
                return doc.to_dict()
            else:
                # Initialize reward tracking for this rescuer
                initial_data = {
                    'approved_applications_count': 0,
                    'last_reward_milestone': 0,
                    'total_rewards_earned': 0,
                    'created_at': datetime.now(),
                    'updated_at': datetime.now()
                }
                doc_ref.set(initial_data)
                return initial_data
        except Exception as e:
            print(f"Error getting rescuer rewards: {str(e)}")
            return {
                'approved_applications_count': 0,
                'last_reward_milestone': 0,
                'total_rewards_earned': 0
            }
    
    @classmethod
    def increment_approved_count(cls, rescuer_id):
        try:
            # Get current rewards data
            rewards = cls.get_by_rescuer(rescuer_id)
            current_count = rewards.get('approved_applications_count', 0)
            last_milestone = rewards.get('last_reward_milestone', 0)
            total_rewards = rewards.get('total_rewards_earned', 0)
            
            # Increment the counter
            new_count = current_count + 1
            
            # Check if a new milestone is reached (every 5 approved applications)
            # A milestone is reached when the count is exactly divisible by 5
            new_reward_earned = new_count % 5 == 0
            new_milestone = new_count if new_reward_earned else last_milestone
            
            if new_reward_earned:
                total_rewards += 1
            
            # Update the document
            doc_ref = cls.collection.document(rescuer_id)
            doc_ref.update({
                'approved_applications_count': new_count,
                'last_reward_milestone': new_milestone if new_reward_earned else last_milestone,
                'total_rewards_earned': total_rewards,
                'updated_at': datetime.now()
            })
            
            return {
                'approved_applications_count': new_count,
                'new_reward_earned': new_reward_earned,
                'milestone': new_milestone if new_reward_earned else last_milestone
            }
        except Exception as e:
            print(f"Error incrementing approved count: {str(e)}")
            return {
                'approved_applications_count': 0,
                'new_reward_earned': False
            } 