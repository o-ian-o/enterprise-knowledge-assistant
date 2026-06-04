from django.core.management.base import BaseCommand
from integrations.discord_bot import run_discord_bot

class Command(BaseCommand):
    help = 'Runs the Discord bot for the Enterprise Knowledge Assistant'

    def handle(self, *args, **options):
        self.stdout.write("Starting Discord Bot...")
        run_discord_bot()
