from django.apps import AppConfig


class PantryConfig(AppConfig):
    name = 'pantry'

    def ready(self):
        # Every time the server starts up (e.g. you run
        # "python manage.py runserver"), clear out any old login
        # sessions. Without this, if your browser still has a valid
        # session cookie from last time, Django keeps you logged in
        # as whoever you were before - even after restarting the
        # server. This forces the Login page to show every time you
        # start the project fresh.
        from django.contrib.sessions.models import Session
        try:
            Session.objects.all().delete()
        except Exception:
            # The sessions table won't exist yet the very first time
            # you run "manage.py migrate" - just skip it in that case.
            pass
