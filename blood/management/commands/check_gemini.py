from django.conf import settings

from django.core.management.base import (
    BaseCommand,
    CommandError
)

from google import genai
from google.genai import types


class Command(BaseCommand):

    help = (
        'Verify Gemini API connectivity using fictional data.'
    )

    def handle(self, *args, **options):

        api_key = getattr(
            settings,
            'GEMINI_API_KEY',
            ''
        )

        model = getattr(
            settings,
            'GEMINI_MODEL',
            ''
        )

        timeout = getattr(
            settings,
            'GEMINI_TIMEOUT_MS',
            30000
        )

        if not api_key:

            raise CommandError(
                'Gemini API key is not configured.'
            )

        if not model:

            raise CommandError(
                'Gemini model is not configured.'
            )

        self.stdout.write(
            f'Testing configured model: {model}'
        )

        self.stdout.write(
            f'Request timeout: {timeout} ms'
        )

        client = None

        try:

            client = genai.Client(

                api_key=api_key,

                http_options=types.HttpOptions(
                    timeout=timeout
                )

            )

            response = client.models.generate_content(

                model=model,

                contents='Reply only with BLOODLINK_OK.'

            )

            result = (response.text or '').strip()

            if result != 'BLOODLINK_OK':

                raise CommandError(
                    'Gemini responded, but the verification '
                    'output was unexpected.'
                )

        except CommandError:

            raise

        except Exception as error:

            error_type = type(error).__name__

            error_code = getattr(
                error,
                'code',
                'Unavailable'
            )

            error_status = getattr(
                error,
                'status',
                'Unavailable'
            )

            raise CommandError(

                'Gemini connectivity test failed. '
                f'Error type: {error_type}. '
                f'HTTP code: {error_code}. '
                f'API status: {error_status}.'

            ) from None

        finally:

            if client is not None:

                client.close()

        self.stdout.write(

            self.style.SUCCESS(
                'Gemini connectivity verified successfully.'
            )

        )