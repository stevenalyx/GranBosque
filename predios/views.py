import csv
import json

from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.db.models.deletion import ProtectedError, RestrictedError
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import FormView

from .decorators import (
    ACCESO_TOTAL,
    cargo_de,
    puede_crear_entidad,
    roles_permitidos,
    tiene_acceso_total,
)
from .forms import (
    BrigadaForm,
    CargoPerfilForm,
    CrearUsuarioForm,
    FuenteAguaForm,
    OperativoForm,
    PerfilContactoForm,
    PerfilUsuarioForm,
    PersonalForm,
    PredioForm,
)
from .models import (
    Brigada,
    FuenteAgua,
    HistorialOperacion,
    Operativo,
    Perfil,
    Personal,
    Predio,
)

ENTIDADES = {
    'predios': (
        Predio,
        PredioForm,
        'Predios',
        ['nombre', 'codigo', 'comuna', 'region'],
        ['estado', 'region'],
    ),
    'fuentes': (
        FuenteAgua,
        FuenteAguaForm,
        'Fuentes de agua',
        ['nombre', 'predio__nombre', 'tipo'],
        ['tipo', 'predio'],
    ),
    'brigadas': (
        Brigada,
        BrigadaForm,
        'Brigadas',
        ['nombre', 'codigo', 'base__nombre'],
        ['estado', 'base'],
    ),
    'personal': (
        Personal,
        PersonalForm,
        'Personal',
        ['nombres', 'apellidos', 'rut', 'cargo'],
        ['activo', 'brigada', 'predio'],
    ),
    'operativos': (
        Operativo,
        OperativoForm,
        'Operativos',
        ['nombre', 'predio__nombre', 'brigada__nombre', 'detalle'],
        ['estado', 'tipo'],
    ),
}


def registrar(request, accion, objeto, descripcion):
    HistorialOperacion.objects.create(
        usuario=request.user,
        accion=accion,
        entidad=objeto.__class__.__name__,
        registro_id=objeto.pk,
        descripcion=descripcion[:240],
    )


def asignar_errores_guardado(form, error):
    if isinstance(error, ValidationError) and hasattr(error, 'message_dict'):
        for campo, errores in error.message_dict.items():
            destino = campo if campo in form.fields else None
            for mensaje in errores:
                form.add_error(destino, mensaje)
        return
    form.add_error(
        None,
        'No se pudo guardar el registro. Revisa que los datos no estén duplicados '
        'y vuelve a intentarlo.',
    )


def campos_detalle(obj):
    resultado = []
    enlaces = {
        Predio: 'predios',
        FuenteAgua: 'fuentes',
        Brigada: 'brigadas',
        Personal: 'personal',
        Operativo: 'operativos',
    }
    for field in obj._meta.fields:
        if field.name in ('id', 'creado_por'):
            continue
        if field.choices:
            value = getattr(obj, f'get_{field.name}_display')()
        else:
            value = getattr(obj, field.name)
        related_entity = enlaces.get(type(value))
        related_pk = getattr(value, 'pk', None) if related_entity else None
        if isinstance(value, bool):
            value = 'Sí' if value else 'No'
        elif value is None or value == '':
            value = '—'
        resultado.append(
            (
                field.verbose_name.capitalize(),
                value,
                field.name,
                related_entity,
                related_pk,
            )
        )
    return resultado


class AccesoView(LoginView):
    template_name = 'predios/login.html'
    redirect_authenticated_user = True

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        for name, field in form.fields.items():
            field.widget.attrs.update(
                {
                    'class': 'form-control',
                    'aria-describedby': f'id_{name}_help id_{name}_error',
                }
            )
        return form


class CambioClaveView(LoginRequiredMixin, PasswordChangeView):
    template_name = 'predios/form.html'
    success_url = reverse_lazy('predios:perfil')
    extra_context = {'titulo': 'Cambiar contraseña', 'entidad': 'predios'}

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        for name, field in form.fields.items():
            field.widget.attrs.update(
                {
                    'class': 'form-control',
                    'aria-describedby': f'id_{name}_help id_{name}_error',
                }
            )
        return form

    def form_valid(self, form):
        messages.success(self.request, 'Contraseña actualizada correctamente.')
        return super().form_valid(form)


