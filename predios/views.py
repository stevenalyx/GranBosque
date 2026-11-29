import csv
import json
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.db.models import Q, Count
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import FormView
from .decorators import roles_permitidos
from .forms import PredioForm, FuenteAguaForm, BrigadaForm, PersonalForm, OperativoForm, PerfilUsuarioForm, PerfilContactoForm
from .models import Predio, FuenteAgua, Brigada, Personal, Operativo, Perfil, HistorialOperacion

ENTIDADES = {
    'predios': (Predio, PredioForm, 'Predios', ['nombre', 'codigo', 'comuna', 'region'], ['estado', 'region']),
    'fuentes': (FuenteAgua, FuenteAguaForm, 'Fuentes de agua', ['nombre', 'predio__nombre', 'tipo'], ['tipo', 'predio']),
    'brigadas': (Brigada, BrigadaForm, 'Brigadas', ['nombre', 'codigo', 'base__nombre'], ['estado', 'base']),
    'personal': (Personal, PersonalForm, 'Personal', ['nombres', 'apellidos', 'rut', 'cargo'], ['activo', 'brigada']),
    'operativos': (Operativo, OperativoForm, 'Operativos', ['nombre', 'predio__nombre', 'brigada__nombre', 'detalle'], ['estado', 'tipo']),
}


def registrar(request, accion, objeto, descripcion):
    HistorialOperacion.objects.create(usuario=request.user, accion=accion,
        entidad=objeto.__class__.__name__, registro_id=objeto.pk, descripcion=descripcion[:240])


class AccesoView(LoginView):
    template_name = 'predios/login.html'
    redirect_authenticated_user = True

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        for name, field in form.fields.items():
            field.widget.attrs.update({'class': 'form-control', 'aria-describedby': f'id_{name}_help id_{name}_error'})
        return form


class CambioClaveView(LoginRequiredMixin, PasswordChangeView):
    template_name = 'predios/form.html'
    success_url = reverse_lazy('predios:perfil')
    extra_context = {'titulo': 'Cambiar contraseña', 'entidad': 'predios'}

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        for name, field in form.fields.items():
            field.widget.attrs.update({'class': 'form-control', 'aria-describedby': f'id_{name}_help id_{name}_error'})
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
    estado_predios = list(Predio.objects.values('estado').annotate(total=Count('id')).order_by('estado'))
    perfil = getattr(request.user, 'perfil_bosque', None)
    context = {
        'total_predios': Predio.objects.count(), 'predios_activos': Predio.objects.filter(estado='Activo').count(),
        'brigadas_disponibles': Brigada.objects.filter(estado='Disponible').count(),
        'operativos_abiertos': Operativo.objects.filter(estado__in=['Pendiente', 'En proceso']).count(),
        'personal_activo': Personal.objects.filter(activo=True).count(),
        'actividad': HistorialOperacion.objects.select_related('usuario')[:8],
        'chart_labels': json.dumps([item['estado'] for item in estado_predios], ensure_ascii=False),
        'chart_data': json.dumps([item['total'] for item in estado_predios]), 'rol': perfil.rol if perfil else 'Consulta',
        'predios_mapa': Predio.objects.filter(estado='Activo', latitud__isnull=False, longitud__isnull=False),
    }
    return render(request, 'predios/dashboard.html', context)


@login_required
@roles_permitidos('Administrador', 'Operador', 'Consulta')
def entidad_lista(request, entidad):
    if entidad not in ENTIDADES:
        return redirect('predios:dashboard')
    model, form_class, titulo, search_fields, filter_fields = ENTIDADES[entidad]
    queryset = model.objects.all()
    if hasattr(model, 'select_related'):
        relations = {'fuentes': ['predio'], 'brigadas': ['base', 'jefe'], 'personal': ['brigada'], 'operativos': ['predio', 'brigada', 'responsable']}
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
            queryset = queryset.filter(**{field: value})
    ordering = request.GET.get('orden', '')
    allowed_ordering = [f.name for f in model._meta.fields if f.name not in ('observaciones', 'detalle', 'notas')]
    if ordering.lstrip('-') in allowed_ordering:
        queryset = queryset.order_by(ordering)
    from django.core.paginator import Paginator
    page = Paginator(queryset, 15).get_page(request.GET.get('page'))
    query_params = request.GET.copy()
    query_params.pop('page', None)
    choices = {field: model._meta.get_field(field).choices for field in filter_fields if model._meta.get_field(field).choices}
    if entidad in ('fuentes', 'brigadas'):
        choices['predio' if entidad == 'fuentes' else 'base'] = [(str(p.pk), p.nombre) for p in Predio.objects.order_by('nombre')]
    if entidad == 'personal':
        choices['brigada'] = [(str(b.pk), b.nombre) for b in Brigada.objects.order_by('nombre')]
    return render(request, 'predios/lista.html', {'page_obj': page, 'titulo': titulo, 'entidad': entidad,
        'filter_fields': filter_fields, 'choices': choices, 'q': q, 'ordering': ordering, 'query_string': query_params.urlencode()})


