from rest_framework import serializers
from .models import Predio, FuenteAgua, Brigada, Personal, Operativo

class PredioSerializer(serializers.ModelSerializer):
    class Meta:
        model = Predio
        fields = ['id', 'nombre', 'codigo', 'region', 'comuna', 'direccion', 'superficie_ha', 'latitud', 'longitud', 'estado', 'observaciones', 'creado', 'actualizado']
        read_only_fields = ['id', 'creado', 'actualizado']

class FuenteAguaSerializer(serializers.ModelSerializer):
    class Meta:
        model = FuenteAgua
        fields = ['id', 'nombre', 'predio', 'tipo', 'capacidad_litros', 'latitud', 'longitud', 'operativa', 'notas']

class BrigadaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Brigada
        fields = ['id', 'nombre', 'codigo', 'base', 'jefe', 'estado', 'telefono_radio']

class PersonalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Personal
        fields = ['id', 'nombres', 'apellidos', 'rut', 'cargo', 'brigada', 'telefono', 'activo', 'usuario']

class OperativoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Operativo
        fields = ['id', 'nombre', 'tipo', 'predio', 'brigada', 'responsable', 'estado', 'inicio', 'fin', 'detalle', 'creado']
        read_only_fields = ['id', 'creado']