@require_POST
def cerrar_sesion(request):
    logout(request)
    return redirect('predios:login')


@login_required
def dashboard(request):
    estado_predios = list(
        Predio.objects.values('estado').annotate(total=Count('id')).order_by('estado')
    )
    predios_mapa = list(
        Predio.objects.filter(
            estado='Activo',
            latitud__isnull=False,
            longitud__isnull=False,
        )
    )
    perfil = getattr(request.user, 'perfil_bosque', None)
    context = {
        'total_predios': Predio.objects.count(),
        'predios_activos': Predio.objects.filter(estado='Activo').count(),
        'brigadas_disponibles': Brigada.objects.filter(estado='Disponible').count(),
        'operativos_abiertos': Operativo.objects.filter(
            estado__in=['Pendiente', 'En proceso']
        ).count(),
        'personal_activo': Personal.objects.filter(activo=True).count(),
        'actividad': HistorialOperacion.objects.select_related('usuario')[:8],
        'chart_labels': json.dumps(
            [item['estado'] for item in estado_predios], ensure_ascii=False
        ),
        'chart_data': json.dumps([item['total'] for item in estado_predios]),
        'rol': cargo_de(request.user) or 'Brigadista',
        'puede_gestionar': tiene_acceso_total(request.user),
        'predios_mapa': predios_mapa,
        'map_markers': json.dumps(
            [
                [float(p.latitud), float(p.longitud), p.nombre]
                for p in predios_mapa
            ],
            ensure_ascii=False,
        ),
    }
    return render(request, 'predios/dashboard.html', context)


@login_required
@roles_permitidos(*[cargo for cargo, _ in Perfil.CARGOS])
def entidad_lista(request, entidad):
    if entidad not in ENTIDADES:
        return redirect('predios:dashboard')
    model, form_class, titulo, search_fields, filter_fields = ENTIDADES[entidad]
    queryset = model.objects.all()
    if hasattr(model, 'select_related'):
        relations = {
            'fuentes': ['predio'],
            'brigadas': ['base', 'jefe'],
            'personal': ['brigada'],
            'operativos': ['predio', 'brigada', 'responsable'],
        }
        if entidad in relations:
            queryset = queryset.select_related(*relations[entidad])
    q = request.GET.get('q', '').strip()
    if q:
        query = Q()
        for field in search_fields:
            query |= Q(**{f'{field}__icontains': q})
        queryset = queryset.filter(query)
    for field in filter_fields:
        value = request.GET.get(field, '').strip()
        if value:
            if entidad == 'personal' and field == 'predio':
                queryset = queryset.filter(brigada__base_id=value)
            else:
                queryset = queryset.filter(**{field: value})
    ordering = request.GET.get('orden', '')
    allowed_ordering = [
        f.name
        for f in model._meta.fields
        if f.name not in ('observaciones', 'detalle', 'notas')
    ]
    if ordering.lstrip('-') in allowed_ordering:
        queryset = queryset.order_by(ordering)
    page = Paginator(queryset, 15).get_page(request.GET.get('page'))
    query_params = request.GET.copy()
    query_params.pop('page', None)
    choices = {}
    for field in filter_fields:
        if entidad == 'personal' and field == 'predio':
            continue
        field_choices = model._meta.get_field(field).choices
        if field_choices:
            choices[field] = field_choices
    if entidad in ('fuentes', 'brigadas'):
        choices['predio' if entidad == 'fuentes' else 'base'] = [
            (str(p.pk), p.nombre)
            for p in Predio.objects.order_by('nombre')
        ]
    if entidad == 'personal':
        choices['brigada'] = [
            (str(b.pk), b.nombre)
            for b in Brigada.objects.order_by('nombre')
        ]
        choices['predio'] = [
            (str(p.pk), p.nombre)
            for p in Predio.objects.order_by('nombre')
        ]
    return render(
        request,
        'predios/lista.html',
        {
            'page_obj': page,
            'titulo': titulo,
            'entidad': entidad,
            'puede_crear_registro': puede_crear_entidad(request.user, entidad),
            'puede_editar': tiene_acceso_total(request.user),
            'filter_fields': filter_fields,
            'choices': choices,
            'q': q,
            'ordering': ordering,
            'query_string': query_params.urlencode(),
        },
    )


