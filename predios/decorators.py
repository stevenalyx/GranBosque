from functools import wraps
from django.contrib import messages
from django.shortcuts import redirect


def roles_permitidos(*roles):
    """Restringe una vista a roles de Perfil; el superusuario siempre administra."""
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if request.user.is_superuser:
                return view_func(request, *args, **kwargs)
            perfil = getattr(request.user, 'perfil_bosque', None)
            if perfil and perfil.rol in roles:
                return view_func(request, *args, **kwargs)
            messages.error(request, 'No tienes permiso para realizar esta acción.')
            return redirect('predios:dashboard')
        return _wrapped
    return decorator
