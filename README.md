# Event & Workshop RSVP Manager – Backend

A FastAPI backend for an Event and Workshop RSVP Management System. The application allows users to discover events, manage their RSVPs, and gives organizers the ability to create and manage events and monitor attendance.

## Features

- Firebase Authentication and token verification.
- Role-based authorization for organizers.
- Event creation, retrieval, updating, and deletion.
- Event RSVP management.
- Firebase Firestore database integration.
- Pydantic request validation.
- Interactive API documentation using Swagger UI.
- Automated testing with Pytest.
- Test coverage reporting using pytest-cov.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming language |
| FastAPI | REST API framework |
| Firebase Authentication | User authentication |
| Firebase Admin SDK | Server-side Firebase integration |
| Cloud Firestore | Database |
| Pydantic | Data validation |
| Pytest | Automated testing |
| HTTPX | API testing |

## Project Structure

```text
Event-manager-backend/
│
├── app/
│   ├── core/
│   │   ├── auth.py
│   │   └── firebase.py
│   │
│   ├── routes/
│   │   ├── auth.py
│   │   └── events.py
│   │
│   ├── schemas/
│   │   └── event.py
│   │
│   └── services/
│       └── event_service.py
│
├── tests/
│   ├── test_event_schema.py
│   ├── test_event_service.py
│   └── test_event_routes.py
│
├── main.py
├── requirements.txt
└── README.md
```

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/myrabelronoh-cmyk/Event-manager-backend.git
cd Event-manager-backend
```

### 2. Create a virtual environment

```bash
python3 -m venv venv
```

### 3. Activate the virtual environment

On Linux or macOS:

```bash
source venv/bin/activate
```

### 4. Install dependencies

```bash
python -m pip install -r requirements.txt
```

## Firebase Configuration

This backend uses Firebase Authentication to verify user identity and Cloud Firestore to store user profiles and application data.

You must configure your own Firebase project before running the backend.

### Step 1: Create a Firebase project

1. Visit the [Firebase Console](https://console.firebase.google.com/).
2. Sign in using your Google account.
3. Click **Add project**.
4. Enter a project name.
5. Follow the prompts to create the project.
6. Open the newly created Firebase project.

You can also use an existing Firebase project if you already have one.

### Step 2: Enable Firebase Authentication

1. In the Firebase Console, open **Build → Authentication**.
2. Click **Get started** if Authentication has not been configured.
3. Open the **Sign-in method** section.
4. Enable the sign-in provider used by your frontend. For this project, enable **Google** if using Google sign-in.
5. Save the changes.

The frontend authenticates users with Firebase and obtains an ID token. The backend verifies that token using the Firebase Admin SDK.

### Step 3: Create a Cloud Firestore database

1. In the Firebase Console, open **Build → Firestore Database**.
2. Click **Create database**.
3. Choose the production mode option.
4. Select a database location appropriate for your application and deployment region.
5. Complete the database creation process.

The backend uses Firestore to store user profiles and other application data.

### Step 4: Generate a Firebase service account key

The backend needs a service account credential to communicate with Firebase.

1. Open **Project settings** in the Firebase Console.
2. Select the **Service accounts** tab.
3. Choose **Firebase Admin SDK**.
4. Click **Generate new private key**.
5. Confirm the action and download the JSON file.

This file contains private credentials. Never upload it to GitHub or share it publicly.

### Step 5: Add the service account file to the backend

1. Locate the downloaded JSON file.
2. Rename it to:

```text
serviceAccountKey.json
```

3. Move it into the root directory of the backend project.

Your project should look like this:

```text
Event-manager-backend/
│
├── app/
├── tests/
├── serviceAccountKey.json
├── main.py
├── requirements.txt
└── README.md
```

The backend's Firebase configuration checks for credentials in this order:

1. `GOOGLE_APPLICATION_CREDENTIALS`
2. `FIREBASE_CRED`
3. `serviceAccountKey.json` in the project root.

### Step 6: Configure the credentials environment variable

On Ubuntu or Linux, from the backend project directory, run:

```bash
export GOOGLE_APPLICATION_CREDENTIALS="$PWD/serviceAccountKey.json"
```

This tells the Firebase Admin SDK where to find your service account credentials.

The environment variable applies to the current terminal session. If you open another terminal, set it again.

Alternatively, you can use the `FIREBASE_CRED` environment variable:

```bash
export FIREBASE_CRED="$PWD/serviceAccountKey.json"
```

You only need to configure one of these environment variables. If neither is set, the backend looks for `serviceAccountKey.json` in the project root.

### Step 7: Protect your Firebase credentials

The repository's `.gitignore` already includes:

```text
serviceAccountKey.json
.env
```

Keep these entries in place.

Before pushing changes to GitHub, check that your service account key is not staged or tracked:

```bash
git status
```

Never commit your Firebase private key.

### Step 8: Start the backend

After completing the Firebase configuration, activate your virtual environment and run:

```bash
uvicorn main:app --reload
```

The backend should now initialize the Firebase Admin SDK and connect to Firestore.

**Important:** The service account must belong to the Firebase project you intend to use. The backend uses that project's credentials when verifying authentication tokens and accessing Firestore.

## Running the Application

Start the development server:

```bash
uvicorn main:app --reload
```

The API will be available at:

```text
http://127.0.0.1:8000
```

## API Documentation

FastAPI automatically generates interactive API documentation.

**Swagger UI:**

```text
http://127.0.0.1:8000/docs
```

**ReDoc:**

```text
http://127.0.0.1:8000/redoc
```

Use the documentation to explore available endpoints, request formats, responses, and authentication requirements.

## Authentication and Authorization

The backend uses Firebase Authentication and the Firebase Admin SDK.

- Users authenticate through Firebase.
- The frontend sends a Firebase ID token to protected backend endpoints.
- The backend verifies the token using Firebase Admin.
- The authenticated user's UID identifies their user profile.
- Organizer-only operations check the user's role in Firestore.
- New user profiles created through registration receive the attendee role.

Organizer access depends on the user's role in the Firestore `users` collection.

## Testing

The project uses Pytest and pytest-cov for automated testing.

### Run all tests

```bash
PYTHONPATH=. pytest
```

### Run tests with coverage

```bash
PYTHONPATH=. pytest --cov=app --cov-report=term-missing
```

### Test Coverage

The test suite includes:

- Event schema validation.
- Event service operations.
- Event API routes.
- Successful and unsuccessful request scenarios.
- Validation and error handling.

**Latest recorded test results:**

- Tests passed: 54
- Tests failed: 0
- Overall coverage: 76%

The coverage percentage represents the latest recorded local test run and may change as additional tests are added.

## Development Workflow

1. Clone the repository.
2. Create a separate branch for your changes.
3. Install the required dependencies.
4. Configure Firebase credentials.
5. Implement your changes.
6. Run the automated tests.
7. Commit and push your changes.
8. Open a pull request for review.

## Security

- Never commit Firebase service account keys.
- Never expose private credentials or tokens.
- Keep authentication verification on the backend.
- Protect organizer-only operations with role-based authorization.
- Use appropriate Firestore and Google Cloud access controls.

## License

This project is developed as part of a collaborative software development project.