@login_required
@roles_permitidos(*[cargo for cargo, _ in Perfil.CARGOS])
def entidad_detalle(request, entidad, pk):
    if entidad not in ENTIDADES:
        return redirect('predios:dashboard')
    model = ENTIDADES[entidad][0]
    obj = get_object_or_404(model, pk=pk)
    relacionados = []
    if entidad == 'predios':
        relacionados = [
            {'titulo': 'Brigadas asignadas', 'entidad': 'brigadas', 'objetos': obj.brigadas.all()},
            {'titulo': 'Fuentes de agua', 'entidad': 'fuentes', 'objetos': obj.fuentes.all()},
        ]
    elif entidad == 'brigadas':
        relacionados = [
            {
                'titulo': 'Personal de la brigada',
                'entidad': 'personal',
                'objetos': obj.integrantes.all(),
            },
            {
                'titulo': 'Operativos de la brigada',
                'entidad': 'operativos',
                'objetos': obj.operativos.all(),
            },
        ]
    return render(request, 'predios/detalle.html', {
        'obj': obj,
        'entidad': entidad,
        'titulo': ENTIDADES[entidad][2],
        'detail_fields': campos_detalle(obj),
        'related_sections': relacionados,
        'puede_editar': tiene_acceso_total(request.user),
    })


@login_required
def entidad_crear(request, entidad):
    if entidad not in ENTIDADES:
        return redirect('predios:dashboard')
    if not puede_crear_entidad(request.user, entidad):
        messages.error(request, 'Tu cargo no tiene permiso para crear este tipo de registro.')
        return redirect('predios:lista', entidad=entidad)
    model, form_class, titulo = ENTIDADES[entidad][:3]
    initial = {'responsable': request.user} if entidad == 'operativos' else None
    form = form_class(request.POST if request.method == 'POST' else None, initial=initial)
    if request.method == 'POST' and form.is_valid():
        try:
            with transaction.atomic():
                obj = form.save(commit=False)
                if entidad == 'predios':
                    obj.creado_por = request.user
                elif entidad == 'brigadas':
                    if not obj.codigo:
                        obj.codigo = Brigada.generar_codigo(obj.nombre)
                elif entidad == 'operativos' and not obj.responsable_id:
                    obj.responsable = request.user
                obj.full_clean()
                obj.save()
                registrar(request, 'Creación', obj, f'Creó {obj}')
        except (ValidationError, IntegrityError) as exc:
            asignar_errores_guardado(form, exc)
        else:
            messages.success(
                request,
                f'{titulo[:-1] if titulo.endswith("s") else titulo} '
                'creado correctamente.',
            )
            return redirect('predios:detalle', entidad=entidad, pk=obj.pk)
    return render(
        request,
        'predios/form.html',
        {
            'form': form,
            'titulo': f'Crear {titulo[:-1] if titulo.endswith("s") else titulo}',
            'entidad': entidad,
        },
    )


@login_required
@roles_permitidos(*ACCESO_TOTAL)
def entidad_editar(request, entidad, pk):
    if entidad not in ENTIDADES:
        return redirect('predios:dashboard')
    model, form_class, titulo = ENTIDADES[entidad][:3]
    obj = get_object_or_404(model, pk=pk)
    if (
        entidad == 'operativos'
        and obj.estado in ('Completado', 'Cancelado')
        and not request.user.is_superuser
    ):
        messages.error(request, 'Los operativos cerrados no se pueden editar.')
        return redirect('predios:detalle', entidad=entidad, pk=pk)
    form = form_class(request.POST if request.method == 'POST' else None, instance=obj)
    if request.method == 'POST' and form.is_valid():
        try:
            with transaction.atomic():
                updated = form.save(commit=False)
                updated.full_clean()
                updated.save()
                form.save_m2m()
                registrar(request, 'Edición', updated, f'Editó {updated}')
        except (ValidationError, IntegrityError) as exc:
            asignar_errores_guardado(form, exc)
        else:
            messages.success(request, 'Cambios guardados correctamente.')
            return redirect('predios:detalle', entidad=entidad, pk=pk)
    return render(
        request,
        'predios/form.html',
        {'form': form, 'titulo': f'Editar: {obj}', 'entidad': entidad, 'obj': obj},
    )


