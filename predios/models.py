import re
import unicodedata

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class Perfil(models.Model):
    CARGOS = [
        ('Gerente', 'Gerente'),
        ('Jefe Patrimonio', 'Jefe Patrimonio'),
        ('Administrador Patrimonio', 'Administrador Patrimonio'),
        ('Operador Skidder', 'Operador Skidder'),
        ('Piloto', 'Piloto'),
        ('Mecánico', 'Mecánico'),
        ('Supervisor', 'Supervisor'),
        ('Guarda', 'Guarda'),
        ('Jefe Brigada', 'Jefe Brigada'),
        ('Jefe Cuadrilla', 'Jefe Cuadrilla'),
        ('Brigadista', 'Brigadista'),
        ('Conductor', 'Conductor'),
        ('Motosierrista', 'Motosierrista'),
        ('Motobombista', 'Motobombista'),
        ('Encargado Campamento', 'Encargado Campamento'),
    ]
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='perfil_bosque',
    )
    cargo = models.CharField(max_length=32, choices=CARGOS, default='Brigadista')
    telefono = models.CharField(max_length=24, blank=True)
    creado = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.usuario.get_full_name() or self.usuario.username} — {self.cargo}'


class Predio(models.Model):
    ESTADOS = [
        ('Activo', 'Activo'),
        ('En vigilancia', 'En vigilancia'),
        ('Inactivo', 'Inactivo'),
    ]
    nombre = models.CharField(max_length=120, unique=True)
    codigo = models.CharField(max_length=24, unique=True)
    region = models.CharField(max_length=80)
    comuna = models.CharField(max_length=80)
    direccion = models.CharField(max_length=180, blank=True)
    superficie_ha = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    latitud = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[MinValueValidator(-90), MaxValueValidator(90)],
    )
    longitud = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[MinValueValidator(-180), MaxValueValidator(180)],
    )
    estado = models.CharField(max_length=20, choices=ESTADOS, default='Activo')
    observaciones = models.TextField(blank=True)
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='predios_creados',
    )
    actualizado = models.DateTimeField(auto_now=True)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['nombre']

    def clean(self):
        from django.core.exceptions import ValidationError
        if (self.latitud is None) != (self.longitud is None):
            raise ValidationError('Registra ambas coordenadas GPS o deja ambas vacías.')

    def __str__(self):
        return f'{self.codigo} — {self.nombre}'


class FuenteAgua(models.Model):
    TIPOS = [
        ('Río', 'Río'),
        ('Estero', 'Estero'),
        ('Pozo', 'Pozo'),
        ('Piscina', 'Piscina'),
        ('Estanque', 'Estanque'),
    ]
    nombre = models.CharField(max_length=100)
    predio = models.ForeignKey(Predio, on_delete=models.PROTECT, related_name='fuentes')
    tipo = models.CharField(max_length=20, choices=TIPOS)
    capacidad_litros = models.PositiveIntegerField(null=True, blank=True)
    latitud = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[MinValueValidator(-90), MaxValueValidator(90)],
    )
    longitud = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[MinValueValidator(-180), MaxValueValidator(180)],
    )
    operativa = models.BooleanField(default=True)
    notas = models.CharField(max_length=240, blank=True)

    class Meta:
        ordering = ['predio__nombre', 'nombre']
        constraints = [
            models.UniqueConstraint(
                fields=['predio', 'nombre'],
                name='fuente_unica_por_predio',
            )
        ]

    def clean(self):
        from django.core.exceptions import ValidationError
        if (self.latitud is None) != (self.longitud is None):
            raise ValidationError('Registra ambas coordenadas GPS o deja ambas vacías.')

    def __str__(self):
        return f'{self.nombre} ({self.predio.codigo})'


class Brigada(models.Model):
    ESTADOS = [
        ('Disponible', 'Disponible'),
        ('En terreno', 'En terreno'),
        ('Fuera de servicio', 'Fuera de servicio'),
    ]
    nombre = models.CharField(max_length=80, unique=True)
    codigo = models.CharField(max_length=16, unique=True)
    base = models.ForeignKey(
        Predio,
        on_delete=models.PROTECT,
        related_name='brigadas',
    )
    jefe = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='brigadas_a_cargo',
    )
    estado = models.CharField(max_length=24, choices=ESTADOS, default='Disponible')
    telefono_radio = models.CharField(max_length=32, blank=True)

    def __str__(self):
        return f'{self.nombre} ({self.codigo})'

    @classmethod
    def generar_codigo(cls, nombre):
        normalizado = (
            unicodedata.normalize('NFKD', nombre)
            .encode('ascii', 'ignore')
            .decode('ascii')
        )
        palabras = re.findall(r'[A-Za-z0-9]+', normalizado)
        conectores = {'DE', 'DEL', 'LA', 'LAS', 'EL', 'LOS', 'Y'}
        iniciales = ''.join(palabra[0] for palabra in palabras if palabra.upper() not in conectores)
        prefijo = (iniciales or 'BR')[:5].upper()
        existentes = cls.objects.filter(
            codigo__startswith=f'{prefijo}-'
        ).values_list('codigo', flat=True)
        secuencias = []
        for codigo in existentes:
            coincidencia = re.match(r'^{}-(\d+)$'.format(re.escape(prefijo)), codigo)
            if coincidencia:
                secuencias.append(int(coincidencia.group(1)))
        siguiente = max(secuencias, default=0) + 1
        codigo = f'{prefijo}-{siguiente}'
        while cls.objects.filter(codigo=codigo).exists():
            siguiente += 1
            codigo = f'{prefijo}-{siguiente}'
        return codigo


