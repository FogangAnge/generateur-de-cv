from decimal import Decimal

from rest_framework import serializers

from .models import PaymentNotification, Transaction


class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = (
            "id",
            "provider",
            "external_id",
            "amount",
            "currency",
            "plan",
            "status",
            "created_at",
            "updated_at",
        )


class PaymentValidateSerializer(serializers.Serializer):
    """
    Schéma de validation micro-paiement.

    NOTE: MVP/structure. Dans une implémentation réelle, le backend traiterait
    uniquement les webhooks (signature vérifiée) et n'accepterait pas des payloads arbitraires.
    """

    provider = serializers.ChoiceField(choices=Transaction.Provider.choices)
    external_id = serializers.CharField(max_length=200)
    user_id = serializers.IntegerField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    currency = serializers.CharField(max_length=10, required=False, default="USD")
    signature = serializers.CharField(required=False, allow_blank=True)
    provider_payload = serializers.JSONField(required=False)


class PaymentNotificationSerializer(serializers.ModelSerializer):
    transaction_id = serializers.IntegerField(source="transaction.id", read_only=True)

    class Meta:
        model = PaymentNotification
        fields = (
            "id",
            "type",
            "status",
            "message",
            "created_at",
            "read_at",
            "transaction_id",
        )
