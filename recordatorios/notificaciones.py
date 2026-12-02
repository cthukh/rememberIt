import logging
from datetime import timedelta

from django.core.mail import send_mail
from django.utils import timezone

from .models import FechaRecordatorio
from funcionarios.models import Funcionario   # ajusta a donde esté tu modelo

logger = logging.getLogger(__name__)

AVISO_MINUTOS = 15        
TOLERANCIA_MINUTOS = 30   


def destinatarios(fecha):
    residente = fecha.recordatorio.residente
    asignado = residente.funcionario if residente else None

    if asignado and asignado.is_active and asignado.email:
        return [asignado.email]

    return list(
        Funcionario.objects
        .filter(rol__in=["tec", "enf"], is_active=True)
        .exclude(email="")
        .values_list("email", flat=True)
    )


def armar_mensaje(fecha):
    r = fecha.recordatorio
    res = r.residente
    hora = timezone.localtime(fecha.fecha_hora)

    lineas = [
        f"Recordatorio: {r.nombre}",
        f"Hora: {hora:%d/%m/%Y %H:%M}",
    ]
    if res:
        lineas.append(f"Residente: {res.primer_nombre} {res.apellido_paterno}")
        if res.funcionario:
            nombre = res.funcionario.first_name or res.funcionario.email
            lineas.append(f"Funcionario asignado: {nombre}")
    if r.descripcion:
        lineas.append(f"Detalle: {r.descripcion}")
    return "\n".join(lineas)


def enviar_recordatorios_proximos():
    ahora = timezone.now()

    pendientes = (
        FechaRecordatorio.objects
        .filter(
            cumplido=False,
            notificado=False,
            fecha_hora__lte=ahora + timedelta(minutes=AVISO_MINUTOS),
            fecha_hora__gte=ahora - timedelta(minutes=TOLERANCIA_MINUTOS),
        )
        .select_related("recordatorio__residente__funcionario")
    )

    enviados = 0
    for fecha in pendientes:
        para = destinatarios(fecha)
        if not para:
            logger.warning("Sin destinatarios para la fecha %s", fecha.id)
            continue

        hora = timezone.localtime(fecha.fecha_hora)
        try:
            send_mail(
                subject=f"RememberIt: {fecha.recordatorio.nombre} a las {hora:%H:%M}",
                message=armar_mensaje(fecha),
                from_email=None,             
                recipient_list=para,
                fail_silently=False,
            )
        except Exception:
            logger.exception("No se pudo enviar el correo de la fecha %s", fecha.id)
            continue                          

        fecha.notificado = True              
        fecha.save(update_fields=["notificado"])
        enviados += 1

    return enviados