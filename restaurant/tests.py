from decimal import Decimal

from django.contrib.auth.models import User
from django.contrib.staticfiles import finders
from django.test import SimpleTestCase
from django.urls import reverse
from rest_framework.test import APITestCase

from .models import Booking, Menu


class RestaurantUnitTests(SimpleTestCase):
    def test_menu_string_representation(self):
        dish = Menu(title="Greek Salad", price=Decimal("12.50"), inventory=10)
        self.assertEqual(str(dish), "Greek Salad - $12.50")

    def test_booking_string_representation(self):
        self.assertEqual(str(Booking(name="Jordan", no_of_guests=3)), "Jordan (3 guests)")

    def test_homepage_and_stylesheet(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, "<title>Little Lemon | Chicago</title>", html=True)
        self.assertTemplateUsed(response, "restaurant/index.html")
        self.assertContains(response, "/static/restaurant/site.css")
        self.assertIsNotNone(finders.find("restaurant/site.css"))


class RestaurantAPITests(APITestCase):
    menu = {"title": "Bruschetta", "price": "8.75", "inventory": 12}
    booking = {
        "name": "Jordan Lee",
        "no_of_guests": 3,
        "booking_date": "2030-06-15T19:00:00Z",
    }

    def setUp(self):
        self.password = "Sample!Garden-4582"

    def authenticate(self, username, *, staff=False):
        user = User.objects.create_user(username, password=self.password, is_staff=staff)
        response = self.client.post(
            reverse("token-login"), {"username": username, "password": self.password}
        )
        self.assertEqual(response.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {response.data['token']}")
        return user

    def test_register_and_log_in(self):
        registration = {
            "username": "reviewer",
            "email": "reviewer@example.test",
            "password": self.password,
        }
        response = self.client.post(reverse("register"), registration)
        self.assertEqual(response.status_code, 201)
        self.assertNotIn("password", response.data)
        self.assertTrue(User.objects.get(username="reviewer").check_password(self.password))
        self.assertEqual(self.client.post(reverse("register"), registration).status_code, 400)
        credentials = {"username": "reviewer", "password": "wrong"}
        self.assertEqual(self.client.post(reverse("token-login"), credentials).status_code, 400)
        credentials["password"] = self.password
        self.assertIn("token", self.client.post(reverse("token-login"), credentials).data)

    def test_weak_password_is_rejected(self):
        response = self.client.post(
            reverse("register"), {"username": "reviewer", "password": "12345678"}
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("password", response.data)
        self.assertFalse(User.objects.filter(username="reviewer").exists())

    def test_menu_reads_are_public_and_writes_require_staff(self):
        dish = Menu.objects.create(**self.menu)
        url = reverse("menu-list")
        self.assertEqual(self.client.get(url).data[0]["id"], dish.pk)
        self.assertEqual(self.client.post(url, self.menu).status_code, 401)
        self.authenticate("customer")
        self.assertEqual(self.client.post(url, self.menu).status_code, 403)
        detail = reverse("menu-detail", args=[dish.pk])
        self.assertEqual(self.client.delete(detail).status_code, 403)

    def test_staff_menu_crud_and_validation(self):
        self.authenticate("manager", staff=True)
        url = reverse("menu-list")
        self.assertEqual(self.client.post(url, {**self.menu, "price": "-1"}).status_code, 400)
        created = self.client.post(url, self.menu)
        self.assertEqual(created.status_code, 201)
        pk = created.data["id"]
        detail = reverse("menu-detail", args=[pk])
        self.assertEqual(self.client.get(detail).data["title"], "Bruschetta")
        self.assertEqual(self.client.put(detail, {**self.menu, "inventory": 15}).status_code, 200)
        self.assertEqual(Menu.objects.get(pk=pk).inventory, 15)
        self.assertEqual(self.client.delete(detail).status_code, 204)
        self.assertEqual(self.client.get(detail).status_code, 404)

    def test_customer_booking_crud_and_validation(self):
        url = reverse("booking-list")
        self.assertEqual(self.client.get(url).status_code, 401)
        user = self.authenticate("customer")
        self.assertEqual(
            self.client.post(url, {**self.booking, "no_of_guests": 0}).status_code, 400
        )
        created = self.client.post(url, self.booking)
        self.assertEqual(created.status_code, 201)
        pk = created.data["id"]
        self.assertEqual(Booking.objects.get(pk=pk).owner, user)
        self.assertEqual(self.client.get(url).data[0]["id"], pk)
        detail = reverse("booking-detail", args=[pk])
        self.assertEqual(self.client.get(detail).data["name"], "Jordan Lee")
        self.assertEqual(
            self.client.put(detail, {**self.booking, "no_of_guests": 4}).status_code, 200
        )
        self.assertEqual(self.client.patch(detail, {"name": "Jordan T."}).status_code, 200)
        booking = Booking.objects.get(pk=pk)
        self.assertEqual((booking.name, booking.no_of_guests), ("Jordan T.", 4))
        self.assertEqual(self.client.delete(detail).status_code, 204)
        self.assertFalse(Booking.objects.filter(pk=pk).exists())

    def test_bookings_are_private_to_owner_and_staff(self):
        owner = User.objects.create_user("owner")
        booking = Booking.objects.create(owner=owner, **self.booking)
        url = reverse("booking-list")
        detail = reverse("booking-detail", args=[booking.pk])
        self.authenticate("another-customer")
        self.assertEqual(self.client.get(url).data, [])
        self.assertEqual(self.client.get(detail).status_code, 404)
        self.assertEqual(self.client.delete(detail).status_code, 404)
        self.authenticate("manager", staff=True)
        self.assertEqual(self.client.get(url).data[0]["id"], booking.pk)
        self.assertEqual(self.client.get(detail).status_code, 200)
