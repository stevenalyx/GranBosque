from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand
from django.utils import timezone
from predios.models import (
    Brigada,
    FuenteAgua,
    Operativo,
    Perfil,
    Personal,
    Predio,
)


class Command(BaseCommand):
    help = 'Crea roles, usuarios y datos de demostración para Bosque Seguro.'

    def handle(self, *args, **options):
        User = get_user_model()
        passwords = 'BosqueDemo2026!'
        accounts = [
            ('admin', 'Ana', 'Administradora', 'Administrador Patrimonio'),
            ('operador', 'Diego', 'Operador', 'Jefe Cuadrilla'),
            ('consulta', 'Camila', 'Consulta', 'Brigadista'),
        ]
        users = {}
        for username, first, last, role in accounts:
            group, _ = Group.objects.get_or_create(name=role)
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'first_name': first,
                    'last_name': last,
                    'email': f'{username}@bosque.local',
                    'is_staff': username == 'admin',
                    'is_superuser': username == 'admin',
                },
            )
            if created:
                user.set_password(passwords)
                user.save()
            profile, _ = Perfil.objects.get_or_create(
                usuario=user,
                defaults={'cargo': role, 'telefono': '+56 9 5555 0101'},
            )
            if profile.cargo != role:
                profile.cargo = role
                profile.save(update_fields=['cargo'])
            user.groups.add(group)
            users[username] = user

        values = [
            {
                'codigo': 'RM-001',
                'nombre': 'Reserva Quebrada de Macul',
                'region': 'Metropolitana de Santiago',
                'comuna': 'Peñalolén',
                'direccion': 'Acceso por Av. Diagonal Las Torres',
                'superficie_ha': 250,
                'latitud': -33.487,
                'longitud': -70.515,
                'estado': 'Activo',
            },
            {
                'codigo': 'OHI-002',
                'nombre': 'Predio Alto Cachapoal',
                'region': "Libertador General Bernardo O’Higgins",
                'comuna': 'Machalí',
                'direccion': 'Sector cordillerano',
                'superficie_ha': 840,
                'latitud': -34.17,
                'longitud': -70.55,
                'estado': 'En vigilancia',
            },
            {
                'codigo': 'MAU-003',
                'nombre': 'Bosque Río Claro',
                'region': 'Maule',
                'comuna': 'Molina',
                'direccion': 'Camino Parque Nacional Radal Siete Tazas',
                'superficie_ha': 520,
                'latitud': -35.45,
                'longitud': -70.97,
                'estado': 'Activo',
            },
        ]
        predios = {}
        for data in values:
            predio, _ = Predio.objects.update_or_create(
                codigo=data['codigo'],
                defaults={**data, 'creado_por': users['admin']},
            )
            predios[data['codigo']] = predio

        f, _ = FuenteAgua.objects.get_or_create(
            predio=predios['RM-001'],
            nombre='Estanque Norte',
            defaults={
                'tipo': 'Estanque',
                'capacidad_litros': 50000,
                'latitud': -33.4868,
                'longitud': -70.5147,
                'operativa': True,
            },
        )
        FuenteAgua.objects.get_or_create(
            predio=predios['MAU-003'],
            nombre='Río Claro',
            defaults={
                'tipo': 'Río',
                'latitud': -35.451,
                'longitud': -70.968,
                'operativa': True,
            },
        )

        brigade_data = [
            ('BR-01', 'Brigada Cordillera', 'RM-001', 'Disponible'),
            ('BR-02', 'Brigada Cachapoal', 'OHI-002', 'En terreno'),
            ('BR-03', 'Brigada Maule', 'MAU-003', 'Disponible'),
        ]
        brigades = {}
        for code, name, base_code, state in brigade_data:
            brigade, _ = Brigada.objects.update_or_create(
                codigo=code,
                defaults={
                    'nombre': name,
                    'base': predios[base_code],
                    'jefe': users['operador'],
                    'estado': state,
                    'telefono_radio': 'Canal 4',
                },
            )
            brigades[code] = brigade

        staff_data = [
            ('12345678-5', 'Martín', 'Rojas', 'Jefe Brigada', 'BR-01'),
            ('98765432-5', 'Valentina', 'Muñoz', 'Brigadista', 'BR-01'),
            ('11222333-9', 'Javier', 'Pérez', 'Conductor', 'BR-02'),
            ('15666777-3', 'Fernanda', 'Soto', 'Supervisor', 'BR-03'),
        ]
        for rut, first, last, position, brigade_code in staff_data:
            Personal.objects.update_or_create(
                rut=rut,
                defaults={
                    'nombres': first,
                    'apellidos': last,
                    'cargo': position,
                    'brigada': brigades[brigade_code],
                    'telefono': '+56 9 5555 0202',
                    'activo': True,
                },
            )

        now = timezone.now()
        Operativo.objects.get_or_create(
            nombre='Patrullaje preventivo Quebrada',
            defaults={
                'tipo': 'Patrullaje',
                'predio': predios['RM-001'],
                'brigada': brigades['BR-01'],
                'responsable': users['operador'],
                'estado': 'En proceso',
                'inicio': now - timedelta(hours=2),
                'detalle': 'Recorrido preventivo de puntos de acceso y fuentes de agua.',
            },
        )
        Operativo.objects.get_or_create(
            nombre='Inspección de estanques',
            defaults={
                'tipo': 'Abastecimiento',
                'predio': predios['MAU-003'],
                'brigada': brigades['BR-03'],
                'responsable': users['admin'],
                'estado': 'Completado',
                'inicio': now - timedelta(days=1),
                'fin': now - timedelta(days=1) + timedelta(hours=2),
                'detalle': 'Revisión de disponibilidad y accesibilidad de agua.',
            },
        )

        self.stdout.write(
            self.style.SUCCESS(
                'Datos de demostración listos. Cuentas: admin, operador y consulta. '
                'Clave común: BosqueDemo2026!'
            )
        )
