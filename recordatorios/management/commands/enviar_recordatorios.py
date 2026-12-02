from django.core.management.base import BaseCommand

from recordatorios.notificaciones import enviar_recordatorios_proximos
from recordatorios.utils import rellenar_indefinidos


class Command(BaseCommand):
    help = "Envía por correo los recordatorios próximos a realizarse"

    def handle(self, *args, **options):
        rellenar_indefinidos()   
        n = enviar_recordatorios_proximos()
        self.stdout.write(f"{n} correo(s) enviado(s)")