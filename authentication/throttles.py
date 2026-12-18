from rest_framework.throttling import (
    SimpleRateThrottle,
    UserRateThrottle
)


class LoginRateThrottle(SimpleRateThrottle):

    scope = 'login'

    def get_cache_key(self, request, view):

        return self.cache_format % {
            'scope': self.scope,
            'ident': self.get_ident(request)
        }


class RegistrationRateThrottle(LoginRateThrottle):

    scope = 'registration'


class TokenRefreshRateThrottle(LoginRateThrottle):

    scope = 'token_refresh'


class AICoordinationRateThrottle(UserRateThrottle):

    scope = 'ai_coordination'


class ReportSubmissionRateThrottle(UserRateThrottle):

    scope = 'report_submission'