@login_required
@roles_permitidos('Administrador', 'Operador', 'Consulta')
def entidad_detalle(request, entidad, pk):
    if entidad not in ENTIDADES:
        return redirect('predios:dashboard')
    model = ENTIDADES[entidad][0]
    obj = get_object_or_404(model, pk=pk)
    return render(request, 'predios/detalle.html', {'obj': obj, 'entidad': entidad, 'titulo': ENTIDADES[entidad][2]})


@login_required
@roles_permitidos('Administrador', 'Operador')
def entidad_crear(request, entidad):
    if entidad not in ENTIDADES:
        return redirect('predios:dashboard')
    model, form_class, titulo = ENTIDADES[entidad][:3]
    form = form_class(request.POST or None)
    if form.is_valid():
        obj = form.save(commit=False)
        if entidad == 'predios':
            obj.creado_por = request.user
        if entidad == 'operativos':
            obj.responsable = form.cleaned_data['responsable'] or request.user
        obj.save()
        registrar(request, 'Creación', obj, f'Creó {obj}')
        messages.success(request, f'{titulo[:-1] if titulo.endswith("s") else titulo} creado correctamente.')
        return redirect('predios:detalle', entidad=entidad, pk=obj.pk)
    return render(request, 'predios/form.html', {'form': form, 'titulo': f'Crear {titulo[:-1] if titulo.endswith("s") else titulo}', 'entidad': entidad})


@login_required
@roles_permitidos('Administrador', 'Operador')
def entidad_editar(request, entidad, pk):
    if entidad not in ENTIDADES:
        return redirect('predios:dashboard')
    model, form_class, titulo = ENTIDADES[entidad][:3]
    obj = get_object_or_404(model, pk=pk)
    if entidad == 'operativos' and obj.estado in ('Completado', 'Cancelado') and not request.user.is_superuser:
        messages.error(request, 'Los operativos cerrados no se pueden editar.')
        return redirect('predios:detalle', entidad=entidad, pk=pk)
    form = form_class(request.POST or None, instance=obj)
    if form.is_valid():
        updated = form.save()
        registrar(request, 'Edición', updated, f'Editó {updated}')
        messages.success(request, 'Cambios guardados correctamente.')
        return redirect('predios:detalle', entidad=entidad, pk=pk)
    return render(request, 'predios/form.html', {'form': form, 'titulo': f'Editar: {obj}', 'entidad': entidad, 'obj': obj})


@login_required
@roles_permitidos('Administrador')
@require_POST
def entidad_eliminar(request, entidad, pk):
    if entidad not in ENTIDADES:
        return redirect('predios:dashboard')
    obj = get_object_or_404(ENTIDADES[entidad][0], pk=pk)
    label = str(obj)
    record_id = obj.pk
    try:
        obj.delete()
        HistorialOperacion.objects.create(usuario=request.user, accion='Eliminación', entidad=obj.__class__.__name__, registro_id=record_id, descripcion=f'Eliminó {label}')
        messages.success(request, 'Registro eliminado correctamente.')
    except Exception:
        messages.error(request, 'No se puede eliminar: existen registros relacionados que lo requieren.')
    return redirect('predios:lista', entidad=entidad)


