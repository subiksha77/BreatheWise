🌿 BreatheWise – Smart Air Quality & Environmental Monitoring

BreatheWise is an intelligent environmental monitoring platform designed to help people understand air quality, monitor weather conditions, protect family health, and adopt sustainable lifestyles.

It combines real-time environmental data, AI-assisted recommendations, location-based monitoring, and sustainability tracking in one platform.

🎯 Project Objectives

- Monitor air quality using environmental data sources.
- Provide location-specific AQI and weather information.
- Help users understand potential environmental health risks.
- Generate personalized daily recommendations.
- Support family profile management.
- Encourage sustainable habits through carbon footprint tracking.

✨ Key Features

1. Air Quality Monitoring

- AQI monitoring using environmental data.
- Pollutant information including PM2.5, PM10, NO₂, SO₂, O₃ and CO.
- Data source and freshness information.
- CPCB AQI calculation when sufficient eligible station observations are available.
- Separate US EPA AQI reporting.

2. Weather Monitoring

- Temperature
- Humidity
- Wind speed
- Location-based weather information.

3. AI-Powered Recommendations

- Gemini AI integration.
- Environmental health guidance.
- Personalized daily routine suggestions.
- Rule-based fallback recommendations when AI is unavailable.

4. Family Management

- Add, edit and delete family profiles.
- Maintain individual family information.
- Support family-oriented environmental guidance.

5. Sustainability Tracker

- Record sustainable activities.
- Estimate carbon dioxide savings.
- Track environmentally friendly habits.

6. Location Management

- Search and select cities.
- Save preferred locations.
- Display location-specific environmental information.

7. Secure Authentication

- User registration and login.
- JWT-based authentication.
- Password hashing.
- Protected API endpoints.

🛠️ Technology Stack

Component| Technology
Frontend| React.js
Build Tool| Vite
Backend| Python, Flask
Database| MySQL
AI Integration| Google Gemini API
Environmental Data| Open-Meteo, OpenAQ
Authentication| JWT
API Testing| Postman
Version Control| Git, GitHub

🏗️ Application Architecture

User
↓
React + Vite Frontend
↓
Flask REST API Backend
↓
Services and Business Logic
↓
MySQL Database

External integrations:

- Open-Meteo – Environmental and weather data.
- OpenAQ – Ground monitoring station observations.
- Google Gemini – AI-generated recommendations.

📂 Project Structure

BreatheWise/
│
├── backend/
│   ├── routes/
│   ├── services/
│   ├── models/
│   ├── utils/
│   ├── tests/
│   ├── config.py
│   ├── app.py
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── vite.config.js
│
├── .gitignore
└── README.md

⚙️ Installation and Setup

Prerequisites

- Python 3.10 or later (compatible with project dependencies)
- Node.js and npm
- MySQL Server
- Git

1. Clone the Repository

git clone https://github.com/subiksha77/BreatheWise.git
cd BreatheWise

2. Backend Setup

cd backend
python -m venv venv

Activate the environment:

Windows:

venv\Scripts\activate

Install dependencies:

pip install -r requirements.txt

Configure your backend ".env" file with the required database and API credentials.

3. Database Setup

- Start MySQL Server.
- Create the BreatheWise database.
- Configure database credentials in the backend environment.
- Apply the project's database schema or migrations.

Never commit your ".env" file.

4. Start Backend

python app.py

Backend:

http://localhost:5000

5. Frontend Setup

Open another terminal:

cd frontend
npm install
npm run dev

Frontend:

http://localhost:5173

🔑 Environment Configuration

Configure the following variables according to the existing backend configuration:

SECRET_KEY=your_secret_key
JWT_SECRET_KEY=your_jwt_secret
DATABASE_URL=your_mysql_connection
GEMINI_API_KEY=your_gemini_api_key
OPENAQ_API_KEY=your_openaq_api_key

Use the exact variable names expected by the application. Keep all credentials private.

🌍 Data Transparency

BreatheWise distinguishes between:

- Model-based environmental estimates.
- Ground-monitoring station observations.
- Official CPCB AQI calculations.
- US EPA AQI values.

The application should display source, timestamp, units and data freshness wherever available.

CPCB AQI must not be presented as official station AQI when sufficient eligible station observations are unavailable.

🔐 Security

- Password hashing.
- JWT authentication.
- Protected backend routes.
- Environment-based secret management.
- Input validation.
- SQL injection protection through safe database operations.

🚀 Future Enhancements

- More official monitoring station integrations.
- Improved AI-generated personalized recommendations.
- Push notifications for poor air quality.
- Historical AQI trends and analytics.
- Interactive environmental maps.
- Mobile application support.
- Production monitoring and performance optimization.

🎓 Project Information

Project Name: BreatheWise

Category: Environmental Monitoring / AI / Web Application

Developer: Subiksha S

GitHub Repository: https://github.com/subiksha77/BreatheWise

📌 Disclaimer

BreatheWise provides environmental information and general wellness guidance. Its recommendations are not a substitute for professional medical advice. Data availability and accuracy depend on the external providers and monitoring sources.
