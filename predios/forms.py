from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserChangeForm
from .models import Predio, FuenteAgua, Brigada, Personal, Operativo, Perfil

User = get_user_model()


class AccessibleModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            field.widget.attrs.setdefault('class', 'form-control')
            if isinstance(field.widget, (forms.Select, forms.SelectMultiple)):
                field.widget.attrs['class'] = 'form-select'
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs['class'] = 'form-check-input'
            field.widget.attrs['aria-describedby'] = f'id_{name}_help id_{name}_error'


class PredioForm(AccessibleModelForm):
    class Meta:
        model = Predio
        fields = ['nombre', 'codigo', 'region', 'comuna', 'direccion', 'superficie_ha', 'latitud', 'longitud', 'estado', 'observaciones']
        widgets = {'observaciones': forms.Textarea(attrs={'rows': 3}), 'superficie_ha': forms.NumberInput(attrs={'min': '0', 'step': '0.01'}), 'latitud': forms.NumberInput(attrs={'step': '0.000001'}), 'longitud': forms.NumberInput(attrs={'step': '0.000001'})}


class FuenteAguaForm(AccessibleModelForm):
    class Meta:
        model = FuenteAgua
        fields = ['nombre', 'predio', 'tipo', 'capacidad_litros', 'latitud', 'longitud', 'operativa', 'notas']


class BrigadaForm(AccessibleModelForm):
    class Meta:
        model = Brigada
        fields = ['nombre', 'codigo', 'base', 'jefe', 'estado', 'telefono_radio']


class PersonalForm(AccessibleModelForm):
    class Meta:
        model = Personal
        fields = ['nombres', 'apellidos', 'rut', 'cargo', 'brigada', 'telefono', 'activo', 'usuario']


class OperativoForm(AccessibleModelForm):
    responsable = forms.ModelChoiceField(queryset=User.objects.all(), required=False, label='Responsable')
    class Meta:
        model = Operativo
        fields = ['nombre', 'tipo', 'predio', 'brigada', 'responsable', 'estado', 'inicio', 'fin', 'detalle']
        widgets = {'inicio': forms.DateTimeInput(format='%Y-%m-%dT%H:%M', attrs={'type': 'datetime-local'}), 'fin': forms.DateTimeInput(format='%Y-%m-%dT%H:%M', attrs={'type': 'datetime-local'}), 'detalle': forms.Textarea(attrs={'rows': 3})}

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
            field.widget.attrs.update({'class': 'form-control', 'aria-label': field.label, 'aria-describedby': f'id_{name}_help id_{name}_error'})


class PerfilContactoForm(forms.ModelForm):
    class Meta:
        model = Perfil
        fields = ['telefono']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['telefono'].widget.attrs.update({'class': 'form-control', 'aria-label': self.fields['telefono'].label, 'aria-describedby': 'id_telefono_help id_telefono_error'})
