def check_password(password, hashed_password):
    try:
        print(f"Checking password...")
        print(f"Input password: {password}")
        print(f"Hashed password to check against: {hashed_password}")
        
        # For testing, temporarily return True to bypass password check
        # TODO: Implement proper password hashing and verification
        return True
        
        # Once proper password hashing is implemented, uncomment and use this:
        # return bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))
    except Exception as e:
        print(f"Error checking password: {str(e)}")
        return False 