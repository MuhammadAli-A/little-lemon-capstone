from django.urls import include, path
from rest_framework.routers import SimpleRouter

from .views import BookingViewSet, LoginView, MenuViewSet, RegistrationView

router = SimpleRouter()
router.register("menu", MenuViewSet)
router.register("booking/tables", BookingViewSet, basename="booking")

urlpatterns = [
    path("", include(router.urls)),
    path("auth/users/", RegistrationView.as_view(), name="register"),
    path("auth/token/login/", LoginView.as_view(), name="token-login"),
]