@login_required
@roles_permitidos(*ACCESO_TOTAL)
@require_POST
def entidad_eliminar(request, entidad, pk):
    if entidad not in ENTIDADES:
        return redirect('predios:dashboard')
    obj = get_object_or_404(ENTIDADES[entidad][0], pk=pk)
    label = str(obj)
    record_id = obj.pk
    try:
        with transaction.atomic():
            obj.delete()
            HistorialOperacion.objects.create(
                usuario=request.user,
                accion='Eliminación',
                entidad=obj.__class__.__name__,
                registro_id=record_id,
                descripcion=f'Eliminó {label}',
            )
        messages.success(request, 'Registro eliminado correctamente.')
    except (ProtectedError, RestrictedError, IntegrityError):
        messages.error(
            request,
            'No se puede eliminar: existen registros relacionados que lo requieren.',
        )
    return redirect('predios:lista', entidad=entidad)


@login_required
@roles_permitidos(*ACCESO_TOTAL)
@require_POST
def cambiar_estado_operativo(request, pk):
    is_async = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    obj = get_object_or_404(Operativo, pk=pk)
    nuevo = request.POST.get('estado')
    transiciones = {
        'Pendiente': {'En proceso', 'Cancelado'},
        'En proceso': {'Completado', 'Cancelado'},
    }
    if nuevo not in transiciones.get(obj.estado, set()):
        if is_async:
            return JsonResponse(
                {
                    'ok': False,
                    'message': 'La transición de estado solicitada no está permitida.',
                },
                status=400,
            )
        messages.error(request, 'La transición de estado solicitada no está permitida.')
    else:
        anterior = obj.estado
        obj.estado = nuevo
        if nuevo in ('Completado', 'Cancelado'):
            obj.fin = timezone.now()
        try:
            with transaction.atomic():
                obj.full_clean()
                obj.save()
            registrar(
                request,
                'Cambio de estado',
                obj,
                f'{obj.nombre}: {anterior} → {nuevo}',
            )
            if is_async:
                return JsonResponse(
                    {
                        'ok': True,
                        'message': f'Operativo actualizado a {nuevo}.',
                        'estado': nuevo,
                    }
                )
            messages.success(request, f'Operativo actualizado a {nuevo}.')
        except (ValidationError, IntegrityError):
            error_message = 'No se pudo actualizar el estado. Revisa los datos del operativo.'
            if is_async:
                return JsonResponse({'ok': False, 'message': error_message}, status=400)
            messages.error(request, error_message)
    return redirect('predios:detalle', entidad='operativos', pk=pk)


@login_required
def perfil(request):
    default_cargo = 'Administrador Patrimonio' if request.user.is_superuser else 'Brigadista'
    contacto, _ = Perfil.objects.get_or_create(
        usuario=request.user,
        defaults={'cargo': default_cargo},
    )
    data = request.POST if request.method == 'POST' else None
    user_form = PerfilUsuarioForm(data, instance=request.user)
    profile_form = PerfilContactoForm(data, instance=contacto)
    if request.method == 'POST' and user_form.is_valid() and profile_form.is_valid():
        with transaction.atomic():
            user_form.save()
            profile_form.save()
        messages.success(request, 'Perfil actualizado.')
        return redirect('predios:perfil')
    return render(
        request,
        'predios/perfil.html',
        {
            'user_form': user_form,
            'profile_form': profile_form,
            'perfil': contacto,
        },
    )