class Personal(models.Model):
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ficha_personal',
    )
    nombres = models.CharField(max_length=80)
    apellidos = models.CharField(max_length=80)
    rut = models.CharField(max_length=12, unique=True)
    cargo = models.CharField(max_length=80, choices=Perfil.CARGOS)
    brigada = models.ForeignKey(
        Brigada,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='integrantes',
    )
    telefono = models.CharField(max_length=24, blank=True)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ['apellidos', 'nombres']

    def clean(self):
        from django.core.exceptions import ValidationError
        rut = self.rut.replace('.', '').replace('-', '').upper()
        if len(rut) < 2 or not rut[:-1].isdigit() or rut[-1] not in '0123456789K':
            raise ValidationError({'rut': 'Ingresa un RUT válido, por ejemplo 12345678-9.'})
        digits = rut[:-1]
        total = sum(
            int(digit) * weight
            for digit, weight in zip(
                digits[::-1],
                [2, 3, 4, 5, 6, 7] * ((len(digits) // 6) + 1),
            )
        )
        remainder = 11 - (total % 11)
        check_digit = '0' if remainder == 11 else 'K' if remainder == 10 else str(remainder)
        if rut[-1] != check_digit:
            raise ValidationError({'rut': 'El dígito verificador del RUT no es válido.'})
        self.rut = f'{int(digits)}-{check_digit}'

    def __str__(self):
        return f'{self.nombres} {self.apellidos}'


class Operativo(models.Model):
    ESTADOS = [
        ('Pendiente', 'Pendiente'),
        ('En proceso', 'En proceso'),
        ('Completado', 'Completado'),
        ('Cancelado', 'Cancelado'),
    ]
    TIPOS = [
        ('Patrullaje', 'Patrullaje'),
        ('Incendio', 'Incendio'),
        ('Abastecimiento', 'Abastecimiento'),
        ('Mantención', 'Mantención'),
        ('Otro', 'Otro'),
    ]
    nombre = models.CharField(max_length=120)
    tipo = models.CharField(max_length=24, choices=TIPOS)
    predio = models.ForeignKey(
        Predio,
        on_delete=models.PROTECT,
        related_name='operativos',
    )
    brigada = models.ForeignKey(
        Brigada,
        on_delete=models.PROTECT,
        related_name='operativos',
    )
    responsable = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='operativos_responsable',
    )
    estado = models.CharField(max_length=20, choices=ESTADOS, default='Pendiente')
    inicio = models.DateTimeField(default=timezone.now)
    fin = models.DateTimeField(null=True, blank=True)
    detalle = models.TextField(blank=True)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-inicio']

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.fin and self.inicio and self.fin <= self.inicio:
            raise ValidationError({'fin': 'La hora de término debe ser posterior al inicio.'})
        if self.estado == 'Completado' and not self.fin:
            raise ValidationError(
                {'fin': 'Un operativo completado debe registrar su hora de término.'}
            )
        if self.estado == 'En proceso' and self.brigada_id:
            ocupada = Operativo.objects.filter(
                brigada=self.brigada,
                estado='En proceso',
            ).exclude(pk=self.pk)
            if ocupada.exists():
                raise ValidationError({'brigada': 'La brigada ya tiene un operativo en proceso.'})

    def __str__(self):
        return f'{self.nombre} — {self.get_estado_display()}'


class HistorialOperacion(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='acciones_bosque',
    )
    accion = models.CharField(max_length=32)
    entidad = models.CharField(max_length=64)
    registro_id = models.PositiveIntegerField()
    descripcion = models.CharField(max_length=240)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha']
        verbose_name = 'historial de operación'
        verbose_name_plural = 'historial de operaciones'

    def __str__(self):
        return f'{self.fecha:%Y-%m-%d %H:%M} {self.accion}: {self.descripcion}'
