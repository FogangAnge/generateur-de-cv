from rest_framework.throttling import AnonRateThrottle


class LoginAnonThrottle(AnonRateThrottle):
    """Throttle dédié aux tentatives de login anonymes."""

    scope = "login_anon"

