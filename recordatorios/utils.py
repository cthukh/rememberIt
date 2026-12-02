from datetime import timedelta
from dateutil.relativedelta import relativedelta
from django.db.models import Max, Q
from django.utils import timezone



VENTANA_DIAS = 60   # cuántos días hacia adelante se mantienen creados


def ocurrencia(base, frecuencia, k):
    
    if frecuencia == "DIARIA":
        return base + relativedelta(days=k)
    if frecuencia == "SEMANAL":
        return base + relativedelta(weeks=k)
    if frecuencia == "MENSUAL":
        return base + relativedelta(months=k)  
    return base  


def generar_fechas(recordatorio, dias_adelante=VENTANA_DIAS):
    if recordatorio.fecha_inicio is None:
        return []

    base = timezone.localtime(recordatorio.fecha_inicio)  

    if recordatorio.frecuencia == "UNA":
        return [base]

    if recordatorio.indefinido or recordatorio.fecha_fin is None:
        limite = max(base, timezone.now()) + timedelta(days=dias_adelante)
    else:
        limite = timezone.localtime(recordatorio.fecha_fin)

    fechas, k = [], 0
    while True:
        f = ocurrencia(base, recordatorio.frecuencia, k)
        if f > limite:
            break
        fechas.append(f)
        k += 1
    return fechas


def sincronizar_fechas(recordatorio, dias_adelante=VENTANA_DIAS, desde=None):
    from .models import FechaRecordatorio

    existentes = set(recordatorio.fechas.values_list("fecha_hora", flat=True))
    nuevas = [
        FechaRecordatorio(recordatorio=recordatorio, fecha_hora=f)
        for f in generar_fechas(recordatorio, dias_adelante)
        if f not in existentes and (desde is None or f >= desde)
    ]
    FechaRecordatorio.objects.bulk_create(nuevas)
    return len(nuevas)


def rellenar_indefinidos(residente=None):
    
    from .models import Recordatorio

    limite = timezone.now() + timedelta(days=VENTANA_DIAS // 2)
    qs = Recordatorio.objects.filter(indefinido=True).exclude(frecuencia="UNA")
    if residente is not None:
        qs = qs.filter(residente=residente)

    ids = list(
        qs.values("id")
        .annotate(ultima=Max("fechas__fecha_hora"))
        .filter(Q(ultima__isnull=True) | Q(ultima__lt=limite))
        .values_list("id", flat=True)
    )

    for r in Recordatorio.objects.filter(id__in=ids):
        sincronizar_fechas(r)