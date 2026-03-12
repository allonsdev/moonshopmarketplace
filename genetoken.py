import jwt  # Install using 'pip install pyjwt'
import datetime

# Use the Signing Key from Bold Reports Admin Panel
SECRET_KEY = "LWlDNXoTNgpGQF6fDCxnNNg+rc+EJ9WVWikGkBsH2C0HB9yRbrOlIsqgs4yUlF8S"

# JWT Payload (Claims)
payload = {
    "iss": "SacpReports",  # Must match 'Name' field in JWT settings
    "aud": "boldreports",  # Audience (usually 'boldreports' or your custom setting)
    "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=1),  # Expiry (1 hour)
    "sub": "pandoratania01.tam@gmail.com",  # User Email (or unique ID)
    "name": "Reports Administrator",  # Full Name
    "role": "Administrator"  # User Role in Bold Reports
}

# Generate JWT token
token = jwt.encode(payload, SECRET_KEY, algorithm="HS256")

print("Generated JWT Token:")
print(token)
