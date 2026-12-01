from django.contrib import admin
from .models import Residente
from administracion.forms import CrearResidenteForm

# Register your models here.
@admin.register(Residente)
class ResidenteAdmin(admin.ModelAdmin):
    form = CrearResidenteForm
    list_display = (
        'rut',
        'primer_nombre',
        'segundo_nombre',
        'apellido_paterno',
        'apellido_materno',
        'fecha_nacimiento',
        'alergias',
        'telefono_emergencias',
        'funcionario',
        'familiar',
        'fecha_creacion',
        )
    