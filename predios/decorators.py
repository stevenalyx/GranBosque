from functools import wraps

from django.contrib import messages
from django.shortcuts import redirect

ACCESO_TOTAL = (
    'Gerente',
    'Jefe Patrimonio',
    'Administrador Patrimonio',
    'Supervisor',
    'Guarda',
    'Jefe Brigada',
)
ACCESO_LIMITADO = ('Jefe Cuadrilla',)
ENTIDADES_JEFE_CUADRILLA = ('predios', 'fuentes', 'personal')


def cargo_de(user):
    if user.is_superuser:
        return 'Administrador Patrimonio'
    perfil = getattr(user, 'perfil_bosque', None)
    return perfil.cargo if perfil else None


def tiene_acceso_total(user):
    return user.is_superuser or cargo_de(user) in ACCESO_TOTAL


def puede_crear_entidad(user, entidad):
    if tiene_acceso_total(user):
        return True
    return cargo_de(user) in ACCESO_LIMITADO and entidad in ENTIDADES_JEFE_CUADRILLA


def roles_permitidos(*roles):
    """Restringe una vista a cargos de Perfil; el superusuario siempre administra."""
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if request.user.is_superuser:
                return view_func(request, *args, **kwargs)
            if cargo_de(request.user) in roles:
                return view_func(request, *args, **kwargs)
            messages.error(request, 'No tienes permiso para realizar esta acción.')
            return redirect('predios:dashboard')
        return _wrapped
    return decorator
