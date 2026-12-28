QUANTUM EDUCATION — FULL ADMIN MANAGEMENT

This version adds a separate administrator area with management of students,
courses and lessons. Existing student-facing routes/templates are retained.

BACKUP AND INSTALL (Windows / PowerShell)
1. Back up your current project folder and database before making changes.
2. Extract this ZIP to a new folder.
3. Copy your existing private .env file beside app.py. It is intentionally not
   included in this ZIP. Do not upload or share it.
4. Confirm .env contains the same MySQL settings used by your original project:
   MYSQL_HOST, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE, MYSQL_PORT and
   FLASK_SECRET_KEY.
5. Open PowerShell in this folder and run:
       pip install -r requirements.txt
6. Create the first administrator:
       python create_admin.py
   Use a unique password of at least 10 characters.
7. Start the application:
       python app.py
8. Visit http://127.0.0.1:5000/admin/login

ADMIN FEATURES
- Separate administrator sign-in and sign-out; admin passwords are hashed.
- Dashboard counts for students, courses, lessons and completed lessons.
- Student directory: search, create, edit and delete accounts.
- Course catalogue: create, edit and delete courses.
- Lesson manager: create, edit and delete lessons for each course.
- Course and lesson changes are stored in MySQL and loaded into the existing
  student course pages.

DATABASE NOTES
- Existing users table is expected to have id, full_name, email and password,
  matching the original project's registration/login queries.
- lesson_progress is the original project's progress table.
- admins, admin_courses and admin_lessons are created automatically on the
  first admin login. Existing hard-coded courses are copied into the new course
  tables the first time only.
- Student passwords follow the original project's current plain-text password
  storage/login implementation. This was retained for compatibility, but it is
  not suitable for production. Migrate student authentication to password
  hashing before deploying publicly.
- Deleting a student also deletes their lesson_progress rows. Deleting a course
  deletes its lessons. Lesson progress uses lesson indexes, so editing/deleting
  lesson order can affect how old progress appears; take a DB backup first.

SECURITY / TESTING
- Back up both files and database before use. Test on a copy first.
- Add CSRF protection before public deployment. Use HTTPS, a strong secret key,
  and disable Flask debug mode in production.
- The current project uses Flask's development server and debug=True; do not
  expose it to the public internet.
- No database credentials or .env file are included in this archive.
