import threading
from rest_framework import viewsets, status
from rest_framework.response import Response
from .models import Repository, ResearchSession
from .serializers import RepositorySerializer, ResearchSessionSerializer
from .agent_logic import CodebaseAgent

class RepositoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Repository.objects.all().order_by('-last_analyzed_at')
    serializer_class = RepositorySerializer

class ResearchSessionViewSet(viewsets.ModelViewSet):
    queryset = ResearchSession.objects.all().order_by('-created_at')
    serializer_class = ResearchSessionSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        session = serializer.save()
        
        # Trigger the AI Agent in the background
        def run_agent():
            agent = CodebaseAgent(session.id)
            agent.run()
        
        thread = threading.Thread(target=run_agent)
        thread.start()
        
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