@login_required
@roles_permitidos(*ACCESO_TOTAL)
def gestion_cargos(request):
    perfiles = Perfil.objects.select_related('usuario').order_by(
        'usuario__last_name',
        'usuario__first_name',
        'usuario__username',
    )
    if request.method == 'POST':
        if request.POST.get('action') == 'create_user':
            crear_form = CrearUsuarioForm(request.POST)
            if crear_form.is_valid():
                with transaction.atomic():
                    usuario = crear_form.save()
                    perfil_nuevo = Perfil.objects.create(
                        usuario=usuario,
                        cargo=crear_form.cleaned_data['cargo'],
                    )
                    registrar(
                        request,
                        'Creación de usuario',
                        perfil_nuevo,
                        f'Creó la cuenta {usuario.username} con cargo '
                        f'{perfil_nuevo.cargo}',
                    )
                messages.success(request, f'Usuario {usuario.username} creado y cargo asignado.')
                return redirect('predios:gestion_cargos')
            return render(request, 'predios/cargos.html', {
                'perfiles': perfiles,
                'cargo_choices': Perfil.CARGOS,
                'crear_usuario_form': crear_form,
            })
        perfil = get_object_or_404(Perfil, pk=request.POST.get('perfil_id'))
        form = CargoPerfilForm(request.POST, instance=perfil)
        if form.is_valid():
            with transaction.atomic():
                actualizado = form.save()
                registrar(
                    request,
                    'Cambio de cargo',
                    actualizado,
                    f'Asignó {actualizado.cargo} a {actualizado.usuario.username}',
                )
            messages.success(
                request,
                'Cargo actualizado para '
                f'{perfil.usuario.get_full_name() or perfil.usuario.username}.',
            )
        else:
            messages.error(request, 'No se pudo actualizar el cargo seleccionado.')
        return redirect('predios:gestion_cargos')
    return render(request, 'predios/cargos.html', {
        'perfiles': perfiles,
        'cargo_choices': Perfil.CARGOS,
        'crear_usuario_form': CrearUsuarioForm(),
    })


def filtrar_reporte(request):
    qs = Operativo.objects.select_related('predio', 'brigada', 'responsable')
    q = request.GET.get('q', '').strip()
    estado = request.GET.get('estado', '').strip()
    tipo = request.GET.get('tipo', '').strip()
    predio = request.GET.get('predio', '').strip()
    if q:
        qs = qs.filter(
            Q(nombre__icontains=q)
            | Q(predio__nombre__icontains=q)
            | Q(brigada__nombre__icontains=q)
        )
    if estado:
        qs = qs.filter(estado=estado)
    if tipo:
        qs = qs.filter(tipo=tipo)
    if predio:
        qs = qs.filter(predio_id=predio)
    return qs, {'q': q, 'estado': estado, 'tipo': tipo, 'predio': predio}


@login_required
@roles_permitidos(*[cargo for cargo, _ in Perfil.CARGOS])
def reportes(request):
    qs, filtros = filtrar_reporte(request)
    if request.GET.get('export') == 'csv':
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="reporte_operativos.csv"'
        response.write('\ufeff')
        writer = csv.writer(response)
        writer.writerow(
            [
                'Operativo', 'Tipo', 'Predio', 'Brigada', 'Estado', 'Inicio',
                'Término', 'Responsable',
            ]
        )
        def safe_cell(value):
            text = str(value or '')
            if text.lstrip().startswith(('=', '+', '-', '@', '\t', '\r')):
                return "'" + text
            return text
        for item in qs:
            writer.writerow(
                [
                    safe_cell(item.nombre),
                    safe_cell(item.get_tipo_display()),
                    safe_cell(item.predio.nombre),
                    safe_cell(item.brigada.nombre),
                    safe_cell(item.estado),
                    safe_cell(item.inicio),
                    safe_cell(item.fin),
                    safe_cell(
                        item.responsable.get_full_name()
                        or item.responsable.username
                    ),
                ]
            )
        return response
    page = Paginator(qs, 20).get_page(request.GET.get('page'))
    return render(
        request,
        'predios/reportes.html',
        {
            'page_obj': page,
            'filtros': filtros,
            'estados': Operativo.ESTADOS,
            'tipos': Operativo.TIPOS,
            'predios': Predio.objects.order_by('nombre'),
        },
    )


@login_required
@roles_permitidos(*ACCESO_TOTAL)
def historial(request):
    qs = HistorialOperacion.objects.select_related('usuario')
    q = request.GET.get('q', '').strip()
    if q:
        qs = qs.filter(
            Q(descripcion__icontains=q)
            | Q(usuario__username__icontains=q)
            | Q(entidad__icontains=q)
        )
    return render(
        request,
        'predios/historial.html',
        {'page_obj': Paginator(qs, 15).get_page(request.GET.get('page')), 'q': q},
    )
