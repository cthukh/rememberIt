from django import forms
from .models import Residente
from django.contrib.auth.forms import UserCreationForm
from funcionarios.models import Funcionario

class ActualizarResidenteForm(forms.ModelForm):
    class Meta:
        model = Residente
        fields = ("fecha_nacimiento", "alergias", "telefono_emergencias", "funcionario", "familiar")
        labels = {
            "alergias": "Alergias",
            "telefono_emergencias": "Teléfono de emergencias",
            "funcionario": "Funcionario",
            "familiar": "Familiar",
        }
        widgets = {
            "fecha_nacimiento": forms.DateInput(
                format="%Y-%m-%d",
                attrs={"class": "form-control", "type": "date"},
            ),
        }

        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        funcionarios = Funcionario.objects.filter(
            rol__nombre__in=["enf", "tec"],
            is_active=True,
        )
        if self.instance.funcionario_id and not self.instance.funcionario.is_active:
            funcionarios |= Funcionario.objects.filter(pk=self.instance.funcionario_id)
        self.fields["funcionario"].queryset = funcionarios
        
        for name, field in self.fields.items():
            field.widget.attrs.setdefault(
                "class", "form-select" if name == "rol" else "form-control"
            )