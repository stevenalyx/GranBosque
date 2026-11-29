from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .decorators import puede_crear_entidad
from .models import (
    Brigada,
    FuenteAgua,
    HistorialOperacion,
    Operativo,
    Personal,
    Predio,
)
from .serializers import (
    BrigadaSerializer,
    FuenteAguaSerializer,
    OperativoSerializer,
    PersonalSerializer,
    PredioSerializer,
)

ENDPOINTS = {
    'predios': (Predio, PredioSerializer),
    'fuentes': (FuenteAgua, FuenteAguaSerializer),
    'brigadas': (Brigada, BrigadaSerializer),
    'personal': (Personal, PersonalSerializer),
    'operativos': (Operativo, OperativoSerializer),
}


def endpoint(entidad):
    model, serializer_class = ENDPOINTS[entidad]

    @api_view(['GET', 'POST'])
    @permission_classes([IsAuthenticated])
    def view(request):
        if request.method == 'GET':
            paginator = PageNumberPagination()
            paginator.page_size = 20
            page = paginator.paginate_queryset(model.objects.all(), request)
            return paginator.get_paginated_response(serializer_class(page, many=True).data)

        if not puede_crear_entidad(request.user, entidad):
            return Response(
                {'detail': 'No tienes permiso para crear registros.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = serializer_class(data=request.data, context={'request': request})
        if serializer.is_valid():
            extra = {}
            if model is Predio:
                extra['creado_por'] = request.user
            if model is Operativo and 'responsable' not in serializer.validated_data:
                extra['responsable'] = request.user
            obj = serializer.save(**extra)
            HistorialOperacion.objects.create(
                usuario=request.user,
                accion='Creación',
                entidad=model.__name__,
                registro_id=obj.pk,
                descripcion=f'Creó {obj} mediante API',
            )
            return Response(serializer_class(obj).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    view.__name__ = f'{entidad}_api'
    return view


predios_api = endpoint('predios')
fuentes_api = endpoint('fuentes')
brigadas_api = endpoint('brigadas')
personal_api = endpoint('personal')
operativos_api = endpoint('operativos')
