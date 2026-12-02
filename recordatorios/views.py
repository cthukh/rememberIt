from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.http import JsonResponse
from django.utils.dateparse import parse_datetime
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from django.contrib import messages


from residentes.models import Residente
from funcionarios.models import Funcionario

from .forms import CrearRecordatorioForm

from .models import FechaRecordatorio, Recordatorio

from .utils import sincronizar_fechas, rellenar_indefinidos

# Para mandar correos
from django.core.mail import send_mail


@login_required
def crear_recordatorio(request, uuid):
    residente = get_object_or_404(Residente, uuid=uuid)
    if request.method == 'POST':
        form = CrearRecordatorioForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                recordatorio = form.save(commit=False)
                recordatorio.residente = residente
                recordatorio.save()
                sincronizar_fechas(recordatorio)
            messages.success(request, "Recordatorio creado.")
            return redirect('residentes:detalle_residente', uuid=residente.uuid)
    else:
        form = CrearRecordatorioForm()

    return render(request, 'crear_recordatorio.html', {'form': form, 'residente': residente})


@login_required
@require_POST
def marcar_cumplido(request, fecha_id):
    fecha = get_object_or_404(
        FechaRecordatorio,
        id=fecha_id,
        recordatorio__residente__funcionario=request.user,
    )

    if not fecha.cumplido:
        fecha.cumplido = True
        fecha.save(update_fields=["cumplido"])
        messages.success(
            request,
            f"{fecha.recordatorio.nombre} de las {timezone.localtime(fecha.fecha_hora):%H:%M} marcado como realizado."
        )

    return redirect("funcionarios:funcionario")


@login_required
def modi_recordatorio(request, uuid):
    recordatorio = get_object_or_404(
        Recordatorio,
        uuid=uuid,
        residente__funcionario=request.user, 
    )

    if request.method == 'POST':
        form = CrearRecordatorioForm(request.POST, instance=recordatorio)
        if form.is_valid():
            with transaction.atomic():
                recordatorio = form.save()

                campos_horario = {'frecuencia', 'indefinido', 'fecha_inicio', 'fecha_fin'}
                if campos_horario & set(form.changed_data):
                    ahora = timezone.now()

                    recordatorio.fechas.filter(cumplido=False, fecha_hora__gte=ahora).delete()

                    sincronizar_fechas(recordatorio, desde=ahora)

            messages.success(request, "Recordatorio actualizado.")
            return redirect("funcionarios:funcionario")
    else:
        form = CrearRecordatorioForm(instance=recordatorio)

    return render(request, 'crear_recordatorio.html', {
        'form': form,
        'residente': recordatorio.residente,
        'editando': True,
    })


@login_required
@require_POST
def eliminar_recordatorio(request, uuid):
    recordatorio = get_object_or_404(
        Recordatorio,
        uuid=uuid,
        residente__funcionario=request.user,
    )
    nombre = recordatorio.nombre
    recordatorio.delete()
    messages.success(request, f"Recordatorio «{nombre}» eliminado.")
    return redirect("funcionarios:funcionario")


@login_required
def eventos_calendario(request, uuid):
    residente = get_object_or_404(Residente, uuid=uuid)

    rellenar_indefinidos(residente)   # que los indefinidos nunca se queden sin fechas

    fechas = FechaRecordatorio.objects.filter(
        recordatorio__residente=residente
    ).select_related("recordatorio")

    inicio = parse_datetime(request.GET.get("start", ""))
    fin = parse_datetime(request.GET.get("end", ""))
    if inicio and fin:
        fechas = fechas.filter(fecha_hora__gte=inicio, fecha_hora__lt=fin)

    eventos = [
        {
            "id": f.id,
            "title": f.recordatorio.nombre,
            "start": timezone.localtime(f.fecha_hora).isoformat(),
            "color": "#2f7d5b" if f.cumplido else "#d9a520",
        }
        for f in fechas
    ]
    return JsonResponse(eventos, safe=False)

def recordatorio_correo(recordatorio):
    hoy = timezone.now()
    
    
    recordatorio_hoy = Recordatorio.objects.filter(fecha_inicio=hoy)
    
    if recordatorio_hoy:

        destinatario = Funcionario.objects.filter(rol__in=["tec","enf"], is_active=True)
        
        correos = [fu.email for fu in destinatario if fu.email]
        
        if not correos:
            return
        
        send_mail(
            subject=f"RememberIT",
            message=(
                f"El recordatorio {recordatorio.nombre} está proximo a realizarse.\n "
                f"Recordatorio de residente: {recordatorio.residente.primer_nombre} {recordatorio.residente.apellido_paterno}.\n"
                f"Enfermero asignado: {recordatorio.residente.funcionario.first_name}"
            ),
        )