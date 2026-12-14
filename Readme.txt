LITTLE LEMON | BACK-END DEVELOPER CAPSTONE

Run with Docker Compose
-----------------------
1. Start Docker and run: docker compose up --build -d
2. Open http://127.0.0.1:8000/ for the HTML homepage served by Django.
3. On a fresh database, load sample dishes:
   docker compose exec web python manage.py loaddata menu
4. To create a staff account for menu writes:
   docker compose exec web python manage.py createsuperuser
5. Run the automated tests against MySQL:
   docker compose exec web python manage.py test
6. Stop the services with: docker compose down

Compose starts MySQL 8.4, sets up the application database and test database
permissions, then applies the Django migrations. The web port is loopback-only.
The default Compose passwords are local development values.

Run with an existing MySQL server
--------------------------------
Use Python 3.13 and MySQL 8.0.11 or newer. Create a virtual environment and
install requirements.txt. On systems without a mysqlclient wheel, install the
MySQL client headers, compiler, and pkg-config before installing dependencies.

  python -m venv .venv
  # Activate .venv for your shell, then run:
  python -m pip install -r requirements.txt

In MySQL, create a database using utf8mb4 and grant your application user full
access to it. To run tests on MySQL, grant the same user access to the test
database name, which is the application database name prefixed with test_.

Set MYSQL_HOST, MYSQL_PORT, MYSQL_DATABASE, MYSQL_USER, and MYSQL_PASSWORD.
The defaults are 127.0.0.1, 3306, little_lemon, little_lemon, and lemon-local.

  python manage.py migrate
  python manage.py loaddata menu
  python manage.py createsuperuser
  python manage.py runserver
  python manage.py test

An optional quick test run uses in-memory SQLite and does not check MySQL:
  python manage.py test --settings=littlelemon.settings_test

API paths
---------
Base URL: http://127.0.0.1:8000
Keep the trailing slash. Send Content-Type: application/json for JSON bodies.

Method(s)                  Path                                     Access
GET                        /                                        Public
POST                       /restaurant/auth/users/                  Public
POST                       /restaurant/auth/token/login/            Public
GET                        /restaurant/menu/                        Public
POST                       /restaurant/menu/                        Staff
GET                        /restaurant/menu/{id}/                   Public
PUT, PATCH, DELETE         /restaurant/menu/{id}/                   Staff
GET, POST                  /restaurant/booking/tables/              Signed in
GET, PUT, PATCH, DELETE    /restaurant/booking/tables/{id}/         Owner or staff

Signed-in customers see only their bookings. Staff can view and manage all
bookings. A booking created through the API belongs to the authenticated user.

Insomnia walkthrough
--------------------
Import insomnia.json using Import > File. The collection provides JSON bodies
and the Authorization header.

1. Run Register customer (201), then Log in as customer (200). Copy the token
   from the JSON response into the collection environment's customer_token.
2. List menu (200), then create a booking (201). Set booking_id to the id in
   the response. Fetch and update it (200), then delete it (204).
3. For menu CRUD, use the staff account created during setup. Send Log in as
   staff after replacing the sample username and password in its body. Copy
   the returned token into staff_token. Run Create menu item (201), set menu_id
   to the returned id, then fetch, update, and delete it (200, 200, 204).
   Edit the staff login body locally and keep real credentials and tokens out
   of Git. Use a new username if repeating customer registration.
4. Remove the Authorization header from a booking request to check for 401.
   A valid customer token returns 403 on menu writes. Requesting a missing
   booking or one owned by another customer returns 404.

Sample JSON for manual requests
-------------------------------
Registration:
{"username":"reviewer","email":"reviewer@example.test","password":"Grove!Dinner-8074"}

Token login:
{"username":"reviewer","password":"Grove!Dinner-8074"}

For authenticated calls send: Authorization: Token <token>

Menu POST or PUT:
{"title":"Lemon Pasta","price":"14.50","inventory":18}

Booking POST or PUT (booking_date is an ISO 8601 timestamp):
{"name":"Jordan Lee","no_of_guests":3,"booking_date":"2030-06-15T19:00:00Z"}

PATCH accepts only the fields you want to change. DELETE has no request body.
