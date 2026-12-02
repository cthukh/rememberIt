from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from .forms import CrearFuncionarioForm, CrearResidenteForm, ActualizarFuncionarioForm
from funcionarios.models import Funcionario

@login_required
def inicio_admin(request):
    user = request.user
    if user.is_superuser == True or user.rol_id==1 and user.is_active == True:
        funcionarios = Funcionario.objects.all()
        return render(request,  'inicio_admin.html', {'funcionarios':funcionarios})

    elif user.is_superuser == False or user.is_active == False:
        return redirect("funcionarios:funcionario")


# ----------------------------------- funcionarios ----------------------------------- 
@login_required
def crear_funcionario(request):
    user = request.user
    if user.is_superuser == True and user.is_active == True:
        if request.method == 'POST':
            form = CrearFuncionarioForm(request.POST)
            if form.is_valid():
                form.save()
                messages.success(request, "Cuenta creada con exito.")
                return redirect("administracion:inicio_admin")
            else:
                messages.error(request, "¡Ocurrio un error al crear la cuenta!")
                return render(request,"crear_funcionario.html", {"form":form})
        else:
            form = CrearFuncionarioForm()
        return render(request,"crear_funcionario.html", {"form":form})

    elif user.is_superuser == False or user.is_active == False:
        return redirect("funcionarios:funcionario")


@login_required
def modificar_funcionario(request, uuid):
    if request.user.is_superuser == True or request.user.rol_id == 1 and request.user.is_active == True:
        user = get_object_or_404(Funcionario, uuid=uuid)
        form = ActualizarFuncionarioForm(request.POST, instance=user)

        if request.method != "POST":
            return redirect("funcionarios:perfil", uuid=uuid)

                
        if form.is_valid():
            form.save()
            messages.success(request, "Los datos de perfil se actualizaron correctamente.")
            return redirect("funcionarios:perfil", uuid=uuid )

        return render(request, "perfil_funcionario.html", {"datUsu": user, "form": form})

    elif request.user.is_superuser == False or request.user.is_active == False:
        return redirect("funcionarios:perfil", uuid=request.user.uuid)


@login_required
@require_POST
def cambiar_estado_funcionario(request, uuid):
    if not request.user.is_superuser or not request.user.is_active:
        return redirect("funcionarios:funcionario")

    funcionario = get_object_or_404(Funcionario, uuid=uuid)
    if funcionario == request.user:
        messages.error(request, "No puedes cambiar el estado de tu propia cuenta.")
    else:
        funcionario.is_active = not funcionario.is_active
        funcionario.save(update_fields=["is_active"])
        estado = "activado" if funcionario.is_active else "desactivado"
        messages.success(request, f"El funcionario fue {estado} correctamente.")

    return redirect("funcionarios:perfil", uuid=uuid)

# ----------------------------------- residentes -----------------------------------
@login_required
def crear_residente(request):
    user = request.user
    if user.is_superuser == True or user.rol_id == 1 and user.is_active == True:
        if request.method == 'POST':
            form = CrearResidenteForm(request.POST)
            if form.is_valid():
                form.save()
                messages.success(request, "Cuenta creada con exito.")
                return redirect('residentes:inicio_residentes')
            else:
                messages.error(request, "¡Ocurrio un error al crear la cuenta!")
                return render(request, 'crear_residente.html', {'form': form})
        else:
            form = CrearResidenteForm()
        return render(request, 'crear_residente.html', {'form': form})

    elif user.is_superuser == False or user.is_active == False:
        return redirect("funcionarios:funcionario")
