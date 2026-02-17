from flask import jsonify
import requests

BASE_URL = "http://localhost:8000/api"  # Adjust the base URL as needed

def get_credentials(user_id):
    response = requests.get(f"{BASE_URL}/credentials/{user_id}/")
    if response.status_code == 200:
        return jsonify(response.json())
    else:
        return jsonify({"error": "Unable to fetch credentials"}), response.status_code

def create_credential(user_id, credential_data):
    response = requests.post(f"{BASE_URL}/credentials/{user_id}/", json=credential_data)
    if response.status_code == 201:
        return jsonify(response.json()), 201
    else:
        return jsonify({"error": "Unable to create credential"}), response.status_code

def update_credential(user_id, credential_id, credential_data):
    response = requests.put(f"{BASE_URL}/credentials/{user_id}/{credential_id}/", json=credential_data)
    if response.status_code == 200:
        return jsonify(response.json())
    else:
        return jsonify({"error": "Unable to update credential"}), response.status_code

def delete_credential(user_id, credential_id):
    response = requests.delete(f"{BASE_URL}/credentials/{user_id}/{credential_id}/")
    if response.status_code == 204:
        return jsonify({"message": "Credential deleted successfully"}), 204
    else:
        return jsonify({"error": "Unable to delete credential"}), response.status_code