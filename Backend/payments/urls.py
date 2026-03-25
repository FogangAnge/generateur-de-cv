from django.urls import path

from .views import (
    PaymentNotificationMarkReadView,
    PaymentNotificationsUnreadView,
    PaymentValidateView,
    MobileMoneyWebhookView,
    PaypalWebhookView,
    StripeWebhookView,
)

urlpatterns = [
    path("validate/", PaymentValidateView.as_view(), name="payment-validate"),
    path("notifications/unread/", PaymentNotificationsUnreadView.as_view(), name="payment-unread"),
    path("notifications/<int:pk>/read/", PaymentNotificationMarkReadView.as_view(), name="payment-read"),
    path("stripe/webhook/", StripeWebhookView.as_view(), name="stripe-webhook"),
    path("paypal/webhook/", PaypalWebhookView.as_view(), name="paypal-webhook"),
    path("mobile-money/webhook/", MobileMoneyWebhookView.as_view(), name="mobile-money-webhook"),
]

