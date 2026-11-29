from django.db import migrations, models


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


def migrar_roles_a_cargos(apps, schema_editor):
    Perfil = apps.get_model('predios', 'Perfil')
    equivalencias = {
        'Administrador': 'Administrador Patrimonio',
        'Operador': 'Jefe Cuadrilla',
        'Consulta': 'Brigadista',
    }
    for anterior, nuevo in equivalencias.items():
        Perfil.objects.filter(cargo=anterior).update(cargo=nuevo)


def revertir_cargos_a_roles(apps, schema_editor):
    Perfil = apps.get_model('predios', 'Perfil')
    equivalencias = {
        'Administrador Patrimonio': 'Administrador',
        'Jefe Cuadrilla': 'Operador',
        'Brigadista': 'Consulta',
    }
    for anterior, nuevo in equivalencias.items():
        Perfil.objects.filter(cargo=anterior).update(cargo=nuevo)


class Migration(migrations.Migration):
    dependencies = [
        ('predios', '0001_initial'),
    ]

    operations = [
        migrations.RenameField(
            model_name='perfil',
            old_name='rol',
            new_name='cargo',
        ),
        migrations.AlterField(
            model_name='perfil',
            name='cargo',
            field=models.CharField(
                choices=CARGOS,
                default='Brigadista',
                max_length=32,
            ),
        ),
        migrations.RunPython(
            migrar_roles_a_cargos,
            revertir_cargos_a_roles,
        ),
        migrations.AlterField(
            model_name='personal',
            name='cargo',
            field=models.CharField(
                choices=CARGOS,
                max_length=80,
            ),
        ),
    ]
