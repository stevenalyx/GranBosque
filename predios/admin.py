from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin

from .models import (
    Brigada,
    FuenteAgua,
    HistorialOperacion,
    Operativo,
    Perfil,
    Personal,
    Predio,
)


@admin.register(Perfil)
class PerfilAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'cargo', 'telefono', 'creado')
    list_filter = ('cargo',)
    search_fields = (
        'usuario__username',
        'usuario__first_name',
        'usuario__last_name',
        'usuario__email',
    )


@admin.register(Predio)
class PredioAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'nombre', 'comuna', 'region', 'estado', 'superficie_ha')
    list_filter = ('estado', 'region')
    search_fields = ('nombre', 'codigo', 'comuna')


@admin.register(Operativo)
class OperativoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'tipo', 'predio', 'brigada', 'estado', 'inicio')
    list_filter = ('estado', 'tipo')
    search_fields = ('nombre', 'predio__nombre', 'brigada__nombre')

admin.site.register((FuenteAgua, Brigada, Personal, HistorialOperacion))


class PerfilInline(admin.StackedInline):
    model = Perfil
    fk_name = 'usuario'
    extra = 1
    max_num = 1


User = get_user_model()
admin.site.unregister(User)


@admin.register(User)
class UsuarioAdmin(UserAdmin):
    inlines = [PerfilInline]
