
# BloodLink

### Intelligent Blood Donor Availability and Coordination Platform

## About the Project

BloodLink is a full-stack web application developed as part of my Python Full Stack Development internship at Luminar Technolabs.

The main purpose of this project is to connect blood donors with people who need blood. It helps users find suitable donors based on blood group, availability and location.

The platform also helps hospitals and blood banks manage blood requests, donations and blood stock.

## Technologies Used

- Python
- Django
- Django REST Framework
- MySQL
- HTML
- CSS
- JavaScript
- Bootstrap
- JWT Authentication
- Google Gemini API
- Geopy
- Pydantic
- Git and GitHub

## Main Features

- User registration and login
- Role-based access
- Donor profile management
- Blood request management
- Smart donor matching
- Location-based donor search
- AI-assisted donor coordination
- Blood inventory management
- Donation history
- Email notifications
- Admin dashboard
- Reports and analytics

## User Roles

The application supports five user roles:

- Donor: Manages availability and responds to blood requests.
- Requester: Creates blood requests and searches for donors.
- Hospital: Manages and coordinates blood requests.
- Blood Bank: Manages blood stock and supply.
- Admin: Manages users and monitors the application.

## How It Works

1. Users register and log in to the application.
2. Donors provide their blood group, location and availability.
3. Requesters create blood requests.
4. The system identifies suitable and available donors.
5. Nearby donors are prioritized using distance calculations.
6. Hospitals and blood banks help coordinate the requests.
7. Users can track their request and donation status.

## AI Integration

The Google Gemini API is used to assist in blood donation coordination.

Pydantic validates the AI responses. If the AI service is unavailable, the application uses its existing rule-based matching logic.

## Security

- JWT authentication
- Password validation
- Role-based permissions
- Secure session management
- API rate limiting

## Testing

The application was tested using Django automated tests and Playwright browser tests to verify functionality, security and user workflows.

## Future Improvements

- Mobile application
- SMS notifications
- Real-time blood availability updates

## Project Status

Completed academic internship project for local demonstration.

## Developer

Fayas S

B.Tech Computer Science and Engineering

Python Full Stack Development Intern
