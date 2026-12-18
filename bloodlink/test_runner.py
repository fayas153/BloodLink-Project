from unittest import TextTestResult

from django.core.cache import cache
from django.test.runner import DiscoverRunner


# ==================================================
# CACHE-ISOLATED TEST RESULT
# ==================================================

class CacheIsolatedTestResult(TextTestResult):

    def startTest(self, test):

        cache.clear()

        super().startTest(test)

    def stopTest(self, test):

        try:

            cache.clear()

        finally:

            super().stopTest(test)


# ==================================================
# BLOODLINK TEST RUNNER
# ==================================================

class BloodLinkTestRunner(DiscoverRunner):

    def get_resultclass(self):

        return CacheIsolatedTestResult