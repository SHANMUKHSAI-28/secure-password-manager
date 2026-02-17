import os
import base64
from django.conf import settings
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend

def get_key():
    """
    Retrieve the encryption key from settings.
    Ensures it is 32 bytes (256 bits) for AES-256.
    """
    key = getattr(settings, 'ENCRYPTION_KEY', settings.SECRET_KEY)
    # Ensure key is bytes
    if isinstance(key, str):
        key = key.encode()
    
    # Pad or truncate to 32 bytes
    if len(key) < 32:
        return key.ljust(32, b'0')
    return key[:32]

def encrypt_password(plaintext):
    """
    Encrypts a plaintext password using AES-256 GCM.
    Returns a base64 encoded string containing IV, Tag, and Ciphertext.
    """
    if not plaintext:
        return ""
        
    key = get_key()
    iv = os.urandom(12)  # Recommended IV length for GCM
    
    encryptor = Cipher(
        algorithms.AES(key),
        modes.GCM(iv),
        backend=default_backend()
    ).encryptor()
    
    ciphertext = encryptor.update(plaintext.encode()) + encryptor.finalize()
    
    # Combine IV + Tag + Ciphertext
    encrypted_data = iv + encryptor.tag + ciphertext
    return base64.b64encode(encrypted_data).decode('utf-8')

def decrypt_password(encrypted_data):
    """
    Decrypts a base64 encoded string back to plaintext password.
    """
    if not encrypted_data:
        return ""
        
    try:
        data = base64.b64decode(encrypted_data)
        
        # Extract components
        iv = data[:12]
        tag = data[12:28]
        ciphertext = data[28:]
        
        key = get_key()
        
        decryptor = Cipher(
            algorithms.AES(key),
            modes.GCM(iv, tag),
            backend=default_backend()
        ).decryptor()
        
        return (decryptor.update(ciphertext) + decryptor.finalize()).decode('utf-8')
    except Exception as e:
        # In case of decryption failure (e.g. old plaintext data), return raw or error
        # For now, we return the data as is if it looks like it wasn't encrypted or key mismatch
        # But strictly, we should log error.
        return "[Decryption Error]"
