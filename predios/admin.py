from django.contrib import admin
from .models import Perfil, Predio, FuenteAgua, Brigada, Personal, Operativo, HistorialOperacion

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

admin.site.register((Perfil, FuenteAgua, Brigada, Personal, HistorialOperacion))
