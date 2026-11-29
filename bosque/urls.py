from django.contrib import admin
from django.urls import include, path
from predios import api_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('predios.urls')),
    path('api/predios/', api_views.predios_api, name='api-predios'),
    path('api/fuentes/', api_views.fuentes_api, name='api-fuentes'),
    path('api/brigadas/', api_views.brigadas_api, name='api-brigadas'),
    path('api/personal/', api_views.personal_api, name='api-personal'),
    path('api/operativos/', api_views.operativos_api, name='api-operativos'),
]
