from django import forms
from django.utils import timezone
from .models import Recordatorio

FORMATO_DT = "%Y-%m-%dT%H:%M"


class CrearRecordatorioForm(forms.ModelForm):
    class Meta:
        model = Recordatorio
        fields = ("nombre", "descripcion", "frecuencia", "fecha_inicio", "fecha_fin", "indefinido")
        labels = {
            "nombre": "NOMBRE RECORDATORIO",
            "descripcion": "DESCRIPCIÓN RECORDATORIO",
            "frecuencia": "FRECUENCIA",
            "fecha_inicio": "FECHA DE INICIO",
            "fecha_fin": "FECHA DE TÉRMINO",
            "indefinido": "Repetir indefinidamente (sin fecha de término)",
        }
        widgets = {
            "fecha_inicio": forms.DateTimeInput(attrs={"type": "datetime-local"}, format=FORMATO_DT),
            "fecha_fin": forms.DateTimeInput(attrs={"type": "datetime-local"}, format=FORMATO_DT),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["fecha_inicio"].required = True      # sin fecha no se crea
        self.fields["fecha_fin"].required = False

        self.fields["fecha_inicio"].input_formats = [FORMATO_DT]
        self.fields["fecha_fin"].input_formats = [FORMATO_DT]

        self.fields["frecuencia"].choices = [
            c for c in Recordatorio.FRECUENCIA_CHOICES if c[0] != "INDEFINIDO"
        ]

        for name, field in self.fields.items():
            if name == "indefinido":
                clase = "form-check-input"
            elif name == "frecuencia":
                clase = "form-select"
            else:
                clase = "form-control"
            field.widget.attrs.setdefault("class", clase)

    def clean(self):
        cleaned = super().clean()
        inicio = cleaned.get("fecha_inicio")
        fin = cleaned.get("fecha_fin")
        frecuencia = cleaned.get("frecuencia")
        indefinido = cleaned.get("indefinido")

        # 1. El inicio no puede ser antes de hoy
        
        if inicio and (not self.instance.pk or "fecha_inicio" in self.changed_data):
            if timezone.localtime(inicio).date() < timezone.localdate():
                self.add_error("fecha_inicio", "La fecha de inicio no puede ser anterior a hoy.")

        # 2. Una sola vez: sin término y sin repetición indefinida
        if frecuencia == "UNA":
            if indefinido:
                self.add_error("indefinido", "Un recordatorio de una sola vez no puede ser indefinido.")
            cleaned["fecha_fin"] = None
            return cleaned

        # 3. Indefinido: se ignora cualquier fecha de término
        if indefinido:
            cleaned["fecha_fin"] = None
            return cleaned

        if frecuencia:
            if not fin:
                self.add_error("fecha_fin", "Indica la fecha de término o marca 'indefinido'.")
            elif inicio and fin < inicio:
                self.add_error("fecha_fin", "La fecha de término no puede ser anterior al inicio.")

        return cleaned