@login_required
@roles_permitidos('Administrador', 'Operador')
@require_POST
def cambiar_estado_operativo(request, pk):
    is_async = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    obj = get_object_or_404(Operativo, pk=pk)
    nuevo = request.POST.get('estado')
    transiciones = {'Pendiente': {'En proceso', 'Cancelado'}, 'En proceso': {'Completado', 'Cancelado'}}
    if nuevo not in transiciones.get(obj.estado, set()):
        if is_async:
            return JsonResponse({'ok': False, 'message': 'La transición de estado solicitada no está permitida.'}, status=400)
        messages.error(request, 'La transición de estado solicitada no está permitida.')
    else:
        anterior = obj.estado
        obj.estado = nuevo
        if nuevo in ('Completado', 'Cancelado'):
            from django.utils import timezone
            obj.fin = timezone.now()
        try:
            obj.full_clean()
            obj.save()
            registrar(request, 'Cambio de estado', obj, f'{obj.nombre}: {anterior} → {nuevo}')
            if is_async:
                return JsonResponse({'ok': True, 'message': f'Operativo actualizado a {nuevo}.', 'estado': nuevo})
            messages.success(request, f'Operativo actualizado a {nuevo}.')
        except Exception as exc:
            if is_async:
                return JsonResponse({'ok': False, 'message': str(exc)}, status=400)
            messages.error(request, str(exc))
    return redirect('predios:detalle', entidad='operativos', pk=pk)


@login_required
def perfil(request):
    contacto, _ = Perfil.objects.get_or_create(usuario=request.user)
    user_form = PerfilUsuarioForm(request.POST or None, instance=request.user)
    profile_form = PerfilContactoForm(request.POST or None, instance=contacto)
    if request.method == 'POST' and user_form.is_valid() and profile_form.is_valid():
        user_form.save(); profile_form.save()
        messages.success(request, 'Perfil actualizado.')
        return redirect('predios:perfil')
    return render(request, 'predios/perfil.html', {'user_form': user_form, 'profile_form': profile_form, 'perfil': contacto})


def filtrar_reporte(request):
    qs = Operativo.objects.select_related('predio', 'brigada', 'responsable')
    q = request.GET.get('q', '').strip()
    estado = request.GET.get('estado', '').strip()
    tipo = request.GET.get('tipo', '').strip()
    predio = request.GET.get('predio', '').strip()
    if q:
        qs = qs.filter(Q(nombre__icontains=q) | Q(predio__nombre__icontains=q) | Q(brigada__nombre__icontains=q))
    if estado:
        qs = qs.filter(estado=estado)
    if tipo:
        qs = qs.filter(tipo=tipo)
    if predio:
        qs = qs.filter(predio_id=predio)
    return qs, {'q': q, 'estado': estado, 'tipo': tipo, 'predio': predio}


@login_required
@roles_permitidos('Administrador', 'Operador', 'Consulta')
def reportes(request):
    qs, filtros = filtrar_reporte(request)
    if request.GET.get('export') == 'csv':
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="reporte_operativos.csv"'
        response.write('\ufeff')
        writer = csv.writer(response)
        writer.writerow(['Operativo', 'Tipo', 'Predio', 'Brigada', 'Estado', 'Inicio', 'Término', 'Responsable'])
        def safe_cell(value):
            text = str(value or '')
            if text.lstrip().startswith(('=', '+', '-', '@', '\t', '\r')):
                return "'" + text
            return text
        for item in qs:
            writer.writerow([safe_cell(item.nombre), safe_cell(item.get_tipo_display()), safe_cell(item.predio.nombre), safe_cell(item.brigada.nombre), safe_cell(item.estado), safe_cell(item.inicio), safe_cell(item.fin), safe_cell(item.responsable.get_full_name() or item.responsable.username)])
        return response
    from django.core.paginator import Paginator
    page = Paginator(qs, 20).get_page(request.GET.get('page'))
    return render(request, 'predios/reportes.html', {'page_obj': page, 'filtros': filtros,
        'estados': Operativo.ESTADOS, 'tipos': Operativo.TIPOS, 'predios': Predio.objects.order_by('nombre')})


@login_required
@roles_permitidos('Administrador')
def historial(request):
    qs = HistorialOperacion.objects.select_related('usuario')
    q = request.GET.get('q', '').strip()
    if q:
        qs = qs.filter(Q(descripcion__icontains=q) | Q(usuario__username__icontains=q) | Q(entidad__icontains=q))
    from django.core.paginator import Paginator
    return render(request, 'predios/historial.html', {'page_obj': Paginator(qs, 25).get_page(request.GET.get('page')), 'q': q})
