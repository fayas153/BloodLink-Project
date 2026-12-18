from django.db import connection

from django.http import JsonResponse

from django.views.decorators.http import require_GET


@require_GET
def health_check(request):

    return JsonResponse({

        'status': 'ok'

    })


@require_GET
def readiness_check(request):

    try:

        with connection.cursor() as cursor:

            cursor.execute('SELECT 1')

            cursor.fetchone()

    except Exception:

        return JsonResponse(

            {'status': 'unavailable'},

            status=503

        )

    return JsonResponse({

        'status': 'ready'

    })