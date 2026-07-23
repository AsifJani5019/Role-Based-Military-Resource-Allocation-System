import os
import base64
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

ENCRYPTION_KEY_FILE = 'encryption_key.key'

def get_or_create_key():
    if os.path.exists(ENCRYPTION_KEY_FILE):
        with open(ENCRYPTION_KEY_FILE, 'rb') as f:
            return f.read()
    else:
        key = Fernet.generate_key()
        with open(ENCRYPTION_KEY_FILE, 'wb') as f:
            f.write(key)
        return key

def get_fernet():
    key = get_or_create_key()
    return Fernet(key)

def encrypt_file(file_data):
    fernet = get_fernet()
    encrypted_data = fernet.encrypt(file_data)
    return encrypted_data

def decrypt_file(encrypted_data):
    fernet = get_fernet()
    decrypted_data = fernet.decrypt(encrypted_data)
    return decrypted_data

def encrypt_message(message):
    if isinstance(message, str):
        message = message.encode('utf-8')
    fernet = get_fernet()
    encrypted = fernet.encrypt(message)
    return base64.b64encode(encrypted).decode('utf-8')

def decrypt_message(encrypted_message):
    fernet = get_fernet()
    encrypted_bytes = base64.b64decode(encrypted_message.encode('utf-8'))
    decrypted = fernet.decrypt(encrypted_bytes)
    return decrypted.decode('utf-8')
