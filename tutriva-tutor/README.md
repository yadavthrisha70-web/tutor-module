# Tutriva – Member 2: Tutor module

Flask + MySQL + Bootstrap 5 + Leaflet/OpenStreetMap.

## Setup (VS Code terminal)
```bash
python -m venv venv
venv\Scripts\activate          # Windows      (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env         # macOS/Linux: cp .env.example .env  -> then put your MySQL password in .env
mysql -u root -p < schema.sql  # creates the `tutriva` database and tables
python app.py                  # http://127.0.0.1:5000
```
1. Register a tutor at `/register`, fill in **My Profile**, add slots in **My Availability**.
2. Want requests to appear? `python seed_demo.py your@email.com` adds a demo student and 3 pending requests.

## What's here
| Part | Files |
|---|---|
| Tutor profile form (subjects, qualifications, experience, fee, mode, teaching area map) | `templates/tutor/profile.html`, `static/js/profile.js`, `tutor.py` |
| My Availability | `templates/tutor/availability.html`, `static/js/availability.js` |
| Booking Requests (accept / reject) | `templates/tutor/requests.html`, `static/js/requests.js` |
| DB schema | `schema.sql` |

## Integrating with the other members
- **Shared tables:** `users` and `bookings` are shared. Keep one copy of each in the team's schema.
  Student module creates `bookings` rows with `status='pending'`; this module only changes status to accepted/rejected.
- **Auth:** `auth.py` is a minimal tutor login so this runs alone. If the team has one shared login,
  keep `tutor_required` and make sure login sets `session['user_id']`, `session['role']='tutor'`, `session['name']`.
- **For Member 3 (search / map):** tutor location is in `tutor_profiles.latitude/longitude/radius_km`,
  mode in `teaching_mode`, subjects in `tutor_subjects`, open times in `availability_slots` (`is_booked=0`).
- **Blueprints:** register `tutor.bp` in the main `create_app()`.
