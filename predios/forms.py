import re

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError

from .models import (
    Brigada,
    FuenteAgua,
    Operativo,
    Perfil,
    Personal,
    Predio,
)

User = get_user_model()


class AccessibleModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            field.widget.attrs.setdefault('class', 'form-control')
            if name == 'cargo' and self.instance.pk:
                cargo_actual = getattr(self.instance, name, '')
                if cargo_actual and cargo_actual not in dict(field.choices):
                    field.choices = [
                        (cargo_actual, f'{cargo_actual} (actual)')
                    ] + list(field.choices)
            if isinstance(field.widget, (forms.Select, forms.SelectMultiple)):
                field.widget.attrs['class'] = 'form-select'
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs['class'] = 'form-check-input'
            field.widget.attrs['aria-describedby'] = (
                f'id_{name}_help id_{name}_error'
            )


class PredioForm(AccessibleModelForm):
    class Meta:
        model = Predio
        fields = [
            'nombre', 'codigo', 'region', 'comuna', 'direccion',
            'superficie_ha', 'latitud', 'longitud', 'estado', 'observaciones',
        ]
        widgets = {
            'observaciones': forms.Textarea(attrs={'rows': 3}),
            'superficie_ha': forms.NumberInput(
                attrs={'min': '0', 'step': '0.01'}
            ),
            'latitud': forms.NumberInput(attrs={'step': '0.000001'}),
            'longitud': forms.NumberInput(attrs={'step': '0.000001'}),
        }


class FuenteAguaForm(AccessibleModelForm):
    class Meta:
        model = FuenteAgua
        fields = [
            'nombre', 'predio', 'tipo', 'capacidad_litros', 'latitud',
            'longitud', 'operativa', 'notas',
        ]


class BrigadaForm(AccessibleModelForm):
    codigo = forms.CharField(
        label='Código',
        max_length=16,
        required=False,
        help_text=(
            'Escribe el código que quieres usar, por ejemplo CV-6. '
            'Si lo dejas vacío, se generará automáticamente.'
        ),
    )

    class Meta:
        model = Brigada
        fields = ['nombre', 'codigo', 'base', 'jefe', 'estado', 'telefono_radio']

    def clean_codigo(self):
        codigo = self.cleaned_data.get('codigo', '')
        codigo = re.sub(r'\s*-\s*', '-', codigo.strip()).upper()
        if not codigo:
            if self.instance.pk:
                raise ValidationError('Ingresa el código de la brigada.')
            nombre = self.cleaned_data.get('nombre')
            if not nombre:
                raise ValidationError(
                    'Ingresa el nombre para generar un código automáticamente.'
                )
            codigo = Brigada.generar_codigo(nombre)
        if not re.fullmatch(r'[A-Z0-9]+-[A-Z0-9]+', codigo):
            raise ValidationError(
                'Usa el formato LETRAS-NÚMERO, por ejemplo CV-6.'
            )
        brigadas = Brigada.objects.filter(codigo__iexact=codigo)
        if self.instance.pk:
            brigadas = brigadas.exclude(pk=self.instance.pk)
        if brigadas.exists():
            raise ValidationError('Ya existe una brigada con ese código.')
        return codigo


class PersonalForm(AccessibleModelForm):
    class Meta:
        model = Personal
        fields = [
            'nombres', 'apellidos', 'rut', 'cargo', 'brigada', 'telefono',
            'activo', 'usuario',
        ]


class OperativoForm(AccessibleModelForm):
    class Meta:
        model = Operativo
        fields = [
            'nombre', 'tipo', 'predio', 'brigada', 'responsable', 'estado',
            'inicio', 'fin', 'detalle',
        ]
        widgets = {
            'inicio': forms.DateTimeInput(
                format='%Y-%m-%dT%H:%M',
                attrs={'type': 'datetime-local'},
            ),
            'fin': forms.DateTimeInput(
                format='%Y-%m-%dT%H:%M',
                attrs={'type': 'datetime-local'},
            ),
            'detalle': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['inicio'].input_formats = ['%Y-%m-%dT%H:%M']
        self.fields['fin'].input_formats = ['%Y-%m-%dT%H:%M']


class PerfilUsuarioForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            field.widget.attrs.update(
                {
                    'class': 'form-control',
                    'aria-label': field.label,
                    'aria-describedby': f'id_{name}_help id_{name}_error',
                }
            )


class PerfilContactoForm(forms.ModelForm):
    class Meta:
        model = Perfil
        fields = ['telefono']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['telefono'].widget.attrs.update(
            {
                'class': 'form-control',
                'aria-label': self.fields['telefono'].label,
                'aria-describedby': 'id_telefono_help id_telefono_error',
            }
        )


class CargoPerfilForm(forms.ModelForm):
    class Meta:
        model = Perfil
        fields = ['cargo']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['cargo'].widget.attrs.update(
            {'class': 'form-select', 'aria-label': 'Cargo y permisos'}
        )


class CrearUsuarioForm(UserCreationForm):
    cargo = forms.ChoiceField(choices=Perfil.CARGOS, label='Cargo')

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'first_name', 'last_name', 'email')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['first_name'].required = True
        self.fields['last_name'].required = True
        self.fields['email'].required = True
        for name, field in self.fields.items():
            field.widget.attrs['class'] = (
                'form-select'
                if isinstance(field.widget, forms.Select)
                else 'form-control'
            )
            field.widget.attrs['aria-describedby'] = f'id_{name}_help id_{name}_error'
        self.fields['password1'].widget.attrs['autocomplete'] = 'new-password'
        self.fields['password2'].widget.attrs['autocomplete'] = 'new-password'
