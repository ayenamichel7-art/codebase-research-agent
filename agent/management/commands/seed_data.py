from django.core.management.base import BaseCommand
from agent.models import Repository, ResearchSession, AgentFinding

class Command(BaseCommand):
    help = 'Seeds the database with sample data'

    def handle(self, *args, **kwargs):
        # Create a sample repository
        repo, created = Repository.objects.get_or_create(
            url='https://github.com/tiangolo/fastapi',
            defaults={'name': 'fastapi'}
        )
        
        if created:
            self.stdout.write(self.style.SUCCESS(f'Created repository: {repo.name}'))

        # Create a sample session
        session = ResearchSession.objects.create(
            repository=repo,
            question='How does FastAPI handle dependency injection internally?',
            answer='FastAPI uses a dependency injection system based on the `Depends` class and Python type hints. It inspects function signatures at runtime...',
            status='completed',
            total_tokens=1500
        )
        self.stdout.write(self.style.SUCCESS(f'Created session for: {repo.name}'))

        # Create sample findings
        AgentFinding.objects.create(
            session=session,
            thought='I need to list the files in the repository to find where dependency injection is defined.',
            tool_name='list_files',
            tool_input={'path': '.'},
            tool_output='fastapi/, tests/, README.md, ...'
        )

        AgentFinding.objects.create(
            session=session,
            thought='The core logic should be in the fastapi/ directory. I will search for "Depends".',
            tool_name='search_code',
            tool_input={'query': 'class Depends'},
            tool_output='fastapi/params.py: class Depends:\nfastapi/dependencies/utils.py: ...'
        )

        AgentFinding.objects.create(
            session=session,
            thought='I will summarize fastapi/params.py to understand how Depends is structured.',
            tool_name='get_file_summary',
            tool_input={'path': 'fastapi/params.py'},
            tool_output='This file defines the basic parameters for FastAPI, including the Depends class used for DI.'
        )

        AgentFinding.objects.create(
            session=session,
            thought='I found that dependencies are processed in utils.py. Saving this as a key finding.',
            tool_name='save_finding',
            tool_input={'file_path': 'fastapi/dependencies/utils.py', 'note': 'This is the main entry point for dependency resolution logic.'},
            tool_output='This is the main entry point for dependency resolution logic.'
        )

        self.stdout.write(self.style.SUCCESS('Successfully seeded sample data'))
