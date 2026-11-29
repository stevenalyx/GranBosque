from django.urls import path
from . import views

app_name = 'predios'
urlpatterns = [
    path('ingresar/', views.AccesoView.as_view(), name='login'),
    path('salir/', views.cerrar_sesion, name='logout'),
    path('', views.dashboard, name='dashboard'),
    path('perfil/', views.perfil, name='perfil'),
    path('perfil/clave/', views.CambioClaveView.as_view(), name='cambiar_clave'),
    path('cargos/', views.gestion_cargos, name='gestion_cargos'),
    path('reportes/', views.reportes, name='reportes'),
    path('historial/', views.historial, name='historial'),
    path('operativos/<int:pk>/estado/', views.cambiar_estado_operativo, name='cambiar_estado'),
    path('<str:entidad>/', views.entidad_lista, name='lista'),
    path('<str:entidad>/nuevo/', views.entidad_crear, name='crear'),
    path('<str:entidad>/<int:pk>/', views.entidad_detalle, name='detalle'),
    path('<str:entidad>/<int:pk>/editar/', views.entidad_editar, name='editar'),
    path('<str:entidad>/<int:pk>/eliminar/', views.entidad_eliminar, name='eliminar'),
]
