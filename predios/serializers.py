from rest_framework import serializers
from django.core.exceptions import ValidationError as DjangoValidationError
from .models import Predio, FuenteAgua, Brigada, Personal, Operativo


class BusinessValidatedSerializer(serializers.ModelSerializer):
    def validate(self, attrs):
        candidate = self.Meta.model(**attrs)
        try:
            candidate.full_clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(getattr(exc, 'message_dict', exc.messages))
        if hasattr(candidate, 'rut'):
            attrs['rut'] = candidate.rut
        return attrs


class PredioSerializer(BusinessValidatedSerializer):
    class Meta:
        model = Predio
        fields = ['id', 'nombre', 'codigo', 'region', 'comuna', 'direccion', 'superficie_ha', 'latitud', 'longitud', 'estado', 'observaciones', 'creado', 'actualizado']
        read_only_fields = ['id', 'creado', 'actualizado']

class FuenteAguaSerializer(BusinessValidatedSerializer):
    class Meta:
        model = FuenteAgua
        fields = ['id', 'nombre', 'predio', 'tipo', 'capacidad_litros', 'latitud', 'longitud', 'operativa', 'notas']

class BrigadaSerializer(BusinessValidatedSerializer):
    class Meta:
        model = Brigada
        fields = ['id', 'nombre', 'codigo', 'base', 'jefe', 'estado', 'telefono_radio']

class PersonalSerializer(BusinessValidatedSerializer):
    class Meta:
        model = Personal
        fields = ['id', 'nombres', 'apellidos', 'rut', 'cargo', 'brigada', 'telefono', 'activo', 'usuario']

class OperativoSerializer(BusinessValidatedSerializer):
    class Meta:
        model = Operativo
        fields = ['id', 'nombre', 'tipo', 'predio', 'brigada', 'responsable', 'estado', 'inicio', 'fin', 'detalle', 'creado']
        read_only_fields = ['id', 'creado']
