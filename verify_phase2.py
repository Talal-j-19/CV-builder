import requests
import time
import os

BASE_URL = "http://localhost:8000"

def test_flow():
    # 1. Register
    print("[1] Registering User...")
    email = f"test_{int(time.time())}@example.com"
    password = "securepassword"
    
    resp = requests.post(f"{BASE_URL}/auth/register", json={
        "email": email,
        "password": password,
        "full_name": "Test User"
    })
    if resp.status_code != 200:
        print("Registration Failed:", resp.text)
        return
    print("Registration Success")

    # 2. Login
    print("\n[2] Logging In...")
    resp = requests.post(f"{BASE_URL}/auth/login", data={
        "username": email,
        "password": password
    })
    if resp.status_code != 200:
        print("Login Failed:", resp.text)
        return
    token = resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("Login Success (Token received)")

    # 3. Test Generate Structured
    print("\n[3] Testing Structured Generation...")
    data = {
        "template_name": "Basic",
        "data": {
            "basics": {
                "name": "John Doe",
                "email": "john@doe.com",
                "phone": "555-0100",
                "summary": "Experienced Developer"
            },
            "work": [
                {
                    "company": "Tech Corp",
                    "position": "Senior Dev",
                    "startDate": "2020",
                    "endDate": "Present",
                    "summary": "Built things."
                }
            ],
            "education": [
                {
                    "institution": "University of Code",
                    "area": "CS",
                    "startDate": "2016",
                    "endDate": "2020"
                }
            ]
        }
    }
    resp = requests.post(f"{BASE_URL}/generate/structured", json=data, headers=headers)
    if resp.status_code == 200:
        print("Structured Gen Success! PDF URL:", resp.json().get("pdf_url"))
    else:
        print("Structured Gen Failed:", resp.text)

    # 4. Test Parse (Mock file)
    print("\n[4] Testing Resume Parsing (Mock PDF)...")
    # create dummy pdf
    with open("dummy.pdf", "wb") as f:
        f.write(b"%PDF-1.4 dummy content")
    
    files = {'file': ('dummy.pdf', open('dummy.pdf', 'rb'), 'application/pdf')}
    resp = requests.post(f"{BASE_URL}/parse", files=files, headers=headers)
    
    if resp.status_code == 200:
        print("Parse Success! Data:", resp.json())
    else:
        print("Parse Failed:", resp.text)

if __name__ == "__main__":
    # Wait for server to be up
    print("Waiting for server...")
    time.sleep(5)
    try:
        test_flow()
    except Exception as e:
        print(f"Test failed: {e}")
